"""ETFTREND-01 : tendance mensuelle (clôture > moyenne 200 séances, contrôlée en fin de mois) sur SPY, EFA, IEF, VNQ, GLD ; espèces à 0 sinon.
Règle, périodes et critères : signals/carte_etftrend.md (gelée avant le test). Un seul passage par étape, inscrit dans signals/ledger.csv."""
from __future__ import annotations

import hashlib

import numpy as np
import pandas as pd

from . import signal_lab as sl

ASSETS = ["SPY", "EFA", "IEF", "VNQ", "GLD"]
SMA = 200
COST_BPS = 5.0
DESIGN = ("2005-10-03", "2009-12-31")
FINAL = ("2010-01-04", None)
IDEA_ID = "ETFTREND-01"
SPEC = f"ETFTREND-01|{ASSETS}|SMA{SMA}|monthly|cash0|cost{COST_BPS}"
SPEC_HASH = hashlib.sha256(SPEC.encode()).hexdigest()[:12]
ALPHA = 0.05


def load() -> pd.DataFrame:
    import yfinance as yf
    d = yf.download(ASSETS, start="2003-01-01", auto_adjust=True, progress=False)["Close"]
    return d[ASSETS].dropna()


def monthly_signal(px: pd.DataFrame) -> pd.DataFrame:
    """Signal 0/1 connu à la clôture du dernier jour de bourse de chaque mois ; tenu jusqu'à la fin du mois suivant, appliqué dès le lendemain."""
    on = (px > px.rolling(SMA).mean()).astype(float).where(px.rolling(SMA).mean().notna())
    ends = px.groupby([px.index.year, px.index.month]).tail(1).index
    return on.loc[ends]


def weights(px: pd.DataFrame, sig: pd.DataFrame | None = None) -> pd.DataFrame:
    sig = monthly_signal(px) if sig is None else sig
    W = sig.reindex(px.index).ffill().fillna(0.0) / len(ASSETS)
    return W


def run(px: pd.DataFrame, W: pd.DataFrame, start, end=None) -> pd.Series:
    R = px.pct_change()
    Wl = W.shift(1).fillna(0.0)                                  # décidé à la clôture t, gagné à partir de t+1
    r = (Wl * R).sum(axis=1) - Wl.diff().abs().sum(axis=1).fillna(0.0) * COST_BPS / 1e4
    return r.loc[start:end]


def buy_hold(px: pd.DataFrame, start, end=None) -> pd.Series:
    """Référence : poids constants 1/5 (rééquilibrage continu, sans frais : léger avantage donné à la référence, donc exigeant pour la règle)."""
    W = pd.DataFrame(1.0 / len(ASSETS), index=px.index, columns=px.columns)
    return run(px, W, start, end)


def placebo_sharpes(px, sig, start, end, n=1000, seed=7) -> list[float]:
    """Mêmes actifs, suites mensuelles aléatoires investi/pas investi, même probabilité moyenne d'être investi qu'observée sur la période testée."""
    rng = np.random.default_rng(seed)
    lo = sig.loc[start:end] if end else sig.loc[start:]
    p = lo.mean()
    out = []
    for _ in range(n):
        fake = pd.DataFrame({a: (rng.random(len(sig)) < p[a]).astype(float) for a in ASSETS}, index=sig.index)
        r = run(px, weights(px, fake), start, end)
        out.append(sl.stats(r)["sharpe"])
    return out


