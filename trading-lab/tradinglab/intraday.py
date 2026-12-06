"""Agent Intérieur de bougie : que contient une journée que la bougie journalière ne montre pas ?

Deux questions, testées sur des bougies d'1 heure (Yahoo limite l'historique à ~730 jours) :
 A. DIRECTION : le début de journée prédit-il la fin de journée ? (« momentum intrajournalier »)
 B. VOLATILITÉ : l'agitation mesurée heure par heure prédit-elle mieux l'agitation de demain
    que la simple bougie journalière ?
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from scipy import stats

# actif -> (bougies attendues par jour, nombre d'heures du « début de journée », fuseau)
SPECS = {"BTC-USD": (24, 6, "UTC"), "ETH-USD": (24, 6, "UTC"), "SPY": (7, 1, "America/New_York"), "QQQ": (7, 1, "America/New_York")}


def download_hourly(ticker: str) -> pd.DataFrame:
    import yfinance as yf
    raw = yf.download(ticker, period="730d", interval="1h", auto_adjust=False, progress=False)
    if isinstance(raw.columns, pd.MultiIndex):
        raw.columns = raw.columns.get_level_values(0)
    raw.columns = [c.lower() for c in raw.columns]
    return raw[["open", "high", "low", "close"]].dropna()


def daily_table(h: pd.DataFrame, per_day: int, first_k: int, tz: str) -> pd.DataFrame:
    idx = h.index.tz_convert(tz) if h.index.tz is not None else h.index.tz_localize("UTC").tz_convert(tz)
    h = h.copy(); h.index = idx
    rows = []
    for day, g in h.groupby(h.index.date):
        if len(g) != per_day:                       # on écarte les jours incomplets
            continue
        o0, c = g["open"].iloc[0], g["close"]
        hourly = np.log(g["close"] / g["open"])
        rows.append(dict(day=pd.Timestamp(day), r_first=c.iloc[first_k - 1] / o0 - 1,
                         r_rest=c.iloc[-1] / c.iloc[first_k - 1] - 1, r_day=c.iloc[-1] / o0 - 1,
                         close=c.iloc[-1], rv=float(np.sqrt((hourly ** 2).sum()))))
    return pd.DataFrame(rows).set_index("day")


def direction_test(d: pd.DataFrame) -> dict:
    res = stats.linregress(d["r_first"], d["r_rest"])
    half = len(d) // 2
    s1 = stats.linregress(d["r_first"].iloc[:half], d["r_rest"].iloc[:half]).slope
    s2 = stats.linregress(d["r_first"].iloc[half:], d["r_rest"].iloc[half:]).slope
    return dict(n=len(d), pente=res.slope, corr=res.rvalue, t=res.slope / res.stderr, p=res.pvalue,
                meme_signe_2_moities=bool(np.sign(s1) == np.sign(s2)))


def volatility_test(d: pd.DataFrame) -> dict:
    cc = d["close"].pct_change()
    target = cc.abs().shift(-1)                       # agitation du lendemain (clôture -> clôture)
    x_daily, x_hourly = cc.abs(), d["rv"]
    ok = target.notna() & x_daily.notna()
    r_d = stats.pearsonr(x_daily[ok], target[ok])[0]
    r_h = stats.pearsonr(x_hourly[ok], target[ok])[0]
    return dict(n=int(ok.sum()), r2_bougie_jour=r_d ** 2, r2_heure_par_heure=r_h ** 2)


def run(tickers=tuple(SPECS)) -> str:
    L = ["# Ce qu'il y a à l'intérieur d'une bougie (bougies d'1 heure, ~2 ans)", ""]
    dir_rows, vol_rows = [], []
    for t in tickers:
        per_day, k, tz = SPECS[t]
        d = daily_table(download_hourly(t), per_day, k, tz)
        dr, vr = direction_test(d), volatility_test(d)
        dir_rows.append((t, k, per_day, dr)); vol_rows.append((t, vr))
    n_tests = len(dir_rows)
    L += ["## A. Le début de journée prédit-il la fin de journée ?", "",
          "| Actif | Jours | Début = | Corrélation | t | p | p corrigé | Même signe dans les 2 moitiés |", "|---|---|---|---|---|---|---|---|"]
    for t, k, pd_, r in dir_rows:
        L.append(f"| {t} | {r['n']} | {k} h/{pd_} | {r['corr']:+.3f} | {r['t']:+.2f} | {r['p']:.3f} | {min(1, r['p']*n_tests):.3f} | {'oui' if r['meme_signe_2_moities'] else 'non'} |")
    L += ["", "## B. L'agitation d'hier prédit-elle celle de demain ? (part de variance expliquée, R²)", "",
          "| Actif | Jours | Avec la bougie journalière | Avec les 24 (ou 7) bougies horaires | Gain |", "|---|---|---|---|---|"]
    for t, r in vol_rows:
        L.append(f"| {t} | {r['n']} | {r['r2_bougie_jour']:.1%} | {r['r2_heure_par_heure']:.1%} | {r['r2_heure_par_heure']/max(r['r2_bougie_jour'],1e-9):.1f}x |")
    return "\n".join(L)
