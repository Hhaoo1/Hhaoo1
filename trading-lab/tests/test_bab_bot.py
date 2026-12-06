import pytest

from tradinglab import bab_bot as bb

H = 3600_000


def mk(ts=10**12, px=None, rate=0.0, spread=0.0002, absent=()):
    px = px or {"AAA": 100.0, "BBB": 50.0, "CCC": 10.0}
    names = {c: c for c in px if c not in absent}
    return bb.Market(ts, dict(px), {c: p * (1 - spread) for c, p in px.items()}, {c: p * (1 + spread) for c, p in px.items()},
                     {c: [(ts - 1000 * (i + 1), rate) for i in range(24)] for c in px}, names)


W = {"AAA": 0.35, "BBB": 0.35, "CCC": -0.30}


def new(tmp_path):
    return bb.State(allotted=200.0, cash=200.0), tmp_path


def test_first_rebalance_positions_and_costs(tmp_path):
    st, d = new(tmp_path)
    log, eq, sk = bb.tick(mk(), st, ("2026-12-05", W), d)
    g, net = bb.gross_net(st, mk())
    assert g == pytest.approx(200.0, rel=1e-3) and net == pytest.approx(80.0, rel=1e-2)       # brut 1x ; net +40 % car les achetées pèsent plus (bêtas différents)
    assert st.pos["CCC"]["sz"] < 0 and st.pos["AAA"]["sz"] > 0
    assert st.fees_paid == pytest.approx(200 * 0.00045, rel=0.05)
    assert eq == pytest.approx(200 - st.fees_paid - 200 * 0.0002, rel=0.02)                   # frais + demi-écart payés à l'entrée
    assert sk == 0 and st.last_rebal == "2026-12-05"


def test_same_decision_not_replayed(tmp_path):
    st, d = new(tmp_path)
    bb.tick(mk(), st, ("2026-12-05", W), d)
    f = st.fees_paid
    bb.tick(mk(ts=10**12 + H), st, ("2026-12-05", W), d)
    assert st.fees_paid == f


def test_funding_sign_long_pays_short_receives(tmp_path):
    st, d = new(tmp_path)
    bb.tick(mk(rate=0.0), st, ("2026-12-05", W), d)
    bb.accrue_funding(st, mk(ts=10**12 + 24 * H, rate=0.0001))
    # rendez les horodatages postérieurs au dernier passage
    m = mk(ts=10**12 + 24 * H, rate=0.0001)
    m.funding = {c: [(10**12 + (i + 1) * H, 0.0001) for i in range(24)] for c in m.mid}
    st.last_ts_ms = 10**12
    before = st.funding_received
    bb.accrue_funding(st, m)
    longs = sum(p["sz"] * m.mid[n] for n, p in st.pos.items() if p["sz"] > 0)
    shorts = -sum(p["sz"] * m.mid[n] for n, p in st.pos.items() if p["sz"] < 0)
    assert st.funding_received - before == pytest.approx((shorts - longs) * 0.0001 * 24, rel=1e-6)


def test_untradable_coin_stays_in_cash_and_is_logged(tmp_path):
    st, d = new(tmp_path)
    log, _, sk = bb.tick(mk(absent=("CCC",)), st, ("2026-12-05", W), d)
    assert "CCC" not in st.pos and sk == pytest.approx(0.30) and any("non négociable" in x for x in log)


def test_min_order_skips_tiny_changes(tmp_path):
    st, d = new(tmp_path)
    bb.tick(mk(), st, ("2026-12-05", W), d)
    W2 = {"AAA": 0.351, "BBB": 0.349, "CCC": -0.30}                                           # écart de 0,2 $ : sous le minimum
    log, _, _ = bb.tick(mk(ts=10**12 + H), st, ("2026-12-12", W2), d)
    assert any("sous le minimum" in x for x in log)


def test_price_move_hedged_pnl_and_flat_decision_closes(tmp_path):
    st, d = new(tmp_path)
    bb.tick(mk(), st, ("2026-12-05", W), d)
    up = mk(ts=10**12 + H, px={"AAA": 110.0, "BBB": 55.0, "CCC": 11.0})                       # +10 % partout
    e = bb.equity(st, up)
    assert e == pytest.approx(200 - st.fees_paid - 200 * 0.0002 + 200 * 0.35 * 0.1 * 2 - 200 * 0.30 * 0.1, rel=0.02)
    log, _, _ = bb.tick(up, st, ("2026-12-12", {}), d)
    assert not st.pos


def test_stop_loss_closes_everything(tmp_path):
    st, d = new(tmp_path)
    bb.tick(mk(), st, ("2026-12-05", W), d)
    bad = mk(ts=10**12 + H, px={"AAA": 60.0, "BBB": 30.0, "CCC": 14.0})                       # longs -40 %, short +40 %
    log, eq, _ = bb.tick(bad, st, ("2026-12-05", W), d)
    assert st.stopped and not st.pos and (tmp_path / "STOP").exists()
    bb.tick(mk(ts=10**12 + 2 * H), st, ("2026-12-12", W), d)
    assert not st.pos                                                                           # arrêté : aucune réouverture


def test_state_roundtrip_and_no_order_code(tmp_path):
    st, d = new(tmp_path)
    bb.tick(mk(), st, ("2026-12-05", W), d)
    st2 = bb.State.from_json((tmp_path / "state.json").read_text())
    assert st2.pos.keys() == st.pos.keys()
    src = open(bb.__file__).read()
    assert "Exchange(" not in src and "def withdraw" not in src and "usd_transfer" not in src
    assert "eth_account" not in src and "api_secret" not in src.lower() and "HL_API" not in src


def test_daily_task_runs_bab_bot():
    import inspect
    from tradinglab import forward
    s = inspect.getsource(forward.run)
    assert "bab_bot.run(200.0)" in s and "testnet" not in s
