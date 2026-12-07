from datetime import datetime, timezone

import numpy as np
import pandas as pd

from tradinglab import forward_smc as fs, smc_lab as sm


def tr(sig, fill_min, exit_min, why, r=-1.0, coin="BTC"):
    t0 = pd.Timestamp("2026-12-07 00:00")
    return dict(coin=coin, side=1, t_signal=t0 + pd.Timedelta(minutes=sig), t_fill=t0 + pd.Timedelta(minutes=fill_min), t_exit=t0 + pd.Timedelta(minutes=exit_min),
                entry=100.0, sl=99.0, tp1=101.0, tp2=103.0, stop_frac=0.01, rr=3.0, net_rr=2.5, r=r, why=why)


def test_unfinished_trades_are_not_recorded():
    last = pd.Timestamp("2026-12-07 06:00")
    ok_stop = tr(0, 5, 60, "stop")                                       # fini par un stop : définitif
    early_time = tr(0, 5, 300, "temps")                                  # « 8 h écoulées » mais seulement 295 min depuis l'entrée : pas définitif
    full_time = tr(0, 5, 5 + 480, "temps")
    future = tr(0, 5, 400, "stop")                                       # sortie après la dernière bougie connue
    kept = fs.final_only([ok_stop, early_time, full_time, future], last + pd.Timedelta(hours=3))
    assert ok_stop in kept and full_time in kept and early_time not in kept
    assert future not in fs.final_only([future], last)                   # sortie dans le futur : ignorée


def test_journal_is_append_only_and_deduplicated(tmp_path, monkeypatch):
    monkeypatch.setattr(fs, "DIR", tmp_path)
    a, b = tr(0, 5, 60, "stop"), tr(100, 105, 200, "tp2", r=2.0)
    now = datetime(2026, 12, 8, 1, 0, tzinfo=timezone.utc)
    assert fs.log_trades([a], now) == 1
    first = pd.read_csv(tmp_path / "trades.csv")
    assert fs.log_trades([a, b], now) == 1                              # a est déjà là
    assert fs.log_trades([a, b], now) == 0
    after = pd.read_csv(tmp_path / "trades.csv")
    assert len(after) == 2 and first.equals(after.iloc[:1])
    assert [x["why"] for x in fs.load_trades()] == ["stop", "tp2"]


def test_judge_states_and_rule_is_strict():
    days = pd.date_range("2026-01-01", periods=30)
    cap = pd.Series(200.0, index=days)
    assert fs.judge(cap, pd.DataFrame())[0].startswith("trop tôt")
    rng = np.random.default_rng(0)
    days = pd.date_range("2026-01-01", periods=200)
    good = 200 * np.cumprod(1 + 0.002 + 0.001 * rng.standard_normal(200))
    trades = pd.DataFrame({"pnl": rng.normal(0.2, 1.0, 80), "r": rng.normal(0.2, 1.0, 80)})
    assert fs.judge(pd.Series(good, index=days), trades)[0].startswith("VALIDÉE")
    bad = 200 * np.cumprod(1 - 0.001 + 0.001 * rng.standard_normal(200))
    assert fs.judge(pd.Series(bad, index=days), trades)[0] == "ABANDONNÉE"
    assert fs.judge(pd.Series(good, index=days), trades.iloc[:10])[0].startswith("trop tôt")   # pas assez de trades : pas de verdict


def test_record_bars_timestamps_are_epoch_milliseconds_whatever_the_index_unit(tmp_path, monkeypatch):
    import pandas as pd
    from tradinglab import forward_smc as fs, smc_lab as sm
    monkeypatch.setattr(fs, "DIR", tmp_path)
    for unit in ("ms", "us", "ns"):
        idx = pd.date_range("2026-12-07", periods=6, freq="5min").as_unit(unit)
        d = {c: pd.DataFrame(dict(o=1.0, h=2.0, l=0.5, c=1.5), index=idx) for c in sm.COINS}
        assert fs.record_bars(d) in (6 * len(sm.COINS), 0)
        got = pd.read_csv(tmp_path / "bars" / f"{sm.COINS[0]}_5m.csv.gz")
        assert got.t.iloc[0] == 1796601600000 and len(got) == 6 and got.t.is_unique
