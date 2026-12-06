import numpy as np

from tradinglab import triangle_scan as ts

SYM = {"AUSDT": ("A", "USDT"), "ABTC": ("A", "BTC"), "BTCUSDT": ("BTC", "USDT")}


def _scanner(prices):
    sc = ts.Scanner.__new__(ts.Scanner)
    sc.symbols = SYM
    sc.names, sc.cycles = ts.build_cycles(SYM)
    sc.idx = {n: i for i, n in enumerate(sc.names)}
    c = sc.cycles
    sc.s = [np.array([x[3 + j][0] for x in c]) for j in range(3)]
    sc.k = [np.array([x[3 + j][1] for x in c]) for j in range(3)]
    sc.start = [x[0] for x in c]
    sc._usd = None
    sc.min_notional = np.zeros(len(sc.names))
    n = len(sc.names)
    bid, ask, bq, aq = (np.zeros(n) for _ in range(4))
    for sym, (b, a) in prices.items():
        i = sc.idx[sym]; bid[i], ask[i], bq[i], aq[i] = b, a, 1000.0, 1000.0
    return sc, (bid, ask, bq, aq)


def test_enumerates_each_triangle_in_both_directions_once():
    names, cycles = ts.build_cycles(SYM)
    assert len(cycles) == 2                                    # un triangle, deux sens, pas de doublon par rotation


def test_consistent_prices_give_no_edge():
    # A = 10 USDT, BTC = 100 USDT, donc A = 0,1 BTC ; aucun écart
    sc, snap = _scanner({"AUSDT": (10, 10), "ABTC": (0.1, 0.1), "BTCUSDT": (100, 100)})
    edge, _ = sc.evaluate(snap)
    assert np.allclose(edge, 0.0, atol=1e-6)


def test_mispricing_gives_exactly_one_positive_direction():
    # A vaut 10 USDT mais seulement 0,099 BTC (= 9,9 USDT) : acheter A en BTC et le vendre en USDT gagne 1 %
    sc, snap = _scanner({"AUSDT": (10, 10), "ABTC": (0.099, 0.099), "BTCUSDT": (100, 100)})
    edge, usd = sc.evaluate(snap)
    assert sorted(np.round(edge, 1)) == [-99.0, 101.0] or (edge.max() > 100 and edge.min() < -90)
    assert (usd > 0).all()


def test_spread_kills_small_gap():
    sc, snap = _scanner({"AUSDT": (9.995, 10.005), "ABTC": (0.0999, 0.1001), "BTCUSDT": (99.95, 100.05)})
    edge, _ = sc.evaluate(snap)
    assert edge.max() < 0                                      # un carnet de 10 pb de large mange tout écart de 1 pb


def test_tiny_top_of_book_below_min_order_is_not_feasible():
    sc, snap = _scanner({"AUSDT": (10, 10), "ABTC": (0.099, 0.099), "BTCUSDT": (100, 100)})
    sc.min_notional = np.array([5.0] * len(sc.names))
    bid, ask, bq, aq = snap
    bq[:] = 0.001                      # le meilleur prix ne porte que 0,001 unité : bien en dessous du minimum d'ordre
    aq[:] = 0.001
    edge, usd = sc.evaluate((bid, ask, bq, aq))
    assert not sc.last_feasible.any()


def test_normal_depth_is_feasible():
    sc, snap = _scanner({"AUSDT": (10, 10), "ABTC": (0.099, 0.099), "BTCUSDT": (100, 100)})
    sc.min_notional = np.array([5.0] * len(sc.names))
    sc.evaluate(snap)
    assert sc.last_feasible.all()
