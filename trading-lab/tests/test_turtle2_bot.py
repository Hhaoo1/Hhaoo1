import numpy as np
import pandas as pd
import pytest

from tradinglab import bab_bot as bb
from tradinglab import trend_bot as tb
from tradinglab import turtle2 as t2
from tradinglab import turtle2_bot as bot

DAY = tb.DAY_MS


def candles(closes, start_t=1):
    c = np.asarray(closes, float)
    t = start_t + np.arange(len(c)) * DAY
    return pd.DataFrame({"t": t, "T": t + DAY - 1, "o": c, "h": c * 1.01, "l": c * 0.99, "c": c})


def up_then_break(n_flat=260, n_up=3, g=0.03, base=100.0):
    return candles(base * np.cumprod(1 + np.r_[np.zeros(n_flat), np.full(n_up, g)]))


def market(px, names=("BTC",), ts=10**13):
    return bb.Market(ts, {n: px for n in names}, {n: px - 0.05 for n in names}, {n: px + 0.05 for n in names}, {}, {n: n for n in names})


def new_state():
    return bot.T2State(allotted=200.0, cash=200.0, peak=200.0)


def test_long_entry_requires_breakout_and_filter_and_sets_stop(tmp_path):
    st = new_state()
    c = up_then_break()
    log, eq, _ = bot.tick(market(float(c["c"].iloc[-1])), st, {"BTC": c}, tmp_path)
    assert "BTC" in st.pos and st.pos["BTC"]["sz"] > 0
    assert st.meta["BTC"]["stop"] < c["c"].iloc[-1] and st.meta["BTC"]["atr0"] > 0


def test_no_short_in_uptrend_even_on_a_down_candle(tmp_path):
    st = new_state()
    c = candles(100 * np.cumprod(1 + np.r_[np.zeros(260), np.full(70, 0.01), [-0.5]]))
    bot.tick(market(float(c["c"].iloc[-1])), st, {"BTC": c}, tmp_path)
    assert not st.pos                                                 # clôture sous le plus bas 55 j mais au-dessus de la SMA 200 : pas de short


def test_trailing_stop_moves_up_and_never_down():
    m = {"stop": 90.0, "best": 100.0, "atr0": 2.0, "risk": 1}
    bot.update_stop(1, m, {"l": 99.0, "h": 112.0, "c": 110.0})
    assert m["stop"] == pytest.approx(110.0 - 3 * 2.0) and m["best"] == 110.0
    bot.update_stop(1, m, {"l": 105.0, "h": 108.0, "c": 106.0})       # repli : l'arrêt ne recule pas
    assert m["stop"] == pytest.approx(104.0)
    assert bot.update_stop(1, m, {"l": 103.0, "h": 107.0, "c": 105.0}) is True


def test_stop_hit_closes_position_next_candle(tmp_path):
    st = new_state()
    c = up_then_break()
    bot.tick(market(float(c["c"].iloc[-1])), st, {"BTC": c}, tmp_path)
    stop = st.meta["BTC"]["stop"]
    last = c.iloc[-1]
    crash = pd.DataFrame([{"t": last.t + DAY, "T": last["T"] + DAY, "o": last.c, "h": last.c, "l": stop - 5, "c": stop - 4}])
    c2 = pd.concat([c, crash], ignore_index=True)
    log, _, _ = bot.tick(market(stop - 4, ts=10**13 + 1), st, {"BTC": c2}, tmp_path)
    assert any("fermé (arrêt de perte" in x for x in log)
    assert st.pos["BTC"]["sz"] < 0                                    # la clôture casse aussi le plus bas 55 j sous la SMA 200 : retournement en short


def test_per_side_cap_and_risk_cap(tmp_path):
    names = [f"C{i}" for i in range(6)]
    st = new_state()
    cs = {n: up_then_break() for n in names}
    bot.tick(market(float(cs[names[0]]["c"].iloc[-1]), names), st, cs, tmp_path)
    assert 1 <= len(st.pos) <= t2.MAX_PER_SIDE
    assert sum(m["risk"] for m in st.meta.values()) <= 0.06 * 200.0 + 1e-6


def test_drawdown_brake_reduces_size(tmp_path):
    c = up_then_break()
    st1, st2 = new_state(), new_state()
    st2.peak = 200.0 / 0.8                                            # compte à -20 % de son plus haut : risque 0,5 %
    bot.tick(market(float(c["c"].iloc[-1])), st1, {"BTC": c}, tmp_path / "a")
    bot.tick(market(float(c["c"].iloc[-1])), st2, {"BTC": c}, tmp_path / "b")
    assert st2.meta["BTC"]["risk"] < st1.meta["BTC"]["risk"]


def test_one_action_per_new_candle_and_stop_file(tmp_path):
    st = new_state()
    c = up_then_break()
    bot.tick(market(float(c["c"].iloc[-1])), st, {"BTC": c}, tmp_path)
    fees = st.fees_paid
    bot.tick(market(float(c["c"].iloc[-1]), ts=10**13 + 5), st, {"BTC": c}, tmp_path)
    assert st.fees_paid == fees
    st.cash -= 70.0                                                   # perte simulée > 25 %
    bot.tick(market(float(c["c"].iloc[-1]), ts=10**13 + 9), st, {"BTC": c}, tmp_path)
    assert st.stopped and not st.pos and (tmp_path / "STOP").exists()
