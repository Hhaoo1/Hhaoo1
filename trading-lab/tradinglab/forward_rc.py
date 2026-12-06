"""Suivi quotidien en argent fictif du PORTAGE INVERSÉ (perpétuel Hyperliquid acheté + comptant Binance vendu à découvert).

Même discipline que `forward.py` : journal des décisions en AJOUT SEULEMENT, décisions tardives marquées et non comptées,
règle de jugement fixée ICI avant les résultats. Lancé par `python run_lab.py forward` (après le suivi de funding_xs).

Décision fixée (choisie sur les données d'apprentissage de la simulation, jamais changée) : en position sur une crypto si son financement
moyen des 7 derniers jours est sous -50 %/an ; poids égaux, plancher de 3 (au plus 1/3 du capital par crypto).
Univers : les cryptos du suivi principal qui sont aussi empruntables sur Binance (marge), figées au premier jour.
Taux d'emprunt SUPPOSÉ 30 %/an (le réel est privé) ; sensibilité à 60 %/an et 100 %/an dans le rapport.
"""
from __future__ import annotations

import json
import time
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

from . import backtest, flow_lab, forward, reverse_carry as rc

DIR = Path("forward/reverse_carry")
X = 0.50
BORROW = 0.30
BORROW_STRESS = (0.60, 1.00)
MIN_DAYS_TO_JUDGE = 120
MIN_POSITION_DAYS = 20
JUDGEMENT = ("Après %d jours à l'heure ET au moins %d jours en position : validée pour un TEST RÉEL TRÈS PETIT seulement si, avec un emprunt de 30 %%/an, "
             "rendement net > 0, Sharpe > 0,5, pire baisse > -25 %%, t > 1,65 ; ET rendement net encore > 0 avec un emprunt de 60 %%/an ; "
             "ET rendement net encore > 0 SANS la crypto qui a le plus gagné. S'il y a moins de %d jours en position : « non concluant », on continue. "
             "Sinon : abandonnée. Cette règle ne change pas.") % (MIN_DAYS_TO_JUDGE, MIN_POSITION_DAYS, MIN_POSITION_DAYS)


def frozen_universe(coins: list[str]) -> list[str]:
    f = DIR / "universe.json"
    if f.exists():
        return json.loads(f.read_text())
    DIR.mkdir(parents=True, exist_ok=True)
    u = rc.margin_ok(coins)
    f.write_text(json.dumps(u))
    return u


def refresh_spot(coins: list[str]) -> pd.DataFrame:
    """Clôtures journalières du comptant Binance (bougies terminées seulement), conservées dans le dossier suivi."""
    now = int(time.time() * 1000)
    end = now - now % 86_400_000
    start = int(pd.Timestamp("2023-12-01").timestamp() * 1000)
    out = {}
    for c in coins:
        sym = (c[1:] if c.startswith("k") and c[1:].isupper() else c) + "USDT"
        df = flow_lab._fetch(sym, "1d", start, end)
        out[c] = df[df.index < pd.Timestamp(end, unit="ms")].c
    P = pd.DataFrame(out)
    DIR.mkdir(parents=True, exist_ok=True)
    P.to_csv(DIR / "spot_daily.csv.gz")
    return P


def paper_pnl(Rp, Rs, F, path: Path, borrow: float = BORROW, drop: str | None = None):
    log = pd.read_csv(path, index_col=0, parse_dates=True)
    cols = [c for c in Rp.columns if c in log.columns]
    Wl = log[cols].reindex(Rp.index).fillna(0.0)
    if drop:
        Wl[drop] = 0.0
    r = rc.pnl(Wl, Rp[cols], Rs[cols], F[cols], borrow)
    return r[r.index > log.index[0]], log, cols


def judge(r: pd.Series, r60: pd.Series, r_wo_best: pd.Series, position_days: int) -> tuple[str, dict]:
    n = len(r)
    m = backtest.metrics(r, periods=365)
    t = float(r.mean() / (r.std() / np.sqrt(n))) if n > 2 and r.std() > 0 else 0.0
    st = dict(jours=n, jours_en_position=position_days, sharpe=m.sharpe, rendement=m.total_return, pire_baisse=m.max_drawdown, t=t,
              rendement_60=float((1 + r60).prod() - 1), rendement_sans_meilleure=float((1 + r_wo_best).prod() - 1))
    if n < MIN_DAYS_TO_JUDGE:
        return f"trop tôt ({n}/{MIN_DAYS_TO_JUDGE} jours)", st
    if position_days < MIN_POSITION_DAYS:
        return f"non concluant ({position_days}/{MIN_POSITION_DAYS} jours en position), on continue", st
    ok = (m.total_return > 0 and m.sharpe > 0.5 and m.max_drawdown > -0.25 and t > 1.65
          and st["rendement_60"] > 0 and st["rendement_sans_meilleure"] > 0)
    return ("VALIDÉE pour un test réel très petit" if ok else "ABANDONNÉE"), st


