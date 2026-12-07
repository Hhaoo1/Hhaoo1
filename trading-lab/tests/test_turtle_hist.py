import numpy as np
import pandas as pd
import pytest

from tradinglab import trend_bot as tb
from tradinglab import turtle_hist as th


def frame(closes, spread=0.01, start="2019-01-01"):
    c = np.asarray(closes, float)
    idx = pd.date_range(start, periods=len(c), freq="D")
    return pd.DataFrame({"t": idx.astype("int64") // 10**6, "o": c, "h": c * (1 + spread), "l": c * (1 - spread), "c": c}, index=idx)


def test_vector_indicators_match_the_bot_signals():
    rng = np.random.default_rng(2)
    df = frame(100 * np.cumprod(1 + rng.normal(0.001, 0.03, 200)))
    ind = th.indicators(df)
    for i in (60, 100, 150, 199):
        sg = tb.signals(df.iloc[:i + 1])
        assert ind["entry"].iloc[i] == sg["entry"]
        assert bool(ind["xl"].iloc[i]) == sg["exit_long"] and bool(ind["xs"].iloc[i]) == sg["exit_short"]
        assert ind["atr"].iloc[i] == pytest.approx(sg["atr"])


def test_uptrend_makes_money_long_and_downtrend_makes_money_short():
    up = frame(100 * np.cumprod(1 + np.r_[np.zeros(60), np.full(100, 0.01)]))
    dn = frame(100 * np.cumprod(1 + np.r_[np.zeros(60), np.full(100, -0.01)]))
    r_up, n1 = th.simulate({"BTC": up})
    r_dn, n2 = th.simulate({"BTC": dn})
    assert n1 >= 1 and n2 >= 1
    assert (1 + r_up).prod() > 1.0 and (1 + r_dn).prod() > 1.0


def test_flat_market_loses_only_costs_and_no_trade_when_no_breakout():
    flat = frame([100.0] * 150)
    r, n = th.simulate({"BTC": flat})
    assert n == 0 and (1 + r).prod() == pytest.approx(1.0)


def test_random_sides_reduce_the_edge_in_a_trend():
    up = frame(100 * np.cumprod(1 + np.r_[np.zeros(60), np.full(100, 0.01)]))
    base = (1 + th.simulate({"BTC": up})[0]).prod()
    rnd = np.mean([(1 + th.simulate({"BTC": up}, np.random.default_rng(b))[0]).prod() for b in range(20)])
    assert rnd < base
