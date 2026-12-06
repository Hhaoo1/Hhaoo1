import json
from datetime import datetime, timezone

import numpy as np
import pandas as pd

from tradinglab import forward_bab as fb, forward_babwide as fw, signal_ideas as si, signal_lab as sl


def world(n=330, k=79, seed=11):
    rng = np.random.default_rng(seed)
    idx = pd.date_range("2026-01-01", periods=n, freq="D")
    m = rng.normal(0.0005, 0.03, n)
    names = [f"C{i}" for i in range(k)]
    r = m[:, None] * rng.uniform(0.3, 1.8, k) + rng.normal(0, 0.02, (n, k))
    px = pd.DataFrame(100 * np.cumprod(1 + r, axis=0), index=idx, columns=names)
    px["BTC"] = 100 * np.cumprod(1 + m)
    qv = pd.DataFrame(rng.uniform(1, 2, (n, k + 1)) * np.arange(1, k + 2) * 1e6, index=idx, columns=list(px.columns))
    return px, qv


def fake_fetcher(px, qv, dead=None):
    def f(c, s, e):
        df = pd.DataFrame({"c": px[c], "qv": qv[c]})
        df = df[(df.index >= pd.Timestamp(s, unit="ms")) & (df.index < pd.Timestamp(e, unit="ms"))]
        if dead and c in dead:
            df = df[df.index < pd.Timestamp(dead[c])]
        return df
    return f


def test_matches_backtest_engine_and_is_append_only(tmp_path):
    px, qv = world()
    now = datetime(2026, 11, 20, 8, tzinfo=timezone.utc)
    p, q = fw.update(tmp_path, now, fake_fetcher(px, qv), lambda: list(px.columns))
    assert p.index.max() == pd.Timestamp("2026-11-19") and p.shape[1] == 80
    assert p.index.min() == pd.Timestamp("2026-04-14")                       # amorçage : 220 jours d'historique
    (tmp_path / "start.json").write_text(json.dumps({"start": str(p.index[98].date())}))
    fb.log_decisions(p, tmp_path / "decisions.csv", fw.decide_wide(q))
    dec = pd.read_csv(tmp_path / "decisions.csv", parse_dates=["date"])
    panel = {"c": p, "qv": q}
    S = si.build_babwide(panel).reindex(p.index)
    ref = sl.portfolio(S, p.pct_change(), 7, 0.2, 10.0, beta=-S)
    mine = fb.paper_returns(p, dec, 0.0)
    a, b = mine.loc[p.index[100]:], ref.loc[p.index[100]:]
    assert len(a) > 100 and np.allclose(a.to_numpy(), b.to_numpy(), atol=1e-12)
    before = (tmp_path / "decisions.csv").read_text()
    assert fb.log_decisions(p, tmp_path / "decisions.csv", fw.decide_wide(q)) == 0
    p2, q2 = fw.update(tmp_path, datetime(2026, 11, 25, 8, tzinfo=timezone.utc), fake_fetcher(px, qv), lambda: list(px.columns))
    fb.log_decisions(p2, tmp_path / "decisions.csv", fw.decide_wide(q2))
    assert (tmp_path / "decisions.csv").read_text().startswith(before) and p2.index.max() == pd.Timestamp("2026-11-24")


def test_universe_is_top60_by_volume_and_no_lookahead(tmp_path):
    px, qv = world()
    (tmp_path / "start.json").write_text(json.dumps({"start": str(px.index[98].date())}))
    fb.log_decisions(px, tmp_path / "decisions.csv", fw.decide_wide(qv))
    dec = pd.read_csv(tmp_path / "decisions.csv", parse_dates=["date"])
    d = dec.date.max()
    vol30 = qv.rolling(30).mean().drop(columns="BTC").loc[d]
    top = set(vol30.sort_values(ascending=False).index[:60])
    assert set(dec[dec.date == d].coin) <= top
    pd.testing.assert_series_equal(fw.decide_wide(qv)(px, d), fw.decide_wide(qv.iloc[:px.index.get_loc(d) + 1])(px.iloc[:px.index.get_loc(d) + 1], d))


def test_disappeared_coin_is_kept_not_refetched_forever_and_new_coin_backfilled(tmp_path):
    px, qv = world(n=120)
    f = fake_fetcher(px, qv, dead={"C5": "2026-03-20"})
    now = datetime(2026, 4, 20, 8, tzinfo=timezone.utc)
    fw.update(tmp_path, now, f, lambda: [c for c in px.columns if c != "C7"])
    calls = []
    g = lambda c, s, e: (calls.append(c), f(c, s, e))[1]
    p, q = fw.update(tmp_path, datetime(2026, 4, 25, 8, tzinfo=timezone.utc), g, lambda: list(px.columns))
    assert "C5" in p.columns and p["C5"].last_valid_index() == pd.Timestamp("2026-03-19")        # gardée, dernier prix connu
    assert "C5" not in calls                                                                       # plus de téléchargement : disparue depuis plus de 30 jours
    assert "C7" in p.columns and p["C7"].notna().sum() > 60                                         # nouvelle crypto : historique rempli


def test_noncrypto_assets_are_excluded_but_real_coins_are_kept():
    from tradinglab import listing_lab as ll
    for b in ("GOOGLB", "QQQB", "NVDAB", "PAXG", "XAUT", "BFUSD", "WBTC", "WBETH", "USDE", "U"):
        assert ll.is_noncrypto(b), b
    for b in ("BTC", "ETH", "BNB", "SHIB", "DOGE", "SOL", "TRX", "WLD", "PUMP", "MUB", "S"):
        assert not ll.is_noncrypto(b), b
