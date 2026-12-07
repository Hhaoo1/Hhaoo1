"""BOT DE PORTAGE (cash-and-carry) sur UNE plateforme (Hyperliquid) : MODE TEST UNIQUEMENT.

Ce que fait le bot : acheter du BTC et de l'ETH au comptant (UBTC, UETH), vendre le même montant en perpétuel, encaisser le financement.
Il suit signals/PROCESSUS_PORTAGE.md : levier 1x (marge 100 % du perpétuel), 50 % BTC / 50 % ETH, pas de levier ajouté.

SÉCURITÉS (dans le code, pas dans une promesse) :
  - modes possibles : "dry" (défaut : AUCUN ordre, journal local seulement, données publiques en lecture) et "testnet" (réseau de DÉMO d'Hyperliquid).
    Il n'existe AUCUN mode « réel » : l'adresse du réseau réel n'est pas écrite dans le code d'ordres, et la démo vérifie que l'adresse contient « testnet ».
  - aucune fonction de retrait ni de transfert n'existe dans ce fichier ; seuls des ordres IOC sur BTC/ETH (comptant et perpétuel) sont possibles.
  - le mode testnet exige HL_ACCOUNT et HL_API_SECRET (clé d'un portefeuille agent de DÉMO, jamais une clé de compte réel) ET l'option --confirm-testnet.
  - arrêt automatique : perte de 25 % du montant alloué -> fermeture des deux jambes puis arrêt (fichier STOP).

STATUT : écrit le 2026-12-06 à la demande de l'utilisateur. signals/REGLE_DECISION.md dit « aucune démo avant le verdict » (au plus tôt 2027-04-04).
Ce bot n'est branché sur AUCUNE tâche planifiée. Le lancer en testnet avant la règle est une décision de l'utilisateur, pas du code.
L'adaptateur testnet (HLTestnetBroker) n'a PAS été exécuté ici (réseau testnet non autorisé, pas de clé) : seule la partie logique et le mode papier sont testés.
"""
from __future__ import annotations

import json
import os
import time
from dataclasses import dataclass, field
from pathlib import Path

MAINNET_INFO = "https://api.hyperliquid.xyz/info"            # lecture publique seulement (prix, financement)
TESTNET_BASE = "https://api.hyperliquid-testnet.xyz"
COINS = ("BTC", "ETH")
SPOT_TOKEN = {"BTC": "UBTC", "ETH": "UETH"}
SPOT_FEE, PERP_FEE = 0.0007, 0.00045                           # preneur, niveau de base (API userFees, 2026-12-06)
SLIPPAGE = 0.0001
FEE_RESERVE = 0.003                                           # réserve pour frais d'entrée + glissement (0,3 % du notionnel)
MARGIN = 1.0                                                   # marge = 100 % du notionnel du perpétuel
STOP_LOSS = 0.25
DRIFT_MAX = 0.05
MARGIN_MIN_RATIO = 0.5
EXIT_NEG_DAYS = 14
ENTRY_MIN_ANNUAL = 0.0023                                      # frais aller-retour amortis sur 1 an (PROCESSUS_PORTAGE, étape 1)
DIR = Path("forward/carry_bot")


@dataclass
class Market:
    ts_ms: int
    spot_px: dict                                              # coin -> prix comptant
    perp_px: dict                                              # coin -> prix perpétuel
    funding: dict                                              # coin -> liste [(t_ms, taux horaire)] triée, ~21 jours


@dataclass
class Leg:
    spot_sz: float
    perp_sz: float                                             # taille vendue (positive)
    perp_entry: float
    margin: float                                              # dollars bloqués pour ce perpétuel


@dataclass
class State:
    allotted: float
    legs: dict = field(default_factory=dict)                   # coin -> Leg
    funding_received: float = 0.0
    fees_paid: float = 0.0
    cash: float = 0.0
    last_ts_ms: int = 0
    stopped: bool = False

    def to_json(self):
        d = dict(self.__dict__)
        d["legs"] = {k: v.__dict__ for k, v in self.legs.items()}
        return json.dumps(d, indent=1)

    @staticmethod
    def from_json(s):
        d = json.loads(s)
        d["legs"] = {k: Leg(**v) for k, v in d["legs"].items()}
        return State(**d)


# ---------------------------------------------------------------- logique pure (testée)

