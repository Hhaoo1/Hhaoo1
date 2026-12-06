"""Suivi futur en ARGENT FICTIF de BAB-01 sur l'UNIVERS LARGE (parallèle à forward_bab, qui suit 30 cryptos survivantes). Aucun ordre, aucune clé.
Règle gelée = celle de BABWIDE-01 (signal_ideas.build_babwide) : bêta 90 j contre BTC ; univers à chaque date = les 60 cryptos de plus fort volume en dollars moyen sur 30 jours (connu à la clôture) ;
long 20 % bêtas faibles / short 20 % forts, neutre en bêta, 7 jours, 10 pb. Pourquoi : BABWIDE-01 a montré que l'avantage de BAB-01 s'effondre sans biais de survie ; ce suivi mesure ce qui arrive sur le vrai marché.
Exclus d'office (liste fixe listing_lab.NONCRYPTO + motif des actions/ETF tokenisés) : stablecoins, or tokenisé, jetons enveloppés, actions et ETF tokenisés : leur bêta contre BTC n'a pas de sens.
Données : toutes les paires USDT candidates (top 120 par volume 24 h à chaque jour, plus celles déjà suivies, BTC toujours). Les cryptos qui disparaissent restent dans les fichiers : leur dernier prix connu est gardé, leur rendement ensuite est compté 0
(même convention que le test historique : la perte entre la dernière cotation et la suspension n'est pas observée).
Sensibilités : frais 10 / 30 pb ; emprunt de la jambe courte 0 / 30 / 60 % par an. Jugement possible après 120 jours."""
from __future__ import annotations

import json
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
import requests

from . import forward_bab as fb, signal_lab as sl, signal_ideas as si, listing_lab as ll

DIR = Path("forward/babwide")
TOP_CANDIDATES = 120
HISTORY_DAYS = 220
STALE_DAYS = 30
TICKER = "https://data-api.binance.vision/api/v3/ticker/24hr"


def candidates() -> list[str]:
    """Cryptos USDT (exchangeInfo, hors stablecoins et jetons à effet de levier) classées par volume 24 h en dollars ; BTC toujours inclus."""
    ok = {b for b in ll.symbols() if not ll.is_noncrypto(b) or b == "BTC"}
    t = requests.get(TICKER, timeout=60).json()
    vol = {x["symbol"][:-4]: float(x["quoteVolume"]) for x in t if x["symbol"].endswith("USDT") and x["symbol"][:-4] in ok}
    top = sorted(vol, key=vol.get, reverse=True)[:TOP_CANDIDATES]
    return sorted(set(top) | {"BTC"})


def fetch(base: str, start_ms: int, end_ms: int) -> pd.DataFrame:
    return sl._daily(base + "USDT", start_ms, end_ms)


def update(dirpath: Path = DIR, now: datetime | None = None, fetcher=fetch, lister=candidates) -> tuple[pd.DataFrame, pd.DataFrame]:
    now = now or datetime.now(timezone.utc)
    dirpath.mkdir(parents=True, exist_ok=True)
    fp, fq = dirpath / "prices.csv.gz", dirpath / "qv.csv.gz"
    px = pd.read_csv(fp, index_col=0, parse_dates=True) if fp.exists() else pd.DataFrame()
    qv = pd.read_csv(fq, index_col=0, parse_dates=True) if fq.exists() else pd.DataFrame()
    end = pd.Timestamp(now.date())
    todo = {}
    for c in lister():
        if c in px.columns:
            lv = px[c].last_valid_index()
            if lv is None or lv >= end - pd.Timedelta(days=1):
                continue
            if lv < end - pd.Timedelta(days=STALE_DAYS):                  # disparue : on ne la redemande plus
                continue
            todo[c] = lv + pd.Timedelta(days=1)
        else:
            todo[c] = end - pd.Timedelta(days=HISTORY_DAYS)
    for c in px.columns:                                                  # déjà suivies mais plus dans la liste du jour : on continue de les mettre à jour
        if c not in todo:
            lv = px[c].last_valid_index()
            if lv is not None and end - pd.Timedelta(days=STALE_DAYS) <= lv < end - pd.Timedelta(days=1):
                todo[c] = lv + pd.Timedelta(days=1)

    def one(item):
        c, start = item
        try:
            df = fetcher(c, int(start.timestamp() * 1000), int(end.timestamp() * 1000))
        except Exception:                                                 # noqa: BLE001
            return c, None
        return c, (df[df.index < end] if len(df) else None)
    with ThreadPoolExecutor(4) as ex:
        res = [r for r in ex.map(one, todo.items()) if r[1] is not None and len(r[1])]
    if res:
        npx = pd.DataFrame({c: df.c for c, df in res})
        nqv = pd.DataFrame({c: df.qv for c, df in res})
        px = px.combine_first(npx).sort_index()
        qv = qv.combine_first(nqv).sort_index()
        px.to_csv(fp)
        qv.to_csv(fq)
    return px, qv


