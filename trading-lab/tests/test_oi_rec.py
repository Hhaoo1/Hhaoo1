from datetime import datetime, timezone

from tradinglab import oi_rec

PAY = ({"universe": [{"name": "BTC"}, {"name": "OLD", "isDelisted": True}, {"name": "ETH"}]},
       [dict(openInterest="1", markPx="2", oraclePx="2", funding="0.1", dayNtlVlm="5")] * 3)


def test_one_snapshot_per_day_and_delisted_skipped(tmp_path):
    p = tmp_path / "oi" / "s.csv"
    t = datetime(2026, 12, 7, 1, 0, tzinfo=timezone.utc)
    assert oi_rec.run(p, PAY, t) == 2
    assert oi_rec.run(p, PAY, t.replace(hour=5)) == 0
    assert oi_rec.run(p, PAY, datetime(2026, 12, 8, tzinfo=timezone.utc)) == 2
    lines = p.read_text().strip().splitlines()
    assert len(lines) == 5 and lines[0].startswith("date,")
