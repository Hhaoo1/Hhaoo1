import numpy as np
import pandas as pd
import pytest

from tradinglab import xcountry as xc


def synth(drift=0.0, n=15 * 252, seed=3):
    idx = pd.bdate_range("1996-03-18", periods=n)
    rng = np.random.default_rng(seed)
    cols = xc.TICKERS
    mu = np.linspace(-drift, drift, len(cols))                 # persistance : les pays forts le restent
    r = rng.normal(0, 0.01, (n, len(cols))) + mu / 21
    return pd.DataFrame(100 * np.cumprod(1 + r, axis=0), index=idx, columns=cols)


def test_weights_are_dollar_neutral_with_k_each_side():
    M = xc.monthly(synth())
    W = xc.weights_from_scores(xc.signal(M))
    w = W.iloc[20]
    assert w.sum() == pytest.approx(0) and (w > 0).sum() == xc.K and (w < 0).sum() == xc.K
    assert W.iloc[:12].abs().sum().sum() == 0                 # pas de signal avant 12 mois


def test_signal_uses_no_future():
    px = synth()
    M = xc.monthly(px)
    S = xc.signal(M)
    px2 = px.copy(); px2.iloc[-100:] *= 3
    S2 = xc.signal(xc.monthly(px2))
    assert S.iloc[:-6].equals(S2.iloc[:-6])


def test_planted_persistence_detected_and_noise_mostly_refused(tmp_path, monkeypatch):
    monkeypatch.setattr(xc.sl, "LEDGER", tmp_path / "l.csv")
    monkeypatch.setattr(xc, "DESIGN", ("1997-04-01", "2008-12-31"))
    good = xc.stage(synth(drift=0.5), "conception", n_null=60, record=False)
    assert good["verdict"] == "PASSE" and good["mean_month"] > 0
    fp = sum(xc.stage(synth(0.0, seed=s), "conception", n_null=60, record=False)["verdict"] == "PASSE" for s in range(20, 28))
    assert fp <= 2


def test_second_run_refused(tmp_path, monkeypatch):
    monkeypatch.setattr(xc.sl, "LEDGER", tmp_path / "l.csv")
    monkeypatch.setattr(xc, "DESIGN", ("1997-04-01", "2008-12-31"))
    px = synth(drift=0.3)
    xc.stage(px, "conception", n_null=20)
    with pytest.raises(RuntimeError):
        xc.stage(px, "conception", n_null=20)


def test_costs_and_borrow_charged():
    M = xc.monthly(synth())
    W = xc.weights_from_scores(xc.signal(M))
    R = M.pct_change().shift(-1)
    gross = (W * R.fillna(0)).sum(axis=1)
    gross = gross[W.abs().sum(axis=1) > 0]
    gross.index = gross.index + pd.offsets.MonthEnd(1)
    net = xc.run(M, W, "1990-01-01")
    n = len(net)
    # emprunt : 1 x short x 1 %/12 par mois ; coûts : roulement x 10 pb
    assert (gross.loc[net.index] - net).sum() > n * xc.BORROW_YR / 12 * 0.99