def stage(px: pd.DataFrame, which: str, n_null: int = 1000, record: bool = True) -> dict:
    start, end = DESIGN if which == "conception" else FINAL
    led = sl.read_ledger()
    if len(led) and ((led.idea_id == IDEA_ID) & (led.stage == which)).any():
        raise RuntimeError(f"{IDEA_ID} / {which} : déjà exécuté (registre). Une règle modifiée = nouvel identifiant.")
    sig = monthly_signal(px)
    r = run(px, weights(px, sig), start, end)
    b = buy_hold(px, start, end)
    s, sb = sl.stats(r), sl.stats(b)
    null = placebo_sharpes(px, sig, start, end, n_null)
    p = float((np.array(null) >= s["sharpe"]).mean() + 1 / (n_null + 1))
    ok = (s["net_return"] > 0 and s["sharpe"] >= 0.5 and s["max_dd"] >= -0.35 and s["max_dd"] >= sb["max_dd"] + 0.10
          and s["sharpe"] >= sb["sharpe"] - 0.1 and p <= ALPHA and s["n_obs"] >= 300)
    res = dict(stage=which, start=start, end=end or str(px.index[-1].date()), **s, bh_sharpe=sb["sharpe"], bh_return=sb["net_return"], bh_dd=sb["max_dd"],
               p=p, null_median=float(np.median(null)), exposure=float(weights(px, sig).loc[start:end].sum(axis=1).mean() * 1.0), verdict="PASSE" if ok else "REFUSÉE")
    if record:
        sl._append(dict(idea_id=IDEA_ID, stage=which, period=f"{start}..{end or ''}", n_obs=s["n_obs"], sharpe=s["sharpe"], net_return=s["net_return"],
                        max_dd=s["max_dd"], t_stat=s["t_stat"], p_value=p, alpha=ALPHA, verdict=res["verdict"], spec_hash=SPEC_HASH))
    return res


def year_table(px: pd.DataFrame) -> pd.DataFrame:
    """Descriptif seulement : rendement par année, règle contre B&H (ne sert PAS à juger)."""
    r = run(px, weights(px), DESIGN[0])
    b = buy_hold(px, DESIGN[0])
    f = lambda s: (1 + s).groupby(s.index.year).prod() - 1
    return pd.DataFrame({"règle": f(r), "B&H": f(b)})


def report(res: list[dict], yt: pd.DataFrame | None = None) -> str:
    L = ["# ETFTREND-01 : tendance mensuelle sur 5 ETF diversifiés", "",
         f"Règle gelée : clôture > moyenne {SMA} séances, contrôle fin de mois, poids 1/5 par actif investi, reste en espèces à 0 ; frais {COST_BPS:.0f} pb ; actifs {', '.join(ASSETS)}. Carte : signals/carte_etftrend.md.", "",
         "| Étape | Période | Sharpe | Rendement | Pire baisse | B&H : Sharpe / rend. / baisse | Exposition moy. | Hasard (méd.) | p | Verdict |", "|---|---|---|---|---|---|---|---|---|---|"]
    for x in res:
        L.append(f"| {x['stage']} | {x['start']} → {x['end']} | {x['sharpe']:.2f} | {x['net_return']:+.0%} | {x['max_dd']:.0%} | "
                 f"{x['bh_sharpe']:.2f} / {x['bh_return']:+.0%} / {x['bh_dd']:.0%} | {x['exposure']:.0%} | {x['null_median']:.2f} | {x['p']:.3f} | **{x['verdict']}** |")
    if yt is not None:
        L += ["", "## Par année (descriptif, ne sert pas à juger)", "", "| Année | Règle | B&H |", "|---|---|---|"]
        L += [f"| {y} | {r['règle']:+.1%} | {r['B&H']:+.1%} |" for y, r in yt.iterrows()]
    L += ["", "## Limites", "", "- Conception courte (4 ans) : peu de puissance. Examen final non vierge (chasse ETF 2010-2026 déjà faite, p = 0,46).",
          "- Référence B&H à poids constants sans frais (léger avantage à la référence). Espèces à rendement 0 (prudent) ; fiscalité, écarts d'achat-vente réels et risque de remplacement non inclus.", "- Ceci n'est pas un conseil financier."]
    return "\n".join(L)


def main(n_null: int = 1000) -> str:
    px = load()
    res = [stage(px, "conception", n_null)]
    if res[0]["verdict"] == "PASSE":
        res.append(stage(px, "final", n_null))
    return report(res, year_table(px))
