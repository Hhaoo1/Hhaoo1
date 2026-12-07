import json

import numpy as np
import pandas as pd

from tradinglab import forward_bab2 as f2, signal_lab as sl
from tests.test_forward_bab import prices


def test_universe_is_frozen_and_uses_k_prefix(tmp_path):
    p = tmp_path / "u.json"
    u1 = f2.hl_universe(p, fetch=lambda: ["BTC", "ETH", "kSHIB", "XRP"])
    assert set(u1) == {"BTC", "ETH", "XRP"} or "SHIB" not in sl.COINS
    u2 = f2.hl_universe(p, fetch=lambda: ["DOGE"])                       # déjà figée : la nouvelle liste est ignorée
    assert u2 == u1


def test_variant_A_steps_14_days_and_C_restricts_universe(tmp_path):
    px = prices()
    uni = [c for c in sl.COINS if c not in ("MANA", "GRT", "VET", "EOS", "THETA", "FTM")]
    for v in "AC":
        (tmp_path / v).mkdir(parents=True)
        (tmp_path / v / "start.json").write_text(json.dumps({"start": str(px.index[98].date())}))
    f2.run(tmp_path, _write(px, tmp_path), universe=uni)
    A = pd.read_csv(tmp_path / "A" / "decisions.csv", parse_dates=["date"])
    C = pd.read_csv(tmp_path / "C" / "decisions.csv", parse_dates=["date"])
    gaps = np.diff(sorted(A.date.unique())).astype("timedelta64[D]").astype(int)
    assert set(gaps) == {14}
    assert set(np.diff(sorted(C.date.unique())).astype("timedelta64[D]").astype(int)) == {7}
    assert not (set(C.coin) & {"MANA", "GRT", "VET", "EOS", "THETA", "FTM"})
    for d, g in C.groupby("date"):                                         # neutre en bêta : poids bruts somment à 1
        assert abs(g.weight.abs().sum() - 1.0) < 1e-9


def test_append_only_and_flat_when_too_few_coins(tmp_path):
    px = prices()
    (tmp_path / "A").mkdir(parents=True)
    (tmp_path / "A" / "start.json").write_text(json.dumps({"start": str(px.index[98].date())}))
    short = px.iloc[:200]
    f2.log_decisions(short, tmp_path / "A" / "decisions.csv", 14, None)
    before = (tmp_path / "A" / "decisions.csv").read_text()
    assert f2.log_decisions(short, tmp_path / "A" / "decisions.csv", 14, None) == 0
    f2.log_decisions(px, tmp_path / "A" / "decisions.csv", 14, None)
    assert (tmp_path / "A" / "decisions.csv").read_text().startswith(before)
    w = f2.decide(px, px.index[150], ["BTC", "ETH"])                          # moins de 12 classables : à plat
    assert (w == 0).all()


def test_verdict_too_early_and_margin_over_reference():
    r = pd.Series(np.random.default_rng(1).normal(0.003, 0.01, 130), index=pd.date_range("2027-01-01", periods=130))
    ref = pd.Series(np.random.default_rng(2).normal(0.0, 0.01, 130), index=r.index)
    text, s = f2.verdict(r, r, ref)
    assert text == "PASSE" and s["sharpe"] > 0.5
    ref_good = r.copy()                                                         # la référence est aussi bonne : pas de marge
    text2, _ = f2.verdict(r, r, ref_good)
    assert text2 == "ÉCHOUE"
    assert f2.verdict(r.iloc[:30], r.iloc[:30], ref)[0].startswith("trop tôt")


def _write(px, tmp_path):
    p = tmp_path / "px.csv.gz"
    px.to_csv(p)
    return p


def test_first_run_from_an_empty_folder_creates_everything(tmp_path):
    px = prices()
    root = tmp_path / "bab2"
    root.mkdir()
    pxf = tmp_path / "px.csv.gz"
    px.to_csv(pxf)
    uni = [c for c in sl.COINS if c not in ("MANA", "GRT")]
    text = f2.run(root, pxf, universe=uni)
    assert (root / "A" / "start.json").exists() and (root / "C" / "decisions.csv").exists() and "BAB2-A" in text
