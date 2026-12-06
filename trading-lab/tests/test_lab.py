import json

import numpy as np
import pandas as pd
import pytest

from tradinglab import backtest, data_agent, execution_agent
from tradinglab.risk_agent import RiskAgent, RiskLimits
from tradinglab.strategy_agent import candidates
from tradinglab.test_agent import evaluate

DF = data_agent.synthetic(1500, seed=3)


def test_no_lookahead():
    """La position du jour i calculée avec les données jusqu'au jour i doit être identique à celle
    calculée avec TOUTES les données : sinon la stratégie triche en regardant l'avenir."""
    for s in candidates():
        full = s.positions(DF)
        for i in (400, 700, 1100):
            part = s.positions(DF.iloc[: i + 1]).iloc[-1]
            assert part == full.iloc[i], f"{s.name} utilise le futur au jour {i}"


def test_future_poisoning():
    """Si on change la clôture du jour i, la position du jour i ne doit pas bouger."""
    for s in candidates():
        base = s.positions(DF).iloc[900]
        poisoned = DF.copy()
        poisoned.iloc[900, poisoned.columns.get_loc("close")] *= 1.2
        poisoned.iloc[900, poisoned.columns.get_loc("high")] *= 1.2
        assert s.positions(poisoned).iloc[900] == base, s.name


def test_costs_are_charged():
    pos = pd.Series(1.0, index=DF.index)
    free = backtest.run(DF, pos, 0.0)
    paid = backtest.run(DF, pos, 5.0)
    assert np.allclose(free - paid, 2 * 5.0 / 1e4)
    assert backtest.run(DF, pos * 0, 5.0).abs().sum() == 0


def test_noise_is_rejected_and_edge_accepted():
    noise = evaluate(data_agent.synthetic(2500, seed=7, edge=0.0), n_null=40)
    edge = evaluate(data_agent.synthetic(2500, seed=7, edge=0.3), n_null=40)
    assert not noise.accepted
    assert edge.accepted


def test_risk_circuit_breaker_and_no_leverage():
    idx = pd.bdate_range("2020-01-01", periods=300)
    df = pd.DataFrame({"close": 100 * (1 + np.random.default_rng(0).normal(0, 0.01, 300)).cumprod()}, index=idx)
    bad = pd.Series(-0.02, index=idx)           # pertes quotidiennes de 2 %
    out, paused = RiskAgent(RiskLimits(max_drawdown=0.10, cooldown=10)).apply(df, bad)
    assert paused > 0
    assert (out.abs() <= 0.02 + 1e-12).all()    # exposition <= 1 : jamais plus que le rendement brut


def test_risk_vetoes():
    r = RiskAgent(RiskLimits(max_position_frac=0.5, max_daily_loss_frac=0.02))
    assert r.check_order(10_000, 4_000, 0)[0]
    assert not r.check_order(10_000, 6_000, 0)[0]
    assert not r.check_order(10_000, 1_000, -300)[0]


def test_paper_broker(tmp_path):
    b = execution_agent.PaperBroker(cash=10_000, path=str(tmp_path / "b.json"))
    rec = b.submit_day_trade("SPY", 1, 100.0, 101.0, fraction=0.5, cost_bps_side=0)
    assert rec["ok"] and rec["pnl"] == pytest.approx(50.0)
    assert json.loads((tmp_path / "b.json").read_text())["cash"] == pytest.approx(10_050.0)


def test_alpaca_refuses_real_money_and_builds_paper_request(monkeypatch):
    with pytest.raises(ValueError):
        execution_agent.AlpacaPaperBroker("k", "s", base_url="https://api.alpaca.markets")
    sent = {}

    class Resp:
        def __enter__(self): return self
        def __exit__(self, *a): return False
        def read(self): return b'{"id": "x"}'

    def fake_urlopen(req, timeout=0):
        sent["url"], sent["method"], sent["body"] = req.full_url, req.get_method(), json.loads(req.data)
        return Resp()

    monkeypatch.setattr(execution_agent.urllib.request, "urlopen", fake_urlopen)
    execution_agent.AlpacaPaperBroker("k", "s").submit_market("SPY", "buy", 3, "opg")
    assert sent["url"] == "https://paper-api.alpaca.markets/v2/orders"
    assert sent["method"] == "POST" and sent["body"]["qty"] == "3"
