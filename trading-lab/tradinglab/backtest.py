"""Moteur de test : on entre à l'OUVERTURE, on sort à la CLÔTURE, chaque jour.

Règle anti-triche : la position du jour t ne peut utiliser que des informations connues
à l'ouverture du jour t (clôtures précédentes + prix d'ouverture du jour).
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

TRADING_DAYS = 252


def intraday_returns(df: pd.DataFrame) -> pd.Series:
    return df["close"] / df["open"] - 1


def run(df: pd.DataFrame, position: pd.Series, cost_bps_side: float = 2.0) -> pd.Series:
    """Rendement net quotidien. Coût = commissions + glissement, à l'entrée ET à la sortie."""
    pos = position.reindex(df.index).fillna(0.0)
    gross = pos * intraday_returns(df)
    cost = pos.abs() * 2 * cost_bps_side / 1e4
    return gross - cost


@dataclass
class Metrics:
    n_days: int
    n_trades: int
    sharpe: float
    total_return: float
    max_drawdown: float
    hit_rate: float

    def as_dict(self) -> dict:
        return self.__dict__.copy()


def metrics(returns: pd.Series, position: pd.Series | None = None, periods: int = TRADING_DAYS) -> Metrics:
    r = returns.dropna()
    if len(r) < 2:
        return Metrics(len(r), 0, 0.0, 0.0, 0.0, 0.0)
    std = r.std()
    sharpe = float(r.mean() / std * np.sqrt(periods)) if std > 0 else 0.0
    equity = (1 + r).cumprod()
    dd = float((equity / equity.cummax() - 1).min())
    traded = r[r != 0]
    if position is not None:
        n_trades = int((position.reindex(r.index).fillna(0) != 0).sum())
    else:
        n_trades = int(len(traded))
    hit = float((traded > 0).mean()) if len(traded) else 0.0
    return Metrics(len(r), n_trades, sharpe, float(equity.iloc[-1] - 1), dd, hit)
