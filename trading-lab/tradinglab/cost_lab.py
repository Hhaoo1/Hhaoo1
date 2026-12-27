"""Tableau des frais : pour chaque idée « classement » déjà testée, gain avant frais par unité échangée et coût maximal supporté.
DESCRIPTIF (période de conception, déjà consommée) : ce n'est pas un test et il ne change aucune règle."""
from __future__ import annotations
import numpy as np, pandas as pd
from . import signal_lab as sl, signal_ideas as si

def weights_daily(idea, panel):
    c = panel["c"]; S = idea.build(panel).reindex(c.index)
    beta = None
    if idea.scheme == "beta":
        beta = idea.beta_fn(panel).reindex(index=S.index, columns=S.columns) if idea.beta_fn is not None else -S
    dates = S.index[::idea.rebal]
    W = sl.weights_from_scores(S.loc[dates], idea.quantile, None if beta is None else beta.loc[dates]).reindex(S.index).ffill().fillna(0.0)
    return W.shift(1).fillna(0.0), c.pct_change()

def row(idea, panel, period=sl.DESIGN):
    Wl, R = weights_daily(idea, panel)
    sl_ = slice(period[0], period[1])
    gross = (Wl * R).sum(axis=1).loc[sl_]
    turn = Wl.diff().abs().sum(axis=1).fillna(0.0).loc[sl_]
    g_bp, t = gross.mean() * 1e4, turn.mean()
    be = g_bp / t if t > 0 else float("nan")
    net = gross - turn * idea.cost_bps / 1e4
    return dict(idee=idea.id, brut_pb_jour=g_bp, rotation_jour=t, gain_par_unite=be, cout_suppose=idea.cost_bps,
                marge=be / idea.cost_bps if t > 0 else float("nan"),
                sharpe_brut=sl.stats(gross)["sharpe"], sharpe_net=sl.stats(net)["sharpe"], jours=len(gross))

def run() -> pd.DataFrame:
    panel = sl.load_panel()
    ideas = list(si.IDEAS) + list(si.LOT2_IDEAS) + list(si.LOT3_IDEAS) + list(si.LOT3B_IDEAS) + [si.BAB]
    seen, rows = set(), []
    for i in ideas:
        if i.id in seen or i.kind != "ranking":
            continue
        seen.add(i.id)
        try:
            rows.append(row(i, panel))
        except Exception as e:
            rows.append(dict(idee=i.id, erreur=repr(e)[:80]))
    return pd.DataFrame(rows)

if __name__ == "__main__":
    pd.set_option("display.width", 200)
    print(run().round(2).to_string())
