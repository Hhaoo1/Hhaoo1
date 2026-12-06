from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

from tradinglab import forward, multi_asset as ma


def _data(n=600, k=8, seed=0):
    rng = np.random.default_rng(seed)
    idx = pd.date_range("2024-01-01", periods=n, freq="D")
    cols = list("ABCDEFGH")[:k]
    R = pd.DataFrame(rng.normal(0, 0.02, (n, k)), index=idx, columns=cols)
    F = pd.DataFrame(rng.normal(0.0003, 0.0002, (n, k)), index=idx, columns=cols).rolling(3).mean().fillna(0.0003)
    return R, F


def test_journal_is_append_only(tmp_path):
    R, F = _data()
    path = tmp_path / "d.csv"
    now = datetime(2025, 8, 25, 1, 0, tzinfo=timezone.utc)
    forward.log_decisions(R.iloc[:500], F.iloc[:500], path, now)
    first = pd.read_csv(path, index_col=0)
    assert len(first) == 1
    forward.log_decisions(R.iloc[:501], F.iloc[:501], path, now)
    forward.log_decisions(R.iloc[:502], F.iloc[:502], path, now)
    after = pd.read_csv(path, index_col=0)
    assert len(after) == 3
    assert first.equals(after.iloc[:1])                       # la première ligne n'a pas bougé
    forward.log_decisions(R.iloc[:502], F.iloc[:502], path, now)
    assert len(pd.read_csv(path, index_col=0)) == 3           # relancer le même jour n'ajoute rien


def test_late_decisions_are_flagged(tmp_path):
    R, F = _data()
    path = tmp_path / "d.csv"
    forward.log_decisions(R.iloc[:500], F.iloc[:500], path, datetime(2025, 8, 25, 1, 0, tzinfo=timezone.utc))
    # on ne lance plus rien pendant 5 jours, puis on rattrape : ces jours-là sont tardifs
    late_run = datetime(2025, 8, 30, 12, 0, tzinfo=timezone.utc)
    forward.log_decisions(R.iloc[:505], F.iloc[:505], path, late_run)
    log = pd.read_csv(path, index_col=0)
    assert log["late"].iloc[0] in (False, 0)
    assert log["late"].iloc[1:].astype(bool).sum() >= 3


def test_pnl_uses_only_logged_decisions(tmp_path):
    ma.configure([("A", "B")], 365)
    R, F = _data()
    path = tmp_path / "d.csv"
    now = datetime(2025, 8, 25, 1, 0, tzinfo=timezone.utc)
    for i in range(500, 520):
        forward.log_decisions(R.iloc[:i], F.iloc[:i], path, now)
    r, price_only, log = forward.paper_pnl(R.iloc[:520], F.iloc[:520], path)
    assert len(log) == 20 and r.index[0] > log.index[0] and len(r) <= 20
    # une décision effacée du journal => pas de position ce jour-là (le passé ne se réécrit pas dans le calcul)
    W = forward.STRATEGY.weights(R.iloc[:520], F.iloc[:520])
    full = ma.run(W, R.iloc[:520], forward.COST_BPS, 0.0, F.iloc[:520])
    # le suivi démarre À PLAT : le 1er jour paie en plus les frais d'entrée ; ensuite c'est identique au calcul complet
    assert r.iloc[0] < full.loc[r.index[0]]
    assert np.allclose(r.iloc[1:].to_numpy(), full.loc[r.index[1:]].to_numpy(), atol=1e-12)


def test_judgement_rule_is_strict():
    short = pd.Series(0.01, index=pd.date_range("2025-01-01", periods=30))
    assert judge_text(short).startswith("trop tôt")
    rng = np.random.default_rng(1)
    noise = pd.Series(rng.normal(0, 0.02, 200), index=pd.date_range("2025-01-01", periods=200))
    assert judge_text(noise) in ("ABANDONNÉE", "VALIDÉE pour un test réel très petit")
    assert judge_text(noise - 0.01) == "ABANDONNÉE"


def judge_text(r):
    return forward.judge(r)[0]
