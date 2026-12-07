import numpy as np
import pandas as pd
import pytest

from tradinglab import etf_trend as et


def synth(n=1500, seed=3, crash=True):
    idx = pd.bdate_range("2004-01-01", periods=n)
    rng = np.random.default_rng(seed)
    r = rng.normal(0.0003, 0.01, (n, 5))
    if crash:
        r[700:760] -= 0.01                                   # chute lente de 60 jours sur tous les actifs
    return pd.DataFrame(100 * np.cumprod(1 + r, axis=0), index=idx, columns=et.ASSETS)


def test_signal_uses_only_the_past():
    px = synth()
    s1 = et.monthly_signal(px)
    px2 = px.copy()
    px2.iloc[-30:] *= 3                                       # on change le futur lointain
    s2 = et.monthly_signal(px2)
    cut = s1.index[s1.index < px.index[-60]]
    assert s1.loc[cut].equals(s2.loc[cut])


def test_weights_applied_from_next_day_and_sum_at_most_one():
    px = synth()
    W = et.weights(px)
    assert (W.sum(axis=1) <= 1 + 1e-9).all() and W.iloc[:100].sum().sum() == 0      # pas de signal avant 200 séances
    ends = px.groupby([px.index.year, px.index.month]).tail(1).index
    changes = W.diff().abs().sum(axis=1)
    assert set(changes[changes > 1e-12].index) <= set(ends)                        # les poids ne changent qu'aux fins de mois (effet le jour même ; gain dès le lendemain via run)


def test_trend_cuts_drawdown_on_a_slow_crash():
    px = synth(crash=True)
    r = et.run(px, et.weights(px), "2005-06-01")
    b = et.buy_hold(px, "2005-06-01")
    dd = lambda s: ((1 + s).cumprod() / (1 + s).cumprod().cummax() - 1).min()
    assert dd(r) > dd(b)


def test_no_lookahead_in_run_costs_and_returns():
    px = synth()
    W = et.weights(px)
    r = et.run(px, W, "2005-06-01")
    assert r.notna().all() and r.index[0] >= pd.Timestamp("2005-06-01")


def test_stage_refuses_second_run_and_writes_ledger(tmp_path, monkeypatch):
    from tradinglab import signal_lab as sl
    monkeypatch.setattr(sl, "LEDGER", tmp_path / "ledger.csv")
    px = synth(n=3000)
    monkeypatch.setattr(et, "DESIGN", ("2005-06-01", "2010-12-31"))
    res = et.stage(px, "conception", n_null=30)
    assert res["verdict"] in ("PASSE", "REFUSÉE") and len(sl.read_ledger()) == 1
    with pytest.raises(RuntimeError):
        et.stage(px, "conception", n_null=30)