def annual_funding(rates, hours):
    r = [x for _, x in rates][-hours:]
    return sum(r) / len(r) * 8760 if r else 0.0


def negative_streak_days(rates, window_days=7, need_days=EXIT_NEG_DAYS):
    """Vrai si la moyenne glissante de 7 j du financement est < 0 à la fin de chacun des `need_days` derniers jours."""
    v = [x for _, x in rates]
    need = window_days * 24 + (need_days - 1) * 24
    if len(v) < need:
        return False
    for k in range(need_days):
        end = len(v) - k * 24
        w = v[end - window_days * 24:end]
        if sum(w) / len(w) >= 0:
            return False
    return True


def leg_value(leg: Leg, mkt: Market, coin):
    spot = leg.spot_sz * mkt.spot_px[coin]
    perp_pnl = leg.perp_sz * (leg.perp_entry - mkt.perp_px[coin])
    return spot, leg.margin + perp_pnl


def margin_ratio(leg: Leg, mkt: Market, coin):
    _, eq = leg_value(leg, mkt, coin)
    return eq / (leg.perp_sz * mkt.perp_px[coin])


def target_sizes(allotted, mkt: Market, margin=MARGIN):
    per_coin = allotted / len(COINS)
    notional = per_coin / (1 + margin + FEE_RESERVE)            # 200 $ -> ~50 $ par jambe comptant et ~50 $ de perpétuel par actif ; une réserve couvre frais et glissement
    return {c: (notional / mkt.spot_px[c], notional / mkt.perp_px[c], notional * margin) for c in COINS}


def equity(st: State, mkt: Market):
    tot = st.cash
    for c, leg in st.legs.items():
        s, p = leg_value(leg, mkt, c)
        tot += s + p
    return tot


def decide(st: State, mkt: Market):
    """Renvoie une liste d'actions : ('open', coin) | ('close', coin, raison) | ('adjust', coin) | ('stop', raison)."""
    acts = []
    if st.stopped:
        return acts
    if st.legs and equity(st, mkt) < st.allotted * (1 - STOP_LOSS):
        return [("close", c, "perte de 25 % atteinte") for c in st.legs] + [("stop", "perte de 25 % atteinte")]
    for c in COINS:
        rates = mkt.funding.get(c, [])
        if c in st.legs:
            leg = st.legs[c]
            if negative_streak_days(rates):
                acts.append(("close", c, "financement 7 j négatif depuis 14 jours"))
            elif margin_ratio(leg, mkt, c) < MARGIN_MIN_RATIO:
                acts.append(("close", c, "marge restante < 50 %"))
            else:
                s, _ = leg_value(leg, mkt, c)
                if abs(s - leg.perp_sz * mkt.perp_px[c]) / s > DRIFT_MAX:
                    acts.append(("adjust", c))
        else:
            if annual_funding(rates, 24 * 30) > ENTRY_MIN_ANNUAL and annual_funding(rates, 24 * 7) > 0:
                acts.append(("open", c))
    return acts


def accrue_funding(st: State, mkt: Market):
    """Ajoute le financement horaire reçu depuis le dernier passage (vendeur reçoit quand le taux est positif)."""
    if st.last_ts_ms:
        for c, leg in st.legs.items():
            for t, r in mkt.funding.get(c, []):
                if t > st.last_ts_ms:
                    amt = leg.perp_sz * mkt.perp_px[c] * r
                    st.funding_received += amt
                    leg.margin += amt
    st.last_ts_ms = mkt.ts_ms


# ---------------------------------------------------------------- courtiers

