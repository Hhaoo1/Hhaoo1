"""MESURE du market making sur Hyperliquid à partir des enregistrements (carnet + transactions). Aucun ordre n'est passé.

Modèle : on garde en permanence un ordre d'achat au MEILLEUR prix acheteur et un ordre de vente au MEILLEUR prix vendeur (petite taille).
Notre vue du carnet a un RETARD `latency_ms` (par défaut 300 ms) : le prix de notre ordre est celui du meilleur prix vu `latency_ms` avant la transaction.
Une transaction d'un agresseur VENDEUR au prix p exécute notre achat à notre prix b si p <= b (si le prix a baissé en traversant notre ordre, on est servi : c'est
la sélection adverse). Idem pour la vente. On est exécuté au prix de NOTRE ordre.
Position dans la file d'attente (inconnue, on donne la FOURCHETTE) :
  devant : toutes les transactions au meilleur prix nous servent (limite haute, irréaliste)
  milieu : on est servi avec une probabilité min(1, taille de la transaction / taille affichée au meilleur prix)
  derrière : seulement si la transaction vide tout le niveau (limite basse)
Résultat de chaque exécution, à l'horizon tau (1, 10, 60 s) : gain = (mid(t+tau) - prix d'achat) pour un achat, (prix de vente - mid(t+tau)) pour une vente,
en pb du prix, moins les frais maker. Sortie « au mid » = optimiste (on suppose pouvoir se défaire du stock sans frais) ;
sortie « en traversant l'écart + frais taker » = réaliste pour un stock non couvert.
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

DIR = Path("forward/mm")
TAUS = (1, 10, 60)
MAKER_FEE_BPS = 1.5          # niveau de base supposé (à vérifier sur le compte) ; scénarios dans le rapport
TAKER_FEE_BPS = 4.5


def load(coin: str, root: Path = DIR):
    def cat(kind):
        fs = sorted((root / coin).glob(f"{kind}_*.csv.gz"))
        return pd.concat(pd.read_csv(f) for f in fs) if fs else pd.DataFrame()
    b, t = cat("books"), cat("trades")
    if len(b):
        b = b.sort_values("t").reset_index(drop=True)
        b["mid"] = (b.bid_px + b.ask_px) / 2
    if len(t):
        t = t.drop_duplicates("tid").sort_values("t").reset_index(drop=True)
    return b, t


def check_side(b: pd.DataFrame, t: pd.DataFrame) -> dict:
    """Quel code `side` correspond à un agresseur vendeur ? Les ventes agressives se font au meilleur prix ACHETEUR (ou en dessous)."""
    m = pd.merge_asof(t, b[["t", "bid_px", "ask_px", "mid"]], on="t", direction="backward")
    m = m.dropna(subset=["mid"])
    m["rel"] = (m.px - m.mid) / m.mid * 1e4
    out = {s: float(g.rel.mean()) for s, g in m.groupby("side")}
    sell = min(out, key=out.get)                               # le code dont le prix moyen est SOUS le mid
    return {"vente_agressive": sell, "achat_agressif": [s for s in out if s != sell][0], "prix_moyen_vs_mid_pb": out}


def simulate(b: pd.DataFrame, t: pd.DataFrame, sell_code: str, latency_ms: int = 300, taus=TAUS) -> pd.DataFrame:
    """Une ligne par (transaction, variante) où l'on est servi : sens, prix, poids, écart encaissé, gains à chaque horizon."""
    bk = b.set_index("t")
    t = t.copy()
    t["is_sell"] = t.side == sell_code
    seen = pd.merge_asof(t.assign(tq=t.t - latency_ms).sort_values("tq"), b.rename(columns={"t": "tb"}),
                         left_on="tq", right_on="tb", direction="backward").dropna(subset=["bid_px"])
    seen["quote"] = np.where(seen.is_sell, seen.bid_px, seen.ask_px)
    through = np.where(seen.is_sell, seen.px < seen.quote, seen.px > seen.quote)           # le prix a traversé notre ordre
    at = seen.px == seen.quote
    lvl = np.where(seen.is_sell, seen.bid_sz, seen.ask_sz)
    ok = through | at
    s = seen[ok].copy()
    s["through"] = through[ok]
    s["lvl"] = lvl[ok]
    W = {"devant": pd.Series(1.0, index=s.index),
         "milieu": pd.Series(np.where(s.through, 1.0, np.minimum(1.0, s.sz / s.lvl.replace(0, np.nan)).astype(float)), index=s.index).fillna(1.0),
         "derrière": pd.Series(np.where(s.through | (s.sz >= s.lvl), 1.0, 0.0), index=s.index)}
    s["sens"] = np.where(s.is_sell, 1, -1)                                                   # +1 : on ACHÈTE, -1 : on VEND
    mid_t = pd.merge_asof(s[["t"]].sort_values("t"), b[["t", "mid"]], on="t", direction="backward").mid.to_numpy()
    s = s.sort_values("t")
    s["capture"] = s.sens * (mid_t - s.quote) / s.quote * 1e4                                # écart encaissé à l'instant de la transaction
    for tau in taus:
        fut = pd.merge_asof(pd.DataFrame({"t": s.t + tau * 1000}), b[["t", "mid", "bid_px", "ask_px"]], on="t", direction="backward")
        s[f"m{tau}"] = s.sens.to_numpy() * (fut.mid.to_numpy() - s.quote.to_numpy()) / s.quote.to_numpy() * 1e4
        half = (fut.ask_px.to_numpy() - fut.bid_px.to_numpy()) / 2 / fut.mid.to_numpy() * 1e4
        s[f"h{tau}"] = half
    out = []
    for name, w in W.items():
        x = s.copy()
        x["variante"], x["poids"] = name, w.reindex(s.index).to_numpy()
        out.append(x[x.poids > 0])
    return pd.concat(out)


