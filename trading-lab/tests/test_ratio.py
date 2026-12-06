import numpy as np
import pandas as pd

from tradinglab import ratio_lab as rl


def _noise(n=1500, k=6, freq="1D", seed=0):
    rng = np.random.default_rng(seed)
    idx = pd.date_range("2022-01-01", periods=n, freq=freq)
    Rc = pd.DataFrame(rng.normal(0, 0.02, (n, k)), index=idx, columns=list("ABCDEF")[:k])
    Rb = pd.Series(rng.normal(0, 0.015, n), index=idx)
    Z = pd.DataFrame(0.0, index=idx, columns=Rc.columns)
    return Rc, Rb, Z, pd.Series(0.0, index=idx)


def test_rules_no_lookahead():
    Rc, Rb, *_ = _noise(900, 3, "4h")
    x = (np.log1p(Rc).sub(np.log1p(Rb), axis=0)).cumsum()
    full = rl.make_rules(x, rl.TF["4h"][2], True, 30)
    for i in (400, 600):
        part = rl.make_rules(x.iloc[: i + 1], rl.TF["4h"][2], True, 30)
        for name in full:
            assert np.allclose(part[name].iloc[-1].to_numpy(), full[name].iloc[i].to_numpy()), f"{name} utilise le futur ({i})"


def test_costs_and_funding_sign():
    Rc, Rb, Z, Zb = _noise(200, 2)
    pos = pd.DataFrame(1.0, index=Rc.index, columns=Rc.columns)
    free = rl.pair_returns(Rc, Rb, Z, Zb, pos, 0.0, 1)
    paid = rl.pair_returns(Rc, Rb, Z, Zb, pos, 10.0, 1)
    assert (free - paid).iloc[1].min() > 0                       # frais d entrée (1re bougie où la position travaille)
    F = Z + 0.001                                                # crypto au financement plus haut que BTC
    assert rl.pair_returns(Rc, Rb, F, Zb, pos, 0.0, 1).sum().sum() < free.sum().sum()   # l'acheteur paie


def test_noise_refused_and_planted_reversion_accepted():
    Rc, Rb, Z, Zb = _noise(1500, 6, "1D", seed=1)
    assert not rl.evaluate_tf("1d", Rc, Rb, Z, Zb, n_null=40, n_timeframes=1).accepted
    # avantage planté : l'écart de A contre BTC revient vers sa moyenne (processus d'Ornstein-Uhlenbeck)
    rng = np.random.default_rng(5); s = np.zeros(len(Rc))
    for t in range(1, len(s)):
        s[t] = 0.85 * s[t - 1] + rng.normal(0, 0.02)
    Rc2 = Rc.copy(); Rc2["A"] = Rb.to_numpy() + np.diff(s, prepend=0.0)
    res = rl.evaluate_tf("1d", Rc2, Rb, Z, Zb, n_null=40, n_timeframes=1)
    assert res.accepted and res.best[0] == "A"