class PaperBroker:
    """Simule les ordres : remplissage au prix du marché, frais preneur du barème de base, 1 pb de glissement. Aucun réseau."""

    def execute(self, st: State, acts, mkt: Market):
        log = []
        sizes = target_sizes(st.allotted, mkt)
        for a in acts:
            kind, c = a[0], a[1] if len(a) > 1 else None
            if kind == "open":
                s_sz, p_sz, mg = sizes[c]
                spx, ppx = mkt.spot_px[c] * (1 + SLIPPAGE), mkt.perp_px[c] * (1 - SLIPPAGE)
                fee = s_sz * spx * SPOT_FEE + p_sz * ppx * PERP_FEE
                cost = s_sz * spx + mg + fee
                if cost > st.cash:
                    log.append(f"open {c} refusé : fonds insuffisants ({st.cash:.2f} $)")
                    continue
                st.cash -= cost
                st.fees_paid += fee
                st.legs[c] = Leg(s_sz, p_sz, ppx, mg)
                log.append(f"open {c} : comptant {s_sz:.6f} @ {spx:.2f}, perpétuel vendu {p_sz:.6f} @ {ppx:.2f}, marge {mg:.2f} $, frais {fee:.3f} $")
            elif kind == "close":
                leg = st.legs.pop(c)
                spx, ppx = mkt.spot_px[c] * (1 - SLIPPAGE), mkt.perp_px[c] * (1 + SLIPPAGE)
                fee = leg.spot_sz * spx * SPOT_FEE + leg.perp_sz * ppx * PERP_FEE
                st.cash += leg.spot_sz * spx + leg.margin + leg.perp_sz * (leg.perp_entry - ppx) - fee
                st.fees_paid += fee
                log.append(f"close {c} ({a[2]}) : frais {fee:.3f} $")
            elif kind == "adjust":
                leg = st.legs[c]
                target = leg.spot_sz * mkt.spot_px[c] / mkt.perp_px[c]
                d = target - leg.perp_sz
                fee = abs(d) * mkt.perp_px[c] * PERP_FEE
                st.cash -= fee
                st.fees_paid += fee
                if d > 0:                                       # on vend plus de perpétuel : prix d'entrée moyen
                    leg.perp_entry = (leg.perp_entry * leg.perp_sz + mkt.perp_px[c] * d) / (leg.perp_sz + d)
                leg.perp_sz = target
                log.append(f"adjust {c} : perpétuel ramené à {target:.6f}")
            elif kind == "stop":
                st.stopped = True
                log.append(f"STOP : {a[1]}")
        return log


class HLTestnetBroker:
    """Ordres sur le réseau de DÉMO d'Hyperliquid via le SDK officiel (pip install hyperliquid-python-sdk).
    NON TESTÉ ICI. Uniquement testnet, uniquement des ordres IOC ; aucune fonction de retrait ou de transfert."""

    def __init__(self):
        acct, secret = os.environ.get("HL_ACCOUNT"), os.environ.get("HL_API_SECRET")
        if not acct or not secret:
            raise SystemExit("HL_ACCOUNT et HL_API_SECRET (clé de portefeuille agent de DÉMO) sont requis.")
        from eth_account import Account                              # import tardif : absent en mode dry
        from hyperliquid.exchange import Exchange
        from hyperliquid.info import Info
        assert "testnet" in TESTNET_BASE
        self.info = Info(TESTNET_BASE, skip_ws=True)
        self.ex = Exchange(Account.from_key(secret), TESTNET_BASE, account_address=acct)
        self.pairs = {}
        sm = self.info.spot_meta()
        tok = {t["index"]: t["name"] for t in sm["tokens"]}
        for u in sm["universe"]:
            b, q = u["tokens"]
            self.pairs[(tok[b], tok[q])] = u["name"]
        self.perp_dec = {u["name"]: u["szDecimals"] for u in self.info.meta()["universe"]}

    def _order(self, name, buy, sz, px, dec):
        px = float(f"{px * (1.005 if buy else 0.995):.5g}")
        return self.ex.order(name, buy, round(sz, dec), px, {"limit": {"tif": "Ioc"}})

    def execute(self, st: State, acts, mkt: Market):
        log = []
        sizes = target_sizes(st.allotted, mkt)
        for a in acts:
            kind, c = a[0], a[1] if len(a) > 1 else None
            if kind == "stop":
                st.stopped = True
                log.append(f"STOP : {a[1]}")
                continue
            pair = self.pairs.get((SPOT_TOKEN[c], "USDC"))
            if pair is None:
                log.append(f"{kind} {c} impossible : paire comptant {SPOT_TOKEN[c]}/USDC absente du testnet")
                continue
            dec = self.perp_dec[c]
            if kind == "open":
                s_sz, p_sz, mg = sizes[c]
                r1 = self._order(pair, True, s_sz, mkt.spot_px[c], dec)
                r2 = self._order(c, False, p_sz, mkt.perp_px[c], dec)
                st.legs[c] = Leg(round(s_sz, dec), round(p_sz, dec), mkt.perp_px[c], mg)
                st.cash -= s_sz * mkt.spot_px[c] + mg                  # estimation : la valeur réelle est à lire sur le compte de démo
                log.append(f"open {c} : {r1} | {r2}")
            elif kind == "close":
                leg = st.legs.pop(c)
                st.cash += leg.spot_sz * mkt.spot_px[c] + leg.margin + leg.perp_sz * (leg.perp_entry - mkt.perp_px[c])
                r1 = self._order(pair, False, leg.spot_sz, mkt.spot_px[c], dec)
                r2 = self._order(c, True, leg.perp_sz, mkt.perp_px[c], dec)
                log.append(f"close {c} ({a[2]}) : {r1} | {r2}")
            elif kind == "adjust":
                log.append(f"adjust {c} : à faire à la main sur testnet (non automatisé)")
        return log


