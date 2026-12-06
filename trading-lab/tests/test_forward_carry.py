import json

import numpy as np
import pandas as pd

from tradinglab import carry, forward_carry as fc


def world(n=200, fund=0.0002, seed=1):
    idx = pd.date_range("2026-01-01", periods=n, freq="D")
    rng = np.random.default_rng(seed)
    r = rng.normal(0, 0.02, (n, 2))
    R = pd.DataFrame(r, index=idx, columns=["BTC", "ETH"])                     # perpétuel et comptant bougent pareil : la base s'annule
    spot = 100 * (1 + R).cumprod()
    F = pd.DataFrame(fund, index=idx, columns=["BTC", "ETH"])
    return R, F, spot


def test_exact_accounting_funding_minus_fees(tmp_path):
    R, F, spot = world()
    fc.run(R, F, spot, tmp_path)
    start = pd.Timestamp(json.loads((tmp_path / "start.json").read_text())["start"])
    assert start == R.index.max() and not (tmp_path / "daily.csv").exists()                         # premier passage : départ au dernier jour, aucun rendement encore
    # on simule des jours ultérieurs : départ ancien
    (tmp_path / "start.json").write_text(json.dumps({"start": str(R.index[99].date())}))
    fc.run(R, F, spot, tmp_path)
    comp = pd.read_csv(tmp_path / "daily.csv", index_col=0, parse_dates=True)
    assert len(comp) == 100
    r25 = fc.net_returns(comp, 0.25)
    day = (0.0002 - carry.REBALANCE_BPS_YEAR / 1e4 / 365) / 1.25
    assert abs(r25.iloc[5] - day) < 1e-9                                      # la base s'annule (spot ~ perpétuel, rendements spot décalés d'un jour : voir tolérance ci-dessous)


def test_base_cancels_when_spot_equals_perp_and_entry_fee_once(tmp_path):
    R, F, spot = world()
    spot_ret = spot.pct_change()
    assert np.allclose(spot_ret.iloc[1:].to_numpy(), R.iloc[1:].to_numpy())
    (tmp_path / "start.json").write_text(json.dumps({"start": str(R.index[99].date())}))
    fc.run(R, F, spot, tmp_path)
    comp = pd.read_csv(tmp_path / "daily.csv", index_col=0, parse_dates=True)
    assert comp.base.abs().max() < 1e-12
    assert abs(comp.frais.iloc[0] - 16e-4) < 1e-12 and (comp.frais.iloc[1:] == 0).all()


def test_daily_log_is_append_only_and_report_says_too_early(tmp_path):
    R, F, spot = world()
    (tmp_path / "start.json").write_text(json.dumps({"start": str(R.index[99].date())}))
    fc.run(R.iloc[:150], F.iloc[:150], spot.iloc[:150], tmp_path)
    before = (tmp_path / "daily.csv").read_text()
    text = fc.run(R, F, spot, tmp_path)
    after = (tmp_path / "daily.csv").read_text()
    assert after.startswith(before) and len(after) > len(before)
    assert "Trop tôt pour juger" in text and "Règle de jugement" in text


def test_verdict_passes_with_steady_funding_and_fails_with_negative_funding(tmp_path):
    for name, fund, expect in (("pos", 0.0003, "PASSE"), ("neg", -0.0003, "ÉCHOUE")):
        d = tmp_path / name
        R, F, spot = world(n=300, fund=fund, seed=3)
        d.mkdir()
        (d / "start.json").write_text(json.dumps({"start": str(R.index[10].date())}))
        assert f"**{expect}**" in fc.run(R, F, spot, d)
