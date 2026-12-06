"""Chaque crypto CONTRE LE BTC, à plusieurs échelles de temps (grandes bougies -> petites bougies).

Une « paire » = acheter la crypto et vendre le BTC du même montant (position neutre : le prix du marché s'annule,
il reste l'écart entre la crypto et le BTC). On suit le logarithme du rapport  x = log(prix crypto / prix BTC).

Règles déclarées à l'avance (jamais ajoutées après avoir vu un résultat), par échelle de temps :
  RETOUR   : si x est exceptionnellement haut/bas par rapport à sa moyenne récente, on parie sur le retour (2 seuils x 3 durées)
  TENDANCE : on suit le sens de l'écart des n dernières bougies (3 durées)
  HAUT->BAS (échelles < 1 jour) : les mêmes paris de RETOUR, autorisés seulement dans le sens de la tendance
            de la GRANDE bougie journalière des 30 derniers jours (on regarde d'abord le grand temps, puis le petit)
Chaque échelle est jugée comme avant : 60 % choix / 40 % jamais vu / comparaison au hasard (bougies mélangées).
Comme on teste plusieurs échelles, le seuil de hasard est divisé par le nombre d'échelles (correction de Bonferroni).
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

from . import hyperliquid_data as hl

TF = {   # intervalle : (bougies par jour, bougies par an, durées en bougies)
    "1d": (1, 365, (10, 30, 90)),
    "4h": (6, 2190, (30, 90, 270)),
    "1h": (24, 8760, (24, 72, 240)),
    "15m": (96, 35040, (96, 288, 960)),
}
Z_IN = (1.5, 2.5)
TREND_DAYS = {"1d": 30, "4h": 30, "1h": 30, "15m": 7}   # 15m : seulement 52 jours d'historique, donc tendance sur 7 jours
MIN_TRADES = 20


# --------------------------------------------------------------------------- données
def intraday_closes(coins: list[str], interval: str, cache: str = ".cache_hl", workers: int = 3) -> pd.DataFrame:
    from concurrent.futures import ThreadPoolExecutor
    Path(cache).mkdir(exist_ok=True)

    def one(c):
        f = Path(cache) / f"{c}_{interval}.csv"
        if not f.exists():
            now = int(__import__("time").time() * 1000)
            b = hl._post({"type": "candleSnapshot", "req": {"coin": c, "interval": interval, "startTime": 0, "endTime": now}})
            s = pd.Series({pd.Timestamp(x["t"], unit="ms"): float(x["c"]) for x in b}).sort_index().iloc[:-1]
            s.to_csv(f)
        return c, pd.read_csv(f, index_col=0, parse_dates=True).iloc[:, 0]
    with ThreadPoolExecutor(workers) as ex:
        d = dict(ex.map(one, coins))
    return pd.DataFrame(d)


# --------------------------------------------------------------------------- règles
def daily_trend_sign(x: pd.DataFrame, days: int = 30) -> pd.DataFrame:
    """Sens de la tendance journalière sur `days` jours, connu AVANT chaque journée (on prend la veille)."""
    dx = x.resample("1D").last()
    sign = np.sign(dx - dx.shift(days)).shift(1)
    out = sign.reindex(x.index.normalize())
    out.index = x.index
    return out


def make_rules(x: pd.DataFrame, ns: tuple, topdown: bool, trend_days: int = 30) -> dict[str, pd.DataFrame]:
    """Renvoie {nom de règle: position (+1 = acheter la crypto/vendre BTC, -1 = l'inverse, 0 = rien)}, décidée à la clôture."""
    rules = {}
    dsign = daily_trend_sign(x, trend_days) if topdown else None
    for n in ns:
        m, s = x.rolling(n).mean(), x.rolling(n).std()
        z = (x - m) / s
        for zin in Z_IN:
            raw = pd.DataFrame(np.nan, index=x.index, columns=x.columns)
            raw = raw.mask(z > zin, -1.0).mask(z < -zin, 1.0).mask(z.abs() < 0.5, 0.0)
            state = raw.ffill().fillna(0.0).where(z.notna(), 0.0)
            rules[f"retour(n={n},z={zin})"] = state
            if topdown:
                rules[f"haut→bas retour(n={n},z={zin})"] = state.where(np.sign(state) == dsign, 0.0)
        rules[f"tendance(n={n})"] = np.sign(x - x.shift(n)).fillna(0.0)
    return rules


# --------------------------------------------------------------------------- moteur
def pair_returns(Rc: pd.DataFrame, Rb: pd.Series, Fc: pd.DataFrame, Fb: pd.Series, pos: pd.DataFrame,
                 cost_bps: float, bars_per_day: int) -> pd.DataFrame:
    """Rendement net par bougie. Position +1 = 0,5 en crypto acheté et 0,5 en BTC vendu."""
    pl = pos.shift(1).fillna(0.0)
    gross = pl * 0.5 * Rc.sub(Rb, axis=0)
    fees = pl.diff().abs().fillna(pl.abs()) * cost_bps / 1e4            # 1 unité de position = 1,0 de montant échangé
    funding = pl * 0.5 * Fc.sub(Fb, axis=0) / bars_per_day               # l'acheteur paie, le vendeur touche si taux > 0
    return gross - fees - funding


def _sharpe(r: pd.DataFrame, per_year: int) -> pd.Series:
    sd = r.std()
    return (r.mean() / sd.replace(0, np.nan) * np.sqrt(per_year)).fillna(0.0)


@dataclass
class TFResult:
    interval: str
    n_bars: int
    span: tuple
    days: float
    n_candidates: int
    best: tuple              # (crypto, règle)
    train_sharpe: float
    test_sharpe: float
    test_return: float
    test_dd: float
    p_value: float
    n_null: int
    pos_test_real: int
    pos_test_null_mean: float
    gross_pos_test: int
    table: pd.DataFrame
    accepted: bool
    reasons: list


def _select(Rc, Rb, Fc, Fb, x, interval, cost_bps, cut, topdown=True):
    bars_day, per_year, ns = TF[interval]
    td = TREND_DAYS[interval]
    warm = max(max(ns) + 2, (td + 3) * bars_day if topdown else 0)
    rules = make_rules(x, ns, topdown, td)
    rows = []
    cache = {}
    for name, pos in rules.items():
        net = pair_returns(Rc, Rb, Fc, Fb, pos, cost_bps, bars_day)
        gross = pair_returns(Rc, Rb, Fc, Fb, pos, 0.0, bars_day)
        trades = pos.iloc[warm:cut].diff().abs().gt(0).sum()
        tr, te, gte = _sharpe(net.iloc[warm:cut], per_year), _sharpe(net.iloc[cut:], per_year), _sharpe(gross.iloc[cut:], per_year)
        for c in x.columns:
            rows.append((c, name, float(tr[c]), float(te[c]), float(gte[c]), int(trades[c])))
        cache[name] = net
    t = pd.DataFrame(rows, columns=["crypto", "règle", "sharpe_appr", "sharpe_jamais_vu", "sharpe_jamais_vu_brut", "trades"])
    ok = t[t.trades >= MIN_TRADES]
    best = ok.sort_values("sharpe_appr", ascending=False).iloc[0]
    return t, ok, best, cache


def evaluate_tf(interval: str, Rc: pd.DataFrame, Rb: pd.Series, Fc: pd.DataFrame, Fb: pd.Series, cost_bps: float = 10.0,
                n_null: int = 100, seed: int = 11, n_timeframes: int = 4, min_test_sharpe: float = 0.5,
                max_dd: float = -0.25) -> TFResult:
    bars_day, per_year, ns = TF[interval]
    topdown = interval != "1d"
    x = (np.log1p(Rc).sub(np.log1p(Rb), axis=0)).cumsum()
    cut = int(len(Rc) * 0.6)
    t, ok, best, cache = _select(Rc, Rb, Fc, Fb, x, interval, cost_bps, cut, topdown)
    net_best = cache[best["règle"]][best["crypto"]]
    test = net_best.iloc[cut:]
    eq = (1 + test).cumprod()
    # --- le hasard : on mélange les bougies (mêmes rendements, plus aucun lien dans le temps)
    null_best, null_pos = [], []
    for b in range(n_null):
        perm = np.random.default_rng(seed + b).permutation(len(Rc))
        Rc_s = pd.DataFrame(Rc.to_numpy()[perm], index=Rc.index, columns=Rc.columns)
        Rb_s = pd.Series(Rb.to_numpy()[perm], index=Rb.index)
        Fc_s = pd.DataFrame(Fc.to_numpy()[perm], index=Fc.index, columns=Fc.columns)
        Fb_s = pd.Series(Fb.to_numpy()[perm], index=Fb.index)
        xs = (np.log1p(Rc_s).sub(np.log1p(Rb_s), axis=0)).cumsum()
        _, ok_s, best_s, _ = _select(Rc_s, Rb_s, Fc_s, Fb_s, xs, interval, cost_bps, cut, topdown)
        null_best.append(float(best_s["sharpe_jamais_vu"]))
        null_pos.append(int((ok_s.sharpe_jamais_vu > 0).sum()))
    p = (1 + sum(1 for v in null_best if v >= best["sharpe_jamais_vu"])) / (n_null + 1)
    threshold = 0.05 / n_timeframes
    days = len(Rc) / bars_day
    reasons, accepted = [], True
    if days < 300:
        accepted = False; reasons.append(f"historique trop court pour juger ({days:.0f} jours < 300)")
    if best["sharpe_appr"] <= 0:
        accepted = False; reasons.append("Sharpe d'apprentissage <= 0")
    if best["sharpe_jamais_vu"] < min_test_sharpe:
        accepted = False; reasons.append(f"Sharpe jamais vu {best['sharpe_jamais_vu']:.2f} < {min_test_sharpe}")
    if test.add(1).prod() - 1 <= 0:
        accepted = False; reasons.append("rendement net jamais vu <= 0")
    if float((eq / eq.cummax() - 1).min()) < max_dd:
        accepted = False; reasons.append("perte maximale trop forte")
    if p > threshold:
        accepted = False; reasons.append(f"indiscernable du hasard (p = {p:.3f} > {threshold:.4f} après correction)")
    if accepted:
        reasons.append("a battu le hasard avec la correction du nombre d'échelles")
    return TFResult(interval, len(Rc), (Rc.index[0], Rc.index[-1]), days, len(ok), (best["crypto"], best["règle"]),
                    float(best["sharpe_appr"]), float(best["sharpe_jamais_vu"]), float(test.add(1).prod() - 1),
                    float((eq / eq.cummax() - 1).min()), p, n_null, int((ok.sharpe_jamais_vu > 0).sum()),
                    float(np.mean(null_pos)), int((ok.sharpe_jamais_vu_brut > 0).sum()), ok, accepted, reasons)


def report(results: list[TFResult], cost_bps: float) -> str:
    L = ["# Chaque crypto contre le BTC, de la grande à la petite bougie", "",
         f"31 cryptos contre le BTC · frais supposés {cost_bps:.0f} pb par montant échangé · seuil de hasard corrigé : 0,05 / {len(results)} = {0.05/len(results):.4f}", "",
         "| Échelle | Historique | Candidats | Meilleur (choisi à l'apprentissage) | Sharpe appr. | Sharpe jamais vu | Rendement jamais vu | p (hasard) | Verdict |", "|---|---|---|---|---|---|---|---|---|"]
    for r in results:
        L.append(f"| {r.interval} | {r.days:.0f} j | {r.n_candidates} | {r.best[0]}/BTC · {r.best[1]} | {r.train_sharpe:.2f} | {r.test_sharpe:.2f} | "
                 f"{r.test_return:+.0%} | {r.p_value:.3f} | {'✅' if r.accepted else '❌'} |")
    for r in results:
        t = r.table.sort_values("sharpe_appr", ascending=False).head(5)
        L += ["", f"## Échelle {r.interval} ({r.span[0].date()} → {r.span[1].date()}, {r.n_bars} bougies)", "",
              "Pourquoi : " + " ; ".join(r.reasons), "",
              f"- Candidats avec un Sharpe positif sur la période jamais vue : **{r.pos_test_real}** sur {r.n_candidates} "
              f"(sur des données mélangées : **{r.pos_test_null_mean:.0f}** en moyenne, donc c'est ce que le hasard donne).",
              f"- Avant frais, {r.gross_pos_test} sont positifs : les frais mangent {'une grande part' if r.gross_pos_test > r.pos_test_real * 1.3 else 'peu'} du gain.", "",
              "5 meilleurs à l'apprentissage (information, ne sert pas à choisir) :", "",
              "| Crypto/BTC | Règle | Appr. | Jamais vu |", "|---|---|---|---|"]
        L += [f"| {a.crypto}/BTC | {a.règle} | {a.sharpe_appr:.2f} | {a.sharpe_jamais_vu:.2f} |" for a in t.itertuples()]
    L += ["", "Ceci n'est pas un conseil financier."]
    return "\n".join(L)


def run(n_null: int = 100, cost_bps: float = 10.0, intervals=("1d", "4h", "1h", "15m")) -> str:
    coins = hl.liquid_universe(70, "2024-01-01")
    R, F = hl.download(coins, first_funding_before="2024-01-01", log=lambda *_: None)
    others = [c for c in coins if c != "BTC"]
    results = []
    for iv in intervals:
        if iv == "1d":
            Rd, Fd = R, F
        else:
            px = intraday_closes(coins, iv).dropna(how="any")
            Rd = px.pct_change().dropna()
            Fd = F.reindex(Rd.index.normalize()).ffill()
            Fd.index = Rd.index
            Fd = Fd.fillna(0.0)
        results.append(evaluate_tf(iv, Rd[others], Rd["BTC"], Fd[others], Fd["BTC"], cost_bps, n_null, n_timeframes=len(intervals)))
    return report(results, cost_bps)