# ---------------------------------------------------------------- données publiques

def _post(url, body):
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


def fetch_market(info_url=MAINNET_INFO, days=21) -> Market:
    now = int(time.time() * 1000)
    sm = _post(info_url, {"type": "spotMeta"})
    tok = {t["index"]: t["name"] for t in sm["tokens"]}
    pair = {}
    for u in sm["universe"]:
        b, q = u["tokens"]
        if tok[q] == "USDC":
            pair[tok[b]] = u["name"]
    mids = _post(info_url, {"type": "allMids"})
    spot, perp, fund = {}, {}, {}
    for c in COINS:
        bk = _post(info_url, {"type": "l2Book", "coin": pair[SPOT_TOKEN[c]]})["levels"]
        spot[c] = (float(bk[0][0]["px"]) + float(bk[1][0]["px"])) / 2
        perp[c] = float(mids[c])
        rows, t0 = [], now - days * 86400000
        while True:
            chunk = _post(info_url, {"type": "fundingHistory", "coin": c, "startTime": t0})
            if not chunk:
                break
            rows += [(int(x["time"]), float(x["fundingRate"])) for x in chunk]
            if len(chunk) < 500:
                break
            t0 = rows[-1][0] + 1
        fund[c] = rows
    return Market(now, spot, perp, fund)


# ---------------------------------------------------------------- un passage

def tick(mkt: Market, st: State, broker, directory: Path = DIR):
    directory.mkdir(parents=True, exist_ok=True)
    if (directory / "STOP").exists():
        st.stopped = True
    accrue_funding(st, mkt)
    acts = decide(st, mkt)
    log = broker.execute(st, acts, mkt)
    if st.stopped:
        (directory / "STOP").write_text("arrêt automatique ou manuel ; supprimer ce fichier pour relancer\n")
    eq = equity(st, mkt)
    row = f"{mkt.ts_ms},{eq:.4f},{st.funding_received:.4f},{st.fees_paid:.4f},{len(st.legs)},{';'.join(log).replace(',', ' ')}\n"
    j = directory / "journal.csv"
    if not j.exists():
        j.write_text("ts_ms,valeur,financement_recu,frais_payes,jambes,actions\n")
    with j.open("a") as f:
        f.write(row)
    (directory / "state.json").write_text(st.to_json())
    return acts, log, eq


def run(mode="dry", allotted=200.0, confirm_testnet=False, directory: Path = DIR):
    if mode not in ("dry", "testnet"):
        raise SystemExit("mode inconnu : seuls 'dry' et 'testnet' existent (pas de mode réel).")
    sp = directory / "state.json"
    st = State.from_json(sp.read_text()) if sp.exists() else State(allotted=allotted, cash=allotted)
    if mode == "testnet":
        if not confirm_testnet:
            raise SystemExit("Le mode testnet exige --confirm-testnet (et la règle de décision doit vous l'autoriser).")
        broker, url = HLTestnetBroker(), TESTNET_BASE + "/info"
    else:
        broker, url = PaperBroker(), MAINNET_INFO
    acts, log, eq = tick(fetch_market(url), st, broker, directory)
    print(f"mode {mode} · valeur {eq:.2f} $ · financement reçu {st.funding_received:.4f} $ · frais {st.fees_paid:.3f} $ · jambes ouvertes {list(st.legs)}")
    for line in log:
        print(" -", line)
    if not acts:
        print(" - aucune action")
    return 0
