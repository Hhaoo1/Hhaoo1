"""BOT DE SUIVI DE TENDANCE EN SIMULATION UNIQUEMENT (aucun ordre, aucune clé, aucun compte). Règle : signals/carte_trenddemo.md (gelée avant le premier passage).
Réutilise l'exécution papier de bab_bot (carnet réel, frais preneur, financement réel). Ceci est une démo d'observation, hors règle de décision."""
from __future__ import annotations

import json
import time
from dataclasses import dataclass, field
from pathlib import Path

import pandas as pd

from . import bab_bot as bb

UNIVERSE = ["BTC", "ETH", "SOL", "BNB", "XRP", "DOGE", "AVAX", "LINK"]
ENTRY_N, EXIT_N, ATR_N = 55, 20, 20
STOP_ATR = 2.0
RISK = 0.01
MAX_RISK = 0.06
MAX_NOTIONAL = 0.5
MAX_GROSS = 2.0
STOP_LOSS = 0.25
DIR = Path("forward/trend_bot")
DAY_MS = 86_400_000


@dataclass
class TState(bb.State):
    meta: dict = field(default_factory=dict)         # nom -> {"stop": prix, "risk": $ risqués au départ}
    last_candle: int = 0
    bench0: dict = field(default_factory=dict)       # nom -> prix de départ du panier « acheter et garder »

    @staticmethod
    def from_json(s):
        return TState(**json.loads(s))


# ---------------------------------------------------------------- logique pure (testée)

def signals(c: pd.DataFrame) -> dict | None:
    """c : bougies JOURNALIÈRES TERMINÉES (colonnes h, l, c), la dernière = celle qui vient de se fermer. None si historique insuffisant."""
    if len(c) < ENTRY_N + 1:
        return None
    prev = c.iloc[:-1]
    last = c.iloc[-1]
    pc = c["c"].shift(1)
    tr = pd.concat([c["h"] - c["l"], (c["h"] - pc).abs(), (c["l"] - pc).abs()], axis=1).max(axis=1)
    atr = float(tr.tail(ATR_N).mean())
    hi, lo = float(prev["h"].tail(ENTRY_N).max()), float(prev["l"].tail(ENTRY_N).min())
    hi_x, lo_x = float(prev["h"].tail(EXIT_N).max()), float(prev["l"].tail(EXIT_N).min())
    cl = float(last["c"])
    return dict(entry=1 if cl > hi else (-1 if cl < lo else 0), exit_long=cl < lo_x, exit_short=cl > hi_x, atr=atr, close=cl)


def stop_hit(side: int, stop: float, new: pd.DataFrame) -> bool:
    """Le plus bas (long) / plus haut (short) des bougies terminées depuis le dernier passage a-t-il touché l'arrêt ?"""
    if not len(new):
        return False
    return float(new["l"].min()) <= stop if side > 0 else float(new["h"].max()) >= stop


def size_entry(eq: float, px: float, atr: float, open_risk: float, gross: float) -> tuple[float, float]:
    """(unités, $ risqués) ; (0, 0) si l'entrée est refusée par un plafond ou le minimum d'ordre."""
    if atr <= 0 or eq <= 0:
        return 0.0, 0.0
    units = min(RISK * eq / (STOP_ATR * atr), MAX_NOTIONAL * eq / px)
    risk = units * STOP_ATR * atr
    if units * px < bb.MIN_ORDER_USD or open_risk + risk > MAX_RISK * eq + 1e-9 or gross + units * px > MAX_GROSS * eq:
        return 0.0, 0.0
    return units, risk


