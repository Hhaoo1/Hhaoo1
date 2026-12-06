"""Enregistre chaque jour l'intérêt ouvert et le contexte de marché (Hyperliquid, valeur du moment) : l'historique n'existe pas dans les sources publiques
accessibles ici ; sans enregistrement, OI-01 ne pourra jamais être testé. Ajout seulement : forward/oi/snapshots.csv."""
from __future__ import annotations

import csv
from datetime import datetime, timezone
from pathlib import Path

from . import hyperliquid_data as hl

PATH = Path("forward/oi/snapshots.csv")
FIELDS = ["date", "ts", "coin", "open_interest", "mark_px", "oracle_px", "funding", "day_ntl_vlm"]


def parse(payload, ts: datetime) -> list[dict]:
    meta, ctxs = payload
    rows = []
    for u, c in zip(meta["universe"], ctxs):
        if u.get("isDelisted"):
            continue
        rows.append(dict(date=f"{ts:%Y-%m-%d}", ts=f"{ts:%Y-%m-%dT%H:%M:%SZ}", coin=u["name"], open_interest=c["openInterest"], mark_px=c["markPx"],
                         oracle_px=c["oraclePx"], funding=c["funding"], day_ntl_vlm=c["dayNtlVlm"]))
    return rows


def run(path: Path = PATH, payload=None, now: datetime | None = None) -> int:
    """Un seul instantané par jour (UTC) ; retourne le nombre de lignes ajoutées."""
    now = now or datetime.now(timezone.utc)
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists() and f"{now:%Y-%m-%d}," in path.read_text():
        return 0
    rows = parse(payload if payload is not None else hl._post({"type": "metaAndAssetCtxs"}), now)
    new = not path.exists()
    with open(path, "a", newline="") as f:
        w = csv.DictWriter(f, FIELDS)
        if new:
            w.writeheader()
        w.writerows(rows)
    return len(rows)
