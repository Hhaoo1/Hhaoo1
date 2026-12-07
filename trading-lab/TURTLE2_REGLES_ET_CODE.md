# TURTLE-02 : toutes les règles et tout le code (simulation seulement, aucun ordre, aucune clé)

## Règles

Voir `signals/carte_turtle2.md` (texte figé avant le test). Résumé : 8 perpétuels Hyperliquid (BTC ETH SOL BNB XRP DOGE AVAX LINK), une décision par jour sur la dernière bougie journalière terminée ; long si clôture > plus haut des 55 jours précédents ET > moyenne 200 jours ; short si clôture < plus bas des 55 jours ET < moyenne 200 jours ; sortie sur arrêt initial 3 x ATR(20), arrêt suivi 3 x ATR depuis le meilleur cours de clôture, ou canal 20 jours opposé ; risque 1 % du compte par position (0,5 % si le compte est ≥ 15 % sous son plus haut, 0,25 % si ≥ 30 %) ; position ≤ 50 % du compte ; risque total ≤ 6 % ; exposition brute ≤ 2 x ; au plus 3 positions du même côté ; ordre minimal 10 $ ; frais preneur 4,5 pb ; financement réel ; arrêt général à -25 % du capital (fichier STOP).

## 1. Constantes
```python
# turtle2.py
SMA_N, TRAIL_ATR, STOP_ATR = 200, 3.0, 3.0
DD_STEPS = ((0.30, 0.0025), (0.15, 0.005))
BASE_RISK, MAX_PER_SIDE = 0.01, 3
DESIGN = ("2015-06-01", "2018-12-31")
FINAL = ("2024-01-01", None)
# trend_bot.py
UNIVERSE = ["BTC", "ETH", "SOL", "BNB", "XRP", "DOGE", "AVAX", "LINK"]
ENTRY_N, EXIT_N, ATR_N = 55, 20, 20
STOP_ATR = 2.0
RISK = 0.01
MAX_RISK = 0.06
MAX_NOTIONAL = 0.5
MAX_GROSS = 2.0
STOP_LOSS = 0.25
# bab_bot.py
TAKER_FEE = 0.00045                       # barème de base, API userFees, 2026-12-06
MIN_ORDER_USD = 10.0                      # à vérifier sur la plateforme
STOP_LOSS = 0.25
```

## 2. Indicateurs et frein de baisse (turtle_hist.py + turtle2.py)
```python
def indicators(df: pd.DataFrame) -> pd.DataFrame:
    """Même définition que trend_bot.signals, calculée pour toutes les dates à la fois."""
    h, l, c = df["h"], df["l"], df["c"]
    pc = c.shift(1)
    tr = pd.concat([h - l, (h - pc).abs(), (l - pc).abs()], axis=1).max(axis=1)
    hi, lo = h.shift(1).rolling(tb.ENTRY_N).max(), l.shift(1).rolling(tb.ENTRY_N).min()
    entry = pd.Series(0, index=df.index)
    entry[c > hi] = 1
    entry[c < lo] = -1
    return pd.DataFrame({"entry": entry.where(hi.notna()), "xl": c < l.shift(1).rolling(tb.EXIT_N).min(), "xs": c > h.shift(1).rolling(tb.EXIT_N).max(),
                         "atr": tr.rolling(tb.ATR_N).mean()})

def indicators(df: pd.DataFrame) -> pd.DataFrame:
    ind = th.indicators(df)
    sma = df["c"].rolling(SMA_N).mean()
    e = ind["entry"].copy()
    e[(e == 1) & ~(df["c"] > sma)] = 0                       # long seulement au-dessus de la moyenne 200 j
    e[(e == -1) & ~(df["c"] < sma)] = 0
    ind["entry"] = e.where(sma.notna())
    return ind


def risk_fraction(dd: float) -> float:
    for lim, r in DD_STEPS:
        if dd >= lim:
            return r
    return BASE_RISK
```

## 3. Taille des positions et plafonds (trend_bot.py)
```python
def size_entry(eq: float, px: float, atr: float, open_risk: float, gross: float) -> tuple[float, float]:
    """(unités, $ risqués) ; (0, 0) si l'entrée est refusée par un plafond ou le minimum d'ordre."""
    if atr <= 0 or eq <= 0:
        return 0.0, 0.0
    units = min(RISK * eq / (STOP_ATR * atr), MAX_NOTIONAL * eq / px)
    risk = units * STOP_ATR * atr
    if units * px < bb.MIN_ORDER_USD or open_risk + risk > MAX_RISK * eq + 1e-9 or gross + units * px > MAX_GROSS * eq:
        return 0.0, 0.0
    return units, risk
```

