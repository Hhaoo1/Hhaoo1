"""Agents multi-actifs : corrélations, classements entre actifs, arbitrage par paires.

Données : rendements quotidiens (clôture ajustée des dividendes) de ~20 ETF.
Timing  : les poids décidés à la clôture du jour t gagnent le rendement du jour t+1.
Coûts   : frais proportionnels au volume échangé + coût d'emprunt des positions vendeuses.
Juge    : mêmes règles que pour un seul actif (60 % choix / 40 % jamais vu / comparaison au hasard),
          le « hasard » étant ici le MÉLANGE DES JOURS (mêmes corrélations entre actifs le même
          jour, mais plus aucun lien d'un jour à l'autre).
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Callable

import numpy as np
import pandas as pd

from . import backtest

UNIVERSE = ["SPY", "QQQ", "IWM", "EFA", "EEM", "TLT", "IEF", "LQD", "HYG", "GLD", "SLV",
            "USO", "XLE", "XLF", "XLK", "XLV", "XLY", "XLP", "XLU", "VNQ"]
# Paires choisies par la logique économique (jamais par les données, pour ne pas tricher)
PAIRS = [("GLD", "SLV"), ("XLE", "USO"), ("QQQ", "XLK"), ("LQD", "HYG"),
         ("TLT", "IEF"), ("IWM", "SPY"), ("EFA", "EEM")]
CRYPTO_UNIVERSE = ["BTC-USD", "ETH-USD", "XRP-USD", "LTC-USD", "BCH-USD", "XLM-USD",
                   "TRX-USD", "BNB-USD", "ADA-USD", "DOGE-USD", "ETC-USD", "LINK-USD"]
# Paires fixées AVANT de regarder les résultats
CRYPTO_PAIRS = [("ETH-USD", "BTC-USD"), ("LTC-USD", "BCH-USD"), ("XRP-USD", "XLM-USD"), ("BNB-USD", "ETH-USD")]
PERIODS = backtest.TRADING_DAYS     # jours de bourse par an (252) ; 365 pour la crypto
WARMUP = 260


def configure(pairs=None, periods: int = backtest.TRADING_DAYS) -> None:
    """Adapte le labo à un autre marché (paires, nombre de jours par an)."""
    global PAIRS, PERIODS
    if pairs is not None:
        PAIRS = pairs
    PERIODS = periods

MIN_ACTIVE_DAYS = 60


# ----------------------------------------------------------------------------- données
def download_returns(tickers: list[str] | None = None, start: str = "2010-01-01", drop_last: bool = False) -> pd.DataFrame:
    import yfinance as yf
    tickers = tickers or UNIVERSE
    raw = yf.download(tickers, start=start, auto_adjust=True, progress=False)["Close"]
    px = raw.dropna(how="any")
    missing = [t for t in tickers if t not in px.columns]
    if missing:
        raise RuntimeError(f"Actifs sans données : {missing}")
    if drop_last:                      # la bougie du jour n'est pas terminée (crypto : 24h/24)
        px = px.iloc[:-1]
    return px[tickers].pct_change().dropna()


def load_returns_csv(path: str) -> pd.DataFrame:
    px = pd.read_csv(path, index_col=0, parse_dates=True).sort_index().dropna(how="any")
    return px.pct_change().dropna() if (px > 5).all().all() else px


def synthetic_universe(n: int = 2500, seed: int = 0, planted: bool = False) -> pd.DataFrame:
    """Univers simulé : un facteur de marché commun + du bruit propre à chaque actif.
    planted=True : les 7 paires ont un écart qui revient vers sa moyenne (vrai avantage de paires)."""
    rng = np.random.default_rng(seed)
    market = rng.normal(0.0003, 0.008, n)
    beta = rng.uniform(0.3, 1.2, len(UNIVERSE))
    R = market[:, None] * beta + rng.normal(0, 0.006, (n, len(UNIVERSE)))
    df = pd.DataFrame(R, columns=UNIVERSE, index=pd.bdate_range("2010-01-01", periods=n))
    if planted:
        for a, b in PAIRS:           # chaque paire a un écart qui revient vers sa moyenne
            s = np.zeros(n)
            for t in range(1, n):
                s[t] = 0.9 * s[t - 1] + rng.normal(0, 0.005)
            df[b] = df[a].to_numpy() + np.diff(s, prepend=0.0) + rng.normal(0, 0.001, n)
    return df


def shuffled_days(R: pd.DataFrame, seed: int) -> pd.DataFrame:
    perm = np.random.default_rng(seed).permutation(len(R))
    return pd.DataFrame(R.to_numpy()[perm], index=R.index, columns=R.columns)


def shuffled_pair(R: pd.DataFrame, F: pd.DataFrame, seed: int):
    perm = np.random.default_rng(seed).permutation(len(R))
    return (pd.DataFrame(R.to_numpy()[perm], index=R.index, columns=R.columns),
            pd.DataFrame(F.to_numpy()[perm], index=F.index, columns=F.columns))


# ----------------------------------------------------------------------------- stratégies
@dataclass(frozen=True)
class MStrategy:
    name: str
    fn: Callable[..., pd.DataFrame]   # (log-prix, rendements[, financement]) -> poids
    needs_funding: bool = False

    def weights(self, R: pd.DataFrame, F: pd.DataFrame | None = None) -> pd.DataFrame:
        P = np.log1p(R).cumsum()
        out = self.fn(P, R, F) if self.needs_funding else self.fn(P, R)
        return out.fillna(0.0)


def _rank_weights(score: pd.DataFrame, k: int, rebal: int) -> pd.DataFrame:
    W = np.zeros(score.shape)
    S = score.to_numpy()
    last = np.zeros(score.shape[1])
    for i in range(len(S)):
        if i % rebal == 0:
            row = S[i]
            ok = ~np.isnan(row)
            last = np.zeros(len(row))
            if ok.sum() >= 2 * k:
                order = np.argsort(np.where(ok, row, np.nan))
                order = order[ok[order]]
                last[order[-k:]] = 0.5 / k
                last[order[:k]] = -0.5 / k
        W[i] = last
    return pd.DataFrame(W, index=score.index, columns=score.columns)


def xs_momentum(lookback: int, skip: int, k: int, rebal: int) -> MStrategy:
    return MStrategy(f"xs_momentum(L={lookback},skip={skip},rebal={rebal})",
                     lambda P, R: _rank_weights(P.shift(skip) - P.shift(lookback), k, rebal))


def xs_reversal(lookback: int, k: int, rebal: int) -> MStrategy:
    return MStrategy(f"xs_reversal(L={lookback},rebal={rebal})",
                     lambda P, R: _rank_weights(-(P - P.shift(lookback)), k, rebal))


def ts_trend(lookback: int, long_only: bool, rebal: int = 5) -> MStrategy:
    def fn(P, R):
        sign = np.sign(P - P.rolling(lookback).mean())
        if long_only:
            sign = sign.clip(lower=0)
        invvol = 1 / R.rolling(60).std()
        raw = (sign * invvol).where(P.rolling(lookback).mean().notna())
        w = raw.div(invvol.sum(axis=1), axis=0)
        keep = pd.Series(np.arange(len(w)) % rebal == 0, index=w.index)
        return w.where(keep).ffill()
    return MStrategy(f"ts_trend(L={lookback},{'long' if long_only else 'long/short'})", fn)


def pairs(z_in: float, window: int) -> MStrategy:
    def fn(P, R):
        W = pd.DataFrame(0.0, index=P.index, columns=P.columns)
        usable = [(a, b) for a, b in PAIRS if a in P.columns and b in P.columns]
        for a, b in usable:
            spread = P[a] - P[b]
            z = ((spread - spread.rolling(window).mean()) / spread.rolling(window).std()).to_numpy()
            state, st = np.zeros(len(z)), 0
            for i, zi in enumerate(z):
                if np.isnan(zi):
                    st = 0
                elif st == 0:
                    st = 1 if zi < -z_in else (-1 if zi > z_in else 0)
                elif abs(zi) < 0.5 or abs(zi) > 4.0:
                    st = 0
                state[i] = st
            W[a] += state * 0.5 / len(usable)
            W[b] -= state * 0.5 / len(usable)
        return W
    return MStrategy(f"pairs(z={z_in},fenêtre={window})", fn)


def funding_xs(window: int, k: int, rebal: int) -> MStrategy:
    """Achète les contrats au financement le plus BAS, vend ceux au financement le plus HAUT
    (le vendeur touche le financement). Le gain de financement est compté dans le moteur."""
    return MStrategy(f"funding_xs(fenêtre={window},rebal={rebal})",
                     lambda P, R, F: _rank_weights(-F.rolling(window).mean(), k, rebal), needs_funding=True)


def funding_extreme(threshold_annual: float, window: int = 7) -> MStrategy:
    """Vend les contrats dont le financement annualisé dépasse le seuil (foule trop acheteuse),
    achète ceux sous l'opposé du seuil. Poids égaux, exposition brute <= 1."""
    def fn(P, R, F):
        avg = F.rolling(window).mean() * 365
        w = pd.DataFrame(0.0, index=F.index, columns=F.columns)
        w[avg > threshold_annual] = -1.0
        w[avg < -threshold_annual] = 1.0
        w = w.where(avg.notna(), 0.0)
        return w / F.shape[1]
    return MStrategy(f"funding_extreme(seuil={threshold_annual:.0%})", fn, needs_funding=True)


