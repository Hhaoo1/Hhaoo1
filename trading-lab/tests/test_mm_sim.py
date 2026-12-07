import pytest

from tradinglab import mm_sim as mm


def book(c, t, bid=(100.0, 5.0), ask=(100.1, 5.0)):
    mm.on_book(c, t, [bid], [ask])


def test_fill_only_when_price_goes_through_or_queue_consumed():
    c = mm.Coin("X"); book(c, 0)
    mm.on_trade(c, 100, 100.0, 1.0, "A")            # avant le délai de 200 ms : rien
    assert not c.fills
    mm.on_trade(c, 300, 100.0, 3.0, "A")            # file devant = 5 : encore 2 devant
    assert not c.fills
    mm.on_trade(c, 400, 100.0, 4.0, "A")            # 4 > 2 : on est exécuté, plafonné à notre quantité
    assert len(c.fills) == 1 and c.fills[0][1] == 1 and c.fills[0][3] == pytest.approx(0.2)


def test_trade_strictly_through_fills_fully_and_same_side_does_not():
    c = mm.Coin("X"); book(c, 0)
    mm.on_trade(c, 500, 100.2, 50, "B")             # achat preneur au-dessus de notre achat : pas de remplissage de l'achat
    assert not [f for f in c.fills if f[1] == 1]
    mm.on_trade(c, 600, 99.9, 0.001, "A")           # strictement en dessous de notre achat
    assert c.fills[-1][1] == 1 and c.fills[-1][3] == pytest.approx(0.2)


def test_fee_and_pnl_roundtrip():
    c = mm.Coin("X"); book(c, 0)
    mm.on_trade(c, 500, 99.0, 1, "A")               # achat à 100.0 (notre prix)
    book(c, 1000, bid=(100.0, 5.0), ask=(100.1, 5.0))
    mm.on_trade(c, 2000, 100.2, 1, "B")             # vente à 100.1
    q1, q2 = 20 / 100.0, 20 / 100.1
    assert c.inv == pytest.approx(q1 - q2)
    expect = -q1 * 100.0 + q2 * 100.1 - (q1 * 100.0 + q2 * 100.1) * 1.5e-4
    assert c.cash - c.fees == pytest.approx(expect, rel=1e-9)


def test_inventory_cap_stops_quoting_the_increasing_side():
    c = mm.Coin("X"); book(c, 0)
    c.inv = 0.7                                       # 70 $ > 60 $
    book(c, 10, bid=(100.0, 5.0), ask=(100.1, 5.0))
    assert c.ob is None and c.oa is not None


def test_requote_when_level_moves_joins_at_back():
    c = mm.Coin("X"); book(c, 0)
    book(c, 1000, bid=(100.05, 2.0), ask=(100.1, 5.0))
    assert c.ob.px == 100.05 and c.ob.ahead == 2.0


def test_insufficient_fills_is_not_concluant():
    assert mm.decide(dict(n_fills=10, net=5, net_per_fill=1, per_coin={"a": 1, "b": 1, "c": 1}, p=0.0)) == "NON CONCLUANT"
    assert mm.decide(dict(n_fills=500, net=5, net_per_fill=1, per_coin={"a": 1, "b": 1, "c": -1}, p=0.01)) == "PASSE"
    assert mm.decide(dict(n_fills=500, net=5, net_per_fill=1, per_coin={"a": 1, "b": 1, "c": 1}, p=0.2)) == "REFUSÉE"