## 4. Exécution papier : ordres, frais, financement (bab_bot.py)
```python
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
```

## 5. Le bot (turtle2_bot.py, fichier complet)
```python
"""BOT TURTLE-02 EN SIMULATION UNIQUEMENT (aucun ordre, aucune clé, aucun compte). Règle : signals/carte_turtle2.md (gelée, testée : rapport_turtle2_2026-12-07.md).
Exécution papier sur le carnet réel d'Hyperliquid (frais preneur 4,5 pb, financement réel). Suivi en direct : ne remplace aucune condition de REGLE_DECISION.md."""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path

import pandas as pd

from . import bab_bot as bb
from . import trend_bot as tb
from . import turtle2 as t2

DIR = Path("forward/turtle2_bot")
UNIVERSE = tb.UNIVERSE
STOP_LOSS = 0.25                                   # arrêt général : -25 % du capital alloué


@dataclass
class T2State(tb.TState):
    peak: float = 0.0                              # plus haut de valeur du compte (frein de baisse)

    @staticmethod
    def from_json(s):
        return T2State(**json.loads(s))


def decide_entry(ind_last: pd.Series) -> int:
    """Sens d'entrée de la dernière bougie terminée (filtre SMA 200 jours déjà appliqué par turtle2.indicators) ; 0 si rien."""
    e = ind_last["entry"]
    return 0 if pd.isna(e) or pd.isna(ind_last["atr"]) else int(e)


def update_stop(side: int, m: dict, candle) -> bool:
    """Passe UNE bougie terminée sur une position : True si l'arrêt est touché ; sinon fait avancer l'arrêt suivi (jamais reculer)."""
    if (side > 0 and candle["l"] <= m["stop"]) or (side < 0 and candle["h"] >= m["stop"]):
        return True
    m["best"] = max(m["best"], candle["c"]) if side > 0 else min(m["best"], candle["c"])
    trail = m["best"] - side * t2.TRAIL_ATR * m["atr0"]
    m["stop"] = max(m["stop"], trail) if side > 0 else min(m["stop"], trail)
    return False


def tick(mk: bb.Market, st: T2State, candles: dict, directory: Path = DIR):
    directory.mkdir(parents=True, exist_ok=True)
    if (directory / "STOP").exists():
        st.stopped = True
    log = []
    bb.accrue_funding(st, mk)
    if not st.bench0:
        st.bench0 = {n: mk.mid[n] for n in mk.mid}
    eq = bb.equity(st, mk)
    st.peak = max(st.peak or st.allotted, eq)
    if not st.stopped and st.pos and eq < st.allotted * (1 - STOP_LOSS):
        for n in list(st.pos):
            bb.trade(st, n, -st.pos[n]["sz"], mk)
        st.meta.clear()
        log.append("STOP : perte de 25 % atteinte, tout est fermé")
        st.stopped = True
    ref = max((int(c["t"].iloc[-1]) for c in candles.values() if len(c)), default=0)
    if not st.stopped and ref > st.last_candle:
        ind = {n: t2.indicators(c.reset_index(drop=True)) for n, c in candles.items() if len(c) > t2.SMA_N}
        for n in list(st.pos):                                              # 1) arrêts (suivis bougie par bougie) puis sortie de canal 20 jours
            c = candles.get(n)
            if c is None or n not in mk.mid or n not in ind:
                continue
            side = 1 if st.pos[n]["sz"] > 0 else -1
            new = c[c["t"] > st.last_candle] if st.last_candle else c.tail(1)
            why = None
            for _, row in new.iterrows():
                if update_stop(side, st.meta[n], row):
                    why = "arrêt de perte touché"
                    break
            last = ind[n].iloc[-1]
            if not why and ((side > 0 and last["xl"]) or (side < 0 and last["xs"])):
                why = "sortie de canal 20 jours"
            if why:
                fee = bb.trade(st, n, -st.pos[n]["sz"], mk)
                st.meta.pop(n, None)
                log.append(f"{n} fermé ({why}), frais {fee:.3f} $")
        for n, c in candles.items():                                        # 2) entrées sur la dernière bougie terminée
            if n in st.pos or n not in mk.mid or n not in ind or int(c["t"].iloc[-1]) <= st.last_candle:
                continue
            side = decide_entry(ind[n].iloc[-1])
            if side == 0:
                continue
            if sum(1 for p in st.pos.values() if (p["sz"] > 0) == (side > 0)) >= t2.MAX_PER_SIDE:
                log.append(f"{n} signal refusé : déjà {t2.MAX_PER_SIDE} positions de ce côté")
                continue
            eq = bb.equity(st, mk)
            px = mk.ask[n] if side > 0 else mk.bid[n]
            atr = float(ind[n]["atr"].iloc[-1])
            units = min(t2.risk_fraction(1 - eq / st.peak) * eq / (t2.STOP_ATR * atr), tb.MAX_NOTIONAL * eq / px)
            risk = units * t2.STOP_ATR * atr
            gross, _ = bb.gross_net(st, mk)
            open_risk = sum(m["risk"] for m in st.meta.values())
            if units * px < bb.MIN_ORDER_USD or open_risk + risk > tb.MAX_RISK * eq + 1e-9 or gross + units * px > tb.MAX_GROSS * eq:
                log.append(f"{n} signal refusé (plafond de risque ou taille minimale)")
                continue
            fee = bb.trade(st, n, side * units, mk)
            st.meta[n] = {"stop": px - side * t2.STOP_ATR * atr, "risk": risk, "best": px, "atr0": atr}
            log.append(f"{n} {'long' if side > 0 else 'short'} {units * px:.2f} $, arrêt {st.meta[n]['stop']:.4g}, risque {risk:.2f} $ (frais {fee:.3f} $)")
        st.last_candle = ref
    if st.stopped:
        (directory / "STOP").write_text("arrêt automatique ou manuel ; supprimer ce fichier pour relancer\n")
    g, net = bb.gross_net(st, mk)
    eq = bb.equity(st, mk)
    st.peak = max(st.peak, eq)
    bench = sum(mk.mid[n] / st.bench0[n] for n in mk.mid if n in st.bench0) / max(1, sum(1 for n in mk.mid if n in st.bench0))
    j = directory / "journal.csv"
    if not j.exists():
        j.write_text("ts_ms,valeur,financement_recu,frais_payes,positions,brut,net,panier_acheter_garder,actions\n")
    with j.open("a") as f:
        f.write(f"{mk.ts_ms},{eq:.4f},{st.funding_received:.4f},{st.fees_paid:.4f},{len(st.pos)},{g:.2f},{net:.2f},{bench:.4f},{';'.join(log).replace(',', ' ')}\n")
    (directory / "state.json").write_text(st.to_json())
    return log, eq, bench


def fetch_candles(names, now_ms: int, days: int = 320) -> dict:
    out = {}
    for n in names:
        rows = bb._post({"type": "candleSnapshot", "req": {"coin": n, "interval": "1d", "startTime": now_ms - days * tb.DAY_MS, "endTime": now_ms}})
        df = pd.DataFrame([{"t": int(r["t"]), "T": int(r["T"]), "o": float(r["o"]), "h": float(r["h"]), "l": float(r["l"]), "c": float(r["c"])} for r in rows])
        if len(df):
            out[n] = df[df["T"] < now_ms].reset_index(drop=True)             # bougies TERMINÉES seulement
    return out


def run(allotted: float = 200.0, directory: Path = DIR):
    sp = directory / "state.json"
    st = T2State.from_json(sp.read_text()) if sp.exists() else T2State(allotted=allotted, cash=allotted, peak=allotted)
    mk = bb.fetch_market(UNIVERSE, st.last_ts_ms, held=list(st.pos))
    candles = fetch_candles(list(mk.names.values()), mk.ts_ms)
    log, eq, bench = tick(mk, st, candles, directory)
    g, net = bb.gross_net(st, mk)
    print(f"bot TURTLE-02 (simulation) · valeur {eq:.2f} $ · panier acheter-garder {bench:.3f} · financement {st.funding_received:+.4f} $ · "
          f"frais {st.fees_paid:.3f} $ · {len(st.pos)} positions · brut {g:.0f} $")
    for line in log:
        print(" -", line)
    return 0
```
