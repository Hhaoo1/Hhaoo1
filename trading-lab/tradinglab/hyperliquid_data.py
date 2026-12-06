"""Données publiques d'Hyperliquid (lecture seule, aucune clé, aucun compte).

- prix : bougies journalières (clôture UTC)
- financement : taux horaire des contrats perpétuels, additionné par jour.
  Convention : un taux POSITIF = les acheteurs (long) paient les vendeurs (short).
"""
from __future__ import annotations

import json
import time
import urllib.error
import urllib.request
from pathlib import Path

import pandas as pd

URL = "https://api.hyperliquid.xyz/info"
COINS = ["BTC", "ETH", "SOL", "BNB", "LTC", "DOGE", "AVAX", "ATOM", "ARB", "OP", "XRP", "LINK", "ADA", "DOT", "SUI", "NEAR", "APT"]
FIRST_FUNDING_BEFORE = "2023-07-01"   # on ne garde que les actifs avec un historique de financement complet


def _post(body: dict, retries: int = 6) -> list | dict:
    for k in range(retries):
        try:
            req = urllib.request.Request(URL, data=json.dumps(body).encode(), headers={"Content-Type": "application/json"})
            with urllib.request.urlopen(req, timeout=30) as r:
                return json.loads(r.read())
        except urllib.error.HTTPError as e:
            if e.code == 429 and k < retries - 1:
                time.sleep(2 ** k)
                continue
            raise
    raise RuntimeError("trop de tentatives")


def daily_close(coin: str) -> pd.Series:
    c = _post({"type": "candleSnapshot", "req": {"coin": coin, "interval": "1d", "startTime": 0,
                                                  "endTime": int(time.time() * 1000)}})
    s = pd.Series({pd.Timestamp(x["t"], unit="ms").normalize(): float(x["c"]) for x in c}).sort_index()
    return s.iloc[:-1]                      # la bougie du jour n'est pas terminée


def daily_funding(coin: str, pause: float = 0.15, start: int = 0) -> pd.Series:
    rows = []
    while True:
        batch = _post({"type": "fundingHistory", "coin": coin, "startTime": start})
        if not batch:
            break
        rows += batch
        if len(batch) < 500:
            break
        start = batch[-1]["time"] + 1
        time.sleep(pause)
    s = pd.Series({pd.Timestamp(x["time"], unit="ms"): float(x["fundingRate"]) for x in rows}).sort_index()
    daily = s.groupby(s.index.normalize()).sum()
    return daily.iloc[:-1]                  # dernier jour incomplet


def liquid_universe(top_n: int = 70, first_funding_before: str = "2024-01-01", workers: int = 4) -> list[str]:
    """Les `top_n` contrats actifs les plus échangés (volume 24 h), dont le financement existe avant la date donnée."""
    from concurrent.futures import ThreadPoolExecutor
    meta, ctxs = _post({"type": "metaAndAssetCtxs"})
    ranked = sorted(((float(c["dayNtlVlm"]), u["name"]) for u, c in zip(meta["universe"], ctxs) if not u.get("isDelisted")), reverse=True)
    names = [n for _, n in ranked[:top_n]]

    def first(c):
        try:
            b = _post({"type": "fundingHistory", "coin": c, "startTime": 0})
            return pd.Timestamp(b[0]["time"], unit="ms") if b else None
        except Exception:
            return None
    with ThreadPoolExecutor(workers) as ex:
        starts = list(ex.map(first, names))
    return [n for n, t in zip(names, starts) if t is not None and t <= pd.Timestamp(first_funding_before)]


def _fetch_one(c: str, cache: str):
    pf, ff = Path(cache) / f"{c}_px.csv", Path(cache) / f"{c}_fu.csv"
    if not pf.exists():
        daily_close(c).to_csv(pf)
    if not ff.exists():
        daily_funding(c).to_csv(ff)
    return (pd.read_csv(pf, index_col=0, parse_dates=True).iloc[:, 0],
            pd.read_csv(ff, index_col=0, parse_dates=True).iloc[:, 0])


def download(coins: list[str] = COINS, cache: str = ".cache_hl", log=print,
             first_funding_before: str = FIRST_FUNDING_BEFORE, workers: int = 3) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Renvoie (rendements quotidiens R, financement quotidien F), mêmes dates et colonnes."""
    from concurrent.futures import ThreadPoolExecutor
    Path(cache).mkdir(exist_ok=True)
    px, fu = {}, {}

    def job(c):
        try:
            return c, _fetch_one(c, cache), None
        except Exception as e:      # un actif en échec ne doit pas bloquer les autres
            return c, None, e
    with ThreadPoolExecutor(workers) as ex:
        for c, res, err in ex.map(job, coins):
            if err is not None:
                log(f"{c}: ignoré ({err})")
                continue
            px[c], fu[c] = res
            log(f"{c}: prix {px[c].index[0].date()}→{px[c].index[-1].date()}, financement {fu[c].index[0].date()}→{fu[c].index[-1].date()}")
    keep = [c for c in coins if c in px and fu[c].index[0] <= pd.Timestamp(first_funding_before)]
    P = pd.DataFrame({c: px[c] for c in keep}).dropna(how="any")
    F = pd.DataFrame({c: fu[c] for c in keep}).reindex(P.index)
    ok = F.dropna(how="any").index
    P, F = P.loc[ok.min():ok.max()], F.loc[ok.min():ok.max()].fillna(0.0)
    R = P.pct_change().dropna()
    return R, F.loc[R.index]
