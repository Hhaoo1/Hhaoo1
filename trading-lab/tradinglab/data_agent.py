"""Agent Données : charge des prix journaliers OHLC.

Trois sources :
  - un fichier CSV (colonnes : date, open, high, low, close),
  - Yahoo Finance via `yfinance` (à lancer sur VOTRE PC, pas besoin de clé),
  - un générateur simulé pour tester le labo (bruit pur, ou bruit + petit avantage planté).
"""
from __future__ import annotations

import numpy as np
import pandas as pd

REQUIRED = ["open", "high", "low", "close"]


def _clean(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df.columns = [str(c).lower() for c in df.columns]
    missing = [c for c in REQUIRED if c not in df.columns]
    if missing:
        raise ValueError(f"Colonnes manquantes : {missing}")
    df = df[REQUIRED].astype(float).dropna()
    df = df[~df.index.duplicated(keep="first")].sort_index()
    if (df[REQUIRED] <= 0).any().any():
        raise ValueError("Prix négatifs ou nuls dans les données.")
    return df


def load_csv(path: str) -> pd.DataFrame:
    df = pd.read_csv(path)
    date_col = next((c for c in df.columns if c.lower() in ("date", "datetime", "time")), df.columns[0])
    df[date_col] = pd.to_datetime(df[date_col])
    return _clean(df.set_index(date_col))


def download_yahoo(symbol: str, start: str = "2010-01-01", end: str | None = None) -> pd.DataFrame:
    try:
        import yfinance as yf
    except ImportError as e:  # pragma: no cover
        raise RuntimeError("Installez yfinance :  pip install yfinance") from e
    raw = yf.download(symbol, start=start, end=end, auto_adjust=False, progress=False)
    if raw.empty:
        raise RuntimeError(f"Aucune donnée reçue pour {symbol}.")
    if isinstance(raw.columns, pd.MultiIndex):
        raw.columns = raw.columns.get_level_values(0)
    return _clean(raw)


def from_returns(gap: np.ndarray, intraday: np.ndarray, start_price: float = 100.0,
                 index: pd.DatetimeIndex | None = None, seed: int = 0) -> pd.DataFrame:
    """Reconstruit des bougies OHLC à partir des écarts d'ouverture (gap) et des
    rendements ouverture->clôture. Sert aussi à fabriquer les données « mélangées »."""
    n = len(gap)
    rng = np.random.default_rng(seed)
    opens, closes = np.empty(n), np.empty(n)
    prev = start_price
    for i in range(n):
        opens[i] = prev * (1 + gap[i])
        closes[i] = opens[i] * (1 + intraday[i])
        prev = closes[i]
    wick = np.abs(rng.normal(0, 0.002, n))
    high = np.maximum(opens, closes) * (1 + wick)
    low = np.minimum(opens, closes) * (1 - wick)
    if index is None:
        index = pd.bdate_range("2010-01-01", periods=n)
    return pd.DataFrame({"open": opens, "high": high, "low": low, "close": closes}, index=index)


def synthetic(n: int = 2500, seed: int = 0, edge: float = 0.0) -> pd.DataFrame:
    """Prix simulés. edge=0 : bruit pur (aucune stratégie ne devrait être validée).
    edge>0 : la journée a tendance à corriger l'écart d'ouverture (petit avantage réel)."""
    rng = np.random.default_rng(seed)
    gap = rng.normal(0.0002, 0.004, n)
    intraday = rng.normal(0.0001, 0.008, n) - edge * gap
    return from_returns(gap, intraday, seed=seed + 1)


def shuffled(df: pd.DataFrame, seed: int) -> pd.DataFrame:
    """Même distribution de gaps et de rendements, mais SANS aucun lien entre les jours.
    Sert à mesurer ce que le hasard seul peut « trouver »."""
    rng = np.random.default_rng(seed)
    gap = (df["open"] / df["close"].shift(1) - 1).dropna().to_numpy()
    intr = (df["close"] / df["open"] - 1).to_numpy()
    gap = rng.permutation(gap)
    intr = rng.permutation(intr)[1:]
    return from_returns(gap, intr, start_price=float(df["close"].iloc[0]), index=df.index[1:], seed=seed)
