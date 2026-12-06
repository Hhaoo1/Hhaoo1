"""Agent Stratégie : fabrique des dizaines de stratégies candidates « mêmes règles chaque jour ».

Chaque stratégie renvoie une position par jour : +1 (acheter à l'ouverture, vendre à la clôture),
-1 (l'inverse) ou 0 (ne rien faire). Aucune ne regarde la clôture du jour même.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Callable

import numpy as np
import pandas as pd


@dataclass(frozen=True)
class Strategy:
    name: str
    fn: Callable[[pd.DataFrame], pd.Series]

    def positions(self, df: pd.DataFrame) -> pd.Series:
        return self.fn(df).astype(float)


def _gap_z(df: pd.DataFrame, vol_window: int = 20) -> pd.Series:
    prev_close = df["close"].shift(1)
    gap = df["open"] / prev_close - 1
    vol = prev_close.pct_change().rolling(vol_window).std().shift(0)  # vol connue à la veille
    return gap / vol


def gap_fade(z: float, side: str) -> Strategy:
    def fn(df):
        g = _gap_z(df)
        pos = pd.Series(0.0, index=df.index)
        pos[g < -z] = 1.0
        if side == "both":
            pos[g > z] = -1.0
        return pos.where(g.notna(), 0.0)
    return Strategy(f"gap_fade(z={z},{side})", fn)


def gap_follow(z: float, side: str) -> Strategy:
    def fn(df):
        g = _gap_z(df)
        pos = pd.Series(0.0, index=df.index)
        pos[g > z] = 1.0
        if side == "both":
            pos[g < -z] = -1.0
        return pos.where(g.notna(), 0.0)
    return Strategy(f"gap_follow(z={z},{side})", fn)


def _past_return(df: pd.DataFrame, k: int) -> pd.Series:
    c = df["close"].shift(1)
    return c / c.shift(k) - 1


def momentum(k: int) -> Strategy:
    return Strategy(f"momentum(k={k})", lambda df: np.sign(_past_return(df, k)).fillna(0.0))


def reversal(k: int) -> Strategy:
    return Strategy(f"reversal(k={k})", lambda df: (-np.sign(_past_return(df, k))).fillna(0.0))


def sma_trend(n: int) -> Strategy:
    def fn(df):
        c = df["close"].shift(1)
        pos = (c > c.rolling(n).mean()).astype(float)
        return pos.where(c.rolling(n).mean().notna(), 0.0)
    return Strategy(f"sma_trend(n={n})", fn)


def rsi_revert(n: int, lo: float) -> Strategy:
    def fn(df):
        c = df["close"].shift(1)
        d = c.diff()
        up = d.clip(lower=0).rolling(n).mean()
        dn = (-d.clip(upper=0)).rolling(n).mean()
        rsi = 100 - 100 / (1 + up / dn.replace(0, np.nan))
        pos = (rsi < lo).astype(float)
        return pos.where(rsi.notna(), 0.0)
    return Strategy(f"rsi_revert(n={n},lo={lo})", fn)


def candidates() -> list[Strategy]:
    out: list[Strategy] = []
    for z in (0.25, 0.5, 1.0, 1.5):
        for side in ("both", "long"):
            out += [gap_fade(z, side), gap_follow(z, side)]
    for k in (1, 2, 3, 5, 10, 20):
        out += [momentum(k), reversal(k)]
    for n in (5, 10, 20, 50, 100, 200):
        out.append(sma_trend(n))
    for n in (2, 3, 5, 14):
        for lo in (10, 20, 30):
            out.append(rsi_revert(n, lo))
    from .ml_agent import ml_candidates   # import tardif : évite une dépendance circulaire
    out += ml_candidates()
    return out
