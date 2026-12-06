import pytest

from tradinglab import triangle as t


def _quotes(a_usdc, a_usdh, usdh_usdc, spread=0.0):
    h = spread / 2
    mk = lambda p: ((p * (1 - h), 100.0), (p * (1 + h), 100.0))
    return {("A", "USDC"): mk(a_usdc), ("A", "USDH"): mk(a_usdh), ("USDH", "USDC"): mk(usdh_usdc)}


LEGS = [("A", "USDC"), ("A", "USDH"), ("USDH", "USDC")]


def test_consistent_prices_no_edge():
    e = t.cycle_edges("A", "USDC", "USDH", LEGS, _quotes(100.0, 100.0 / 0.999, 0.999))
    assert all(abs(v[0]) < 1e-6 for v in e.values())


def test_mispricing_found_in_one_direction_only():
    # A vaut 100 USDC mais 100.5 USDH alors que 1 USDH = 0,999 USDC : acheter A en USDC et le vendre en USDH gagne
    e = t.cycle_edges("A", "USDC", "USDH", LEGS, _quotes(100.0, 100.5, 0.999))
    assert max(v[0] for v in e.values()) > 39.9 and min(v[0] for v in e.values()) < 0


def test_spread_eats_small_gap():
    e = t.cycle_edges("A", "USDC", "USDH", LEGS, _quotes(100.0, 100.0 / 0.999 * 1.0005, 0.999, spread=0.001))
    assert max(v[0] for v in e.values()) < 0      # un écart de 5 pb ne survit pas à un carnet de 10 pb de large
