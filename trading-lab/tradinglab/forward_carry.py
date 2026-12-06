"""Suivi quotidien en ARGENT FICTIF du PORTAGE SIMPLE : BTC + ETH, comptant Binance acheté + perpétuel Hyperliquid vendu, 50 % / 50 %, toujours en position.
Règle gelée le 2026-12-06 (la même que « BTC+ETH toujours en position » de carry.py) : poids constants, aucun réglage, aucun filtre.
Gain du jour = 50 % x [(rendement comptant) - (rendement perpétuel) + financement] pour BTC et pour ETH ; frais d'entrée une seule fois (10 pb comptant + 6 pb perpétuel) ;
usure de rééquilibrage 1 %/an ; capital engagé = 1 + marge : on affiche deux hypothèses de marge (25 % comme dans l'étude, et 100 % = sans risque de liquidation pour un hausse de +100 %).
Journal : forward/carry/daily.csv (ajout seulement), départ figé dans forward/carry/start.json. Les données viennent de forward.py (financement, perpétuel) et de forward_rc.py (comptant)."""
from __future__ import annotations

import json
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd

from . import carry

DIR = Path("forward/carry")
COINS = ("BTC", "ETH")
MARGINS = (0.25, 1.00)
MIN_DAYS_TO_JUDGE = 120
MIN_T = 1.65
MAX_DD = -0.05
JUDGEMENT = ("Après %d jours : validé pour la suite (démo/test réel selon signals/REGLE_DECISION.md) seulement si le rendement net est > 0 avec une marge de 25 %% ET avec une marge de 100 %%, "
             "pire baisse > -5 %% (marge 25 %%) et t > 1,65. Sinon : abandonné. Cette règle ne change pas.") % MIN_DAYS_TO_JUDGE


def components(Rspot: pd.DataFrame, Rperp: pd.DataFrame, F: pd.DataFrame, start: pd.Timestamp) -> pd.DataFrame:
    """Une ligne par jour après le départ : part comptant-perpétuel (base), financement reçu, frais, usure, tous sur le notionnel (avant division par le capital engagé)."""
    cols = list(COINS)
    w = 1.0 / len(cols)
    idx = Rperp.index[Rperp.index > start]
    base = (w * (Rspot[cols] - Rperp[cols])).reindex(idx).sum(axis=1)
    fund = (w * F[cols]).reindex(idx).sum(axis=1)
    fees = pd.Series(0.0, index=idx)
    if len(idx):
        fees.iloc[0] = (carry.SPOT_FEE_BPS + carry.PERP_FEE_BPS) / 1e4                  # entrée : 1,0 de notionnel au total, une seule fois
    drag = pd.Series(carry.REBALANCE_BPS_YEAR / 1e4 / carry.PERIODS, index=idx)
    return pd.DataFrame(dict(base=base, financement=fund, frais=fees, usure=drag))


def net_returns(comp: pd.DataFrame, margin: float) -> pd.Series:
    return (comp.base + comp.financement - comp.frais - comp.usure) / (1 + margin)


def stats(r: pd.Series) -> dict:
    r = r.dropna()
    if len(r) < 3:
        return dict(n=len(r), annual=0.0, total=0.0, sharpe=0.0, dd=0.0, t=0.0)
    eq = (1 + r).cumprod()
    sd = r.std()
    return dict(n=len(r), annual=float(r.mean() * 365), total=float(eq.iloc[-1] - 1), sharpe=float(r.mean() / sd * np.sqrt(365)) if sd > 0 else 0.0,
                dd=float((eq / eq.cummax() - 1).min()), t=float(r.mean() / (sd / np.sqrt(len(r)))) if sd > 0 else 0.0)


def report(comp: pd.DataFrame, start: pd.Timestamp) -> str:
    n = len(comp)
    S = {m: stats(net_returns(comp, m)) for m in MARGINS}
    L = ["# Suivi PORTAGE SIMPLE BTC+ETH (argent fictif)", "",
         f"Début : {start.date()} · jours suivis : {n} · comptant Binance acheté + perpétuel Hyperliquid vendu, 50 % BTC / 50 % ETH, toujours en position · aucun ordre réel.", "",
         "| Marge sur le perpétuel | Rendement net cumulé | Annualisé | Sharpe | Pire baisse | t |", "|---|---|---|---|---|---|"]
    for m, s in S.items():
        L.append(f"| {m:.0%} (capital engagé = {1 + m:.2f}) | {s['total']:+.2%} | {s['annual']:+.1%} | {s['sharpe']:.2f} | {s['dd']:.2%} | {s['t']:.2f} |")
    if n:
        L += ["", f"Détail sur le notionnel (cumul) : financement reçu {comp.financement.sum():+.3%} · écart comptant-perpétuel (base) {comp.base.sum():+.3%} · frais {-comp.frais.sum():+.3%} · usure {-comp.usure.sum():+.3%}.",
              f"Financement des 30 derniers jours, annualisé : {comp.financement.tail(30).mean() * 365:+.1%} · jours à financement négatif : {(comp.financement < 0).sum()} sur {n}."]
    if n < MIN_DAYS_TO_JUDGE:
        L += ["", f"**Trop tôt pour juger** : {n} jours sur {MIN_DAYS_TO_JUDGE} minimum."]
    else:
        ok = S[0.25]["total"] > 0 and S[1.00]["total"] > 0 and S[0.25]["dd"] > MAX_DD and S[0.25]["t"] > MIN_T
        L += ["", f"Verdict ({n} jours) : **{'PASSE' if ok else 'ÉCHOUE'}** selon la règle ci-dessous."]
    L += ["", "## Règle de jugement (fixée avant les résultats)", "", JUDGEMENT, "",
          "Non mesuré ici : risque de la plateforme, liquidation en cas de forte hausse, frais et marge réels, déplacement du capital entre deux plateformes (comptant Binance / perpétuel Hyperliquid : deux contreparties). "
          "Voir signals/PROCESSUS_PORTAGE.md.", "", "Ceci n'est pas un conseil financier."]
    return "\n".join(L)


def run(R: pd.DataFrame, F: pd.DataFrame, spot: pd.DataFrame, dirpath: Path = DIR) -> str:
    """R, F : rendements quotidiens et financement Hyperliquid du suivi principal ; spot : clôtures quotidiennes Binance (forward_rc)."""
    dirpath.mkdir(parents=True, exist_ok=True)
    sf = dirpath / "start.json"
    last = R.index.max()
    if not sf.exists():
        sf.write_text(json.dumps({"start": str(last.date()), "rule": "BTC+ETH 50/50 toujours en position, gelée le 2026-12-06"}))
    start = pd.Timestamp(json.loads(sf.read_text())["start"])
    Rs = spot[list(COINS)].pct_change().reindex(R.index)
    comp = components(Rs, R, F, start).dropna()
    daily = dirpath / "daily.csv"
    old = pd.read_csv(daily, index_col=0, parse_dates=True) if daily.exists() else pd.DataFrame()
    new = comp[~comp.index.isin(old.index)]
    if len(new):
        new.rename_axis("date").to_csv(daily, mode="a", header=not daily.exists())   # ajout seulement : jamais de ligne passée réécrite
    comp = pd.read_csv(daily, index_col=0, parse_dates=True) if daily.exists() else comp.iloc[0:0]
    text = report(comp, start)
    (dirpath / "rapport.md").write_text(text)
    return text
