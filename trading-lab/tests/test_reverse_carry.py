import numpy as np
import pandas as pd

from tradinglab import reverse_carry as rc


def synth(n=900, funding=-0.002, seed=2):
    rng = np.random.default_rng(seed)
    idx = pd.date_range("2024-01-01", periods=n)
    cols = list("ABCD")
    Rs = pd.DataFrame(0.03 * rng.standard_normal((n, 4)), index=idx, columns=cols)
    Rp = Rs.copy()                                             # le perpétuel suit exactement le comptant : pas d'écart de base
    F = pd.DataFrame(funding, index=idx, columns=cols)
    return Rp, Rs, F


def test_pnl_is_funding_minus_borrow_minus_fees():
    Rp, Rs, F = synth()
    W = pd.DataFrame(0.25, index=F.index, columns=F.columns)   # toujours en position, 4 x 25 %
    net, p = rc.pnl(W, Rp, Rs, F, borrow=0.30, parts=True)
    n = len(F) - 1
    assert abs(p["financement"] - 0.002 * 1.0 * n) < 1e-9      # reçoit 0,2 %/jour sur 100 % de capital
    assert abs(p["emprunt"] + 0.30 / 365 * n) < 1e-9
    assert abs(p["frais"] + (16 / 1e4)) < 1e-9                 # une seule entrée de 100 %
    assert abs(p["base"]) < 1e-12


def test_positions_use_only_the_past():
    Rp, Rs, F = synth(200)
    full = rc.positions(F, 0.5)
    F2 = F.copy(); F2.iloc[150:] = 0.01
    pd.testing.assert_frame_equal(full.iloc[:150], rc.positions(F2, 0.5).iloc[:150])


def test_planted_negative_funding_accepted_and_positive_funding_rejected():
    Rp, Rs, F = synth(900, funding=-0.004)                      # -146 %/an, très payé
    r = rc.evaluate(Rp, Rs, F, n_null=20)
    assert r.test_return > 0 and r.sens.rendement.iloc[0] > r.sens.rendement.iloc[-1]
    Rp, Rs, F = synth(900, funding=+0.003, seed=8)               # financement positif : jamais en position
    r = rc.evaluate(Rp, Rs, F, n_null=20)
    assert not r.accepted