def decide_wide(qv: pd.DataFrame):
    def decide(px: pd.DataFrame, d: pd.Timestamp) -> pd.Series:
        panel = {"c": px.loc[:d], "qv": qv.loc[:d].reindex(columns=px.columns)}
        S = si.build_babwide(panel).iloc[[-1]]
        return sl.weights_from_scores(S, fb.Q, beta=-S).iloc[0]
    return decide


def report(px: pd.DataFrame, dec: pd.DataFrame, bab30: pd.Series | None = None) -> str:
    rows = [("10 pb", 0.0, 10.0), ("30 pb", 0.0, 30.0), ("10 pb", 0.3, 10.0), ("10 pb", 0.6, 10.0)]
    res = []
    for label, b, c in rows:
        r = fb.paper_returns(px, dec, b, c)
        res.append((label, b, sl.stats(r) if len(r) > 2 else dict(n_obs=len(r), sharpe=0.0, net_return=0.0, max_dd=0.0, t_stat=0.0), r))
    n = res[0][2]["n_obs"]
    L = ["# Suivi BAB-01 sur l'univers large (argent fictif)", "",
         f"Dernier prix : {px.index.max().date()} · jours suivis : {n} · rééquilibrages : {dec.date.nunique()} · cryptos stockées : {px.shape[1]} · règle gelée (BABWIDE-01), aucun ordre réel.", "",
         "| Frais | Emprunt jambe courte | Sharpe | Rendement net | Pire baisse | t |", "|---|---|---|---|---|---|"]
    for label, b, st, _ in res:
        L.append(f"| {label} | {b:.0%}/an | {st['sharpe']:.2f} | {st['net_return']:+.1%} | {st['max_dd']:.0%} | {st['t_stat']:.2f} |")
    if bab30 is not None and n > 2:
        common = res[0][3].index.intersection(bab30.index)
        if len(common) > 2:
            L += ["", f"Comparaison avec BAB-01 sur 30 cryptos (mêmes {len(common)} jours, sans emprunt, 10 pb) : univers large {(1 + res[0][3].loc[common]).prod() - 1:+.1%} · 30 cryptos {(1 + bab30.loc[common]).prod() - 1:+.1%}."]
    if n < fb.MIN_DAYS_TO_JUDGE:
        L += ["", f"**Trop tôt pour juger** : {n} jours sur {fb.MIN_DAYS_TO_JUDGE} minimum."]
    else:
        s0 = res[0][2]
        ok = s0["net_return"] > 0 and s0["sharpe"] >= 0.5 and s0["max_dd"] >= -0.35 and s0["t_stat"] > 1.65
        L += ["", f"Verdict ({n} jours) : sans emprunt à 10 pb {'PASSE' if ok else 'ÉCHOUE'} (Sharpe ≥ 0,5, net > 0, DD ≥ −35 %, t > 1,65)."]
    last = dec[dec.date == dec.date.max()]
    L += ["", f"Dernière décision ({last.date.iloc[0].date()}) : " + ", ".join(f"{r.coin} {r.weight:+.1%}" for r in last.sort_values("weight", ascending=False).itertuples()), "", "Ceci n'est pas un conseil financier."]
    return "\n".join(L)


def run(dirpath: Path = DIR, now: datetime | None = None, fetcher=fetch, lister=candidates) -> str:
    px, qv = update(dirpath, now, fetcher, lister)
    fb.log_decisions(px, dirpath / "decisions.csv", decide_wide(qv))
    dec = pd.read_csv(dirpath / "decisions.csv", parse_dates=["date"])
    bab30 = None
    f30, d30 = Path("forward/bab/prices.csv.gz"), Path("forward/bab/decisions.csv")
    if f30.exists() and d30.exists():
        bab30 = fb.paper_returns(pd.read_csv(f30, index_col=0, parse_dates=True), pd.read_csv(d30, parse_dates=["date"]), 0.0)
    text = report(px, dec, bab30)
    (dirpath / "rapport.md").write_text(text)
    return text
