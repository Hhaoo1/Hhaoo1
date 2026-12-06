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
