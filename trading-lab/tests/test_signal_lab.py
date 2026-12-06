import numpy as np
import pandas as pd
import pytest

from tradinglab import signal_lab as sl


def panel(n_coins=14, seed=0, planted=0.0):
    rng = np.random.default_rng(seed)
    idx = pd.date_range("2020-01-01", "2025-06-01", freq="D")
    cols = [f"C{i}" for i in range(n_coins)]
    r = 0.03 * rng.standard_normal((len(idx), n_coins))
    c = pd.DataFrame(100 * np.cumprod(1 + r, axis=0), index=idx, columns=cols)
    nxt = c.pct_change().shift(-1)                                       # rendement de DEMAIN (n'existe que dans ce test pour planter un signal)
    sig = planted * nxt.fillna(0.0) + 0.03 * rng.standard_normal(c.shape)
    return {"c": c, "v": c * 0 + 1.0, "qv": c * 0 + 1.0, "tb": c * 0 + 0.5, "o": c, "h": c, "l": c, "sig": sig}


def idea(id_="T-01", note="x"):
    def build_planted(p):
        return p["sig"]
    return sl.Idea(id_, "t", "h", "m", "d", "r" + note, build_planted, rebal=1, quantile=0.3, cost_bps=1.0)


@pytest.fixture(autouse=True)
def tmp_ledger(tmp_path, monkeypatch):
    monkeypatch.setattr(sl, "LEDGER", tmp_path / "ledger.csv")


def test_planted_signal_passes_and_noise_is_refused():
    st = sl.run_stage(idea("P-01"), panel(planted=1.0, seed=1), "conception", n_null=40)
    assert st["verdict"] == "PASSE" and st["sharpe"] > 1
    st = sl.run_stage(idea("N-01"), panel(planted=0.0, seed=2), "conception", n_null=40)
    assert st["verdict"] == "REFUSÉE"


def test_final_exam_rules():
    p = panel(planted=1.0, seed=3)
    with pytest.raises(PermissionError):                                  # pas de final sans conception réussie
        sl.run_stage(idea("A-01"), p, "final", n_null=20)
    sl.run_stage(idea("A-01"), p, "conception", n_null=40)
    sl.run_stage(idea("A-01"), p, "final", n_null=40)
    with pytest.raises(PermissionError):                                  # une seule fois
        sl.run_stage(idea("A-01"), p, "final", n_null=20)
    bad = panel(planted=0.0, seed=4)
    sl.run_stage(idea("B-01"), bad, "conception", n_null=40)               # refusée
    with pytest.raises(PermissionError):
        sl.run_stage(idea("B-01"), bad, "final", n_null=20)


def test_changed_rule_needs_a_new_id_and_every_trial_is_logged():
    p = panel(planted=0.0, seed=5)
    sl.run_stage(idea("C-01", "v1"), p, "conception", n_null=20)
    with pytest.raises(ValueError):
        sl.run_stage(idea("C-01", "v2"), p, "conception", n_null=20)
    sl.run_stage(idea("C-02", "v2"), p, "conception", batch_size=5, n_null=20)
    led = sl.read_ledger()
    assert list(led.trial) == [1, 2] and led.alpha.iloc[1] == 0.05 / 5


def test_weights_are_dollar_neutral_and_use_only_available_coins():
    S = pd.DataFrame(np.arange(40, dtype=float).reshape(2, 20), index=pd.date_range("2024-01-01", periods=2))
    S.iloc[0, :12] = np.nan                                              # 8 cryptos seulement : sous le minimum, à plat
    W = sl.weights_from_scores(S, 0.2)
    assert W.iloc[0].abs().sum() == 0
    assert abs(W.iloc[1].sum()) < 1e-12 and abs(W.iloc[1].abs().sum() - 1.0) < 1e-12 and W.iloc[1].iloc[-1] > 0 > W.iloc[1].iloc[0]


def test_declared_ideas_are_hashable_and_distinct():
    from tradinglab.signal_ideas import IDEAS
    assert len(IDEAS) == 5 and len({i.id for i in IDEAS}) == 5 and len({i.spec_hash for i in IDEAS}) == 5


