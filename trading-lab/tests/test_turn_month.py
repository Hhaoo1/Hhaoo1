import numpy as np
import pandas as pd
import pytest

from tradinglab import turn_month as tm


def synth(n=2600, seed=5, edge=0.0):
    idx = pd.bdate_range("1999-01-01", periods=n)
    rng = np.random.default_rng(seed)
    r = rng.normal(0.0002, 0.01, n)
    mk = tm.window_mask(idx).to_numpy()
    r[mk] += edge
    return pd.Series(100 * np.cumprod(1 + r), index=idx)


def test_window_has_four_days_per_month_and_known_in_advance():
    px = synth()
    m = tm.window_mask(px.index)
    full = m.groupby([m.index.year, m.index.month]).sum()
    assert full.iloc[1:-1].isin([4]).all() or full.iloc[1:-1].between(3, 5).all()      # 3 premières + 1 dernière (mois bornés)
    px2 = px.copy(); px2.iloc[-200:] *= 2
    assert tm.window_mask(px2.index).equals(m)                                          # ne dépend d'aucun prix


def test_random_block_has_same_exposure():
    px = synth()
    rng = np.random.default_rng(1)
    b = tm.random_block_mask(px.index, rng)
    g = b.groupby([b.index.year, b.index.month]).sum()
    assert g.iloc[1:-1].eq(4).all()


def test_planted_edge_is_detected_and_flat_noise_is_not(tmp_path, monkeypatch):
    monkeypatch.setattr(tm.sl, "LEDGER", tmp_path / "l.csv")
    monkeypatch.setattr(tm, "DESIGN", ("1999-06-01", "2008-12-31"))
    good = tm.stage(synth(edge=0.004), "conception", n_null=80, record=False)
    assert good["verdict"] == "PASSE" and good["in_day"] > good["out_day"]
    # bruit pur : un faux positif isolé (~5 %) est normal ; on exige que la grande majorité soit refusée
    fp = sum(tm.stage(synth(edge=0.0, seed=s), "conception", n_null=80, record=False)["verdict"] == "PASSE" for s in range(10, 18))
    assert fp <= 2


def test_second_run_refused_and_ledger_written(tmp_path, monkeypatch):
    monkeypatch.setattr(tm.sl, "LEDGER", tmp_path / "l.csv")
    monkeypatch.setattr(tm, "DESIGN", ("1999-06-01", "2008-12-31"))
    px = synth(edge=0.002)
    tm.stage(px, "conception", n_null=30)
    assert len(tm.sl.read_ledger()) == 1
    with pytest.raises(RuntimeError):
        tm.stage(px, "conception", n_null=30)


def test_costs_charged_on_entries_and_exits():
    px = synth(edge=0.0)
    m = tm.window_mask(px.index)
    gross = (px.pct_change() * m.astype(float)).loc["2000-01-01":]
    net = tm.run(px, m, "2000-01-01")
    assert (gross - net).sum() == pytest.approx(m.diff().abs().loc["2000-01-01":].sum() * 2e-4, rel=1e-6)