def candidates(with_funding: bool = False) -> list[MStrategy]:
    out: list[MStrategy] = []
    for L in (63, 126, 252):
        for rebal in (5, 21):
            out.append(xs_momentum(L, 21, 5, rebal))
    for L in (1, 2, 5):
        for rebal in (1, 5):
            out.append(xs_reversal(L, 5, rebal))
    for L in (50, 100, 200):
        for lo in (True, False):
            out.append(ts_trend(L, lo))
    for z in (1.5, 2.0, 2.5):
        for w in (60, 120):
            out.append(pairs(z, w))
    if with_funding:
        for window in (3, 7, 21):
            for rebal in (1, 7):
                out.append(funding_xs(window, 3, rebal))
        for thr in (0.2, 0.5):
            out.append(funding_extreme(thr))
    return out


# ----------------------------------------------------------------------------- moteur
def run(W: pd.DataFrame, R: pd.DataFrame, cost_bps: float = 2.0, borrow_bps_year: float = 30.0,
        F: pd.DataFrame | None = None) -> pd.Series:
    Wl = W.shift(1).fillna(0.0)
    gross = (Wl * R).sum(axis=1)
    turnover = Wl.diff().abs().sum(axis=1).fillna(0.0)
    borrow = Wl.clip(upper=0).abs().sum(axis=1) * borrow_bps_year / 1e4 / PERIODS
    funding = (Wl * F).sum(axis=1) if F is not None else 0.0     # long paie, short reçoit si taux > 0
    return gross - turnover * cost_bps / 1e4 - borrow - funding


