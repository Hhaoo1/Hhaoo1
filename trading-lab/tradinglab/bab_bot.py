"""BOT BAB-01 EN SIMULATION UNIQUEMENT (aucun ordre, aucune clé, aucun compte, aucun mode testnet ni réel).

Ce que fait le bot : il EXÉCUTE EN PAPIER, sur les perpétuels d'Hyperliquid, les décisions déjà gelées du suivi BAB-01 (forward/bab/decisions.csv),
c'est-à-dire achat des bêtas faibles / vente des bêtas forts, neutre en bêta, rééquilibrage tous les 7 jours. Il ne recalcule aucun signal : la règle reste celle du suivi.
Ce que le bot ajoute au suivi : les coûts réels d'exécution (demi-écart du carnet Hyperliquid, frais preneur 4,5 pb du barème de base), le FINANCEMENT réel
des perpétuels (payé par les acheteurs, reçu par les vendeurs), la taille minimale d'ordre, et les cryptos de la liste qui n'existent pas sur Hyperliquid.

Hypothèses et limites (écrites avant le premier passage) :
  - capital alloué 200 $ en garantie ; exposition brute = 1,0 x le capital (les poids de la décision somment à ±1 en valeur absolue) ;
  - cryptos de la liste sans perpétuel actif sur Hyperliquid (au 2026-12-06 : MANA, GRT, VET, EOS, THETA, FTM) : leur poids n'est PAS exécuté et reste en espèces.
    La neutralité en bêta est alors rompue pour ce rééquilibrage ; on l'écrit au journal (poids non exécuté) ;
  - ordre minimal supposé 10 $ (à vérifier) : une variation inférieure n'est pas exécutée ;
  - remplissage au meilleur prix du carnet (achat à l'offre, vente à la demande), pas de liquidation simulée (exposition brute 1x : non pertinente) ;
  - arrêt à -25 % du montant alloué : fermeture de tout et fichier STOP.
Ceci est un essai de mécanique : il ne compte pas pour la règle de décision (signals/REGLE_DECISION.md).
"""
from __future__ import annotations

import json
import time
from dataclasses import dataclass, field
from pathlib import Path

import pandas as pd

INFO = "https://api.hyperliquid.xyz/info"
DIR = Path("forward/bab_bot")
DECISIONS = Path("forward/bab/decisions.csv")
TAKER_FEE = 0.00045                       # barème de base, API userFees, 2026-12-06
MIN_ORDER_USD = 10.0                      # à vérifier sur la plateforme
STOP_LOSS = 0.25
GROSS = 1.0


@dataclass
class Market:
    ts_ms: int
    mid: dict                             # nom Hyperliquid -> prix moyen
    bid: dict
    ask: dict
    funding: dict                         # nom Hyperliquid -> [(t_ms, taux horaire)] (depuis le dernier passage)
    names: dict                           # crypto de la liste -> nom Hyperliquid (absent = non négociable)


@dataclass
class State:
    allotted: float
    cash: float
    pos: dict = field(default_factory=dict)       # nom -> {"sz": taille signée (+ acheteur), "entry": prix moyen}
    funding_received: float = 0.0                 # signé : positif = reçu
    fees_paid: float = 0.0
    last_ts_ms: int = 0
    last_rebal: str = ""
    stopped: bool = False

    def to_json(self):
        return json.dumps(self.__dict__, indent=1)

    @staticmethod
    def from_json(s):
        return State(**json.loads(s))


# ---------------------------------------------------------------- logique pure (testée)

def equity(st: State, mk: Market):
    return st.cash + sum(p["sz"] * (mk.mid[n] - p["entry"]) for n, p in st.pos.items())


def gross_net(st: State, mk: Market):
    v = [p["sz"] * mk.mid[n] for n, p in st.pos.items()]
    return sum(abs(x) for x in v), sum(v)


def accrue_funding(st: State, mk: Market):
    if st.last_ts_ms:
        for n, p in st.pos.items():
            for t, r in mk.funding.get(n, []):
                if t > st.last_ts_ms:
                    amt = -p["sz"] * mk.mid[n] * r             # acheteur paie quand le taux est positif, vendeur reçoit
                    st.funding_received += amt
                    st.cash += amt
    st.last_ts_ms = mk.ts_ms


def latest_decision(path: Path = DECISIONS):
    """(date texte, {crypto: poids}) de la dernière décision gelée du suivi BAB-01 ; None si absente."""
    if not path.exists():
        return None
    d = pd.read_csv(path)
    if not len(d):
        return None
    last = d[d.date == d.date.max()]
    return str(last.date.iloc[0])[:10], {r.coin: float(r.weight) for r in last.itertuples() if r.coin != "_FLAT"}


def trade(st: State, name: str, dsz: float, mk: Market):
    """Exécute dsz (signé) au carnet ; réalise le gain sur la partie réduite ; renvoie le coût des frais."""
    px = mk.ask[name] if dsz > 0 else mk.bid[name]
    fee = abs(dsz) * px * TAKER_FEE
    p = st.pos.get(name, {"sz": 0.0, "entry": px})
    sz, entry = p["sz"], p["entry"]
    if sz == 0 or (sz > 0) == (dsz > 0):                           # on augmente
        new = sz + dsz
        entry = (entry * abs(sz) + px * abs(dsz)) / abs(new)
    else:                                                          # on réduit (voire on retourne)
        closed = min(abs(dsz), abs(sz))
        st.cash += (px - entry) * closed * (1 if sz > 0 else -1)
        new = sz + dsz
        entry = px if (new != 0 and (new > 0) != (sz > 0)) else entry
    st.cash -= fee
    st.fees_paid += fee
    if abs(new) < 1e-12:
        st.pos.pop(name, None)
    else:
        st.pos[name] = {"sz": new, "entry": entry}
    return fee


