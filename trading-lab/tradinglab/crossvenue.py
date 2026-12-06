"""Écart de prix ENTRE PLATEFORMES : contrat perpétuel Hyperliquid contre comptant Binance, même crypto.

Pour chaque crypto présente des deux côtés, toutes les quelques secondes :
  - perpétuel trop CHER  : vendre le perpétuel (prix acheteur Hyperliquid), acheter le comptant (prix vendeur Binance)
  - perpétuel trop BAS   : acheter le perpétuel (prix vendeur Hyperliquid), vendre le comptant (prix acheteur Binance)
Les prix Hyperliquid sont en USDC, ceux de Binance en USDT : on convertit avec le taux USDC/USDT de Binance.
Aucun ordre n'est passé ; c'est une MESURE.
"""
from __future__ import annotations

import time
from concurrent.futures import ThreadPoolExecutor

import numpy as np
import pandas as pd

from . import hyperliquid_data as hl, triangle_scan as ts


def binance_symbol(coin: str) -> tuple[str, float]:
    """kPEPE (Hyperliquid) = 1000 PEPE ; les autres portent le même nom."""
    if coin.startswith("k") and coin[1:].isupper():
        return coin[1:] + "USDT", 1000.0
    return coin + "USDT", 1.0


def gap_edges(hl_bid, hl_ask, bn_bid, bn_ask, usdc_usdt, scale=1.0):
    """(perpétuel cher, perpétuel bas) en points de base, au meilleur prix de chaque carnet."""
    hb, ha = hl_bid * usdc_usdt / scale, hl_ask * usdc_usdt / scale
    return (hb / bn_ask - 1) * 1e4, (bn_bid / ha - 1) * 1e4


def run(coins: list[str], minutes: float = 4.0, every: float = 6.0, perp_fee_bps: float = 4.5, spot_fee_bps: float = 10.0) -> str:
    bn = ts.load_symbols()
    mapping = {c: binance_symbol(c) for c in coins if binance_symbol(c)[0] in bn}
    skipped = [c for c in coins if c not in mapping]
    rows, t_end = [], time.time() + minutes * 60

    def hl_book(c):
        for k in range(4):
            try:
                lv = hl._post({"type": "l2Book", "coin": c})["levels"]
                return c, (float(lv[0][0]["px"]), float(lv[1][0]["px"]))
            except Exception:
                time.sleep(0.5 * (k + 1))
        return c, None

    while time.time() < t_end:
        t0 = time.time()
        with ThreadPoolExecutor(4) as ex:
            hlb = dict(ex.map(hl_book, list(mapping)))
        bt = {d["symbol"]: d for d in ts._get("/api/v3/ticker/bookTicker")}
        u = bt["USDCUSDT"]
        usdc = (float(u["bidPrice"]) + float(u["askPrice"])) / 2
        for c, (sym, scale) in mapping.items():
            if hlb.get(c) is None or sym not in bt:
                continue
            (hb, ha), d = hlb[c], bt[sym]
            nb, na = float(d["bidPrice"]), float(d["askPrice"])
            if min(hb, ha, nb, na) <= 0:
                continue
            rich, cheap = gap_edges(hb, ha, nb, na, usdc, scale)
            mid = ((hb + ha) / 2 * usdc / scale) / ((nb + na) / 2) - 1
            rows.append(dict(coin=c, rich=rich, cheap=cheap, mid_gap=mid * 1e4,
                             hl_spread=(ha / hb - 1) * 1e4, bn_spread=(na / nb - 1) * 1e4))
        time.sleep(max(0.0, every - (time.time() - t0)))
    df = pd.DataFrame(rows)
    one_way = perp_fee_bps + spot_fee_bps
    L = [f"# Écart de prix Hyperliquid (perpétuel) contre Binance (comptant) : {minutes:.0f} min", "",
         f"{len(mapping)} cryptos comparées ({len(df) // max(1, len(mapping))} relevés chacune)"
         + (f" · sans équivalent Binance : {skipped}" if skipped else ""), "",
         f"Frais supposés (à vérifier) : perpétuel {perp_fee_bps} pb + comptant {spot_fee_bps} pb par ouverture = {one_way} pb ; "
         f"aller-retour complet = {2*one_way} pb.", "",
         "| Crypto | Écart médian perpétuel−comptant (pb) | Meilleure occasion brute (pb) | Relevés brut > 0 | > frais d'ouverture | > aller-retour | Écart acheteur/vendeur HL | Binance |",
         "|---|---|---|---|---|---|---|---|"]
    stat = []
    for c, g in df.groupby("coin"):
        best = np.maximum(g["rich"], g["cheap"])
        stat.append((c, g.mid_gap.median(), best.max(), int((best > 0).sum()), int((best > one_way).sum()),
                     int((best > 2 * one_way).sum()), g.hl_spread.median(), g.bn_spread.median(), len(g)))
    stat.sort(key=lambda r: -r[2])
    for c, med, mx, p0, p1, p2, hs, bs, n in stat:
        L.append(f"| {c} | {med:+.1f} | {mx:+.1f} | {p0}/{n} | {p1} | {p2} | {hs:.1f} | {bs:.1f} |")
    allbest = np.maximum(df["rich"], df["cheap"])
    L += ["", f"Toutes cryptos : meilleur écart brut {allbest.max():+.1f} pb ; relevés au-dessus des frais d'ouverture : {int((allbest > one_way).sum())} ; "
          f"au-dessus de l'aller-retour : {int((allbest > 2*one_way).sum())} sur {len(df)}.", "",
          "Limites : meilleur prix seulement (pas la profondeur) ; les deux carnets sont lus à quelques centaines de ms d'écart ; "
          "vendre le comptant exige de détenir la crypto ; garder deux positions sur deux plateformes immobilise du capital sur chacune. "
          "Aucun ordre passé. Ceci n'est pas un conseil financier."]
    return "\n".join(L)
