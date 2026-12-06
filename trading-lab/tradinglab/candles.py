"""Agent Chandeliers : les figures de bougies (marteau, avalement, doji...) prédisent-elles le lendemain ?

Pour chaque figure, on mesure le rendement du lendemain (clôture -> clôture) quand elle apparaît,
comparé au rendement moyen de tous les jours. Avec correction du nombre de tests (Bonferroni) :
si on teste 40 combinaisons, il faut un t-stat bien plus élevé que 2 pour être crédible.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from scipy import stats

PATTERNS = ["doji", "hammer", "shooting_star", "bull_engulfing", "bear_engulfing",
            "bull_marubozu", "bear_marubozu", "three_white_soldiers", "three_black_crows"]


def detect(df: pd.DataFrame) -> pd.DataFrame:
    o, h, l, c = df["open"], df["high"], df["low"], df["close"]
    rng = (h - l).replace(0, np.nan)
    body = (c - o).abs()
    lower = (np.minimum(o, c) - l) / rng
    upper = (h - np.maximum(o, c)) / rng
    br = body / rng
    po, pc = o.shift(1), c.shift(1)
    out = pd.DataFrame(index=df.index)
    out["doji"] = br <= 0.1
    out["hammer"] = (lower >= 0.6) & (br <= 0.3) & (upper <= 0.1)
    out["shooting_star"] = (upper >= 0.6) & (br <= 0.3) & (lower <= 0.1)
    out["bull_engulfing"] = (pc < po) & (c > o) & (o <= pc) & (c >= po)
    out["bear_engulfing"] = (pc > po) & (c < o) & (o >= pc) & (c <= po)
    out["bull_marubozu"] = (c > o) & (br >= 0.9)
    out["bear_marubozu"] = (c < o) & (br >= 0.9)
    up = c > o
    out["three_white_soldiers"] = up & up.shift(1) & up.shift(2) & (c > pc) & (pc > c.shift(2))
    dn = c < o
    out["three_black_crows"] = dn & dn.shift(1) & dn.shift(2) & (c < pc) & (pc < c.shift(2))
    return out.fillna(False)


def study(name: str, df: pd.DataFrame, n_tests: int) -> list[dict]:
    nxt = (df["close"].shift(-1) / df["close"] - 1).iloc[:-1]
    base = nxt.mean()
    sig = detect(df).iloc[:-1]
    half = len(nxt) // 2
    rows = []
    for p in PATTERNS:
        m = sig[p]
        r = nxt[m]
        if len(r) < 30:
            continue
        t = stats.ttest_1samp(r - base, 0.0)
        h1, h2 = (nxt[m].iloc[:0] if False else nxt[m & (nxt.index < nxt.index[half])]) - base, \
                 (nxt[m & (nxt.index >= nxt.index[half])]) - base
        rows.append(dict(actif=name, figure=p, n=len(r), excess_bps=(r.mean() - base) * 1e4,
                         t=float(t.statistic), p=float(t.pvalue), p_corr=min(1.0, float(t.pvalue) * n_tests),
                         meme_signe=bool(len(h1) and len(h2) and np.sign(h1.mean()) == np.sign(h2.mean())),
                         base_bps=base * 1e4))
    return rows


def run(datasets: dict[str, pd.DataFrame]) -> pd.DataFrame:
    n_tests = len(datasets) * len(PATTERNS)
    rows = []
    for name, df in datasets.items():
        rows += study(name, df, n_tests)
    return pd.DataFrame(rows), n_tests