def rebalance(st: State, weights: dict, mk: Market):
    """Amène les positions vers poids x capital. Renvoie (journal, poids non exécuté)."""
    log, skipped = [], 0.0
    target = {}
    for coin, w in weights.items():
        n = mk.names.get(coin)
        if n is None or n not in mk.mid:
            skipped += abs(w)
            log.append(f"{coin} {w:+.1%} non négociable sur Hyperliquid : reste en espèces")
        else:
            target[n] = w * st.allotted * GROSS / mk.mid[n]
    for n in set(target) | set(st.pos):
        cur = st.pos.get(n, {"sz": 0.0})["sz"]
        d = target.get(n, 0.0) - cur
        if abs(d) * mk.mid[n] < 1e-9:
            continue
        closing = n not in target
        if abs(d) * mk.mid[n] < MIN_ORDER_USD and not closing:
            log.append(f"{n} : écart {d * mk.mid[n]:+.2f} $ sous le minimum d'ordre, non exécuté")
            continue
        fee = trade(st, n, d, mk)
        log.append(f"{n} {'achat' if d > 0 else 'vente'} {abs(d) * mk.mid[n]:.2f} $ (frais {fee:.3f} $)")
    return log, skipped


def tick(mk: Market, st: State, decision, directory: Path = DIR):
    directory.mkdir(parents=True, exist_ok=True)
    if (directory / "STOP").exists():
        st.stopped = True
    log, skipped = [], 0.0
    accrue_funding(st, mk)
    if not st.stopped:
        if st.pos and equity(st, mk) < st.allotted * (1 - STOP_LOSS):
            log, _ = rebalance(st, {}, mk)
            log.append("STOP : perte de 25 % atteinte, tout est fermé")
            st.stopped = True
        elif decision and decision[0] > st.last_rebal:
            log, skipped = rebalance(st, decision[1], mk)
            st.last_rebal = decision[0]
            log.insert(0, f"rééquilibrage selon la décision du {decision[0]}")
    if st.stopped:
        (directory / "STOP").write_text("arrêt automatique ou manuel ; supprimer ce fichier pour relancer\n")
    g, net = gross_net(st, mk)
    eq = equity(st, mk)
    j = directory / "journal.csv"
    if not j.exists():
        j.write_text("ts_ms,valeur,financement_recu,frais_payes,positions,brut,net,poids_non_execute,actions\n")
    with j.open("a") as f:
        f.write(f"{mk.ts_ms},{eq:.4f},{st.funding_received:.4f},{st.fees_paid:.4f},{len(st.pos)},{g:.2f},{net:.2f},{skipped:.3f},{';'.join(log).replace(',', ' ')}\n")
    (directory / "state.json").write_text(st.to_json())
    return log, eq, skipped


# ---------------------------------------------------------------- données publiques (lecture seule)

def _post(body, url=INFO):
    import urllib.error
    import urllib.request
    for k in range(6):                                        # 429 (trop de requêtes) : on attend et on réessaie
        try:
            req = urllib.request.Request(url, data=json.dumps(body).encode(), headers={"Content-Type": "application/json"})
            with urllib.request.urlopen(req, timeout=30) as r:
                return json.loads(r.read())
        except urllib.error.HTTPError as e:
            if e.code != 429 or k == 5:
                raise
            time.sleep(2 ** (k + 1))


def fetch_market(coins, since_ms: int, held=()) -> Market:
    now = int(time.time() * 1000)
    uni = {u["name"]: u for u in _post({"type": "meta"})["universe"]}
    names = {}
    for c in coins:
        for cand in (c, "k" + c):
            if cand in uni and not uni[cand].get("isDelisted"):
                names[c] = cand
                break
    mids = _post({"type": "allMids"})
    mid, bid, ask = {}, {}, {}
    for c, n in names.items():
        lv = _post({"type": "l2Book", "coin": n})["levels"]
        if lv[0] and lv[1] and n in mids:
            bid[n], ask[n], mid[n] = float(lv[0][0]["px"]), float(lv[1][0]["px"]), float(mids[n])
    names = {c: n for c, n in names.items() if n in mid}
    fund = {}
    for n in held:
        rows, t0 = [], since_ms + 1
        while since_ms:
            ch = _post({"type": "fundingHistory", "coin": n, "startTime": t0})
            if not ch:
                break
            rows += [(int(x["time"]), float(x["fundingRate"])) for x in ch]
            if len(ch) < 500:
                break
            t0 = rows[-1][0] + 1
        fund[n] = rows
    return Market(now, mid, bid, ask, fund, names)


def run(allotted: float = 200.0, directory: Path = DIR, decisions: Path = DECISIONS):
    sp = directory / "state.json"
    st = State.from_json(sp.read_text()) if sp.exists() else State(allotted=allotted, cash=allotted)
    from . import signal_lab as sl
    mk = fetch_market(list(sl.COINS), st.last_ts_ms, held=list(st.pos))
    log, eq, skipped = tick(mk, st, latest_decision(decisions), directory)
    g, net = gross_net(st, mk)
    print(f"bot BAB-01 (simulation) · valeur {eq:.2f} $ · financement {st.funding_received:+.4f} $ · frais {st.fees_paid:.3f} $ · "
          f"{len(st.pos)} positions · brut {g:.0f} $ · net {net:+.0f} $ · poids non exécuté {skipped:.1%}")
    for line in log:
        print(" -", line)
    return 0
