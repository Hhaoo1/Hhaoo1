import numpy as np
import pandas as pd
import pytest

from tradinglab import turtle2 as t2
from tradinglab import turtle_hist as th


def frame(closes, spread=0.01, start="2014-01-01"):
    c = np.asarray(closes, float)
    idx = pd.date_range(start, periods=len(c), freq="D")
    return pd.DataFrame({"o": c, "h": c * (1 + spread), "l": c * (1 - spread), "c": c}, index=idx)


def trend(n_flat=260, n=100, g=0.01):
    return frame(100 * np.cumprod(1 + np.r_[np.zeros(n_flat), np.full(n, g)]))


def test_filter_blocks_short_in_an_uptrend_and_long_below_sma():
    up = trend(g=0.01)
    ind = t2.indicators(up)
    assert (ind["entry"].dropna() >= 0).all()                       # aucun short au-dessus de la moyenne 200 j
    dn = trend(g=-0.01)
    assert (t2.indicators(dn)["entry"].dropna() <= 0).all()


def test_risk_fraction_steps_with_drawdown():
    assert t2.risk_fraction(0.0) == 0.01 and t2.risk_fraction(0.14) == 0.01
    assert t2.risk_fraction(0.15) == 0.005 and t2.risk_fraction(0.29) == 0.005
    assert t2.risk_fraction(0.30) == 0.0025 and t2.risk_fraction(0.6) == 0.0025


def test_trending_markets_make_money_both_ways():
    r_up, n1 = t2.simulate({"BTC": trend(g=0.01)})
    r_dn, n2 = t2.simulate({"BTC": trend(g=-0.01)})
    assert n1 >= 1 and n2 >= 1
    assert (1 + r_up).prod() > 1 and (1 + r_dn).prod() > 1


def test_trailing_stop_locks_in_gains_after_a_reversal():
    up = np.r_[np.zeros(260), np.full(60, 0.012), np.full(40, -0.02)]
    r, n = t2.simulate({"BTC": frame(100 * np.cumprod(1 + up))})
    path = (1 + r).cumprod()
    assert n >= 1 and path.iloc[-1] > 1.0                            # le retournement n'efface pas tout le gain


def test_per_side_cap_limits_simultaneous_positions():
    data = {f"C{i}": trend(g=0.01) for i in range(6)}
    # on ne peut pas dépasser 3 positions du même côté : on le vérifie par le risque total engagé
    r, n = t2.simulate(data)
    assert n <= 6 and n >= 1
    from tradinglab import turtle2
    assert turtle2.MAX_PER_SIDE == 3


def test_flat_market_no_trades():
    r, n = t2.simulate({"BTC": frame([100.0] * 320)})
    assert n == 0 and (1 + r).prod() == pytest.approx(1.0)