def report(Rp, Rs, F, path: Path) -> str:
    r, log, cols = paper_pnl(Rp, Rs, F, path)
    ontime = log.index[~log["late"].astype(bool)]
    sel = lambda x: x[x.index > ontime[0]] if len(ontime) else x.iloc[:0]
    r_on = sel(r)
    Wl = log[cols].reindex(Rp.index).fillna(0.0).shift(1).fillna(0.0)
    contrib = (Wl * (Rp[cols] - Rs[cols] - F[cols] - BORROW / 365)).loc[r_on.index].sum() if len(r_on) else pd.Series(0.0, index=cols)
    best = str(contrib.idxmax()) if len(contrib) and contrib.abs().sum() > 0 else None
    r60 = sel(paper_pnl(Rp, Rs, F, path, BORROW_STRESS[0])[0])
    r100 = sel(paper_pnl(Rp, Rs, F, path, BORROW_STRESS[1])[0])
    rwb = sel(paper_pnl(Rp, Rs, F, path, BORROW, drop=best)[0]) if best else r_on
    pos_days = int((Wl.loc[r_on.index].sum(axis=1) > 0).sum()) if len(r_on) else 0
    verdict, st = judge(r_on, r60, rwb, pos_days) if len(r_on) else ("aucun jour encore", dict(jours=0, jours_en_position=0, sharpe=0, rendement=0, pire_baisse=0, t=0, rendement_60=0, rendement_sans_meilleure=0))
    last = log.iloc[-1]
    held = [f"{c} ({last[c]:.0%})" for c in cols if last[c] > 0]
    L = [f"# Suivi quotidien en argent fictif : PORTAGE INVERSÉ (perpétuel acheté + comptant vendu à découvert), {len(cols)} cryptos", "",
         f"Début du suivi : {log.index[0].date()} · dernier jour de données : {Rp.index[-1].date()} · décisions enregistrées : {len(log)} "
         f"(dont {int(log['late'].astype(bool).sum())} tardives, non comptées) · règle : financement 7 j sous -{X:.0%}/an · emprunt SUPPOSÉ {BORROW:.0%}/an", "",
         f"**État : {verdict}**", "",
         f"- Jours à l'heure : {st['jours']} · dont en position : {st['jours_en_position']} · rendement fictif {st['rendement']:+.2%} · Sharpe {st['sharpe']:.2f} · "
         f"pire baisse {st['pire_baisse']:.2%} · t = {st['t']:+.2f}",
         f"- Même suivi avec emprunt {BORROW_STRESS[0]:.0%}/an : {st['rendement_60']:+.2%} · {BORROW_STRESS[1]:.0%}/an : "
         f"{(1 + r100).prod() - 1 if len(r100) else 0:+.2%} · sans la meilleure crypto ({best or '—'}) : {st['rendement_sans_meilleure']:+.2%}",
         f"- Positions décidées pour demain : {', '.join(held) or 'aucune (à plat)'}"]
    if len(r):
        L += ["", "## Les 7 derniers jours", "", "| Jour | Gain/perte fictif |", "|---|---|"]
        L += [f"| {d.date()} | {v:+.2%} |" for d, v in r.tail(7).items()]
    L += ["", "## Règle de jugement (fixée avant les résultats)", "", JUDGEMENT, "",
          "Attendu d'après la simulation (non fiable) : +8,8 % sur ~430 jours mais 92 % venaient de 3 cryptos. "
          "Non vérifiés : taux d'emprunt réel, disponibilité, taille. Ceci n'est pas un conseil financier."]
    return "\n".join(L)


def run(R: pd.DataFrame, F: pd.DataFrame, coins: list[str]) -> str:
    """R, F : rendements quotidiens et financement Hyperliquid du suivi principal."""
    DIR.mkdir(parents=True, exist_ok=True)
    u = [c for c in frozen_universe(coins) if c in R.columns]
    P = refresh_spot(u)
    Rs = P.pct_change().reindex(R.index)
    keep = [c for c in u if Rs[c].notna().mean() > 0.95]
    Rp, Rs, Fk = R[keep], Rs[keep].fillna(0.0), F[keep]
    W = rc.positions(Fk, X)
    forward.log_decisions(Rp, Fk, DIR / "decisions.csv", W=W)
    text = report(Rp, Rs, Fk, DIR / "decisions.csv")
    (DIR / "rapport.md").write_text(text)
    return text
