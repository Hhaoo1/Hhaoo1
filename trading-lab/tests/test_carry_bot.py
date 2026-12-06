import pytest

from tradinglab import carry_bot as cb

H = 3600_000


def mk(ts, rates, spot=100.0, perp=100.0, n=21 * 24):
    t0 = ts - n * H
    f = {c: [(t0 + (i + 1) * H, rates(i)) for i in range(n)] for c in cb.COINS}
    return cb.Market(ts, {c: spot for c in cb.COINS}, {c: perp for c in cb.COINS}, f)


def test_no_real_mode_and_no_withdraw():
    with pytest.raises(SystemExit):
        cb.run(mode="real")
    src = open(cb.__file__).read().lower()
    assert "def withdraw" not in src and "usd_transfer" not in src and "send_asset" not in src
    assert "testnet" in cb.TESTNET_BASE


def test_testnet_requires_confirmation():
    with pytest.raises(SystemExit):
        cb.run(mode="testnet", confirm_testnet=False)


def test_entry_sizes_leverage_one_and_fees(tmp_path):
    ts = 10**12
    m = mk(ts, lambda i: 0.0000125)
    st = cb.State(allotted=200.0, cash=200.0)
    acts, log, eq = cb.tick(m, st, cb.PaperBroker(), tmp_path)
    assert [a[0] for a in acts] == ["open", "open"]
    for leg in st.legs.values():
        assert leg.spot_sz * 100 == pytest.approx(50.0, rel=0.01) and leg.margin == pytest.approx(50.0, rel=0.01)
    assert 0 <= st.cash < 0.6                                           # tout est engagé ; il reste la réserve de frais
    assert 199.3 < eq < 200.0 and st.fees_paid == pytest.approx(0.115, rel=0.05)


def test_funding_accrues_to_seller(tmp_path):
    ts = 10**12
    st = cb.State(allotted=200.0, cash=200.0)
    cb.tick(mk(ts, lambda i: 0.0000125), st, cb.PaperBroker(), tmp_path)
    cb.tick(mk(ts + 24 * H, lambda i: 0.0000125), st, cb.PaperBroker(), tmp_path)
    assert st.funding_received == pytest.approx(2 * 49.85 * 0.0000125 * 24, rel=0.03)


def test_no_entry_when_funding_negative_or_tiny(tmp_path):
    st = cb.State(allotted=200.0, cash=200.0)
    acts, _, _ = cb.tick(mk(10**12, lambda i: -0.00001), st, cb.PaperBroker(), tmp_path)
    assert acts == [] and not st.legs


def test_exit_after_14_negative_days(tmp_path):
    st = cb.State(allotted=200.0, cash=200.0)
    cb.tick(mk(10**12, lambda i: 0.0000125), st, cb.PaperBroker(), tmp_path)
    neg = mk(10**12 + 24 * H, lambda i: -0.00002)
    acts, _, _ = cb.tick(neg, st, cb.PaperBroker(), tmp_path)
    assert {a[0] for a in acts} == {"close"} and not st.legs


def test_no_exit_for_short_negative_spell(tmp_path):
    st = cb.State(allotted=200.0, cash=200.0)
    cb.tick(mk(10**12, lambda i: 0.0000125), st, cb.PaperBroker(), tmp_path)
    m = mk(10**12 + 24 * H, lambda i: -0.00002 if i > 21 * 24 - 5 * 24 else 0.0000125)
    acts, _, _ = cb.tick(m, st, cb.PaperBroker(), tmp_path)
    assert acts == []


def test_price_rally_hedge_stays_flat_and_margin_alarm(tmp_path):
    st = cb.State(allotted=200.0, cash=200.0)
    cb.tick(mk(10**12, lambda i: 0.0000125), st, cb.PaperBroker(), tmp_path)
    e0 = cb.equity(st, mk(10**12, lambda i: 0.0000125))
    up = mk(10**12 + H, lambda i: 0.0000125, spot=130.0, perp=130.0)
    assert cb.equity(st, up) == pytest.approx(e0, rel=0.01)           # le prix s'annule
    assert cb.margin_ratio(st.legs["BTC"], up, "BTC") == pytest.approx(0.0 + (st.legs["BTC"].margin - st.legs["BTC"].perp_sz * 30) / (st.legs["BTC"].perp_sz * 130), rel=0.01)
    crash_margin = mk(10**12 + H, lambda i: 0.0000125, spot=100.0, perp=185.0)   # jambe vendeuse seule perd : ratio < 0,5
    assert any(a[0] == "close" for a in cb.decide(st, crash_margin))


def test_stop_loss_closes_and_stops(tmp_path):
    st = cb.State(allotted=200.0, cash=200.0)
    cb.tick(mk(10**12, lambda i: 0.0000125), st, cb.PaperBroker(), tmp_path)
    m = mk(10**12 + H, lambda i: 0.0000125, spot=40.0, perp=40.0)       # le comptant s'effondre et le perpétuel reste (écart anormal)
    m.perp_px = {c: 100.0 for c in cb.COINS}
    acts, _, _ = cb.tick(m, st, cb.PaperBroker(), tmp_path)
    assert ("stop", "perte de 25 % atteinte") in acts and st.stopped and (tmp_path / "STOP").exists()
    assert cb.decide(st, m) == []


def test_state_roundtrip(tmp_path):
    st = cb.State(allotted=200.0, cash=200.0)
    cb.tick(mk(10**12, lambda i: 0.0000125), st, cb.PaperBroker(), tmp_path)
    st2 = cb.State.from_json((tmp_path / "state.json").read_text())
    assert st2.legs.keys() == st.legs.keys() and st2.cash == pytest.approx(st.cash)


def test_daily_task_runs_bot_in_dry_mode_only():
    import inspect
    from tradinglab import forward
    src = inspect.getsource(forward.run)
    assert 'carry_bot.run("dry", 200.0)' in src and "testnet" not in src
