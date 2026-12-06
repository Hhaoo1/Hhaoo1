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


def daily_funding(coin: str, pause: float = 0.15) -> pd.Series:
    rows, start = [], 0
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


def download(coins: list[str] = COINS, cache: str = ".cache_hl", log=print) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Renvoie (rendements quotidiens R, financement quotidien F), mêmes dates et colonnes."""
    Path(cache).mkdir(exist_ok=True)
    px, fu = {}, {}
    for c in coins:
        pf, ff = Path(cache) / f"{c}_px.csv", Path(cache) / f"{c}_fu.csv"
        try:
            if not pf.exists():
                daily_close(c).to_csv(pf)
            if not ff.exists():
                daily_funding(c).to_csv(ff)
            px[c] = pd.read_csv(pf, index_col=0, parse_dates=True).iloc[:, 0]
            fu[c] = pd.read_csv(ff, index_col=0, parse_dates=True).iloc[:, 0]
            log(f"{c}: prix {px[c].index[0].date()}→{px[c].index[-1].date()}, financement {fu[c].index[0].date()}→{fu[c].index[-1].date()}")
        except Exception as e:      # un actif en échec ne doit pas bloquer les autres
            log(f"{c}: ignoré ({e})")
    keep = [c for c in px if fu[c].index[0] <= pd.Timestamp(FIRST_FUNDING_BEFORE)]
    P = pd.DataFrame({c: px[c] for c in keep}).dropna(how="any")
    F = pd.DataFrame({c: fu[c] for c in keep}).reindex(P.index)
    ok = F.dropna(how="any").index
    P, F = P.loc[ok.min():ok.max()], F.loc[ok.min():ok.max()].fillna(0.0)
    R = P.pct_change().dropna()
    return R, F.loc[R.index]
