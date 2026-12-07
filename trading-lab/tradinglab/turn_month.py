"""TOM-01 : SPY détenu seulement la dernière séance du mois et les 3 premières du mois suivant ; espèces sinon. Règle : signals/carte_turnmonth.md (gelée avant le test)."""
from __future__ import annotations

import hashlib

import numpy as np
import pandas as pd

from . import signal_lab as sl

IDEA_ID = "TOM-01"
DESIGN = ("1993-02-01", "2009-12-31")
FINAL = ("2010-01-04", None)
COST_BPS = 2.0
LAST, FIRST = 1, 3
SPEC = f"TOM-01|SPY|last{LAST}|first{FIRST}|cash0|cost{COST_BPS}"
SPEC_HASH = hashlib.sha256(SPEC.encode()).hexdigest()[:12]
ALPHA = 0.05


def load() -> pd.Series:
    import yfinance as yf
    return yf.download("SPY", start="1993-01-01", auto_adjust=True, progress=False)["Close"].squeeze().dropna()


def window_mask(index: pd.DatetimeIndex) -> pd.Series:
    """Vrai pour les jours de rendement investis : la dernière séance du mois, les 3 premières du mois (calendrier, connu à l'avance)."""
    s = pd.Series(index, index=index)
    g = s.groupby([index.year, index.month])
    pos = g.cumcount()
    size = g.transform("size")
    return pd.Series(((pos < FIRST) | (pos >= size - LAST)).to_numpy(), index=index)


def run(px: pd.Series, mask: pd.Series, start, end=None) -> pd.Series:
    R = px.pct_change()
    pos = mask.astype(float)
    # la décision de détenir pendant le jour t est connue la veille : position(t) = mask(t), rendement du jour t = clôture(t-1) -> clôture(t)
    r = R * pos - pos.diff().abs().fillna(0.0) * COST_BPS / 1e4
    return r.loc[start:end]


def random_block_mask(index: pd.DatetimeIndex, rng) -> pd.Series:
    """Même exposition : un bloc de 4 séances consécutives tiré au hasard dans chaque mois."""
    m = np.zeros(len(index), dtype=bool)
    ym = pd.Series(range(len(index)), index=index).groupby([index.year, index.month])
    for _, ix in ym:
        pos = ix.to_numpy()
        if len(pos) < LAST + FIRST:
            m[pos] = True
            continue
        k = int(rng.integers(0, len(pos) - (LAST + FIRST) + 1))
        m[pos[k:k + LAST + FIRST]] = True
    return pd.Series(m, index=index)


def stage(px: pd.Series, which: str, n_null: int = 1000, record: bool = True) -> dict:
    start, end = DESIGN if which == "conception" else FINAL
    led = sl.read_ledger()
    if len(led) and ((led.idea_id == IDEA_ID) & (led.stage == which)).any():
        raise RuntimeError(f"{IDEA_ID} / {which} : déjà exécuté (registre).")
    mask = window_mask(px.index)
    r = run(px, mask, start, end)
    s = sl.stats(r)
    rng = np.random.default_rng(11)
    null = [sl.stats(run(px, random_block_mask(px.index, rng), start, end))["sharpe"] for _ in range(n_null)]
    p = float((np.array(null) >= s["sharpe"]).mean() + 1 / (n_null + 1))
    R = px.pct_change().loc[start:end]
    mk = mask.loc[R.index]
    n_in = int(mk.sum())
    ok = s["net_return"] > 0 and s["sharpe"] >= 0.5 and s["max_dd"] >= -0.35 and p <= ALPHA and n_in >= 300
    res = dict(stage=which, start=start, end=end or str(px.index[-1].date()), **s, p=p, null_median=float(np.median(null)),
               in_day=float(R[mk].mean()), out_day=float(R[~mk].mean()), n_in=n_in, share_in=float(mk.mean()), verdict="PASSE" if ok else "REFUSÉE")
    if record:
        sl._append(dict(idea_id=IDEA_ID, stage=which, period=f"{start}..{end or ''}", n_obs=s["n_obs"], sharpe=s["sharpe"], net_return=s["net_return"],
                        max_dd=s["max_dd"], t_stat=s["t_stat"], p_value=p, alpha=ALPHA, verdict=res["verdict"], spec_hash=SPEC_HASH))
    return res


def report(res: list[dict]) -> str:
    L = ["# TOM-01 : effet « tournant du mois » sur SPY", "",
         "Règle gelée : SPY détenu la dernière séance du mois et les 3 premières du mois suivant, espèces sinon ; 2 pb par côté. Carte : signals/carte_turnmonth.md.", "",
         "| Étape | Période | Sharpe | Rendement | Pire baisse | Jours investis | Rend. moyen/jour dedans | dehors | Hasard (méd.) | p | Verdict |", "|---|---|---|---|---|---|---|---|---|---|---|"]
    for x in res:
        L.append(f"| {x['stage']} | {x['start']} → {x['end']} | {x['sharpe']:.2f} | {x['net_return']:+.0%} | {x['max_dd']:.0%} | {x['n_in']} ({x['share_in']:.0%}) | "
                 f"{x['in_day']*1e4:+.1f} pb | {x['out_day']*1e4:+.1f} pb | {x['null_median']:.2f} | {x['p']:.3f} | **{x['verdict']}** |")
    L += ["", "## Limites", "", "- SPY déjà utilisé dans une chasse précédente (refusée) : l'examen final n'est pas vierge.",
          "- Espèces à rendement 0 (prudent), pas de fiscalité ni d'écart d'achat-vente réel. Ceci n'est pas un conseil financier."]
    return "\n".join(L)


def main(n_null: int = 1000) -> str:
    px = load()
    res = [stage(px, "conception", n_null)]
    if res[0]["verdict"] == "PASSE":
        res.append(stage(px, "final", n_null))
    return report(res)
