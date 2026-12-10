"""Lance la CONCEPTION (une seule fois par idée) ou l'EXAMEN FINAL (idées passées, une seule fois) du lot M15."""
import sys
import numpy as np, pandas as pd
from tradinglab import m15_lab as L

stage = sys.argv[1]                      # conception | final
ideas = sys.argv[2:] or list(L.IDEAS)
period = L.DESIGN if stage == "conception" else L.FINAL
alpha = L.ALPHA_DESIGN if stage == "conception" else L.ALPHA_FINAL
O, C = L.panel()
rows = []
for idea in ideas:
    cfg = L.IDEAS[idea]
    pos = L.decision_positions(len(C), cfg["k"])
    if idea == "M15-D":
        S = pd.read_pickle(".cache_m15/tfm_scores.pkl").reindex(C.index[pos]).reindex(columns=C.columns)
        S.index = C.index[pos]
    else:
        S = L.raw_scores(C, idea).iloc[pos]
    res = L.evaluate(idea, O, S, pos, period)
    p, ok = L.verdict(res["base"], res["null"], alpha)
    rob = L.robust(res)
    L.record(idea, stage, period, res["base"], p, alpha, ok)
    b = res["base"]
    print(f"\n== {idea} {cfg['title']} · {stage} · {len(res['rets'])} jours")
    print(f"Sharpe {b['sharpe']:.2f} · rendement net {b['net_return']*100:.1f}% · pire baisse {b['max_dd']*100:.1f}% · t {b['t_stat']:.2f} · p {p:.4f} (seuil {alpha}) · hasard moyen {np.mean(res['null']):.2f}")
    print(f"frais x2 : {res['cost2']['net_return']*100:.1f}% · retard 1 bougie : {res['delay']['net_return']*100:.1f}% · sans {res['sans_meilleure']['coin']} : {res['sans_meilleure']['net_return']*100:.1f}%")
    print("VERDICT :", "PASSE" if ok else "REFUSÉE", "| robustesse :", rob)
    m = res["rets"]
    gross = m.sum()
    print(f"rendement quotidien moyen {m.mean()*1e4:.2f} pb ; mois positifs {(m.groupby(m.index.to_period('M')).sum()>0).mean()*100:.0f}%")
