"""Chasse aux triangles sur TOUTES les paires d'une grande plateforme (données publiques, lecture seule).

1. On liste toutes les paires en cours d'échange et on énumère tous les triangles A -> B -> C -> A.
2. Toutes les secondes, on lit le meilleur prix acheteur/vendeur de chaque paire (une seule requête).
3. Pour chaque triangle, on calcule le résultat brut d'une boucle au meilleur prix du carnet, le montant que le carnet
   peut absorber, puis ce qui reste après les frais des 3 jambes.
Aucun ordre n'est passé : c'est une MESURE. Un prix lu n'est pas un prix obtenu (délai, concurrence, carnet qui bouge).
"""
from __future__ import annotations

import json
import time
import urllib.request
from collections import defaultdict

import numpy as np

HOST = "https://data-api.binance.vision"
FIAT = {"THB", "TRY", "EUR", "JPY", "IDR", "BRL", "ARS", "MXN", "PLN", "RON", "CZK", "UAH", "ZAR", "COP", "NGN", "GBP", "AUD", "KES", "RUB"}
STABLES = {"USDT", "USDC", "FDUSD", "USD1", "TUSD", "USDP", "U", "RLUSD", "BFUSD"}


def _get(path: str):
    req = urllib.request.Request(HOST + path, headers={"User-Agent": "trading-lab"})
    for k in range(4):
        try:
            with urllib.request.urlopen(req, timeout=20) as r:
                return json.loads(r.read())
        except Exception:
            if k == 3:
                raise
            time.sleep(0.5 * (k + 1))


def load_symbols(with_min_notional: bool = False):
    out, minn = {}, {}
    for s in _get("/api/v3/exchangeInfo")["symbols"]:
        if s["status"] != "TRADING":
            continue
        out[s["symbol"]] = (s["baseAsset"], s["quoteAsset"])
        f = {x["filterType"]: x for x in s["filters"]}
        minn[s["symbol"]] = float((f.get("NOTIONAL") or f.get("MIN_NOTIONAL") or {}).get("minNotional", 0) or 0)
    return (out, minn) if with_min_notional else out


def build_cycles(symbols: dict[str, tuple[str, str]]):
    """Renvoie (noms de symboles, cycles) ; un cycle = (S, X, Y, (s1,k1), (s2,k2), (s3,k3)).
    k = 0 : on ACHÈTE la base en payant la cotation (prix vendeur) ; k = 1 : on VEND la base contre la cotation (prix acheteur)."""
    names = list(symbols)
    move = {}                                   # (depuis, vers) -> (index du symbole, sens)
    for i, s in enumerate(names):
        b, q = symbols[s]
        move[(q, b)] = (i, 0)                   # payer q pour obtenir b
        move[(b, q)] = (i, 1)                   # vendre b pour obtenir q
    adj = defaultdict(list)
    for (p, q) in move:
        adj[p].append(q)
    cycles = []
    for S, nbrs in adj.items():
        for X in nbrs:
            for Y in adj[X]:
                if Y == S or (Y, S) not in move:
                    continue
                t = (S, X, Y)
                if t != min(t, (X, Y, S), (Y, S, X)):
                    continue                    # une seule rotation de chaque triangle
                cycles.append((S, X, Y, move[(S, X)], move[(X, Y)], move[(Y, S)]))
    return names, cycles


class Scanner:
    def __init__(self):
        self.symbols, minn = load_symbols(True)
        self.names, self.cycles = build_cycles(self.symbols)
        self.min_notional = np.array([minn[n] for n in self.names])
        self.idx = {n: i for i, n in enumerate(self.names)}
        c = self.cycles
        self.s = [np.array([x[3 + j][0] for x in c]) for j in range(3)]
        self.k = [np.array([x[3 + j][1] for x in c]) for j in range(3)]
        self.start = [x[0] for x in c]
        self.is_fiat = np.array([bool({x[0], x[1], x[2]} & FIAT) for x in c])
        self._usd = None

    def snapshot(self):
        n = len(self.names)
        bid, ask, bq, aq = (np.full(n, np.nan) for _ in range(4))
        for d in _get("/api/v3/ticker/bookTicker"):
            i = self.idx.get(d["symbol"])
            if i is None:
                continue
            b, a, x, y = float(d["bidPrice"]), float(d["askPrice"]), float(d["bidQty"]), float(d["askQty"])
            if b > 0 and a > 0 and x > 0 and y > 0:
                bid[i], ask[i], bq[i], aq[i] = b, a, x, y
        return bid, ask, bq, aq

    def usd_price(self, bid, ask):
        if self._usd is None:
            px = {}
            for a in {x for x in self.start}:
                if a in STABLES:
                    px[a] = 1.0
                else:
                    for q in ("USDT", "USDC", "FDUSD"):
                        i = self.idx.get(a + q)
                        if i is not None and not np.isnan(bid[i]):
                            px[a] = (bid[i] + ask[i]) / 2
                            break
            self._usd = np.array([px.get(a, np.nan) for a in self.start])
        return self._usd

    def evaluate(self, snap):
        """Pour chaque triangle : écart brut en points de base, et montant absorbable (en dollars)."""
        bid, ask, bq, aq = snap
        rate, cap_in = [], []
        for j in range(3):
            s, k = self.s[j], self.k[j]
            rate.append(np.where(k == 0, 1.0 / ask[s], bid[s]))
            cap_in.append(np.where(k == 0, aq[s] * ask[s], bq[s]))
        prod = rate[0] * rate[1] * rate[2]
        cum = [np.ones_like(prod), rate[0], rate[0] * rate[1]]          # facteur pour ramener chaque jambe en unités de départ
        cap = np.minimum.reduce([cap_in[j] / cum[j] for j in range(3)])
        # montant MINIMUM exigé par la plateforme sur chaque jambe (valeur de l'ordre en monnaie de cotation)
        need = []
        for j in range(3):
            s, k = self.s[j], self.k[j]
            min_in = np.where(k == 0, self.min_notional[s], self.min_notional[s] / bid[s])   # en unités de la monnaie d'entrée
            need.append(min_in / cum[j])
        self.last_feasible = cap >= np.maximum.reduce(need)              # un montant existe qui passe sur les 3 jambes
        usd = cap * self.usd_price(bid, ask)
        return (prod - 1.0) * 1e4, usd

    def label(self, i):
        S, X, Y = self.cycles[i][:3]
        return f"{S}→{X}→{Y}→{S}"


