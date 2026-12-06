import numpy as np
import pandas as pd

from tradinglab import mm_sim as ms


def make(informed: bool, n=200):
    """Carnet 100 / 101 (1 unité de chaque côté). Transactions alternées : une vente agressive à 100, une achat agressif à 101.
    informed=True : après chaque vente agressive le prix baisse de 2, après chaque achat il monte de 2 (flux informé)."""
    t0, rows, trades, mid_shift = 1_700_000_000_000, [], [], 0.0
    for i in range(n):
        t = t0 + i * 2000
        rows.append((t, 100 + mid_shift, 1.0, 101 + mid_shift, 1.0))
        sell = i % 2 == 0
        trades.append((t + 500, (100 if sell else 101) + mid_shift, 0.5, "A" if sell else "B", i))
        if informed:
            mid_shift += -2.0 if sell else 2.0
            rows.append((t + 600, 100 + mid_shift, 1.0, 101 + mid_shift, 1.0))
    b = pd.DataFrame(rows, columns=["t", "bid_px", "bid_sz", "ask_px", "ask_sz"])
    b["mid"] = (b.bid_px + b.ask_px) / 2
    return b, pd.DataFrame(trades, columns=["t", "px", "sz", "side", "tid"])


def test_no_information_earns_the_half_spread():
    b, t = make(False)
    f = ms.simulate(b, t, "A", latency_ms=300)
    g = f[f.variante == "devant"]
    assert len(g) == len(t)
    assert abs(g.capture.mean() - 0.5 / 100 * 1e4 * 1) < 60          # ~ +50 pb (demi-écart sur 100,5 / 101)
    assert (g.m10 > 40).all()                                          # le prix ne bouge pas : on garde l'écart
    s = ms.summarize(f, hours=1.0, maker_fee=1.5)
    assert s[s.variante == "devant"].mid_10s.iloc[0] > 40


def test_informed_flow_destroys_the_gain_and_queue_variants_are_ordered():
    b, t = make(True)
    f = ms.simulate(b, t, "A", latency_ms=300)
    s = ms.summarize(f, hours=1.0, maker_fee=1.5).set_index("variante")
    # chaque fois qu'on est servi, le prix part contre nous : le gain à 10 s est plus faible que sans information
    quiet = ms.summarize(ms.simulate(*make(False), "A", 300), hours=1.0, maker_fee=1.5).set_index("variante")
    assert s.loc["devant", "mid_10s"] < quiet.loc["devant", "mid_10s"] - 100
    n = f.groupby("variante").poids.sum().reindex(["devant", "milieu", "derrière"]).fillna(0.0)
    assert n["devant"] >= n["milieu"] >= n["derrière"]


def test_stale_quote_is_filled_when_price_runs_through_it():
    b = pd.DataFrame([(1000, 100.0, 1.0, 101.0, 1.0), (1400, 98.0, 1.0, 99.0, 1.0), (60_000, 98.0, 1.0, 99.0, 1.0)],
                     columns=["t", "bid_px", "bid_sz", "ask_px", "ask_sz"])
    b["mid"] = (b.bid_px + b.ask_px) / 2
    t = pd.DataFrame([(1500, 98.0, 5.0, "A", 1)], columns=["t", "px", "sz", "side", "tid"])
    f = ms.simulate(b, t, "A", latency_ms=300)                          # notre vue date de 1200 ms : bid 100 ; la transaction est à 98, elle traverse
    g = f[f.variante == "derrière"]
    assert len(g) == 1 and g.quote.iloc[0] == 100.0 and g.m1.iloc[0] < 0   # on achète à 100 alors que le prix vaut 98,5
