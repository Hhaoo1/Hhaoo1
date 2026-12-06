import numpy as np
import pandas as pd

from tradinglab import listing_lab as ll


def coin(start, closes):
    idx = pd.date_range(start, periods=len(closes), freq="D")
    c = np.array(closes, float)
    return pd.DataFrame({"o": c, "c": c}, index=idx)


def test_event_is_short_entered_day2_exit_day31_with_costs():
    closes = [10, 10, 10] + [10 - 0.1 * i for i in range(30)] + [5] * 5      # J+2 ouverture = 10 ; J+31 clôture = index 31
    d = {"AAA": coin("2022-03-01", closes)}
    e = ll.events(d, "2019-02-01", "2023-12-31")
    exp = -(closes[31] / 10 - 1) - 2 * 20 / 1e4 - 30 * 3 / 1e4
    assert len(e) == 1 and abs(e.ret.iloc[0] - exp) < 1e-12 and not e.delisted_early.iloc[0]


def test_early_delisting_exits_at_last_close_and_old_listings_excluded():
    d = {"BBB": coin("2022-03-01", [10, 10, 10, 8, 6]), "OLD": coin("2018-01-01", [1] * 50)}
    e = ll.events(d, "2019-02-01", "2023-12-31")
    assert list(e.coin) == ["BBB"] and e.delisted_early.iloc[0] and abs(e.ret.iloc[0] - (0.4 - 0.004 - 2 * 3 / 1e4 * 1.5)) < 1e-9
