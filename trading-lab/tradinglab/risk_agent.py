"""Agent Risque : il peut dire NON au chef.

Backtest : taille de position inversement proportionnelle à la volatilité (jamais de levier
par défaut) + coupe-circuit : si la perte depuis le sommet dépasse `max_drawdown`, on arrête
de trader pendant `cooldown` jours.
Direct : `check_order` refuse un ordre trop gros ou après une trop grosse perte du jour.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd


@dataclass
class RiskLimits:
    target_daily_vol: float = 0.01   # ~16 % de volatilité annuelle visée
    max_leverage: float = 1.0        # 1.0 = aucun levier
    max_drawdown: float = 0.15       # coupe-circuit à -15 %
    cooldown: int = 20               # jours de pause après le coupe-circuit
    max_position_frac: float = 1.0   # part max du capital dans un ordre
    max_daily_loss_frac: float = 0.03


class RiskAgent:
    def __init__(self, limits: RiskLimits | None = None):
        self.limits = limits or RiskLimits()

    def apply(self, df: pd.DataFrame, raw_returns: pd.Series) -> tuple[pd.Series, int]:
        """Renvoie (rendements après gestion du risque, nombre de jours coupés)."""
        L = self.limits
        mkt_vol = df["close"].pct_change().rolling(20).std()
        mkt_vol = mkt_vol.reindex(raw_returns.index)
        expo = (L.target_daily_vol / mkt_vol).clip(upper=L.max_leverage).fillna(0.0)
        out = np.zeros(len(raw_returns))
        equity, peak, pause, paused_days = 1.0, 1.0, 0, 0
        for i, (r, e) in enumerate(zip(raw_returns.to_numpy(), expo.to_numpy())):
            if pause > 0:
                pause -= 1; paused_days += 1
                continue
            out[i] = r * e
            equity *= 1 + out[i]
            peak = max(peak, equity)
            if equity / peak - 1 < -L.max_drawdown:
                pause = L.cooldown
                peak = equity          # on repart d'une base neuve après la pause
        return pd.Series(out, index=raw_returns.index), paused_days

    def check_order(self, equity: float, notional: float, pnl_today: float) -> tuple[bool, str]:
        L = self.limits
        if equity <= 0:
            return False, "capital nul"
        if notional > L.max_position_frac * equity:
            return False, f"ordre trop gros ({notional/equity:.0%} du capital > {L.max_position_frac:.0%})"
        if pnl_today < -L.max_daily_loss_frac * equity:
            return False, "perte maximale du jour atteinte : on arrête pour aujourd'hui"
        return True, "ok"
