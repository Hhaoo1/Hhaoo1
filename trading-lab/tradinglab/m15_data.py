"""Données 15 minutes Binance (spot) pour 20 cryptos. Téléchargement seulement, aucun calcul de stratégie."""
from __future__ import annotations
import os, time
from concurrent.futures import ThreadPoolExecutor
import pandas as pd, requests

API = "https://data-api.binance.vision/api/v3/klines"
COINS = ["BTC","ETH","BNB","XRP","ADA","DOGE","SOL","LTC","LINK","AVAX",
         "DOT","TRX","ATOM","ETC","XLM","BCH","UNI","NEAR","FIL","AAVE"]
START = "2021-06-01"
CACHE = ".cache_m15"
STEP = 15 * 60 * 1000


def _get(params, tries=6):
    for k in range(tries):
        r = requests.get(API, params=params, timeout=30)
        if r.status_code == 200:
            return r.json()
        time.sleep(2 * (k + 1))
    raise RuntimeError(f"HTTP {r.status_code} {params}")


def fetch(coin: str, end_ms: int, cache: str = CACHE) -> pd.DataFrame:
    os.makedirs(cache, exist_ok=True)
    path = f"{cache}/{coin}.parquet"
    start = int(pd.Timestamp(START, tz="UTC").timestamp() * 1000)
    old = None
    if os.path.exists(path):
        old = pd.read_parquet(path)
        start = int(old.index[-1].timestamp() * 1000) + STEP
    rows = []
    while start < end_ms - STEP:
        data = _get({"symbol": f"{coin}USDT", "interval": "15m", "startTime": start, "limit": 1000})
        if not data:
            break
        rows += data
        start = data[-1][0] + STEP
        if len(data) < 1000:
            break
    df = pd.DataFrame(rows, columns=["t","o","h","l","c","v","ct","qv","n","tb","tq","x"])
    if len(df):
        df = df[["t","o","h","l","c","qv"]].astype(float)
        df.index = pd.to_datetime(df.pop("t"), unit="ms", utc=True)
        df = df[df.index.map(lambda x: x.timestamp() * 1000 + STEP) <= end_ms]
    if old is not None:
        df = pd.concat([old, df]) if len(df) else old
    df = df[~df.index.duplicated()].sort_index()
    df.to_parquet(path)
    return df


def load_all(end_ms: int | None = None) -> dict[str, pd.DataFrame]:
    end_ms = end_ms or int(time.time() * 1000)
    with ThreadPoolExecutor(6) as ex:
        out = list(ex.map(lambda c: fetch(c, end_ms), COINS))
    return dict(zip(COINS, out))


if __name__ == "__main__":
    d = load_all()
    for c, df in d.items():
        print(c, len(df), df.index[0], df.index[-1])
