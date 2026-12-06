"""Suivi futur en ARGENT FICTIF de BAB-01 (parier contre le bêta, neutre en bêta). Aucun ordre, aucune clé, aucun compte.
RÈGLE GELÉE (identique à signal_ideas.BAB, validée conception + examen final le 2026-12-06) : bêta 90 j contre BTC, long 20 % bêtas faibles / short 20 % forts, neutre en bêta,
rééquilibrage tous les 7 jours à partir de la date de départ, 10 pb de frais par unité de rotation, 30 cryptos Binance (liste figée).
Les décisions sont écrites en AJOUT SEULEMENT (decisions.csv) à chaque date de rééquilibrage, calculées avec les seuls prix connus à cette clôture ; le résultat est calculé depuis ce journal.
Sensibilité à l'emprunt de la jambe courte : 0 / 30 / 60 % par an (coût non inclus dans le test historique). Jugement possible après 120 jours."""
from __future__ import annotations

import json
import time
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

from . import signal_lab as sl, signal_ideas as si

DIR = Path("forward/bab")
COST_BPS, REBAL, Q = 10.0, 7, 0.2
BORROWS = (0.0, 0.3, 0.6)
MIN_DAYS_TO_JUDGE = 120
HISTORY_DAYS = 220                         # amorçage : 90 j de bêta + marge


def fetch(sym_base: str, start_ms: int, end_ms: int) -> pd.DataFrame:
    return sl._daily(sym_base + "USDT", start_ms, end_ms)


def update_prices(dirpath: Path = DIR, now: datetime | None = None, fetcher=fetch) -> pd.DataFrame:
    """Clôtures quotidiennes terminées ; ajout seulement des jours manquants. Un fichier prices.csv.gz (dates x cryptos)."""
    now = now or datetime.now(timezone.utc)
    dirpath.mkdir(parents=True, exist_ok=True)
    f = dirpath / "prices.csv.gz"
    old = pd.read_csv(f, index_col=0, parse_dates=True) if f.exists() else pd.DataFrame()
    end = pd.Timestamp(now.date())                                     # minuit UTC d'aujourd'hui : exclut la bougie du jour en cours
    start = (old.index.max() + pd.Timedelta(days=1)) if len(old) else end - pd.Timedelta(days=HISTORY_DAYS)
    if start >= end:
        return old
    cols = {}
    for c in sl.COINS:
        try:
            df = fetcher(c, int(start.timestamp() * 1000), int(end.timestamp() * 1000))
        except Exception:                                              # noqa: BLE001 : une crypto manquante ne bloque pas les autres
            continue
        if len(df):
            cols[c] = df.c[df.index < end]
        time.sleep(0.2)
    new = pd.DataFrame(cols)
    px = pd.concat([old, new]).sort_index()
    px = px[~px.index.duplicated(keep="last")]
    px.to_csv(f)
    return px


def decide(px: pd.DataFrame, d: pd.Timestamp) -> pd.Series:
    """Poids décidés à la clôture d, avec les seuls prix jusqu'à d."""
    S = si.build_bab({"c": px.loc[:d]}).iloc[[-1]]
    return sl.weights_from_scores(S, Q, beta=-S).iloc[0]


def log_decisions(px: pd.DataFrame, path: Path, decide_fn=None) -> int:
    decide_fn = decide_fn or decide
    start_f = path.parent / "start.json"
    last = px.index.max()
    if not start_f.exists():
        start_f.write_text(json.dumps({"start": str(last.date()), "rule": "BAB-01 gelée le 2026-12-06"}))
    start = pd.Timestamp(json.loads(start_f.read_text())["start"])
    done = set(pd.read_csv(path, parse_dates=["date"]).date) if path.exists() else set()
    rows = []
    d = start
    while d <= last:
        if d not in done and d in px.index:
            w = decide_fn(px, d)
            rows += [dict(date=d, coin=c, weight=float(v)) for c, v in w.items() if abs(v) > 0]
            if not len(w[w.abs() > 0]):
                rows.append(dict(date=d, coin="_FLAT", weight=0.0))
        d += pd.Timedelta(days=REBAL)
    if rows:
        pd.DataFrame(rows).to_csv(path, mode="a", header=not path.exists(), index=False)
    return len(rows)


