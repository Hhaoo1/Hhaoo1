"""STABLE-01 : exposition à BTC selon la croissance de l'offre de stablecoins (carte gelée : signals/carte_stable.md)."""
from __future__ import annotations
import json, os, time
import numpy as np, pandas as pd, requests
from . import signal_lab as sl

CACHE = ".cache_stable/all.json"

def supply() -> pd.Series:
    if not os.path.exists(CACHE):
        os.makedirs(".cache_stable", exist_ok=True)
        r = requests.get("https://stablecoins.llama.fi/stablecoincharts/all", timeout=60); r.raise_for_status()
        open(CACHE, "w").write(r.text)
    d = json.load(open(CACHE))
    return pd.Series({pd.Timestamp(int(x["date"]), unit="s"): float(x["totalCirculatingUSD"]["peggedUSD"]) for x in d}).sort_index()

def build_stable(p):
    """Exposition 1 si log(offre(t-1) / offre(t-29)) > 0 (offre totale de stablecoins, retard d'un jour), sinon 0. Valeurs connues à la clôture t."""
    s = supply()
    g = np.log(s.shift(1) / s.shift(29))
    e = (g > 0).astype(float).where(g.notna(), 0.0)
    return e.reindex(p["c"].index).fillna(0.0)

STABLE = sl.Idea("STABLE-01", "Offre de stablecoins comme indicateur de liquidité (BTC)", "voir signals/carte_stable.md", "voir signals/carte_stable.md",
                 "DefiLlama offre totale de stablecoins ; clôtures quotidiennes Binance BTC", "voir signals/carte_stable.md",
                 build_stable, rebal=7, cost_bps=10.0, kind="overlay", assets=("BTC",))

def run(stage: str) -> dict:
    return sl.run_stage(STABLE, sl.load_panel(), stage, batch_size=1, n_null=400)
