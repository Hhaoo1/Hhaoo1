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
