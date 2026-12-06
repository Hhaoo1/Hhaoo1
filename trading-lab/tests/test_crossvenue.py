from tradinglab import crossvenue as cv


def test_symbol_mapping():
    assert cv.binance_symbol("BTC") == ("BTCUSDT", 1.0)
    assert cv.binance_symbol("kPEPE") == ("PEPEUSDT", 1000.0)


def test_equal_prices_have_no_edge_and_spread_is_a_cost():
    rich, cheap = cv.gap_edges(100.0, 100.0, 100.0, 100.0, 1.0)
    assert abs(rich) < 1e-9 and abs(cheap) < 1e-9
    rich, cheap = cv.gap_edges(99.99, 100.01, 99.99, 100.01, 1.0)      # mêmes carnets larges des deux côtés
    assert rich < 0 and cheap < 0


def test_rich_perp_detected_and_currency_conversion():
    rich, cheap = cv.gap_edges(100.5, 100.6, 100.0, 100.1, 1.0)
    assert rich > 30 and cheap < 0
    rich2, _ = cv.gap_edges(100.5, 100.6, 100.0, 100.1, 1.001)         # 1 USDC vaut 1,001 USDT : l'écart grandit
    assert rich2 > rich
    r3, _ = cv.gap_edges(100000.0, 100000.0, 100.0, 100.0, 1.0, scale=1000.0)   # kPEPE : 1000 unités
    assert abs(r3) < 1e-9
