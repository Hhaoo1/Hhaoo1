"""Agent Chef : il orchestre les autres et prend la décision finale."""
from __future__ import annotations

import pandas as pd

from . import backtest, report_agent
from .risk_agent import RiskAgent, RiskLimits
from .test_agent import Verdict, evaluate, split_index


class Master:
    def __init__(self, cost_bps_side: float = 2.0, n_null: int = 40, limits: RiskLimits | None = None):
        self.cost = cost_bps_side
        self.n_null = n_null
        self.risk = RiskAgent(limits)

    def research(self, symbol: str, df: pd.DataFrame) -> tuple[Verdict, str]:
        if len(df) < 800:
            raise ValueError("Il faut au moins ~800 jours de données (3 ans) pour juger sérieusement.")
        verdict = evaluate(df, self.cost, self.n_null)
        sel = verdict.selection
        cut = split_index(len(df))
        pos = sel.strategy.positions(df)
        raw = backtest.run(df, pos, self.cost).iloc[cut:]
        managed, paused = self.risk.apply(df, raw)
        rm = backtest.metrics(managed, pos.iloc[cut:])
        return verdict, report_agent.render(symbol, verdict, rm, paused, self.cost)

    def decision_today(self, df: pd.DataFrame, strategy) -> int:
        """Position du jour (+1 / -1 / 0). `df` doit se terminer par la bougie du jour avec son
        prix d'OUVERTURE ; sa clôture n'est pas utilisée par les stratégies."""
        return int(strategy.positions(df).iloc[-1])
