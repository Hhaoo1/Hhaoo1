"""REGIME-01 : bot par régime (carte gelée : signals/carte_regime.md). Aucun paramètre n'est choisi après coup."""
from __future__ import annotations
import numpy as np, pandas as pd
from . import signal_lab as sl
from . import signal_ideas as si

COST_BPS, REBAL, Q = 10.0, 7, 0.2
DESIGN, FINAL = sl.DESIGN, sl.FINAL
N_NULL, ALPHA, MIN_GAIN = 1000, 0.05, 0.2
CODE = {"TENDANCE": 1, "OSCILLATION": 2, "CRISE": 0}

def regime_labels(p: dict) -> pd.Series:
    """Régime décidé à la clôture t avec des données <= t (BTC seulement). Codes : 1 tendance, 2 oscillation, 0 crise/espèces ; NaN avant l'échauffement."""
    c = p["c"]["BTC"]
    er = (c - c.shift(60)).abs() / c.diff().abs().rolling(60).sum()
    er_med = er.rolling(365, min_periods=365).median()
    vol = c.pct_change().rolling(20).std()
    vol_q90 = vol.rolling(365, min_periods=365).quantile(0.9)
    lab = pd.Series(np.where(er > er_med, 1.0, 2.0), index=c.index).where(er_med.notna() & vol_q90.notna())
    return lab.where(~(vol > vol_q90), 0.0)

def legs(p: dict):
    c = p["c"]
    dates = c.index[::REBAL]
    Wm = sl.weights_from_scores(si.build_xmom(p).reindex(c.index).loc[dates], Q)
    Wr = sl.weights_from_scores(si.build_rev7(p).reindex(c.index).loc[dates], Q)
    return dates, Wm, Wr

def select(Wm, Wr, lab_dates):
    m = lab_dates.reindex(Wm.index)
    return Wm.mul((m == 1).astype(float), axis=0) + Wr.mul((m == 2).astype(float), axis=0)

def returns(Wd, R, index, cost=COST_BPS, lag=1):
    W = Wd.reindex(index).ffill().fillna(0.0)
    Wl = W.shift(lag).fillna(0.0)
    return (Wl * R).sum(axis=1) - Wl.diff().abs().sum(axis=1).fillna(0.0) * cost / 1e4

def evaluate(panel: dict, period, n_null=N_NULL) -> dict:
    c = panel["c"]; R = c.pct_change(); idx = c.index
    lab = regime_labels(panel); dates, Wm, Wr = legs(panel)
    lab_d = lab.loc[dates]
    sel = select(Wm, Wr, lab_d)
    sl_ = slice(period[0], period[1])
    r = returns(sel, R, idx).loc[sl_]
    st = sl.stats(r)
    refs = {"(a) toujours XMOM-01": returns(Wm, R, idx), "(b) toujours REV7-01": returns(Wr, R, idx),
            "(c) 50/50 permanent": returns(0.5 * (Wm + Wr), R, idx),
            "(d) 50/50 sauf crise": returns(0.5 * (Wm + Wr).mul((lab_d != 0).astype(float), axis=0), R, idx)}
    refst = {k: sl.stats(v.loc[sl_]) for k, v in refs.items()}
    # hasard : étiquettes décalées circulairement d'au moins 8 semaines
    arr = lab_d.to_numpy(); n = len(arr); null = []
    for b in range(n_null):
        rng = np.random.default_rng(101 + b)
        sh = pd.Series(np.roll(arr, int(rng.integers(8, n - 8))), index=lab_d.index)
        null.append(sl.stats(returns(select(Wm, Wr, sh), R, idx).loc[sl_])["sharpe"])
    p = (1 + sum(x >= st["sharpe"] for x in null)) / (n_null + 1)
    best_simple = max(refst[k]["sharpe"] for k in list(refst)[:3])
    ok = (st["n_obs"] >= 300 and st["sharpe"] >= 0.5 and st["net_return"] > 0 and st["max_dd"] >= -0.35
          and p <= ALPHA and st["sharpe"] >= best_simple + MIN_GAIN)
    # robustesse (information) : frais x2, retard d'un jour, sans la crypto la plus contributrice
    r2 = returns(sel, R, idx, cost=2 * COST_BPS).loc[sl_]
    rd = returns(sel, R, idx, lag=2).loc[sl_]
    Wl = sel.reindex(idx).ffill().fillna(0.0).shift(1).fillna(0.0)
    contrib = (Wl * R).loc[sl_].sum()
    top = contrib.idxmax()
    rt = returns(sel.drop(columns=top), R.drop(columns=top), idx).loc[sl_]
    inp = lab_d.loc[period[0]:period[1]]
    share = {k: float((inp == v).mean()) for k, v in CODE.items()}
    sleeve = {}
    for name, W in (("XMOM", Wm), ("REV7", Wr)):
        rr = returns(W, R, idx).loc[sl_]
        mask = pd.Series(lab_d.reindex(idx).ffill().shift(1), index=idx).loc[sl_]
        code = 1 if name == "XMOM" else 2
        sleeve[name] = sl.stats(rr[mask == code]) if (mask == code).sum() > 30 else None
    st.update(p_value=p, alpha=ALPHA, verdict="PASSE" if ok else "REFUSÉE", null_mean=float(np.mean(null)), n_trades=int((sel.diff().abs().sum(axis=1) > 0).sum()))
    return dict(st=st, refs=refst, best_simple=best_simple, rob=dict(cout_x2=sl.stats(r2), retard_1j=sl.stats(rd), sans_top=(top, sl.stats(rt))),
                share=share, sleeve=sleeve)

