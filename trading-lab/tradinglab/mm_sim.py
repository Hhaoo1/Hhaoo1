"""MM-01 : simulation de market making sur flux publics Hyperliquid. Règle : signals/carte_mm.md (gelée avant la collecte). AUCUN ordre réel."""
from __future__ import annotations

import bisect
import glob
import gzip
import hashlib
import json
from dataclasses import dataclass, field

import numpy as np

from . import signal_lab as sl

IDEA_ID = "MM-01"
NOTIONAL = 20.0
INV_CAP = 60.0
MAKER_BPS, TAKER_BPS = 1.5, 4.5
DELAY_MS = 200
MARKOUT_MS = 10_000
BLOCK_MS = 5 * 60_000
MIN_FILLS = 100
ALPHA = 0.05
SPEC = f"MM-01|n{NOTIONAL}|cap{INV_CAP}|maker{MAKER_BPS}|taker{TAKER_BPS}|delay{DELAY_MS}|markout{MARKOUT_MS}|block{BLOCK_MS}"
SPEC_HASH = hashlib.sha256(SPEC.encode()).hexdigest()[:12]


@dataclass
class Order:
    px: float
    ahead: float                 # quantité devant nous (file)
    live_at: int
    left: float                  # quantité restante à exécuter


@dataclass
class Coin:
    name: str
    bid: tuple | None = None     # (px, sz) meilleur achat
    ask: tuple | None = None
    ob: Order | None = None      # notre achat
    oa: Order | None = None      # notre vente
    inv: float = 0.0             # unités (+ long)
    cash: float = 0.0
    fees: float = 0.0
    fills: list = field(default_factory=list)      # (t, côté +1 achat/-1 vente, px, q, mid)
    mids: list = field(default_factory=list)       # (t, mid)
    eq: list = field(default_factory=list)         # (t, équité au milieu)

    def mid(self):
        return (self.bid[0] + self.ask[0]) / 2 if self.bid and self.ask else None


def _requote(c: Coin, t: int):
    """Place / déplace nos deux ordres au meilleur niveau, EN DERNIER dans la file ; coupe le côté qui dépasserait la limite de stock."""
    if not (c.bid and c.ask):
        return
    mid = c.mid()
    inv_usd = c.inv * mid
    if inv_usd >= INV_CAP:
        c.ob = None
    elif c.ob is None or c.ob.px != c.bid[0]:
        c.ob = Order(c.bid[0], c.bid[1], t + DELAY_MS, NOTIONAL / c.bid[0])
    if inv_usd <= -INV_CAP:
        c.oa = None
    elif c.oa is None or c.oa.px != c.ask[0]:
        c.oa = Order(c.ask[0], c.ask[1], t + DELAY_MS, NOTIONAL / c.ask[0])


def _fill(c: Coin, t: int, side: int, px: float, q: float):
    c.inv += side * q
    c.cash -= side * q * px
    c.fees += q * px * MAKER_BPS / 1e4
    c.fills.append((t, side, px, q, c.mid() or px))


def on_book(c: Coin, t: int, bids, asks):
    c.bid, c.ask = tuple(bids[0]), tuple(asks[0])
    _requote(c, t)
    c.mids.append((t, c.mid()))
    c.eq.append((t, c.cash - c.fees + c.inv * c.mid()))


def on_trade(c: Coin, t: int, px: float, sz: float, side: str):
    """side 'A' = preneur vend (frappe les achats) ; 'B' = preneur achète (frappe les ventes)."""
    o = c.ob if side == "A" else c.oa
    if o is None or t < o.live_at or o.left <= 0:
        return
    through = px < o.px if side == "A" else px > o.px
    equal = px == o.px
    if through:
        q = o.left
    elif equal:
        o.ahead -= sz
        if o.ahead >= 0:
            return
        q = min(-o.ahead, o.left)
        o.ahead = 0.0
    else:
        return
    o.left -= q
    _fill(c, t, 1 if side == "A" else -1, o.px, q)
    if o.left <= 1e-12:
        if side == "A":
            c.ob = None
        else:
            c.oa = None
        _requote(c, t)


def liquidate(c: Coin, t: int):
    if not c.inv or not (c.bid and c.ask):
        return
    px = c.bid[0] if c.inv > 0 else c.ask[0]
    c.cash += c.inv * px
    c.fees += abs(c.inv) * px * TAKER_BPS / 1e4
    c.inv = 0.0
    c.eq.append((t, c.cash - c.fees))


