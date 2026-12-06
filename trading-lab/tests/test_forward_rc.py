from datetime import datetime, timezone

import numpy as np
import pandas as pd

from tradinglab import forward, forward_rc as frc, reverse_carry as rc


def _data(n=400, seed=3):
    rng = np.random.default_rng(seed)
    idx = pd.date_range("2025-01-01", periods=n)
    cols = list("ABCD")
    Rs = pd.DataFrame(0.02 * rng.standard_normal((n, 4)), index=idx, columns=cols)
    F = pd.DataFrame(-0.003, index=idx, columns=cols)         # financement très négatif en permanence
    return Rs.copy(), Rs, F


def test_log_is_append_only_and_pnl_matches_simulation(tmp_path):
    Rp, Rs, F = _data()
    path = tmp_path / "d.csv"
    now = datetime(2026, 1, 1, tzinfo=timezone.utc)
    W = rc.positions(F, frc.X)
    for i in range(300, 320):
        forward.log_decisions(Rp.iloc[:i], F.iloc[:i], path, now, W=W.iloc[:i])
    first = pd.read_csv(path, index_col=0).iloc[:1]
    forward.log_decisions(Rp.iloc[:320], F.iloc[:320], path, now, W=W.iloc[:320])
    assert len(pd.read_csv(path, index_col=0)) == 21 and first.equals(pd.read_csv(path, index_col=0).iloc[:1])
    r, log, cols = frc.paper_pnl(Rp.iloc[:320], Rs.iloc[:320], F.iloc[:320], path)
    full = rc.pnl(W.iloc[:320], Rp.iloc[:320], Rs.iloc[:320], F.iloc[:320])
    assert np.allclose(r.iloc[1:].to_numpy(), full.loc[r.index[1:]].to_numpy(), atol=1e-12)   # 1er jour : entrée à plat, frais en plus


def test_judge_states():
    z = pd.Series(0.001, index=pd.date_range("2025-01-01", periods=200))
    assert frc.judge(z.iloc[:30], z.iloc[:30], z.iloc[:30], 25)[0].startswith("trop tôt")
    assert frc.judge(z, z, z, 5)[0].startswith("non concluant")
    rng = np.random.default_rng(0)
    good = pd.Series(0.001 + 0.0005 * rng.standard_normal(200), index=z.index)
    assert frc.judge(good, good, good, 60)[0].startswith("VALIDÉE")
    assert frc.judge(good, good - 0.01, good, 60)[0] == "ABANDONNÉE"           # négatif avec emprunt 60 %
    assert frc.judge(good, good, good - 0.01, 60)[0] == "ABANDONNÉE"           # négatif sans la meilleure crypto