def tick(mk: bb.Market, st: TState, candles: dict, directory: Path = DIR):
    """candles : nom Hyperliquid -> DataFrame (t, h, l, c) de bougies terminées. Un seul traitement par nouvelle bougie journalière."""
    directory.mkdir(parents=True, exist_ok=True)
    if (directory / "STOP").exists():
        st.stopped = True
    log = []
    bb.accrue_funding(st, mk)
    if not st.bench0:
        st.bench0 = {n: mk.mid[n] for n in mk.mid}
    if not st.stopped and st.pos and bb.equity(st, mk) < st.allotted * (1 - STOP_LOSS):
        for n in list(st.pos):
            bb.trade(st, n, -st.pos[n]["sz"], mk)
        st.meta.clear()
        log.append("STOP : perte de 25 % atteinte, tout est fermé")
        st.stopped = True
    ref = max((int(c["t"].iloc[-1]) for c in candles.values() if len(c)), default=0)
    if not st.stopped and ref > st.last_candle:
        first_run = st.last_candle == 0
        # 1) sorties et arrêts
        for n in list(st.pos):
            c = candles.get(n)
            if c is None or not len(c) or n not in mk.mid:
                continue
            side = 1 if st.pos[n]["sz"] > 0 else -1
            sg = signals(c)
            new = c[c["t"] > st.last_candle] if not first_run else c.tail(1)
            why = None
            if n in st.meta and stop_hit(side, st.meta[n]["stop"], new):
                why = "arrêt de perte touché"
            elif sg and ((side > 0 and sg["exit_long"]) or (side < 0 and sg["exit_short"])):
                why = "sortie de canal 20 jours"
            if why:
                fee = bb.trade(st, n, -st.pos[n]["sz"], mk)
                st.meta.pop(n, None)
                log.append(f"{n} fermé ({why}), frais {fee:.3f} $")
        # 2) entrées
        for n, c in candles.items():
            if n in st.pos or n not in mk.mid or not len(c):
                continue
            sg = signals(c)
            if not sg or sg["entry"] == 0 or int(c["t"].iloc[-1]) <= st.last_candle:
                continue
            eq = bb.equity(st, mk)
            gross, _ = bb.gross_net(st, mk)
            open_risk = sum(m["risk"] for m in st.meta.values())
            px = mk.ask[n] if sg["entry"] > 0 else mk.bid[n]
            units, risk = size_entry(eq, px, sg["atr"], open_risk, gross)
            if units <= 0:
                log.append(f"{n} signal {'long' if sg['entry'] > 0 else 'short'} refusé (plafond de risque ou taille minimale)")
                continue
            fee = bb.trade(st, n, sg["entry"] * units, mk)
            st.meta[n] = {"stop": px - sg["entry"] * STOP_ATR * sg["atr"], "risk": risk}
            log.append(f"{n} {'long' if sg['entry'] > 0 else 'short'} {units * px:.2f} $, arrêt {st.meta[n]['stop']:.4g}, risque {risk:.2f} $ (frais {fee:.3f} $)")
        st.last_candle = ref
    if st.stopped:
        (directory / "STOP").write_text("arrêt automatique ou manuel ; supprimer ce fichier pour relancer\n")
    g, net = bb.gross_net(st, mk)
    eq = bb.equity(st, mk)
    bench = sum(mk.mid[n] / st.bench0[n] for n in mk.mid if n in st.bench0) / max(1, sum(1 for n in mk.mid if n in st.bench0))
    j = directory / "journal.csv"
    if not j.exists():
        j.write_text("ts_ms,valeur,financement_recu,frais_payes,positions,brut,net,panier_acheter_garder,actions\n")
    with j.open("a") as f:
        f.write(f"{mk.ts_ms},{eq:.4f},{st.funding_received:.4f},{st.fees_paid:.4f},{len(st.pos)},{g:.2f},{net:.2f},{bench:.4f},{';'.join(log).replace(',', ' ')}\n")
    (directory / "state.json").write_text(st.to_json())
    return log, eq, bench


# ---------------------------------------------------------------- données publiques (lecture seule)

def fetch_candles(names, now_ms: int, days: int = 120) -> dict:
    out = {}
    for n in names:
        rows = bb._post({"type": "candleSnapshot", "req": {"coin": n, "interval": "1d", "startTime": now_ms - days * DAY_MS, "endTime": now_ms}})
        df = pd.DataFrame([{"t": int(r["t"]), "T": int(r["T"]), "h": float(r["h"]), "l": float(r["l"]), "c": float(r["c"])} for r in rows])
        if len(df):
            out[n] = df[df["T"] < now_ms].reset_index(drop=True)          # on ne garde que les bougies TERMINÉES
    return out


def run(allotted: float = 200.0, directory: Path = DIR):
    sp = directory / "state.json"
    st = TState.from_json(sp.read_text()) if sp.exists() else TState(allotted=allotted, cash=allotted)
    mk = bb.fetch_market(UNIVERSE, st.last_ts_ms, held=list(st.pos))
    candles = fetch_candles(list(mk.names.values()), mk.ts_ms)
    log, eq, bench = tick(mk, st, candles, directory)
    g, net = bb.gross_net(st, mk)
    print(f"bot tendance (simulation) · valeur {eq:.2f} $ · panier acheter-garder {bench:.3f} · financement {st.funding_received:+.4f} $ · "
          f"frais {st.fees_paid:.3f} $ · {len(st.pos)} positions · brut {g:.0f} $")
    for line in log:
        print(" -", line)
    return 0
