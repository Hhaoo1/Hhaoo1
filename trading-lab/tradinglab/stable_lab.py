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


# ---- STABLE-02 (ETH) / STABLE-03 (SOL) : offre de la chaîne (signals/carte_stable2.md)
def chain_supply(chain: str) -> pd.Series:
    f = f".cache_stable/{chain}.json"
    if not os.path.exists(f):
        os.makedirs(".cache_stable", exist_ok=True)
        r = requests.get(f"https://stablecoins.llama.fi/stablecoincharts/{chain}", timeout=60); r.raise_for_status()
        open(f, "w").write(r.text)
    return pd.Series({pd.Timestamp(int(x["date"]), unit="s"): float(x["totalCirculatingUSD"]["peggedUSD"]) for x in json.load(open(f))}).sort_index()

def _build_chain(chain):
    def b(p):
        s = chain_supply(chain)
        g = np.log(s.shift(1) / s.shift(29))
        e = ((g > 0) & (s.shift(29) >= 1e8)).astype(float)
        return e.reindex(p["c"].index).fillna(0.0)
    return b

STABLE2 = sl.Idea("STABLE-02", "Offre de stablecoins Ethereum -> exposition ETH", "voir signals/carte_stable2.md", "voir signals/carte_stable2.md",
                  "DefiLlama chaîne Ethereum ; clôtures Binance ETH", "voir signals/carte_stable2.md", _build_chain("Ethereum"), rebal=7, cost_bps=10.0, kind="overlay", assets=("ETH",))
STABLE3 = sl.Idea("STABLE-03", "Offre de stablecoins Solana -> exposition SOL", "voir signals/carte_stable2.md", "voir signals/carte_stable2.md",
                  "DefiLlama chaîne Solana ; clôtures Binance SOL (depuis 2021-11-01)", "voir signals/carte_stable2.md", _build_chain("Solana"), rebal=7, cost_bps=10.0, kind="overlay", assets=("SOL",))

def run_chain(idea, stage: str) -> dict:
    p = sl.load_panel()
    if idea.id == "STABLE-03":
        p = dict(p); p["c"] = p["c"].loc["2021-11-01":]
    return sl.run_stage(idea, p, stage, batch_size=2, n_null=400)