def paper_returns(px: pd.DataFrame, dec: pd.DataFrame, borrow: float = 0.0, cost_bps: float | None = None) -> pd.Series:
    """Rendements quotidiens depuis le journal de décisions : poids décidés à la clôture d, gagnés à partir de d+1 ; frais sur la rotation ; emprunt sur la jambe courte."""
    W = dec[dec.coin != "_FLAT"].pivot(index="date", columns="coin", values="weight").reindex(columns=px.columns).fillna(0.0)
    dates = sorted(dec.date.unique())
    W = W.reindex(dates).fillna(0.0)
    Wd = W.reindex(px.index.union(W.index)).ffill().reindex(px.index).fillna(0.0)
    Wl = Wd.shift(1).fillna(0.0)
    R = px.pct_change()
    r = (Wl * R).sum(axis=1) - Wl.diff().abs().sum(axis=1).fillna(0.0) * (COST_BPS if cost_bps is None else cost_bps) / 1e4 - (-Wl.clip(upper=0)).sum(axis=1) * borrow / 365
    return r.loc[pd.Timestamp(min(dates)) + pd.Timedelta(days=1):]


def summarize(px: pd.DataFrame, dec: pd.DataFrame) -> dict:
    out = {}
    for b in BORROWS:
        r = paper_returns(px, dec, b)
        st = sl.stats(r) if len(r) > 2 else dict(n_obs=len(r), sharpe=0.0, net_return=0.0, max_dd=0.0, t_stat=0.0)
        out[b] = st
    return out


def report(px: pd.DataFrame, dec: pd.DataFrame) -> str:
    S = summarize(px, dec)
    n = S[0.0]["n_obs"]
    L = ["# Suivi BAB-01 (argent fictif)", "", f"Dernier prix : {px.index.max().date()} · jours suivis : {n} · rééquilibrages enregistrés : {dec.date.nunique()} · règle gelée, aucun ordre réel.", "",
         "| Emprunt jambe courte | Sharpe | Rendement net | Pire baisse | t |", "|---|---|---|---|---|"]
    for b, st in S.items():
        L.append(f"| {b:.0%}/an | {st['sharpe']:.2f} | {st['net_return']:+.1%} | {st['max_dd']:.0%} | {st['t_stat']:.2f} |")
    if n < MIN_DAYS_TO_JUDGE:
        L += ["", f"**Trop tôt pour juger** : {n} jours sur {MIN_DAYS_TO_JUDGE} minimum. Aucune conclusion avant."]
    else:
        ok0 = S[0.0]["net_return"] > 0 and S[0.0]["sharpe"] >= 0.5 and S[0.0]["max_dd"] >= -0.35 and S[0.0]["t_stat"] > 1.65
        ok30 = S[0.3]["net_return"] > 0
        L += ["", f"Verdict ({n} jours) : sans emprunt {'PASSE' if ok0 else 'ÉCHOUE'} (Sharpe ≥ 0,5, net > 0, DD ≥ −35 %, t > 1,65) ; à 30 %/an : rendement {'positif' if ok30 else 'négatif'}."]
    last = dec[dec.date == dec.date.max()]
    L += ["", f"Dernière décision ({last.date.iloc[0].date()}) : " + ", ".join(f"{r.coin} {r.weight:+.1%}" for r in last.sort_values("weight", ascending=False).itertuples()),
          "", "Ceci n'est pas un conseil financier."]
    return "\n".join(L)


def run(dirpath: Path = DIR, now: datetime | None = None, fetcher=fetch) -> str:
    px = update_prices(dirpath, now, fetcher)
    log_decisions(px, dirpath / "decisions.csv")
    dec = pd.read_csv(dirpath / "decisions.csv", parse_dates=["date"])
    text = report(px, dec)
    (dirpath / "rapport.md").write_text(text)
    return text