# ----------------------------------------------------------------------------- juge
@dataclass
class MSelection:
    strategy: MStrategy
    train: backtest.Metrics
    test: backtest.Metrics
    table: list          # (nom, sharpe_train, sharpe_test) pour tous les candidats
    n_candidates: int


@dataclass
class MVerdict:
    accepted: bool
    reasons: list
    selection: MSelection
    null_scores: list
    p_value: float
    managed: backtest.Metrics | None = None


def select(R: pd.DataFrame, cost_bps: float = 2.0, train_frac: float = 0.6,
           strategies: list[MStrategy] | None = None, borrow_bps: float = 30.0,
           F: pd.DataFrame | None = None) -> MSelection:
    strategies = strategies or candidates(with_funding=F is not None)
    cut = int(len(R) * train_frac)
    table, best = [], None
    for s in strategies:
        W = s.weights(R, F)
        r = run(W, R, cost_bps, borrow_bps, F)
        active = (W.abs().sum(axis=1) > 0)
        tr = backtest.metrics(r.iloc[WARMUP:cut], periods=PERIODS)
        te = backtest.metrics(r.iloc[cut:], periods=PERIODS)
        table.append((s.name, tr.sharpe, te.sharpe))
        if active.iloc[WARMUP:cut].sum() < MIN_ACTIVE_DAYS:
            continue
        if best is None or tr.sharpe > best[1].sharpe:
            best = (s, tr, te)
    if best is None:
        raise ValueError("Aucune stratégie assez active pour être évaluée.")
    return MSelection(best[0], best[1], best[2], table, len(strategies))


