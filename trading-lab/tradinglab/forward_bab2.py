"""Suivi futur en ARGENT FICTIF de BAB2-A (rééquilibrage 14 jours) et BAB2-C (univers négociable sur Hyperliquid). Aucun ordre, aucune clé.
Règles gelées dans signals/carte_bab2.md. Le signal est celui de BAB-01 (signal_ideas.build_bab, 20 %/20 %, neutre en bêta) ; seuls l'univers (C) et le rythme (A) changent.
Journaux en ajout seulement : forward/bab2/<A|C>/decisions.csv ; prix lus dans forward/bab/prices.csv.gz (mis à jour par forward_bab)."""
from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

from . import forward_bab as fb, signal_lab as sl, signal_ideas as si

DIR = Path("forward/bab2")
PRICES = Path("forward/bab/prices.csv.gz")
VARIANTS = {"A": dict(rebal=14, hl_only=False), "C": dict(rebal=7, hl_only=True)}
MIN_CLASSIFIABLE = 12
MIN_DAYS_TO_JUDGE = 120
T_MIN = 1.96
SHARPE_MARGIN = 0.2


def hl_universe(path: Path = DIR / "hl_universe.json", fetch=None) -> list[str]:
    """Liste figée au premier passage : cryptos de la liste BAB-01 avec un perpétuel actif sur Hyperliquid (nom direct ou préfixe k)."""
    if path.exists():
        return json.loads(path.read_text())["coins"]
    if fetch is None:
        from . import hyperliquid_data as hl
        meta = hl._post({"type": "meta"})["universe"]
        names = {u["name"] for u in meta if not u.get("isDelisted")}
    else:
        names = set(fetch())
    coins = [c for c in sl.COINS if c in names or ("k" + c) in names]
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"coins": coins, "frozen": True}))
    return coins


def decide(px: pd.DataFrame, d: pd.Timestamp, universe: list[str] | None) -> pd.Series:
    S = si.build_bab({"c": px.loc[:d]}).iloc[[-1]]
    if universe is not None:
        S = S.copy()
        S.loc[:, ~S.columns.isin(universe)] = float("nan")
        if S.notna().sum(axis=1).iloc[0] < MIN_CLASSIFIABLE:
            return pd.Series(0.0, index=S.columns)
    return sl.weights_from_scores(S, fb.Q, beta=-S).iloc[0]


def log_decisions(px: pd.DataFrame, path: Path, rebal: int, universe: list[str] | None) -> int:
    start_f = path.parent / "start.json"
    last = px.index.max()
    path.parent.mkdir(parents=True, exist_ok=True)
    if not start_f.exists():
        start_f.write_text(json.dumps({"start": str(last.date()), "rule": "BAB-02 gelée le 2026-12-07", "rebal": rebal}))
    start = pd.Timestamp(json.loads(start_f.read_text())["start"])
    done = set(pd.read_csv(path, parse_dates=["date"]).date) if path.exists() else set()
    rows, d = [], start
    while d <= last:
        if d not in done and d in px.index:
            w = decide(px, d, universe)
            rows += [dict(date=d, coin=c, weight=float(v)) for c, v in w.items() if abs(v) > 0]
            if not len(w[w.abs() > 0]):
                rows.append(dict(date=d, coin="_FLAT", weight=0.0))
        d += pd.Timedelta(days=rebal)
    if rows:
        path.parent.mkdir(parents=True, exist_ok=True)
        pd.DataFrame(rows).to_csv(path, mode="a", header=not path.exists(), index=False)
    return len(rows)


def verdict(r0: pd.Series, r30: pd.Series, ref0: pd.Series) -> tuple[str, dict]:
    n = len(r0)
    s = sl.stats(r0) if n > 2 else dict(n_obs=n, sharpe=0.0, net_return=0.0, max_dd=0.0, t_stat=0.0)
    s30 = sl.stats(r30) if len(r30) > 2 else dict(net_return=0.0)
    aligned = ref0.reindex(r0.index).dropna()
    sref = sl.stats(aligned) if len(aligned) > 2 else dict(sharpe=0.0)
    if n < MIN_DAYS_TO_JUDGE:
        return f"trop tôt ({n}/{MIN_DAYS_TO_JUDGE} jours)", dict(s, ref_sharpe=sref["sharpe"], r30=s30["net_return"])
    ok = (s["net_return"] > 0 and s["sharpe"] >= 0.5 and s["max_dd"] >= -0.35 and s["t_stat"] > T_MIN
          and s["sharpe"] >= sref["sharpe"] + SHARPE_MARGIN and s30["net_return"] > 0)
    return ("PASSE" if ok else "ÉCHOUE"), dict(s, ref_sharpe=sref["sharpe"], r30=s30["net_return"])


def report(px: pd.DataFrame, root: Path = DIR) -> str:
    bab = pd.read_csv(Path("forward/bab/decisions.csv"), parse_dates=["date"]) if Path("forward/bab/decisions.csv").exists() else None
    L = ["# Suivi BAB-02 (argent fictif) : variantes de BAB-01", "", f"Dernier prix : {px.index.max().date()} · règles gelées dans signals/carte_bab2.md · aucun ordre réel · ne compte pas pour la règle de décision v1.", ""]
    for v, cfg in VARIANTS.items():
        f = root / v / "decisions.csv"
        if not f.exists():
            continue
        dec = pd.read_csv(f, parse_dates=["date"])
        r0, r30 = fb.paper_returns(px, dec, 0.0), fb.paper_returns(px, dec, 0.3)
        ref = fb.paper_returns(px, bab, 0.0) if bab is not None and len(bab) else pd.Series(dtype=float)
        text, s = verdict(r0, r30, ref)
        last = dec[dec.date == dec.date.max()]
        L += [f"## BAB2-{v} ({'rééquilibrage 14 jours' if v == 'A' else 'univers négociable Hyperliquid, 7 jours'})", "",
              f"- {s['n_obs']} jours · Sharpe {s['sharpe']:.2f} (BAB-01 sur les mêmes jours : {s['ref_sharpe']:.2f}) · rendement {s['net_return']:+.1%} · pire baisse {s['max_dd']:.0%} · t = {s['t_stat']:.2f} · à 30 %/an d'emprunt : {s['r30']:+.1%}",
              f"- **État : {text}**", "",
              f"Dernière décision ({last.date.iloc[0].date()}) : " + ", ".join(f"{r.coin} {r.weight:+.1%}" for r in last.sort_values("weight", ascending=False).itertuples()), ""]
    L += ["Ceci n'est pas un conseil financier."]
    return "\n".join(L)


def run(root: Path = DIR, prices: Path = PRICES, universe: list[str] | None = None) -> str:
    px = pd.read_csv(prices, index_col=0, parse_dates=True)
    uni = universe if universe is not None else hl_universe(root / "hl_universe.json")
    for v, cfg in VARIANTS.items():
        log_decisions(px, root / v / "decisions.csv", cfg["rebal"], uni if cfg["hl_only"] else None)
    text = report(px, root)
    (root / "rapport.md").write_text(text)
    return text