def summarize(f: pd.DataFrame, hours: float, maker_fee: float = MAKER_FEE_BPS, taus=TAUS) -> pd.DataFrame:
    rows = []
    for v, g in f.groupby("variante"):
        w = g.poids
        n = w.sum()
        if n == 0:
            continue
        wm = lambda c: float((g[c] * w).sum() / n)
        row = {"variante": v, "exec_par_heure": n / hours, "capture_pb": wm("capture")}
        for tau in taus:
            row[f"mid_{tau}s"] = wm(f"m{tau}") - maker_fee                                  # sortie au mid, après frais maker
            row[f"taker_{tau}s"] = wm(f"m{tau}") - maker_fee - wm(f"h{tau}") - TAKER_FEE_BPS   # sortie en traversant l'écart + frais taker
        rows.append(row)
    return pd.DataFrame(rows)


def report(coins: list[str], root: Path = DIR, latency_ms: int = 300) -> str:
    L = ["# Market making sur Hyperliquid : MESURE (aucun ordre passé)", "",
         f"Modèle : ordre au meilleur prix des deux côtés, retard de vue {latency_ms} ms, frais maker supposé {MAKER_FEE_BPS} pb (à vérifier), frais taker {TAKER_FEE_BPS} pb. "
         "Gains en pb du prix **par exécution**, après frais maker. « mid » = on se défait du stock au prix du milieu (optimiste) ; « taker » = on s'en défait en traversant l'écart et en payant les frais taker.", ""]
    notes = []
    for c in coins:
        b, t = load(c, root)
        if len(b) < 100 or len(t) < 100:
            notes.append(f"- {c} : pas assez de données ({len(b)} carnets, {len(t)} transactions)")
            continue
        hours = (b.t.max() - b.t.min()) / 3.6e6
        sd = check_side(b, t)
        f = simulate(b, t, sd["vente_agressive"], latency_ms)
        sp = float(((b.ask_px - b.bid_px) / b.mid * 1e4).median())
        L += [f"## {c} : {hours:.1f} h enregistrées, {len(t):,} transactions, écart médian {sp:.2f} pb "
              f"(sens vérifié : `{sd['vente_agressive']}` = vente agressive)", ""]
        if f.empty:
            L += ["Aucune exécution simulée.", ""]
            continue
        s = summarize(f, hours)
        L += ["| File d'attente | Exéc./heure | Écart encaissé | mid 1 s | mid 10 s | mid 60 s | taker 10 s | taker 60 s |", "|---|---|---|---|---|---|---|---|"]
        for r in s.itertuples():
            L.append(f"| {r.variante} | {r.exec_par_heure:.0f} | {r.capture_pb:+.2f} | {r.mid_1s:+.2f} | {r.mid_10s:+.2f} | {r.mid_60s:+.2f} | {r.taker_10s:+.2f} | {r.taker_60s:+.2f} |")
        L.append("")
    L += ["## Sensibilité : gain à 10 s (sortie au mid), position « milieu », pb par exécution", "",
          "| Crypto | latence 0 ms, frais 1,5 | latence 100 ms, frais 1,5 | latence 300 ms, frais 1,5 | latence 300 ms, frais 0 | latence 300 ms, rebate 0,3 |", "|---|---|---|---|---|---|"]
    for c in coins:
        b, t = load(c, root)
        if len(b) < 100 or len(t) < 100:
            continue
        hours, sell = (b.t.max() - b.t.min()) / 3.6e6, check_side(b, t)["vente_agressive"]
        cells = []
        for lat, fee in ((0, 1.5), (100, 1.5), (300, 1.5), (300, 0.0), (300, -0.3)):
            sm = summarize(simulate(b, t, sell, lat), hours, fee).set_index("variante").mid_10s
            cells.append(f"{sm.get('milieu', float('nan')):+.2f}")
        L.append(f"| {c} | " + " | ".join(cells) + " |")
    L.append("")
    L += notes + ["", "Lecture : une valeur positive dans « mid » avec « milieu » ou « derrière » serait un signe encourageant ; « taker » dit ce qui reste si on ne peut pas se défaire du stock gratuitement. "
                  "Ceci n'est pas un conseil financier."]
    return "\n".join(L)
