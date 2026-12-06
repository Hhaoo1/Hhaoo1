import numpy as np
import pandas as pd

from tradinglab import multi_asset as ma

R0 = ma.synthetic_universe(1000, seed=2, planted=True)


def test_multi_no_lookahead():
    """Les poids décidés au jour i ne changent pas si on supprime tout ce qui vient après i."""
    for s in ma.candidates():
        full = s.weights(R0)
        for i in (400, 650):
            part = s.weights(R0.iloc[: i + 1]).iloc[-1]
            assert np.allclose(part.to_numpy(), full.iloc[i].to_numpy()), f"{s.name} utilise le futur (jour {i})"


def test_costs_and_borrow_charged():
    W = pd.DataFrame(0.0, index=R0.index, columns=R0.columns)
    W["SPY"], W["QQQ"] = 0.5, -0.5            # constant : on n'échange qu'au premier jour
    free = ma.run(W, R0, cost_bps=0.0, borrow_bps_year=0.0)
    paid = ma.run(W, R0, cost_bps=10.0, borrow_bps_year=100.0)
    assert (free - paid).sum() > 0.5 * 10 / 1e4 * 2          # frais d'entrée
    assert (free - paid).iloc[50:].round(10).ge(0.5 * 100 / 1e4 / 252 - 1e-9).all()   # emprunt quotidien


def test_noise_rejected_and_planted_pair_accepted():
    noise = ma.evaluate(ma.synthetic_universe(2500, 5), n_null=40)
    planted = ma.evaluate(ma.synthetic_universe(2500, 5, planted=True), n_null=40)
    assert not noise.accepted
    assert planted.accepted and planted.selection.strategy.name.startswith("pairs")


def _funding(R, seed=9):
    rng = np.random.default_rng(seed)
    base = rng.normal(0.0003, 0.0002, R.shape[1])
    persist = pd.DataFrame(rng.normal(0, 0.0002, R.shape), index=R.index, columns=R.columns).rolling(5).mean().fillna(0)
    return persist + base


def test_funding_sign_short_receives():
    R = pd.DataFrame(0.0, index=pd.bdate_range("2024-01-01", periods=50), columns=["A", "B"])
    F = pd.DataFrame(0.001, index=R.index, columns=R.columns)         # taux positif : les longs paient
    W_long = pd.DataFrame({"A": 1.0, "B": 0.0}, index=R.index)
    W_short = pd.DataFrame({"A": -1.0, "B": 0.0}, index=R.index)
    long_pnl = ma.run(W_long, R, cost_bps=0, borrow_bps_year=0, F=F).iloc[5:].sum()
    short_pnl = ma.run(W_short, R, cost_bps=0, borrow_bps_year=0, F=F).iloc[5:].sum()
    assert long_pnl < 0 < short_pnl
    assert abs(short_pnl) == abs(long_pnl) > 0


def test_funding_strategies_no_lookahead():
    F0 = _funding(R0)
    for s in ma.candidates(with_funding=True):
        if not s.needs_funding:
            continue
        full = s.weights(R0, F0)
        for i in (400, 650):
            part = s.weights(R0.iloc[: i + 1], F0.iloc[: i + 1]).iloc[-1]
            assert np.allclose(part.to_numpy(), full.iloc[i].to_numpy()), f"{s.name} utilise le futur (jour {i})"


def test_carry_neutral_and_funding_income():
    from tradinglab import carry
    idx = pd.bdate_range("2024-01-01", periods=200)
    rnd = pd.DataFrame(np.random.default_rng(1).normal(0, 0.02, (200, 2)), index=idx, columns=["BTC", "ETH"])
    F0 = pd.DataFrame(0.0, index=idx, columns=["BTC", "ETH"])
    rule = carry.Rule("t", ["BTC", "ETH"], None)
    flat = carry.pnl(rule, rnd, rnd, F0)                     # comptant == perpétuel, aucun financement
    assert flat.iloc[5:].abs().max() < 1e-3                  # seulement le petit coût de rééquilibrage
    assert flat.sum() < 0                                    # les frais ne sont jamais gratuits
    paid = carry.pnl(rule, rnd, rnd, F0 + 0.0003)            # le vendeur touche le loyer
    assert paid.iloc[5:].mean() > flat.iloc[5:].mean() + 0.0002
    neg = carry.pnl(rule, rnd, rnd, F0 - 0.0003)             # financement négatif : il paie
    assert neg.iloc[5:].mean() < flat.iloc[5:].mean() - 0.0002


def test_carry_threshold_no_lookahead():
    from tradinglab import carry
    idx = pd.bdate_range("2024-01-01", periods=300)
    F = pd.DataFrame(np.random.default_rng(2).normal(0.0003, 0.0003, (300, 2)), index=idx, columns=["BTC", "ETH"])
    rule = carry.Rule("t", ["BTC", "ETH"], 0.05)
    full = carry.weights(rule, F)
    for i in (50, 150, 250):
        assert np.allclose(carry.weights(rule, F.iloc[: i + 1]).iloc[-1].to_numpy(), full.iloc[i].to_numpy())