def evaluate(R: pd.DataFrame, cost_bps: float = 2.0, n_null: int = 40, seed: int = 321, borrow_bps: float = 30.0,
             F: pd.DataFrame | None = None,
             min_test_sharpe: float = 0.5, max_test_drawdown: float = -0.25) -> MVerdict:
    sel = select(R, cost_bps, borrow_bps=borrow_bps, F=F)
    null = []
    for b in range(n_null):
        if F is None:
            null.append(select(shuffled_days(R, seed + b), cost_bps, borrow_bps=borrow_bps).test.sharpe)
        else:
            Rs, Fs = shuffled_pair(R, F, seed + b)
            null.append(select(Rs, cost_bps, borrow_bps=borrow_bps, F=Fs).test.sharpe)
    p = (1 + sum(1 for x in null if x >= sel.test.sharpe)) / (n_null + 1)
    reasons, ok = [], True
    if sel.train.sharpe <= 0:
        ok = False; reasons.append("Sharpe d'apprentissage <= 0")
    if sel.test.sharpe < min_test_sharpe:
        ok = False; reasons.append(f"Sharpe hors échantillon {sel.test.sharpe:.2f} < {min_test_sharpe}")
    if sel.test.total_return <= 0:
        ok = False; reasons.append("rendement net hors échantillon <= 0 (après frais)")
    if sel.test.max_drawdown < max_test_drawdown:
        ok = False; reasons.append(f"perte maximale {sel.test.max_drawdown:.0%} pire que {max_test_drawdown:.0%}")
    if p > 0.05:
        ok = False; reasons.append(f"indiscernable du hasard (p = {p:.2f} > 0.05)")
    if ok:
        reasons.append("a battu 95 % des tirages de hasard, après frais, sur des données jamais vues")
    return MVerdict(ok, reasons, sel, null, p)


def _fmt(m) -> str:
    return (f"Sharpe {m.sharpe:.2f} · rendement {m.total_return:+.1%} · pire baisse {m.max_drawdown:.0%}")


def report(label: str, R: pd.DataFrame, v: MVerdict, cost_bps: float = 2.0, borrow_bps: float = 30.0,
           F: pd.DataFrame | None = None) -> str:
    s = v.selection
    pos_test = sum(1 for _, _, te in s.table if te > 0)
    top = sorted(s.table, key=lambda x: -x[1])[:6]
    L = [f"# Rapport multi-actifs : {label}", "",
         f"**Verdict : {'✅ ACCEPTÉE pour le test en argent fictif' if v.accepted else '❌ REFUSÉE'}**", "",
         f"{R.shape[1]} actifs · {len(R)} jours ({R.index[0].date()} → {R.index[-1].date()}) · "
         f"{s.n_candidates} stratégies · frais {cost_bps} pb par achat/vente + {borrow_bps/100:.2f} %/an d'emprunt sur les ventes à découvert", "",
         f"Une seule retenue (choisie sur les 60 % premiers jours) : `{s.strategy.name}`", "",
         "## Résultats", "",
         f"- Apprentissage : {_fmt(s.train)}",
         f"- **Jamais vu (40 %)** : {_fmt(s.test)}", "",
         "## Le hasard seul", "",
         f"Sur {len(v.null_scores)} jeux aux jours mélangés, la même chasse a donné un Sharpe médian de "
         f"{sorted(v.null_scores)[len(v.null_scores)//2]:.2f} et un maximum de {max(v.null_scores):.2f}. "
         f"Probabilité que ce soit du hasard : **{v.p_value:.2f}**.", "",
         "## Pourquoi ce verdict", ""]
    L += [f"- {r}" for r in v.reasons]
    if F is not None:
        cut = int(len(R) * 0.6)
        W = s.strategy.weights(R, F)
        with_f = run(W, R, cost_bps, borrow_bps, F).iloc[cut:]
        no_f = run(W, R, cost_bps, borrow_bps, None).iloc[cut:]
        L += ["", "## D'où vient le gain (période jamais vue)", "",
              f"- Prix et frais seuls : {no_f.sum():+.1%} (somme des rendements quotidiens)",
              f"- Financement touché ou payé : {(with_f - no_f).sum():+.1%}"]
    L += ["", "## Pour information (ne sert PAS à choisir)", "",
          f"{pos_test} stratégies sur {s.n_candidates} ont un Sharpe positif sur la période jamais vue. "
          "Les 6 meilleures à l'apprentissage :", "",
          "| Stratégie | Sharpe apprentissage | Sharpe jamais vu |", "|---|---|---|"]
    L += [f"| `{n}` | {a:.2f} | {b:.2f} |" for n, a, b in top]
    L += ["", "Même acceptée, une stratégie doit tourner 3 à 6 mois en argent fictif avant toute somme réelle. "
          "Ceci n'est pas un conseil financier."]
    return "\n".join(L)
