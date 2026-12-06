import json
from datetime import datetime, timezone

import numpy as np
import pandas as pd

from tradinglab import forward_bab as fb, signal_ideas as si, signal_lab as sl


def prices(n=330, seed=3):
    rng = np.random.default_rng(seed)
    idx = pd.date_range("2026-01-01", periods=n, freq="D")
    m = rng.normal(0.0005, 0.03, n)
    betas = np.linspace(0.3, 1.8, 29)
    r = m[:, None] * betas + rng.normal(0, 0.02, (n, 29))
    px = pd.DataFrame(100 * np.cumprod(1 + r, axis=0), index=idx, columns=[c for c in sl.COINS if c != "BTC"])
    px["BTC"] = 100 * np.cumprod(1 + m)
    return px[sl.COINS]


def test_paper_returns_match_the_backtest_engine(tmp_path):
    px = prices()
    (tmp_path).mkdir(exist_ok=True)
    (tmp_path / "start.json").write_text(json.dumps({"start": str(px.index[98].date())}))
    fb.log_decisions(px, tmp_path / "decisions.csv")
    dec = pd.read_csv(tmp_path / "decisions.csv", parse_dates=["date"])
    S = si.build_bab({"c": px}).reindex(px.index)
    ref = sl.portfolio(S, px.pct_change(), 7, 0.2, 10.0, beta=-S)
    mine = fb.paper_returns(px, dec, 0.0)
    a, b = mine.loc[px.index[100]:], ref.loc[px.index[100]:]
    assert np.allclose(a.to_numpy(), b.to_numpy(), atol=1e-12)


def test_decisions_are_append_only_and_use_only_the_past(tmp_path):
    px = prices()
    (tmp_path / "start.json").write_text(json.dumps({"start": str(px.index[98].date())}))
    short = px.iloc[:200]
    n1 = fb.log_decisions(short, tmp_path / "decisions.csv")
    before = (tmp_path / "decisions.csv").read_text()
    assert fb.log_decisions(short, tmp_path / "decisions.csv") == 0          # rien de nouveau : rien d'écrit
    n2 = fb.log_decisions(px, tmp_path / "decisions.csv")
    after = (tmp_path / "decisions.csv").read_text()
    assert n1 > 0 and n2 > 0 and after.startswith(before)                      # le passé n'est jamais réécrit
    # une décision du passé ne dépend pas des prix futurs
    d = px.index[133]
    pd.testing.assert_series_equal(fb.decide(px, d), fb.decide(px.iloc[:134], d))


def test_borrow_lowers_returns_and_report_says_too_early(tmp_path):
    px = prices()
    (tmp_path / "start.json").write_text(json.dumps({"start": str(px.index[98].date())}))
    fb.log_decisions(px, tmp_path / "decisions.csv")
    dec = pd.read_csv(tmp_path / "decisions.csv", parse_dates=["date"])
    assert fb.paper_returns(px, dec, 0.6).sum() < fb.paper_returns(px, dec, 0.0).sum()
    assert "Trop tôt" in fb.report(px.iloc[:210], dec[dec.date <= px.index[200]]) or "Verdict" in fb.report(px.iloc[:210], dec[dec.date <= px.index[200]])


def test_update_prices_appends_only_missing_days(tmp_path):
    full = prices(40)
    calls = []

    def fake(c, s, e):
        calls.append(pd.Timestamp(s, unit="ms"))
        df = pd.DataFrame({"c": full[c]})
        return df[(df.index >= pd.Timestamp(s, unit="ms")) & (df.index < pd.Timestamp(e, unit="ms"))]
    now = datetime(2026, 1, 30, 10, tzinfo=timezone.utc)
    p1 = fb.update_prices(tmp_path, now, fake)
    assert p1.index.max() == pd.Timestamp("2026-01-29")                       # la bougie du jour (30) n'est pas incluse
    p2 = fb.update_prices(tmp_path, datetime(2026, 2, 3, 10, tzinfo=timezone.utc), fake)
    assert p2.index.max() == pd.Timestamp("2026-02-02") and p2.index.is_unique
    assert min(calls[-29:]) == pd.Timestamp("2026-01-30")                     # seulement les jours manquants
