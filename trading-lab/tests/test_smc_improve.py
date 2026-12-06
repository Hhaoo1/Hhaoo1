import numpy as np
import pandas as pd

from tradinglab import smc_improve as si, smc_lab as sm


def test_variants_are_the_declared_twelve_and_include_the_original():
    assert len(si.VARIANTS) == 12 and len({si.name(v) for v in si.VARIANTS}) == 12
    assert sm.DEFAULT_CFG in si.VARIANTS                                     # la version d'origine fait partie du choix : elle peut gagner


def test_verdict_is_strict():
    good = dict(trades=80, rendement=0.2, sharpe=1.2, pire_baisse=-0.1)
    assert si.verdict(good, 0.01)[0]
    assert not si.verdict({**good, "trades": 30}, 0.01)[0]
    assert not si.verdict({**good, "rendement": -0.01}, 0.01)[0]
    assert not si.verdict({**good, "sharpe": 0.3}, 0.01)[0]
    assert not si.verdict({**good, "pire_baisse": -0.4}, 0.01)[0]
    assert not si.verdict(good, 0.2)[0]


def test_default_variant_reproduces_the_original_strategy():
    rng = np.random.default_rng(2)
    n = 30000
    idx = pd.date_range("2025-01-01", periods=n, freq="5min")
    c = 100 * np.exp(np.cumsum(0.0012 * rng.standard_normal(n)))
    o = np.concatenate([[100], c[:-1]])
    sp = 0.0012 * np.abs(rng.standard_normal((n, 2)))
    m = pd.DataFrame({"o": o, "h": np.maximum(o, c) * np.exp(sp[:, 0]), "l": np.minimum(o, c) * np.exp(-sp[:, 1]), "c": c}, index=idx)
    a = sm.candidates(m, "X")
    b = sm.candidates(m, "X", sm.DEFAULT_CFG)
    prep = (sm.prepare(m, (48, 96)), sm.prepare(sm.mirror(m), (48, 96)))
    c2 = sm.candidates(m, "X", dict(zone_bars=48), prep)                       # préparation partagée : même résultat
    key = lambda L: [(x["side"], x["t_signal"], round(x["r"], 12)) for x in L]
    assert len(a) > 3 and key(a) == key(b) == key(c2)
    stricter = sm.candidates(m, "X", dict(min_stop=0.007))
    assert len(stricter) <= len(a) and all(x["stop_frac"] >= 0.007 for x in stricter)   # une variante plus stricte ne crée pas de nouveaux types de trades
