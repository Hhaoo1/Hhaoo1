import json
from datetime import date

from tradinglab import decision as dc


def test_rule_file_is_unmodified():
    assert dc.rule_intact()                    # modifier REGLE_DECISION.md sans nouvelle version fait échouer ce test


def test_rule_tamper_detected(tmp_path):
    r, h = tmp_path / "r.md", tmp_path / "r.sha256"
    r.write_text("règle")
    import hashlib
    h.write_text(hashlib.sha256(r.read_bytes()).hexdigest())
    assert dc.rule_intact(r, h)
    r.write_text("règle modifiée")
    assert not dc.rule_intact(r, h)


def test_status_counts_days_and_verdict_date(tmp_path):
    (tmp_path / "bab").mkdir()
    (tmp_path / "bab" / "start.json").write_text(json.dumps({"start": "2026-12-05"}))
    rows = {r["suivi"]: r for r in dc.status(date(2026, 12, 15), tmp_path)}
    b = rows["BAB-01 (30 cryptos)"]
    assert b["jours"] == 10 and b["restant"] == 110 and b["verdict_le"] == date(2027, 4, 4)
    assert rows["funding_xs"]["depart"] is None and rows["funding_xs"]["restant"] == 120
