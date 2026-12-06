"""Arbitrage triangulaire au comptant sur Hyperliquid, mesuré en direct sur les carnets d'ordres.

Un triangle : un actif A coté dans deux monnaies Q1 et Q2, et une paire Q1/Q2 qui les relie.
  Boucle 1 : Q1 -> A (on achète au prix vendeur) -> Q2 (on vend au prix acheteur) -> Q1 (via Q1/Q2)
  Boucle 2 : le chemin inverse
Résultat brut = (produit des taux au meilleur prix du carnet) - 1. Il faut ensuite payer les frais des 3 jambes.
Aucune boucle n'est réellement exécutée : c'est une mesure, pas du trading.
"""
from __future__ import annotations

import itertools
import time
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor

import numpy as np
import pandas as pd

from . import hyperliquid_data as hl


def spot_markets():
    m, ctx = hl._post({"type": "spotMetaAndAssetCtxs"})
    tok = {t["index"]: t["name"] for t in m["tokens"]}
    vol = {i: float(c.get("dayNtlVlm", 0) or 0) for i, c in enumerate(ctx)}
    mk = {}
    for p in m["universe"]:
        b, q = tok[p["tokens"][0]], tok[p["tokens"][1]]
        mk[(b, q)] = dict(book=f"@{p['index']}" if p["name"].startswith("@") or True else p["name"], coin=p["name"], vol=vol.get(p["index"], 0.0))
    return mk


def triangles(mk, min_vol: float = 20_000.0):
    """Tous les (A, Q1, Q2) où A/Q1, A/Q2 et une paire reliant Q1 et Q2 existent, avec un volume minimum sur chaque jambe."""
    quotes = defaultdict(set)
    for (b, q) in mk:
        quotes[b].add(q)
    out = []
    for a, qs in quotes.items():
        for q1, q2 in itertools.permutations(sorted(qs), 2):
            if (q1, q2) in mk or (q2, q1) in mk:
                legs = [(a, q1), (a, q2), (q1, q2) if (q1, q2) in mk else (q2, q1)]
                if all(mk[l]["vol"] >= min_vol for l in legs):
                    out.append((a, q1, q2, legs))
    # on ne garde qu'une orientation par triangle
    seen, uniq = set(), []
    for a, q1, q2, legs in out:
        key = (a, frozenset((q1, q2)))
        if key not in seen:
            seen.add(key); uniq.append((a, q1, q2, legs))
    return uniq


def best(book_coin: str):
    b = hl._post({"type": "l2Book", "coin": book_coin})["levels"]
    bid, ask = b[0][0], b[1][0]
    return (float(bid["px"]), float(bid["sz"])), (float(ask["px"]), float(ask["sz"]))


def cycle_edges(a, q1, q2, legs, quotes):
    """Renvoie {'boucle 1': (bps bruts, $ disponibles), 'boucle 2': ...} à partir des meilleurs prix."""
    (bid_a1, sz_bid_a1), (ask_a1, sz_ask_a1) = quotes[legs[0]]
    (bid_a2, sz_bid_a2), (ask_a2, sz_ask_a2) = quotes[legs[1]]
    (bid_x, sz_bid_x), (ask_x, sz_ask_x) = quotes[legs[2]]
    base_x, quote_x = legs[2]
    res = {}
    # prix de conversion Q1 -> Q2 et Q2 -> Q1 via la paire de liaison
    if (base_x, quote_x) == (q1, q2):          # la paire est Q1/Q2 : 1 Q1 = px Q2
        q1_to_q2_sell, q2_to_q1_buy = bid_x, 1 / ask_x       # vendre Q1 contre Q2 ; acheter Q1 avec Q2
    else:                                       # la paire est Q2/Q1
        q1_to_q2_sell, q2_to_q1_buy = 1 / ask_x, bid_x
    # boucle 1 : Q1 -> A (achat au prix vendeur) -> Q2 (vente au prix acheteur) -> Q1
    r1 = (1 / ask_a1) * bid_a2 * q2_to_q1_buy
    usd1 = min(sz_ask_a1 * ask_a1, sz_bid_a2 * bid_a2)
    # boucle 2 : Q1 -> Q2 -> A -> Q1
    r2 = q1_to_q2_sell * (1 / ask_a2) * bid_a1
    usd2 = min(sz_ask_a2 * ask_a2, sz_bid_a1 * bid_a1)
    res["boucle 1"] = ((r1 - 1) * 1e4, usd1)
    res["boucle 2"] = ((r2 - 1) * 1e4, usd2)
    return res


def run(minutes: float = 3.0, every: float = 3.0, fee_bps_per_leg: float = 3.5) -> str:
    mk = spot_markets()
    tris = triangles(mk, 1000.0)
    if not tris:
        return "Aucun triangle trouvé."
    needed = sorted({mk[l]["coin"] for *_, legs in tris for l in legs})
    L = [f"# Arbitrage triangulaire, Hyperliquid comptant : mesure en direct ({minutes:.0f} min)", "",
         f"{len(tris)} triangles avec volume suffisant · {len(needed)} carnets lus toutes les {every:.0f} s.", ""]
    rows = defaultdict(list)
    t_end, rounds = time.time() + minutes * 60, 0
    while time.time() < t_end:
        t0 = time.time()
        with ThreadPoolExecutor(4) as ex:
            books = dict(zip(needed, ex.map(lambda c: _safe_best(c), needed)))
        rounds += 1
        for a, q1, q2, legs in tris:
            qs = {l: books[mk[l]["coin"]] for l in legs}
            if any(v is None for v in qs.values()):
                continue
            for name, (bps, usd) in cycle_edges(a, q1, q2, legs, qs).items():
                rows[(a, q1, q2, name)].append((bps, usd))
        time.sleep(max(0.0, every - (time.time() - t0)))
    L += [f"Tours de mesure : {rounds}.", "",
          "| Triangle | Boucle | Mesures | Écart brut médian (pb) | Meilleur écart brut (pb) | Fois où brut > 0 | Montant dispo. à ce moment ($) | Frais/jambe pour ne rien perdre (pb) |",
          "|---|---|---|---|---|---|---|---|"]
    table = []
    for (a, q1, q2, name), v in rows.items():
        arr = np.array(v)
        i = int(arr[:, 0].argmax())
        table.append((a, q1, q2, name, len(arr), float(np.median(arr[:, 0])), float(arr[i, 0]), int((arr[:, 0] > 0).sum()), float(arr[i, 1])))
    table.sort(key=lambda r: -r[6])
    for a, q1, q2, name, n, med, mx, pos, usd in table[:12]:
        L.append(f"| {a} : {q1}/{q2} | {name} | {n} | {med:+.1f} | {mx:+.1f} | {pos} | {usd:,.0f} | {mx/3:.2f} |")
    allmax = max(r[6] for r in table)
    n_cycles_pos_net = sum(1 for r in table for _ in range(r[7]) if False)
    L += ["", f"Meilleur écart brut observé, toutes boucles confondues : **{allmax:+.1f} pb**. "
          f"Avec {fee_bps_per_leg:.1f} pb de frais par jambe (hypothèse, à vérifier), il faut un écart brut > {3*fee_bps_per_leg:.1f} pb pour ne pas perdre.",
          "Aucun ordre n'a été passé : c'est une mesure sur le meilleur prix du carnet, sans tenir compte du glissement.", "",
          "Ceci n'est pas un conseil financier."]
    return "\n".join(L)


def _safe_best(c):
    for k in range(4):
        try:
            return best(c)
        except Exception:
            time.sleep(0.5 * (k + 1))
    return None
