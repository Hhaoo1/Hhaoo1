import numpy as np
import pandas as pd

from tradinglab import smc_lab as sm


def arr(*rows):
    a = np.array(rows, dtype=float)
    return a[:, 0], a[:, 1], a[:, 2], a[:, 3]          # o, h, l, c


def test_resolve_tp2_stop_and_same_bar_worst_case():
    # achat à 100, stop 99, TP1 101, TP2 103
    o, h, l, c = arr((100, 100.5, 99.8, 100.2), (100.2, 101.5, 100.2, 101.4), (101.4, 103.2, 101, 103))
    r, i, why = sm.resolve(o, h, l, c, 0, 100.0, 99.0, 101.0, 103.0)
    assert why == "tp2" and i == 2
    sf = 0.01
    assert abs(r - (0.5 + 0.5 * 3 - sm.costs_r(sf, [(0.5, sm.MAKER_BPS), (0.5, sm.MAKER_BPS)]))) < 1e-9
    o, h, l, c = arr((100, 100.5, 99.8, 100.2), (100.2, 100.4, 98.9, 99.0))
    r, i, why = sm.resolve(o, h, l, c, 0, 100.0, 99.0, 101.0, 103.0)
    assert why == "stop" and r < -1.0                                                 # -1R moins les frais
    o, h, l, c = arr((100, 100.5, 98.5, 100.2))                                       # exécuté ET stoppé dans la même bougie : le pire
    assert sm.resolve(o, h, l, c, 0, 100.0, 99.0, 101.0, 103.0)[2] == "stop"
    o, h, l, c = arr((100, 100.5, 99.8, 100.2), (100.2, 101.5, 100.2, 101.4), (101.4, 101.6, 99.9, 100.1))   # TP1 puis retour à l'entrée
    r, i, why = sm.resolve(o, h, l, c, 0, 100.0, 99.0, 101.0, 103.0)
    assert why == "tp1+BE" and 0.4 < r < 0.5


def test_account_limits():
    t0 = pd.Timestamp("2025-01-10 08:00")

    def tr(i, coin, minutes_in, hold, r):
        return dict(coin=coin, side=1, t_signal=t0, t_fill=t0 + pd.Timedelta(minutes=minutes_in), t_exit=t0 + pd.Timedelta(minutes=minutes_in + hold),
                    entry=100.0, sl=99.0, tp1=101.0, tp2=103.0, stop_frac=0.01, rr=3.0, net_rr=2.5, r=r, why="x")
    trio = [tr(0, "BTC", 0, 600, 1.0), tr(1, "ETH", 5, 600, 1.0), tr(2, "SOL", 10, 600, 1.0)]
    a, cap = sm.account(trio, t0.normalize(), t0.normalize() + pd.Timedelta(days=2))
    assert len(a) == 2                                                                 # 3e position simultanée refusée
    seq = [tr(i, "BTC", 20 * i, 10, 1.0) for i in range(7)]                            # 7 signaux successifs le même jour
    a, _ = sm.account(seq, t0.normalize(), t0.normalize() + pd.Timedelta(days=2))
    assert len(a) == sm.MAX_DAY
    losers = [tr(i, "BTC", 20 * i, 10, -1.0) for i in range(5)]
    a, cap = sm.account(losers, t0.normalize(), t0.normalize() + pd.Timedelta(days=2))
    assert len(a) == sm.MAX_CONSEC                                                     # arrêt du jour après 2 pertes consécutives
    assert abs(a.risk.iloc[0] - 0.005 * 200) < 1e-9 and abs(a.notional.iloc[0] - a.risk.iloc[0] / 0.01) < 1e-9


def walk(n=40000, seed=1, vol=0.0012):
    rng = np.random.default_rng(seed)
    idx = pd.date_range("2025-01-01", periods=n, freq="5min")
    c = 100 * np.exp(np.cumsum(vol * rng.standard_normal(n)))
    o = np.concatenate([[100], c[:-1]])
    spread = vol * np.abs(rng.standard_normal((n, 2)))
    return pd.DataFrame({"o": o, "h": np.maximum(o, c) * np.exp(spread[:, 0]), "l": np.minimum(o, c) * np.exp(-spread[:, 1]), "c": c}, index=idx)


def test_no_lookahead_truncation():
    m = walk()
    full = sm.candidates(m, "X")
    cut = 30000
    part = sm.candidates(m.iloc[:cut], "X")
    end = m.index[cut - 1] - pd.Timedelta(hours=9)                                    # les trades qui finissent bien avant la coupure
    key = lambda x: (x["side"], x["t_signal"], x["t_fill"], round(x["entry"], 9), round(x["r"], 9))
    a = sorted(key(x) for x in full if x["t_exit"] < end)
    b = sorted(key(x) for x in part if x["t_exit"] < end)
    assert len(a) > 5 and a == b


def test_shuffle_keeps_the_moves_and_kills_nothing_else():
    d = {"A": walk(3000, 1), "B": walk(3000, 2)}
    s = sm.shuffle_bars(d, 5)
    for c in d:
        body0, body1 = np.log(d[c].c / d[c].o), np.log(s[c].c / s[c].o)
        assert np.allclose(np.sort(body0.to_numpy()), np.sort(body1.to_numpy()))
        assert (s[c].h >= s[c][["o", "c"]].max(axis=1) - 1e-12).all() and (s[c].l <= s[c][["o", "c"]].min(axis=1) + 1e-12).all()
    assert not d["A"].c.equals(s["A"].c)


def test_both_directions_exist_and_are_mirror_images():
    m = walk(60000, seed=4)
    both = sm.candidates(m, "X")
    assert {x["side"] for x in both} == {1, -1}                                      # il y a des achats ET des ventes
    flipped = m.assign(o=1e4 / m.o, h=1e4 / m.l, l=1e4 / m.h, c=1e4 / m.c)             # miroir multiplicatif : ventes <-> achats
    n_short = sum(x["side"] == -1 for x in both)
    n_long_flipped = sum(x["side"] == 1 for x in sm.candidates(flipped, "X"))
    assert n_short > 5 and n_long_flipped > 5
    for x in both:
        if x["side"] == -1:
            assert x["sl"] > x["entry"] > x["tp1"] > x["tp2"]                           # vente : stop au-dessus, objectifs en dessous
        else:
            assert x["sl"] < x["entry"] < x["tp1"] < x["tp2"]