def simulate(events, t0: int, t1: int, coins=("BTC", "ETH", "SOL")) -> dict:
    """events : liste triée de (t, type, coin, données). Ne traite que [t0, t1)."""
    cs = {n: Coin(n) for n in coins}
    for t, kind, name, d in events:
        if t < t0 or t >= t1 or name not in cs:
            continue
        if kind == "book":
            on_book(cs[name], t, d[0], d[1])
        else:
            on_trade(cs[name], t, *d)
    for c in cs.values():
        liquidate(c, t1 - 1)
    return cs


def summarize(cs: dict, t0: int, t1: int, n_boot: int = 2000, seed=17) -> dict:
    per, adv, cap, nf = {}, [], [], 0
    for n, c in cs.items():
        per[n] = c.cash - c.fees
        nf += len(c.fills)
        ts = [m[0] for m in c.mids]
        for t, side, px, q, mid in c.fills:
            i = bisect.bisect_left(ts, t + MARKOUT_MS)
            if i < len(ts):
                adv.append(side * (c.mids[i][1] - px) / px * 1e4)          # >0 : le prix a évolué en notre faveur
            cap.append(side * (mid - px) / px * 1e4)
    total = sum(per.values())
    edges = np.arange(t0, t1 + BLOCK_MS, BLOCK_MS)
    blocks = np.zeros(len(edges) - 1)
    for c in cs.values():
        if not c.eq:
            continue
        ts = np.array([e[0] for e in c.eq]); v = np.array([e[1] for e in c.eq])
        at = np.array([v[max(np.searchsorted(ts, e, side="right") - 1, 0)] if e >= ts[0] else 0.0 for e in edges])
        blocks += np.diff(at)
    rng = np.random.default_rng(seed)
    boot = np.array([rng.choice(blocks, len(blocks)).mean() for _ in range(n_boot)]) if len(blocks) else np.array([0.0])
    p = float((boot <= 0).mean())
    return dict(net=total, per_coin=per, n_fills=nf, net_per_fill=total / nf if nf else 0.0, markout_bp=float(np.mean(adv)) if adv else 0.0,
                capture_bp=float(np.mean(cap)) if cap else 0.0, p=p, n_blocks=len(blocks))


def decide(s: dict) -> str:
    if s["n_fills"] < MIN_FILLS:
        return "NON CONCLUANT"
    ok = s["net"] > 0 and s["net_per_fill"] > 0 and sum(v > 0 for v in s["per_coin"].values()) >= 2 and s["p"] <= ALPHA
    return "PASSE" if ok else "REFUSÉE"


def load(pattern="forward/mm/flux_*.jsonl.gz"):
    ev = []
    for path in sorted(glob.glob(pattern)):
        with gzip.open(path, "rt") as f:
            try:
                for line in f:
                    m = json.loads(line)
                    if m["k"] == "trades":
                        ev += [(int(r[1]), "trade", r[0], (r[2], r[3], r[4])) for r in m["d"]]
                    elif m["k"] == "l2Book":
                        r = m["d"][0]
                        if r[2] and r[3]:
                            ev.append((int(r[1]), "book", r[0], (r[2], r[3])))
            except EOFError:
                pass                                    # fichier tronqué : on garde ce qui a été lu
    ev.sort(key=lambda e: e[0])
    return ev


def stage(events, which: str, record: bool = True) -> dict:
    led = sl.read_ledger()
    if len(led) and ((led.idea_id == IDEA_ID) & (led.stage == which)).any():
        raise RuntimeError(f"{IDEA_ID} / {which} : déjà exécuté (registre).")
    ts = [e[0] for e in events]
    a, b = ts[0], ts[-1] + 1
    mid_t = a + (b - a) // 2
    t0, t1 = (a, mid_t) if which == "conception" else (mid_t, b)
    cs = simulate(events, t0, t1)
    s = summarize(cs, t0, t1)
    s["verdict"] = decide(s)
    s.update(stage=which, minutes=(t1 - t0) / 60000)
    if record:
        sl._append(dict(idea_id=IDEA_ID, stage=which, period=f"{t0}..{t1}", n_obs=s["n_fills"], sharpe=0.0, net_return=s["net"] / (3 * NOTIONAL),
                        max_dd=0.0, t_stat=0.0, p_value=s["p"], alpha=ALPHA, verdict=s["verdict"], spec_hash=SPEC_HASH))
    return s
