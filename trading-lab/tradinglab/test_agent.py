"""Agent Test : le sceptique du groupe.

Méthode (contre le surapprentissage) :
 1. On coupe l'historique : 60 % pour CHOISIR une stratégie, 40 % jamais vus pour la JUGER.
 2. On choisit UNE seule stratégie, uniquement sur la première partie.
 3. On refait exactement la même chasse sur des données MÉLANGÉES (le hasard pur) pour savoir
    ce que le hasard « trouve » tout seul. La stratégie n'est validée que si elle fait
    mieux que 95 % des tirages de hasard.
"""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
import pandas as pd

from . import backtest, data_agent
from .strategy_agent import Strategy, candidates

WARMUP = 210          # jours ignorés au début (indicateurs pas encore calculables)
MIN_TRAIN_TRADES = 30


@dataclass
class Selection:
    strategy: Strategy
    train: backtest.Metrics
    test: backtest.Metrics
    n_candidates: int


@dataclass
class Verdict:
    accepted: bool
    reasons: list[str]
    selection: Selection
    null_scores: list[float] = field(default_factory=list)
    p_value: float = 1.0


def split_index(n: int, train_frac: float = 0.6) -> int:
    return int(n * train_frac)


def select(df: pd.DataFrame, cost_bps_side: float = 2.0, train_frac: float = 0.6,
           strategies: list[Strategy] | None = None) -> Selection:
    strategies = strategies or candidates()
    cut = split_index(len(df), train_frac)
    best = None
    for s in strategies:
        pos = s.positions(df)
        r = backtest.run(df, pos, cost_bps_side)
        tr = backtest.metrics(r.iloc[WARMUP:cut], pos.iloc[WARMUP:cut])
        if tr.n_trades < MIN_TRAIN_TRADES:
            continue
        if best is None or tr.sharpe > best[1].sharpe:
            te = backtest.metrics(r.iloc[cut:], pos.iloc[cut:])
            best = (s, tr, te)
    if best is None:
        raise ValueError("Aucune stratégie n'a assez de transactions pour être évaluée.")
    return Selection(best[0], best[1], best[2], len(strategies))


def evaluate(df: pd.DataFrame, cost_bps_side: float = 2.0, n_null: int = 40, seed: int = 123,
             min_test_sharpe: float = 0.5, max_test_drawdown: float = -0.25) -> Verdict:
    sel = select(df, cost_bps_side)
    null = []
    for b in range(n_null):
        fake = data_agent.shuffled(df, seed + b)
        null.append(select(fake, cost_bps_side).test.sharpe)
    p = (1 + sum(1 for x in null if x >= sel.test.sharpe)) / (n_null + 1)

    reasons, ok = [], True
    if sel.train.sharpe <= 0:
        ok = False; reasons.append("Sharpe d'apprentissage <= 0")
    if sel.test.sharpe < min_test_sharpe:
        ok = False; reasons.append(f"Sharpe hors échantillon {sel.test.sharpe:.2f} < {min_test_sharpe}")
    if sel.test.total_return <= 0:
        ok = False; reasons.append("rendement net hors échantillon <= 0 (après frais)")
    if sel.test.max_drawdown < max_test_drawdown:
        ok = False; reasons.append(f"perte maximale {sel.test.max_drawdown:.0%} pire que {max_test_drawdown:.0%}")
    if p > 0.05:
        ok = False; reasons.append(f"indiscernable du hasard (p = {p:.2f} > 0.05)")
    if ok:
        reasons.append("a battu 95 % des tirages de hasard, après frais, sur des données jamais vues")
    return Verdict(ok, reasons, sel, null, p)
