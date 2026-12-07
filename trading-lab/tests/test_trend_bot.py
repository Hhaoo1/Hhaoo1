import numpy as np
import pandas as pd
import pytest

from tradinglab import bab_bot as bb
from tradinglab import trend_bot as tb


def candles(closes, start_t=0, spread=0.01):
    closes = np.asarray(closes, float)
    return pd.DataFrame({"t": start_t + np.arange(len(closes)) * tb.DAY_MS, "h": closes * (1 + spread), "l": closes * (1 - spread), "c": closes})


def flat_then(last, n=70, base=100.0):
    return candles([base] * (n - 1) + [last])


def mkt(px=100.0, names=("BTC",), ts=10**12):
    m = {n: px for n in names}
    return bb.Market(ts, m, {n: px - 0.05 for n in names}, {n: px + 0.05 for n in names}, {}, {n: n for n in names})


def new_state(cash=200.0):
    return tb.TState(allotted=cash, cash=cash)


def test_signals_breakout_up_down_and_inside():
    assert tb.signals(flat_then(105.0))["entry"] == 1
    assert tb.signals(flat_then(95.0))["entry"] == -1
    assert tb.signals(flat_then(100.5))["entry"] == 0
    assert tb.signals(candles([100.0] * 30)) is None                 # historique insuffisant


def test_signal_does_not_use_the_current_candle_in_its_own_channel():
    c = flat_then(105.0)
    c.loc[c.index[-1], "h"] = 500.0                                  # la mèche du jour ne doit pas relever le canal
    assert tb.signals(c)["entry"] == 1


def test_size_risks_one_percent_and_respects_caps():
    u, r = tb.size_entry(200.0, 100.0, 2.0, 0.0, 0.0)               # 1 % de 200 = 2 $ ; arrêt = 4 $ -> 0,5 unité = 50 $
    assert u == pytest.approx(0.5) and r == pytest.approx(2.0)
    u, _ = tb.size_entry(200.0, 100.0, 0.1, 0.0, 0.0)                # arrêt très serré : plafond 50 % de 200 = 100 $
    assert u * 100.0 == pytest.approx(100.0)
    assert tb.size_entry(200.0, 100.0, 2.0, 11.0, 0.0) == (0.0, 0.0)  # risque total > 6 % (12 $)
    assert tb.size_entry(200.0, 100.0, 2.0, 0.0, 380.0) == (0.0, 0.0)  # exposition brute > 2 x
    assert tb.size_entry(20.0, 100.0, 2.0, 0.0, 0.0) == (0.0, 0.0)  # sous l'ordre minimal de 10 $


def test_entry_then_stop_and_exit(tmp_path):
    st = new_state()
    c = flat_then(105.0)
    c["t"] += 1
    log, eq, _ = tb.tick(mkt(105.0), st, {"BTC": c}, tmp_path)
    assert "BTC" in st.pos and st.pos["BTC"]["sz"] > 0 and st.meta["BTC"]["stop"] < 105.0
    stop = st.meta["BTC"]["stop"]
    # jour suivant : la bougie touche l'arrêt
    nxt = pd.concat([c, pd.DataFrame({"t": [c.t.iloc[-1] + tb.DAY_MS], "h": [106.0], "l": [stop - 1], "c": [stop - 0.5]})], ignore_index=True)
    log, _, _ = tb.tick(mkt(stop - 0.5, ts=10**12 + 1), st, {"BTC": nxt}, tmp_path)
    assert "BTC" not in st.pos and any("arrêt de perte" in x for x in log)


def test_short_entry_and_donchian_exit(tmp_path):
    st = new_state()
    c = flat_then(95.0)
    c["t"] += 1
    tb.tick(mkt(95.0), st, {"BTC": c}, tmp_path)
    assert st.pos["BTC"]["sz"] < 0
    # remonte au-dessus du plus haut des 20 jours précédents : sortie de canal
    up = pd.concat([c, pd.DataFrame({"t": [c.t.iloc[-1] + tb.DAY_MS], "h": [103.0], "l": [97.0], "c": [102.0]})], ignore_index=True)
    st.meta["BTC"]["stop"] = 10**6                                    # on isole la sortie de canal de l'arrêt de perte
    log, _, _ = tb.tick(mkt(102.0, ts=10**12 + 1), st, {"BTC": up}, tmp_path)
    assert any("fermé (sortie de canal" in x for x in log)
    assert st.pos["BTC"]["sz"] > 0                                    # la clôture casse aussi le plus haut de 55 jours : retournement en long


def test_one_action_per_new_candle(tmp_path):
    st = new_state()
    c = flat_then(105.0)
    c["t"] += 1
    tb.tick(mkt(105.0), st, {"BTC": c}, tmp_path)
    fees = st.fees_paid
    tb.tick(mkt(105.0, ts=10**12 + 5), st, {"BTC": c}, tmp_path)      # même bougie : rien ne se passe
    assert st.fees_paid == fees and len(st.pos) == 1


def test_stop_loss_closes_all_and_writes_stop_file(tmp_path):
    st = new_state()
    c = flat_then(105.0)
    c["t"] += 1
    tb.tick(mkt(105.0), st, {"BTC": c}, tmp_path)
    st.cash -= 60.0                                                  # perte simulée de 30 % du capital
    tb.tick(mkt(105.0, ts=10**12 + 9), st, {"BTC": c}, tmp_path)
    assert st.stopped and not st.pos and (tmp_path / "STOP").exists()


def test_risk_cap_limits_number_of_positions(tmp_path):
    names = [f"C{i}" for i in range(8)]
    st = new_state()
    cs = {}
    for n in names:
        c = flat_then(105.0)
        c["t"] += 1
        cs[n] = c
    tb.tick(mkt(105.0, names), st, cs, tmp_path)
    assert 1 <= len(st.pos) <= 6                                     # 1 % chacun, plafond 6 %, plus plafonds de taille/brut
    assert sum(m["risk"] for m in st.meta.values()) <= 0.06 * 200.0 + 1e-6
