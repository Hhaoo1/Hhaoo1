"""Agent Apprentissage : de la statistique plus fine, mais soumis au MÊME juge que les autres.

Chaque jour, un modèle de régression (ridge, mathématiques classiques) prédit le rendement
ouverture->clôture à partir de signaux connus à l'ouverture : écart d'ouverture, rendements
passés à 1/2/5/10/20 jours, rapport de volatilité court/long terme, distance à la moyenne.
Le modèle est ré-entraîné toutes les 21 séances sur le PASSÉ seulement (« walk-forward »).
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from .strategy_agent import Strategy

REFIT_EVERY = 21
MIN_TRAIN = 250


def features(df: pd.DataFrame) -> pd.DataFrame:
    c = df["close"]
    pc = c.shift(1)
    ret = pc.pct_change()
    vol20 = ret.rolling(20).std()
    f = pd.DataFrame(index=df.index)
    f["gap"] = (df["open"] / pc - 1) / vol20
    for k in (1, 2, 5, 10, 20):
        f[f"r{k}"] = (pc / pc.shift(k) - 1) / (vol20 * np.sqrt(k))
    f["volratio"] = ret.rolling(5).std() / vol20
    f["dist50"] = (pc / pc.rolling(50).mean() - 1) / vol20
    return f


def target(df: pd.DataFrame) -> pd.Series:
    vol20 = df["close"].shift(1).pct_change().rolling(20).std()
    return (df["close"] / df["open"] - 1) / vol20


def _ridge_fit(X: np.ndarray, y: np.ndarray, alpha: float):
    mu, sd = X.mean(0), X.std(0)
    sd[sd == 0] = 1.0
    Z = (X - mu) / sd
    ym = y.mean()
    w = np.linalg.solve(Z.T @ Z + alpha * np.eye(Z.shape[1]), Z.T @ (y - ym))
    return mu, sd, w, ym


def ridge_walk_forward(alpha: float, threshold: float) -> Strategy:
    """threshold : on ne trade que si |prédiction| dépasse ce multiple de l'écart-type des prédictions passées."""
    def fn(df: pd.DataFrame) -> pd.Series:
        F, y = features(df), target(df)
        n = len(df)
        pos = np.zeros(n)
        Xall = F.to_numpy()
        yall = y.to_numpy()
        valid = ~np.isnan(Xall).any(1)
        for b in range(0, n, REFIT_EVERY):
            # entraînement : seulement des jours dont la clôture est connue AVANT le bloc
            idx = np.where(valid[:b] & ~np.isnan(yall[:b]))[0]
            if len(idx) < MIN_TRAIN:
                continue
            mu, sd, w, ym = _ridge_fit(Xall[idx], yall[idx], alpha)
            train_pred = ((Xall[idx] - mu) / sd) @ w + ym
            scale = train_pred.std()
            for i in range(b, min(b + REFIT_EVERY, n)):
                if not valid[i]:
                    continue
                p = ((Xall[i] - mu) / sd) @ w + ym
                if abs(p) > threshold * scale:
                    pos[i] = np.sign(p)
        return pd.Series(pos, index=df.index)
    return Strategy(f"ridge_wf(alpha={alpha},seuil={threshold})", fn)


def ml_candidates() -> list[Strategy]:
    return [ridge_walk_forward(a, t) for a in (100.0, 1000.0, 10000.0) for t in (0.0, 1.0)]
