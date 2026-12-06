"""Agent Exécution : ARGENT FICTIF UNIQUEMENT.

- PaperBroker : simulateur local (fichier JSON), aucun réseau, aucun risque.
- AlpacaPaperBroker : envoie les ordres au compte de DÉMONSTRATION d'Alpaca (paper-api).
  L'adresse du compte réel n'est volontairement pas prévue : passer à l'argent réel doit
  être un geste conscient de votre part, pas un réglage oublié.
"""
from __future__ import annotations

import json
import os
import urllib.request
from dataclasses import dataclass, field
from pathlib import Path

from .risk_agent import RiskAgent

ALPACA_PAPER_URL = "https://paper-api.alpaca.markets"


@dataclass
class PaperBroker:
    cash: float = 10_000.0
    path: str | None = None
    risk: RiskAgent = field(default_factory=RiskAgent)
    pnl_today: float = 0.0
    log: list = field(default_factory=list)

    def submit_day_trade(self, symbol: str, side: int, open_price: float, close_price: float,
                         fraction: float = 1.0, cost_bps_side: float = 2.0) -> dict:
        """Simule un aller-retour de la journée : entrée à l'ouverture, sortie à la clôture."""
        notional = self.cash * fraction
        ok, why = self.risk.check_order(self.cash, notional, self.pnl_today)
        rec = {"symbol": symbol, "side": side, "ok": ok, "reason": why}
        if ok and side != 0:
            gross = side * (close_price / open_price - 1) * notional
            costs = notional * 2 * cost_bps_side / 1e4
            pnl = gross - costs
            self.cash += pnl
            self.pnl_today += pnl
            rec.update(pnl=round(pnl, 2), cash=round(self.cash, 2))
        self.log.append(rec)
        if self.path:
            Path(self.path).write_text(json.dumps({"cash": self.cash, "log": self.log}, indent=2))
        return rec


class AlpacaPaperBroker:
    """Compte de démonstration Alpaca. Clés lues dans ALPACA_KEY_ID / ALPACA_SECRET_KEY."""

    def __init__(self, key_id: str | None = None, secret: str | None = None, base_url: str = ALPACA_PAPER_URL):
        if base_url != ALPACA_PAPER_URL:
            raise ValueError("Seul le compte de démonstration (paper) est autorisé dans cette version.")
        self.key_id = key_id or os.environ.get("ALPACA_KEY_ID", "")
        self.secret = secret or os.environ.get("ALPACA_SECRET_KEY", "")
        if not self.key_id or not self.secret:
            raise ValueError("Clés Alpaca paper absentes (ALPACA_KEY_ID / ALPACA_SECRET_KEY).")
        self.base_url = base_url

    def _request(self, method: str, path: str, body: dict | None = None) -> dict:
        req = urllib.request.Request(
            self.base_url + path, method=method,
            data=json.dumps(body).encode() if body is not None else None,
            headers={"APCA-API-KEY-ID": self.key_id, "APCA-API-SECRET-KEY": self.secret,
                     "Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=15) as resp:
            return json.loads(resp.read().decode())

    def account(self) -> dict:
        return self._request("GET", "/v2/account")

    def submit_market(self, symbol: str, side: str, qty: int, time_in_force: str = "day") -> dict:
        if side not in ("buy", "sell"):
            raise ValueError("side doit valoir 'buy' ou 'sell'")
        return self._request("POST", "/v2/orders", {
            "symbol": symbol, "side": side, "qty": str(qty), "type": "market",
            "time_in_force": time_in_force})
