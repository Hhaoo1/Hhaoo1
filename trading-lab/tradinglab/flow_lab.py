"""Flux d'ordres par bougie (« footprint allégé ») : qui frappe au marché, les acheteurs ou les vendeurs ?

Données : bougies Binance (comptant, USDT). Chaque bougie donne le volume total ET le volume acheté au marché (acheteur agressif),
donc le DELTA = achats agressifs - ventes agressives. On n'a PAS la répartition par niveau de prix à l'intérieur de la bougie
(pas de point de contrôle, pas de déséquilibres par niveau) : c'est la limite de cette version.

Règles déclarées à l'avance (jamais ajoutées après un résultat), décidées à la clôture d'une bougie, exécutées sur la suivante :
  SUIVRE(n)       : sens du delta moyen des n dernières bougies  (la pression agressive se prolonge)         3 durées
  CONTRER(n)      : sens opposé                                                                                3 durées
  ABSORPTION(z)   : delta exceptionnel (z > seuil) alors que le prix ne bouge presque pas -> on parie CONTRE le delta
                    (un gros ordre passif a absorbé la pression), tenu 4 bougies                                2 seuils
  DIVERGENCE(n)   : le prix monte mais le delta cumulé baisse (ou l'inverse) -> on parie dans le sens du delta cumulé  3 durées
Total : 11 règles par échelle de temps. Un seul panier par échelle (toutes les cryptos, poids égaux).
Jugement : 60 % choix / 40 % jamais vu ; hasard = on décale le delta dans le temps (rotation circulaire par crypto),
ce qui coupe le lien delta-prix tout en gardant la structure ; seuil divisé par le nombre d'échelles (Bonferroni).
"""
from __future__ import annotations

import time
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd
import requests

API = "https://data-api.binance.vision/api/v3/klines"
COINS = ["BTC", "ETH", "SOL", "XRP", "DOGE", "ADA", "AVAX", "LINK", "LTC", "BNB",
         "TRX", "DOT", "NEAR", "ATOM", "UNI", "AAVE", "ARB", "OP", "APT", "SUI"]
TF = {   # intervalle : (bougies par jour, bougies par an, durées en bougies, début de l'historique)
    "1d": (1, 365, (3, 7, 14), "2023-06-01"),
    "4h": (6, 2190, (6, 18, 42), "2023-06-01"),
    "1h": (24, 8760, (12, 48, 168), "2023-06-01"),
    "15m": (96, 35040, (16, 64, 192), "2025-06-01"),
}
Z_ABS = (1.5, 2.5)
ABS_HOLD = 4
LOOK = 200            # fenêtre pour normaliser le delta et le mouvement de prix
MIN_TRADES = 30


# --------------------------------------------------------------------------- données
def _fetch(sym: str, interval: str, start_ms: int, end_ms: int) -> pd.DataFrame:
    rows, t = [], start_ms
    while t < end_ms:
        for k in range(5):
            try:
                r = requests.get(API, params=dict(symbol=sym, interval=interval, startTime=t, limit=1000), timeout=30)
                d = r.json()
                if isinstance(d, list):
                    break
            except requests.RequestException:
                d = None
            time.sleep(1 + k)
        else:
            raise RuntimeError(f"{sym} {interval}: réponse inattendue {d!r:.100}")
        if not d:
            break
        rows += d
        t = d[-1][0] + 1
        if len(d) < 1000:
            break
    df = pd.DataFrame(rows, columns=["t", "o", "h", "l", "c", "v", "ct", "qv", "n", "tb", "tqb", "x"]).astype(
        {"t": "int64", "c": float, "v": float, "tb": float})
    df.index = pd.to_datetime(df.t, unit="ms")
    return df[["c", "v", "tb"]]


def download(coins: list[str], interval: str, cache: str = ".cache_flow", workers: int = 4):
    """Renvoie (clôtures, volumes, volumes acheteurs agressifs), seulement les bougies terminées, alignées sur toutes les cryptos."""
    Path(cache).mkdir(exist_ok=True)
    start = int(pd.Timestamp(TF[interval][3]).timestamp() * 1000)
    now = int(time.time() * 1000)
    step = {"1d": 86400, "4h": 14400, "1h": 3600, "15m": 900}[interval] * 1000
    end = now - now % step                         # on exclut la bougie en cours

    def one(c):
        f = Path(cache) / f"{c}_{interval}.csv.gz"
        if f.exists():
            return c, pd.read_csv(f, index_col=0, parse_dates=True)
        df = _fetch(c + "USDT", interval, start, end)
        df = df[df.index < pd.Timestamp(end, unit="ms")]
        df.to_csv(f)
        return c, df
    with ThreadPoolExecutor(workers) as ex:
        d = dict(ex.map(one, coins))
    C = pd.DataFrame({c: d[c].c for c in coins}).dropna()
    V = pd.DataFrame({c: d[c].v for c in coins}).reindex(C.index)
    TB = pd.DataFrame({c: d[c].tb for c in coins}).reindex(C.index)
    return C, V, TB


