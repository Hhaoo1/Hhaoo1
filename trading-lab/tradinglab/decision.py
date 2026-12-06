"""État des suivis par rapport à signals/REGLE_DECISION.md (lecture seule) : jours écoulés, date de verdict, intégrité de la règle. Ne tranche JAMAIS à la place de la règle."""
from __future__ import annotations

import hashlib
import json
from datetime import date, datetime, timedelta
from pathlib import Path

import pandas as pd

RULE = Path("signals/REGLE_DECISION.md")
HASH = Path("signals/REGLE_DECISION.sha256")
FWD = Path("forward")
JUDGE_DAYS = 120


def rule_intact(rule: Path = RULE, hashf: Path = HASH) -> bool:
    return hashlib.sha256(rule.read_bytes()).hexdigest() == hashf.read_text().strip()


def start_dates(fwd: Path = FWD) -> dict[str, date | None]:
    def first(path):
        return pd.read_csv(path, usecols=["date"]).date.min() if path.exists() else None

    def js(path):
        return json.loads(path.read_text())["start"] if path.exists() else None
    raw = {"funding_xs": first(fwd / "decisions.csv"), "Portage inversé": first(fwd / "reverse_carry" / "decisions.csv"),
           "Liquidity sweep": js(fwd / "smc" / "start.json"), "BAB-01 (30 cryptos)": js(fwd / "bab" / "start.json"), "BAB-01 univers large": js(fwd / "babwide" / "start.json"),
           "Portage simple BTC+ETH (6e suivi, hors règle v1)": js(fwd / "carry" / "start.json")}
    out = {}
    for k, v in raw.items():
        out[k] = None if v is None else pd.Timestamp(v).date()
    return out


def status(today: date | None = None, fwd: Path = FWD) -> list[dict]:
    today = today or datetime.utcnow().date()
    rows = []
    for name, d0 in start_dates(fwd).items():
        if d0 is None:
            rows.append(dict(suivi=name, depart=None, jours=0, verdict_le=None, restant=JUDGE_DAYS))
            continue
        days = max(0, (today - d0).days)
        rows.append(dict(suivi=name, depart=d0, jours=days, verdict_le=d0 + timedelta(days=JUDGE_DAYS), restant=max(0, JUDGE_DAYS - days)))
    return rows


def report(today: date | None = None, fwd: Path = FWD) -> str:
    ok = rule_intact()
    L = ["# État des suivis par rapport à la règle de décision", "",
         f"Règle de décision (signals/REGLE_DECISION.md) : **{'INTACTE' if ok else 'MODIFIÉE : toute décision est invalide tant que l’empreinte ne correspond pas'}**", "",
         "| Suivi | Départ | Jours écoulés | Verdict possible le | Jours restants |", "|---|---|---|---|---|"]
    for r in status(today, fwd):
        L.append(f"| {r['suivi']} | {r['depart'] or '—'} | {r['jours']} | {r['verdict_le'] or '—'} | {r['restant']} |")
    L += ["", "Étape actuelle : **0 (argent fictif seulement)**. Aucun verdict avant la date indiquée, quel que soit le rendement affiché.", "", "Ceci n'est pas un conseil financier."]
    return "\n".join(L)
