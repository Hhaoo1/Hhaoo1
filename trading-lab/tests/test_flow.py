import numpy as np
import pandas as pd

from tradinglab import flow_lab as fl


def synth(n=4000, edge=0.0, seed=1):
    rng = np.random.default_rng(seed)
    idx = pd.date_range("2024-01-01", periods=n, freq="h")
    cols = [f"C{i}" for i in range(6)]
    V = pd.DataFrame(1000 + 100 * rng.random((n, 6)), index=idx, columns=cols)
    share = np.clip(0.5 + 0.1 * rng.standard_normal((n, 6)), 0.05, 0.95)       # part achetée au marché
    TB = pd.DataFrame(share * V.to_numpy(), index=idx, columns=cols)
    d = (2 * TB - V) / V
    ret = 0.002 * rng.standard_normal((n, 6)) + edge * d.shift(1).fillna(0).to_numpy()
    C = pd.DataFrame(100 * np.exp(np.cumsum(ret, axis=0)), index=idx, columns=cols)
    return C, V, TB


def test_no_lookahead():
    C, V, TB = synth(1500)
    full = fl.make_rules(C, V, TB, (12, 48, 168))
    cut = 900
    part = fl.make_rules(C.iloc[:cut], V.iloc[:cut], TB.iloc[:cut], (12, 48, 168))
    for k in full:
        pd.testing.assert_frame_equal(full[k].iloc[:cut], part[k], check_exact=False, atol=1e-12)


def test_planted_flow_edge_is_accepted_and_noise_rejected():
    fl.TF["t"] = (24, 8760, (12, 48, 168), "x")
    C, V, TB = synth(8000, edge=0.004)
    r = fl.evaluate_tf("t", C, V, TB, cost_bps=1.0, n_null=40, n_timeframes=1)
    assert r.best.startswith("suivre") and r.accepted, r.reasons
    C, V, TB = synth(8000, edge=0.0, seed=9)
    r = fl.evaluate_tf("t", C, V, TB, cost_bps=1.0, n_null=40, n_timeframes=1)
    assert not r.accepted