# --------------------------------------------------------------------------- règles
def make_rules(C: pd.DataFrame, V: pd.DataFrame, TB: pd.DataFrame, ns: tuple) -> dict[str, pd.DataFrame]:
    """{nom: position (+1 achat, -1 vente à découvert, 0 rien)} décidée à la clôture de chaque bougie (n'utilise que le passé)."""
    ret = C.pct_change()
    dv = 2 * TB - V                                            # delta en unités de crypto
    d = (dv / V.replace(0, np.nan)).fillna(0.0)                # delta relatif, entre -1 et +1
    rules = {}
    for n in ns:
        m = d.rolling(n).mean()
        rules[f"suivre(n={n})"] = np.sign(m).fillna(0.0)
        rules[f"contrer(n={n})"] = -np.sign(m).fillna(0.0)
        cvd, dpx = dv.rolling(n).sum(), C - C.shift(n)
        div = (np.sign(cvd) != np.sign(dpx)) & cvd.notna() & dpx.notna()
        rules[f"divergence(n={n})"] = np.sign(cvd).where(div, 0.0).fillna(0.0)
    dz = (d - d.rolling(LOOK).mean()) / d.rolling(LOOK).std()
    rz = ret / ret.rolling(LOOK).std()
    for z in Z_ABS:
        sig = (-np.sign(dz)).where((dz.abs() > z) & (rz.abs() < 0.5), np.nan)
        rules[f"absorption(z={z})"] = sig.ffill(limit=ABS_HOLD - 1).fillna(0.0)
    return rules


def net_returns(R: pd.DataFrame, pos: pd.DataFrame, cost_bps: float) -> pd.DataFrame:
    pl = pos.shift(1).fillna(0.0)                              # décidé à la clôture t, gagne la bougie t+1
    return pl * R - pl.diff().abs().fillna(pl.abs()) * cost_bps / 1e4


def _sharpe(r: pd.Series, per_year: int) -> float:
    sd = r.std()
    return float(r.mean() / sd * np.sqrt(per_year)) if sd and sd > 0 else 0.0


@dataclass
class TFResult:
    interval: str
    n_bars: int
    span: tuple
    days: float
    n_candidates: int
    best: str
    train_sharpe: float
    test_sharpe: float
    test_sharpe_gross: float
    test_return: float
    test_dd: float
    hold_sharpe: float
    p_value: float
    n_null: int
    by_coin: pd.Series
    table: pd.DataFrame
    accepted: bool
    reasons: list


def _select(C, V, TB, interval, cost_bps, cut):
    bars_day, per_year, ns, _ = TF[interval]
    R = C.pct_change()
    warm = LOOK + max(ns) + 2
    rows, nets = [], {}
    for name, pos in make_rules(C, V, TB, ns).items():
        net = net_returns(R, pos, cost_bps)
        basket = net.mean(axis=1)
        gross = net_returns(R, pos, 0.0).mean(axis=1)
        trades = int(pos.iloc[warm:cut].diff().abs().gt(0).sum().sum())
        rows.append((name, _sharpe(basket.iloc[warm:cut], per_year), _sharpe(basket.iloc[cut:], per_year),
                     _sharpe(gross.iloc[cut:], per_year), trades))
        nets[name] = net
    t = pd.DataFrame(rows, columns=["règle", "sharpe_appr", "sharpe_jamais_vu", "sharpe_jamais_vu_brut", "trades"])
    ok = t[t.trades >= MIN_TRADES]
    return t, ok.sort_values("sharpe_appr", ascending=False).iloc[0], nets