def idea() -> sl.Idea:
    rule = open("signals/carte_regime.md").read().split("## Règle exacte")[1].split("## Références")[0]
    return sl.Idea("REGIME-01", "Bot par régime (momentum / retour à la moyenne / espèces)",
                   "Technique choisie selon le régime de BTC", "voir signals/carte_regime.md", "30 cryptos Binance, clôtures quotidiennes",
                   rule, regime_labels, rebal=REBAL, quantile=Q, cost_bps=COST_BPS)

def record(stage: str, panel: dict) -> dict:
    i = idea(); sl._guards(i, stage)
    period = DESIGN if stage == "conception" else FINAL
    res = evaluate(panel, period)
    st = res["st"]
    sl._append(dict(idea_id=i.id, stage=stage, period=f"{period[0]}..{period[1] or 'aujourd hui'}", spec_hash=i.spec_hash,
                    **{k: (round(v, 6) if isinstance(v, float) else v) for k, v in st.items() if k in sl.COLS}))
    return res

def show(res: dict) -> str:
    st = res["st"]
    L = [f"Régime : Sharpe {st['sharpe']:.2f} · net {st['net_return']:+.1%} · pire baisse {st['max_dd']:.1%} · p {st['p_value']:.3f} · jours {st['n_obs']} · verdict {st['verdict']}",
         f"Hasard (Sharpe moyen des étiquettes décalées) {st['null_mean']:.2f} · meilleure technique simple {res['best_simple']:.2f} (seuil +0,2)", ""]
    for k, v in res["refs"].items():
        L.append(f"{k} : Sharpe {v['sharpe']:.2f} · net {v['net_return']:+.1%} · baisse {v['max_dd']:.1%}")
    L += ["", f"Part du temps : " + " · ".join(f"{k} {v:.0%}" for k, v in res["share"].items())]
    for k, v in res["sleeve"].items():
        L.append(f"{k} pendant les semaines où il est actif : " + ("n/a" if v is None else f"Sharpe {v['sharpe']:.2f}, {v['n_obs']} j"))
    rb = res["rob"]
    L += ["", f"Frais x2 : net {rb['cout_x2']['net_return']:+.1%} · retard 1 j : net {rb['retard_1j']['net_return']:+.1%} · sans {rb['sans_top'][0]} : net {rb['sans_top'][1]['net_return']:+.1%}"]
    return "\n".join(L)
