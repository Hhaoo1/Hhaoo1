"""XCTRY-01 : momentum 12-1 entre 17 ETF pays, long 4 meilleurs / short 4 pires, mensuel. Règle : signals/carte_xcountry.md (gelée avant le test)."""
from __future__ import annotations

import hashlib

import numpy as np
import pandas as pd

from . import signal_lab as sl

IDEA_ID = "XCTRY-01"
TICKERS = "EWA EWC EWD EWG EWH EWI EWJ EWK EWL EWM EWN EWO EWP EWQ EWS EWU EWW".split()
DESIGN = ("1997-04-01", "2009-12-31")
FINAL = ("2010-01-01", None)
K = 4
COST_BPS = 10.0
BORROW_YR = 0.01
SPEC = f"XCTRY-01|{' '.join(TICKERS)}|12-1|k{K}|cost{COST_BPS}|borrow{BORROW_YR}"
SPEC_HASH = hashlib.sha256(SPEC.encode()).hexdigest()[:12]
ALPHA = 0.05


def load() -> pd.DataFrame:
    import yfinance as yf
    d = yf.download(TICKERS, start="1996-01-01", auto_adjust=True, progress=False)["Close"]
    return d[TICKERS].dropna(how="all")


def monthly(px: pd.DataFrame) -> pd.DataFrame:
    return px.groupby([px.index.year, px.index.month]).last().set_axis(
        px.groupby([px.index.year, px.index.month]).apply(lambda x: x.index[-1]).values)


def signal(M: pd.DataFrame) -> pd.DataFrame:
    return M.shift(1) / M.shift(12) - 1                      # 12-1 : connu à la clôture de fin de mois t


def weights_from_scores(S: pd.DataFrame, rng=None) -> pd.DataFrame:
    W = pd.DataFrame(0.0, index=S.index, columns=S.columns)
    for t, row in S.iterrows():
        v = row.dropna()
        if len(v) < 2 * K:
            continue
        if rng is None:
            order = v.sort_values().index
        else:
            order = pd.Index(rng.permutation(v.index))
        W.loc[t, order[-K:]] = 1.0 / K
        W.loc[t, order[:K]] = -1.0 / K
    return W


def run(M: pd.DataFrame, W: pd.DataFrame, start, end=None) -> pd.Series:
    """Poids décidés à la clôture t, rendement du mois t -> t+1 ; coûts sur variation des poids, emprunt sur le short."""
    R = M.pct_change().shift(-1)                              # rendement du mois suivant, aligné sur la date de décision
    gross = (W * R.fillna(0.0)).sum(axis=1)
    turn = W.diff().abs().sum(axis=1).fillna(W.abs().sum(axis=1))
    short = (-W.clip(upper=0)).sum(axis=1)
    r = gross - turn * COST_BPS / 1e4 - short * BORROW_YR / 12
    r = r[W.abs().sum(axis=1) > 0]
    r.index = r.index + pd.offsets.MonthEnd(1)                # rendement perçu à la fin du mois suivant
    return r.loc[start:end].dropna()


def mstats(r: pd.Series) -> dict:
    """Statistiques mensuelles : Sharpe annualisé par racine de 12 (sl.stats annualise en jours de 365)."""
    d = sl.stats(r)
    d["sharpe"] = float(r.mean() / r.std() * np.sqrt(12)) if r.std() > 0 else 0.0
    return d


def stage(px: pd.DataFrame, which: str, n_null: int = 1000, record: bool = True) -> dict:
    start, end = DESIGN if which == "conception" else FINAL
    led = sl.read_ledger()
    if len(led) and ((led.idea_id == IDEA_ID) & (led.stage == which)).any():
        raise RuntimeError(f"{IDEA_ID} / {which} : déjà exécuté (registre).")
    M = monthly(px)
    S = signal(M)
    r = run(M, weights_from_scores(S), start, end)
    s = mstats(r)
    rng = np.random.default_rng(13)
    null = []
    for _ in range(n_null):
        rr = run(M, weights_from_scores(S, rng), start, end)
        null.append(mstats(rr)["sharpe"])
    p = float((np.array(null) >= s["sharpe"]).mean() + 1 / (n_null + 1))
    ok = s["net_return"] > 0 and s["sharpe"] >= 0.5 and s["max_dd"] >= -0.35 and p <= ALPHA and s["n_obs"] >= 100
    res = dict(stage=which, start=start, end=end or str(M.index[-1].date()), **s, p=p, null_median=float(np.median(null)),
               mean_month=float(r.mean()), verdict="PASSE" if ok else "REFUSÉE")
    if record:
        sl._append(dict(idea_id=IDEA_ID, stage=which, period=f"{start}..{end or ''}", n_obs=s["n_obs"], sharpe=s["sharpe"], net_return=s["net_return"],
                        max_dd=s["max_dd"], t_stat=s["t_stat"], p_value=p, alpha=ALPHA, verdict=res["verdict"], spec_hash=SPEC_HASH))
    return res


def report(res: list[dict]) -> str:
    L = ["# XCTRY-01 : momentum entre pays (ETF)", "", "Règle gelée : signals/carte_xcountry.md.", "",
         "| Étape | Période | Sharpe | Rendement | Pire baisse | Rend. moyen/mois | Hasard (méd.) | p | Verdict |", "|---|---|---|---|---|---|---|---|---|"]
    for x in res:
        L.append(f"| {x['stage']} | {x['start']} → {x['end']} | {x['sharpe']:.2f} | {x['net_return']:+.0%} | {x['max_dd']:.0%} | "
                 f"{x['mean_month']*100:+.2f} % | {x['null_median']:.2f} | {x['p']:.3f} | **{x['verdict']}** |")
    return "\n".join(L)


def main(n_null: int = 1000) -> str:
    px = load()
    res = [stage(px, "conception", n_null)]
    if res[0]["verdict"] == "PASSE":
        res.append(stage(px, "final", n_null))
    return report(res)