def _rotate(df: pd.DataFrame, rng) -> pd.DataFrame:
    """Hasard : chaque crypto garde son delta mais décalé dans le temps (rotation circulaire d'au moins 2 semaines)."""
    n = len(df)
    out = {}
    for c in df.columns:
        k = int(rng.integers(max(n // 20, 14), n - max(n // 20, 14)))
        out[c] = np.roll(df[c].to_numpy(), k)
    return pd.DataFrame(out, index=df.index)


def evaluate_tf(interval: str, C: pd.DataFrame, V: pd.DataFrame, TB: pd.DataFrame, cost_bps: float = 10.0, n_null: int = 120,
                seed: int = 5, n_timeframes: int = 4, min_test_sharpe: float = 0.5, max_dd: float = -0.25) -> TFResult:
    bars_day, per_year, ns, _ = TF[interval]
    cut = int(len(C) * 0.6)
    t, best, nets = _select(C, V, TB, interval, cost_bps, cut)
    net = nets[best["règle"]]
    test = net.mean(axis=1).iloc[cut:]
    eq = (1 + test).cumprod()
    R = C.pct_change()
    hold = _sharpe(R.mean(axis=1).iloc[cut:], per_year)
    null_best = []
    for b in range(n_null):
        rng = np.random.default_rng(seed + b)
        # delta décalé dans le temps (le volume et le prix restent ceux d'origine) ; volume acheteur reconstruit, borné à [0, volume]
        dv_s = _rotate(2 * TB - V, rng)
        TB_new = ((V + dv_s) / 2).clip(lower=0.0).clip(upper=V)
        null_best.append(float(_select(C, V, TB_new, interval, cost_bps, cut)[1]["sharpe_jamais_vu"]))
    p = (1 + sum(1 for v in null_best if v >= best["sharpe_jamais_vu"])) / (n_null + 1)
    threshold = 0.05 / n_timeframes
    days = len(C) / bars_day
    reasons, accepted = [], True
    if days < 300:
        accepted = False; reasons.append(f"historique trop court pour juger ({days:.0f} jours < 300)")
    if best["sharpe_appr"] <= 0:
        accepted = False; reasons.append("Sharpe d'apprentissage <= 0")
    if best["sharpe_jamais_vu"] < min_test_sharpe:
        accepted = False; reasons.append(f"Sharpe jamais vu {best['sharpe_jamais_vu']:.2f} < {min_test_sharpe}")
    if eq.iloc[-1] - 1 <= 0:
        accepted = False; reasons.append("rendement net jamais vu <= 0")
    dd = float((eq / eq.cummax() - 1).min())
    if dd < max_dd:
        accepted = False; reasons.append(f"perte maximale {dd:.0%} trop forte")
    if p > threshold:
        accepted = False; reasons.append(f"indiscernable du hasard (p = {p:.3f} > {threshold:.4f} après correction)")
    if accepted:
        reasons.append("a battu le hasard avec la correction du nombre d'échelles")
    by_coin = pd.Series({c: _sharpe(net[c].iloc[cut:], per_year) for c in C.columns})
    return TFResult(interval, len(C), (C.index[0], C.index[-1]), days, len(t[t.trades >= MIN_TRADES]), best["règle"],
                    float(best["sharpe_appr"]), float(best["sharpe_jamais_vu"]), float(best["sharpe_jamais_vu_brut"]),
                    float(eq.iloc[-1] - 1), dd, hold, p, n_null, by_coin, t[t.trades >= MIN_TRADES], accepted, reasons)


def report(results: list[TFResult], cost_bps: float, n_coins: int) -> str:
    L = ["# Flux d'ordres par bougie (delta acheteurs/vendeurs) : footprint allégé", "",
         f"{n_coins} cryptos Binance (comptant) · panier à poids égaux · frais supposés {cost_bps:.0f} pb par montant échangé · "
         f"seuil de hasard corrigé : 0,05 / {len(results)} = {0.05/len(results):.4f}", "",
         "Limite : le delta est connu par BOUGIE, pas par niveau de prix : ni point de contrôle, ni déséquilibres par niveau.", "",
         "| Échelle | Historique | Règles | Choisie à l'apprentissage | Sharpe appr. | Sharpe jamais vu (net) | avant frais | Acheter-garder | Rendement jamais vu | p (hasard) | Verdict |",
         "|---|---|---|---|---|---|---|---|---|---|---|"]
    for r in results:
        L.append(f"| {r.interval} | {r.days:.0f} j | {r.n_candidates} | {r.best} | {r.train_sharpe:.2f} | {r.test_sharpe:.2f} | "
                 f"{r.test_sharpe_gross:.2f} | {r.hold_sharpe:.2f} | {r.test_return:+.0%} | {r.p_value:.3f} | {'✅' if r.accepted else '❌'} |")
    for r in results:
        t = r.table.sort_values("sharpe_appr", ascending=False)
        L += ["", f"## Échelle {r.interval} ({r.span[0].date()} → {r.span[1].date()}, {r.n_bars} bougies)", "",
              "Pourquoi : " + " ; ".join(r.reasons), "",
              f"- Règles à Sharpe positif sur la période jamais vue : {int((t.sharpe_jamais_vu > 0).sum())} sur {len(t)} (net) ; "
              f"{int((t.sharpe_jamais_vu_brut > 0).sum())} avant frais.", "",
              "Toutes les règles (information ; le choix s'est fait sur la colonne « appr. » seule) :", "",
              "| Règle | Appr. | Jamais vu | Jamais vu avant frais | Trades |", "|---|---|---|---|---|"]
        L += [f"| {a.règle} | {a.sharpe_appr:.2f} | {a.sharpe_jamais_vu:.2f} | {a.sharpe_jamais_vu_brut:.2f} | {a.trades} |" for a in t.itertuples()]
        L += ["", "Sharpe jamais vu de la règle choisie, crypto par crypto (information, pas un choix) : " +
              ", ".join(f"{c} {v:.1f}" for c, v in r.by_coin.items())]
    L += ["", "Ceci n'est pas un conseil financier."]
    return "\n".join(L)


def run(n_null: int = 120, cost_bps: float = 10.0, intervals=("1d", "4h", "1h", "15m"), coins=None) -> str:
    coins = coins or COINS
    results = []
    for iv in intervals:
        C, V, TB = download(coins, iv)
        results.append(evaluate_tf(iv, C, V, TB, cost_bps, n_null, n_timeframes=len(intervals)))
    return report(results, cost_bps, len(coins))