def run(minutes: float = 3.0, every: float = 1.0, fees_bps=(0.0, 7.5, 10.0), min_usd: float = 50.0) -> str:
    sc = Scanner()
    L = [f"# Chasse aux triangles sur toute une plateforme ({minutes:.0f} min)", "",
         f"{len(sc.names)} paires en cours d'échange → **{len(sc.cycles):,} triangles** analysés à chaque relevé.", ""]
    snaps, best_events = 0, []
    maxes, n_pos, n_pos_cap, exec_max, crypto_max = [], [], [], [], []
    net = {f: 0 for f in fees_bps}
    net_cap = {f: 0 for f in fees_bps}
    net_snaps = {f: 0 for f in fees_bps}
    net_snaps_cap = {f: 0 for f in fees_bps}
    t_end = time.time() + minutes * 60
    while time.time() < t_end:
        t0 = time.time()
        try:
            edge, usd = sc.evaluate(sc.snapshot())
        except Exception:
            time.sleep(1); continue
        ok = ~np.isnan(edge)
        e = np.where(ok, edge, -np.inf)
        snaps += 1
        i = int(np.argmax(e))
        maxes.append(float(e[i]))
        n_pos.append(int((e > 0).sum()))
        cap_ok = ok & (np.nan_to_num(usd) >= min_usd) & sc.last_feasible
        n_pos_cap.append(int(((e > 0) & cap_ok).sum()))
        for f in fees_bps:
            m = e > 3 * f
            net[f] += int(m.sum()); net_cap[f] += int((m & cap_ok).sum()); net_snaps[f] += int(m.any()); net_snaps_cap[f] += int((m & cap_ok).any())
        ex = np.where(cap_ok, e, -np.inf)
        j = int(np.argmax(ex))
        exec_max.append(float(ex[j]))
        exc = np.where(cap_ok & ~sc.is_fiat, e, -np.inf)
        crypto_max.append(float(exc.max()))
        if ex[j] > 0:
            best_events.append((float(ex[j]), float(np.nan_to_num(usd[j])), sc.label(j)))
        time.sleep(max(0.0, every - (time.time() - t0)))
    mx = np.array(maxes)
    L += [f"Relevés : {snaps} (un par seconde environ).", "",
          "## Résultat brut (au meilleur prix du carnet, AVANT frais)", "",
          f"- Écart brut du meilleur triangle, médiane des relevés : **{np.median(mx):+.2f} pb** ; maximum : **{mx.max():+.2f} pb**",
          f"- Triangles avec un brut positif, par relevé : médiane {int(np.median(n_pos))}, dont absorbant au moins {min_usd:.0f} $ : médiane {int(np.median(n_pos_cap))}",
          f"- Relevés où au moins un triangle est brut positif : {int((mx > 0).sum())} sur {snaps}",
          f"- **Triangles ENTRE CRYPTOS SEULES, exécutables** (sans THB, TRY, EUR… : {int((~sc.is_fiat).sum()):,} triangles) : meilleur écart brut par relevé, médiane **{np.median(crypto_max):+.2f} pb**, maximum **{max(crypto_max):+.2f} pb**",
          f"- **Meilleur écart brut parmi les triangles EXÉCUTABLES** (≥ {min_usd:.0f} $ disponibles ET au-dessus du minimum d'ordre) : médiane {np.median(exec_max):+.2f} pb ; maximum {max(exec_max):+.2f} pb", "",
          "## Après frais des 3 jambes", "",
          "| Frais par jambe | Écart brut requis | Triangles gagnants (somme des relevés) | … EXÉCUTABLES (≥ %.0f $ et au-dessus du minimum d'ordre) | Relevés avec au moins un gagnant exécutable |" % min_usd,
          "|---|---|---|---|---|"]
    for f in fees_bps:
        L.append(f"| {f:.1f} pb | > {3*f:.1f} pb | {net[f]} | {net_cap[f]} | {net_snaps_cap[f]} / {snaps} |")
    best_events.sort(reverse=True)
    if best_events:
        L += ["", "## Plus gros écarts bruts positifs EXÉCUTABLES observés", "", "| Écart brut (pb) | Montant dispo. ($) | Triangle |", "|---|---|---|"]
        seen = set()
        for g, u, lab in best_events:
            if lab in seen:
                continue
            seen.add(lab); L.append(f"| {g:+.2f} | {u:,.0f} | {lab} |")
            if len(seen) >= 8:
                break
    L += ["", "Frais par jambe : 10 pb = taux standard supposé (à vérifier sur la grille de la plateforme) ; 7,5 pb = avec réduction ; 0 = cas théorique.",
          "Aucun ordre passé. Les prix lus ne garantissent aucune exécution : délai, concurrence et mouvement du carnet ne sont pas comptés.", "",
          "Ceci n'est pas un conseil financier."]
    return "\n".join(L)
