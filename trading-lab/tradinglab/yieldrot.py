"""YIELDROT-01 (carte gelée : signals/carte_yieldrot.md)."""
from __future__ import annotations
import json, os, time
import numpy as np, pandas as pd, requests
C = ".cache_yieldrot"; SW, HYST, COST = 7, 1.0, 0.001
D = ("2024-01-01", "2025-06-30"); F = ("2025-07-01", None)

def load() -> pd.DataFrame:
    f = f"{C}/apy.pkl"
    if os.path.exists(f): return pd.read_pickle(f)
    os.makedirs(C, exist_ok=True)
    pools = requests.get("https://yields.llama.fi/pools", timeout=90).json()["data"]
    sel = [x for x in pools if x.get("stablecoin") and x["tvlUsd"] >= 2e8]
    cols = {}
    for x in sel:
        for k in range(3):
            try:
                c = requests.get(f"https://yields.llama.fi/chart/{x['pool']}", timeout=60).json()["data"]; break
            except Exception: c = []; time.sleep(3)
        s = pd.Series({pd.Timestamp(r["timestamp"][:10]): (r.get("apyBase") if r.get("apyBase") is not None else np.nan) for r in c}).groupby(level=0).last()
        if s.notna().sum() >= 400: cols[f"{x['project']}|{x['chain']}|{x['symbol']}"] = s
    df = pd.DataFrame(cols).sort_index(); df.to_pickle(f); return df

def rot(df, start, end, rng=None, dates=None):
    """Vraie règle (rng=None) ou hasard : mêmes dates de changement (dates), pool d'arrivée tiré au hasard."""
    d = df.loc[start:end]; ma = df.rolling(SW, min_periods=5).mean().shift(1).loc[start:end]
    cur, ret, sw = None, [], []
    for t in d.index:
        m = ma.loc[t].dropna()
        if len(m) == 0 or pd.isna(d.loc[t]).all(): ret.append(0.0); continue
        c = 0.0
        if rng is None:
            best = m.idxmax()
            if cur is None or pd.isna(m.get(cur)): cur = best
            elif m[best] - m[cur] > HYST: cur, c = best, COST; sw.append(t)
        else:
            if cur is None or pd.isna(m.get(cur)): cur = rng.choice(list(m.index))
            elif t in dates: cur, c = rng.choice(list(m.index)), COST
        a = d.loc[t, cur]; ret.append((0.0 if pd.isna(a) else a) / 100 / 365 - c)
    return pd.Series(ret, index=d.index), sw

def tbill(start, end):
    r = requests.get("https://query1.finance.yahoo.com/v8/finance/chart/%5EIRX", params=dict(range="5y", interval="1d"), headers={"User-Agent": "Mozilla/5.0"}, timeout=30).json()["chart"]["result"][0]
    s = pd.Series(r["indicators"]["quote"][0]["close"], index=pd.to_datetime(r["timestamp"], unit="s").normalize()).dropna()
    return s.loc[start:end].mean() / 100

def ann(r): return float(r.mean() * 365)

def stage(df, per):
    r, sw = rot(df, *per); n = len(r); sd = set(sw); eq = df.loc[per[0]:per[1]].mean(axis=1).fillna(0) / 100 / 365
    pl = []
    for b in range(500):
        rng = np.random.default_rng(100 + b); pl.append(ann(rot(df, *per, rng=rng, dates=sd)[0]))
    tb = tbill(*per)
    out = dict(jours=n, ann=ann(r), ann_eq=ann(eq), tbill=tb, chg_an=len(sw) / n * 365, p=(1 + sum(x >= ann(r) for x in pl)) / 501, pools=df.shape[1])
    out["verdict"] = "PASSE" if (n >= 300 and out["ann"] >= out["ann_eq"] + 0.005 and out["ann"] > tb and out["chg_an"] <= 12 and out["p"] <= 0.05) else "REFUSÉE"
    return out