# ----------------------------------------------------------------------------- idées « événements »
def hourly(n=30000, seed=0, rebound=0.0):
    """Bougies horaires synthétiques ; `rebound` > 0 : après une chute extrême à gros volume, la suite des 6 heures remonte (signal planté)."""
    rng = np.random.default_rng(seed)
    idx = pd.date_range("2021-12-01", periods=n, freq="h")
    out = {k: {} for k in ("o", "h", "l", "c", "v")}
    for coin in ("A", "B", "C"):
        r = 0.004 * rng.standard_normal(n)
        v = np.exp(rng.standard_normal(n) * 0.3) * 100
        shock = rng.random(n) < 0.003
        r[shock] = -0.03 * np.sign(rng.standard_normal(shock.sum()) + 1e-9)
        v[shock] *= 8
        for t in np.where(shock)[0]:
            if t + 6 < n and rebound:
                r[t + 1:t + 7] += -np.sign(r[t]) * rebound / 6
        c = 100 * np.exp(np.cumsum(r))
        o = np.concatenate([[100], c[:-1]])
        for k, a in (("o", o), ("h", np.maximum(o, c) * 1.001), ("l", np.minimum(o, c) * 0.999), ("c", c), ("v", v)):
            out[k][coin] = a
    return {k: pd.DataFrame(v, index=idx) for k, v in out.items()}


def test_event_trade_accounting_is_exact():
    idx = pd.date_range("2024-01-01", periods=20, freq="h")
    o = pd.DataFrame({"X": np.arange(100.0, 120.0)}, index=idx)
    c = o + 0.5
    trig = pd.DataFrame({"X": 0.0}, index=idx)
    trig.iloc[3] = 1.0                                                    # déclencheur à la clôture de la bougie 3
    tr = sl.event_trades(trig, {"o": o, "c": c}, hold=6, cost_bps=8.0)
    assert len(tr) == 1
    entry, exit_ = o.iloc[4, 0], c.iloc[9, 0]                             # entrée à l'ouverture de 4, sortie à la clôture de 9
    assert abs(tr.ret.iloc[0] - ((exit_ / entry - 1) - 16 / 1e4)) < 1e-12
    assert tr.entree.iloc[0] == idx[4] and tr.sortie.iloc[0] == idx[9] + pd.Timedelta(hours=1)
    trig.iloc[5] = 1.0                                                    # déclencheur pendant la position : ignoré
    assert len(sl.event_trades(trig, {"o": o, "c": c}, hold=6, cost_bps=8.0)) == 1


def test_event_trigger_uses_only_the_past():
    from tradinglab.signal_ideas import build_liqcasc
    p = hourly(5000, seed=3)
    full = build_liqcasc(p)
    cut = 3000
    part = build_liqcasc({k: v.iloc[:cut] for k, v in p.items()})
    pd.testing.assert_frame_equal(full.iloc[:cut], part)
    assert (full != 0).to_numpy().sum() > 5


def test_event_idea_planted_rebound_passes_and_noise_is_refused(monkeypatch):
    from tradinglab.signal_ideas import build_liqcasc
    monkeypatch.setattr(sl, "EVENT_DESIGN", ("2022-01-01", "2024-06-30"))
    mk = lambda i: sl.Idea(i, "t", "h", "m", "d", "r", build_liqcasc, rebal=6, cost_bps=8.0, kind="event")
    st = sl.run_stage(mk("E-01"), hourly(30000, seed=1, rebound=0.04), "conception", n_null=40)
    assert st["verdict"] == "PASSE" and st["n_trades"] >= 50, st
    st = sl.run_stage(mk("E-02"), hourly(30000, seed=2, rebound=0.0), "conception", n_null=40)
    assert st["verdict"] == "REFUSÉE"
    sl.run_stage(mk("E-01"), hourly(30000, seed=1, rebound=0.04), "final", n_null=20)     # le final est autorisé après une conception réussie
    with pytest.raises(PermissionError):
        sl.run_stage(mk("E-01"), hourly(30000, seed=1, rebound=0.04), "final", n_null=20)


def test_legacy_ideas_keep_their_hash():
    from tradinglab.signal_ideas import IDEAS
    led = pd.read_csv("signals/ledger.csv")
    for i in IDEAS:
        assert i.spec_hash == led[led.idea_id == i.id].spec_hash.iloc[0]
