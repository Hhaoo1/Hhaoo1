"""VOLSHOCK-03 : comme VOLSHOCK-02 avec 20 % d'entrées et 40 % de maintien. Carte gelée : signals/carte_volshock3.md."""
from __future__ import annotations
import inspect
import numpy as np, pandas as pd
from . import signal_lab as sl, signal_ideas as si

COST, REBAL, MIN_N, N_NULL, ALPHA_D, ALPHA_F = 10.0, 7, 10, 500, 0.05 / 3, 0.05

def select_weights(S: pd.DataFrame) -> pd.DataFrame:
    """S : scores aux dates de rééquilibrage (plus haut = acheter). Entrée sur k_in extrêmes, maintien tant que dans k_hold (voir la carte VOLSHOCK-03)."""
    A = S.to_numpy(dtype=float); T, N = A.shape
    W = np.zeros((T, N)); pl, ps = set(), set()
    for t in range(T):
        ok = np.where(~np.isnan(A[t]))[0]; n = len(ok)
        if n < MIN_N:
            pl, ps = set(), set(); continue
        k_in, k_hold = max(3, int(round(0.20 * n))), max(6, int(round(0.40 * n)))
        order = ok[np.argsort(-A[t, ok], kind="stable")]          # du mieux classé au moins bien classé
        top_hold, bot_hold = set(order[:k_hold]), set(order[::-1][:k_hold])
        L = [i for i in order if i in pl and i in top_hold][:k_in]
        for i in order:
            if len(L) >= k_in: break
            if i not in L: L.append(i)
        Ls = set(L)
        Sh = [i for i in order[::-1] if i in ps and i in bot_hold and i not in Ls][:k_in]
        for i in order[::-1]:
            if len(Sh) >= k_in: break
            if i not in Sh and i not in Ls: Sh.append(i)
        for i in L: W[t, i] = 0.5 / len(L)
        for i in Sh: W[t, i] = -0.5 / len(Sh)
        pl, ps = set(L), set(Sh)
    return pd.DataFrame(W, index=S.index, columns=S.columns)

def daily(Wd: pd.DataFrame, R: pd.DataFrame, cost: float):
    Wl = Wd.reindex(R.index).ffill().fillna(0.0).shift(1).fillna(0.0)
    return (Wl * R).sum(axis=1) - Wl.diff().abs().sum(axis=1).fillna(0.0) * cost / 1e4, Wl

def evaluate(panel: dict, period, alpha: float, n_null: int = N_NULL) -> dict:
    c = panel["c"]; R = c.pct_change()
    S = si.build_volshock(panel).reindex(c.index)
    dates = S.index[::REBAL]; Sd = S.loc[dates]
    sl_ = slice(period[0], period[1])
    r, Wl = daily(select_weights(Sd), R, COST)
    r, Wl = r.loc[sl_], Wl.loc[sl_]
    st = sl.stats(r)
    r0, _ = daily(select_weights(Sd), R, 0.0); r0 = r0.loc[sl_]
    r2, _ = daily(select_weights(Sd), R, 2 * COST); r2 = r2.loc[sl_]
    turn = float(Wl.diff().abs().sum(axis=1).mean()); g = float(r0.mean() * 1e4)
    # VOLSHOCK-01 tel quel, même période (information)
    v01 = sl.portfolio(S, R, REBAL, 0.2, COST, *period)
    v01_0 = sl.portfolio(S, R, REBAL, 0.2, 0.0, *period)
    Wl01 = sl.weights_from_scores(Sd, 0.2).reindex(c.index).ffill().fillna(0.0).shift(1).fillna(0.0).loc[sl_]
    t01 = float(Wl01.diff().abs().sum(axis=1).mean())
    valid = Sd.notna(); null = []
    for b in range(n_null):
        keys = pd.DataFrame(np.random.default_rng(701 + b).random(valid.shape), index=Sd.index, columns=Sd.columns).where(valid)
        rb, _ = daily(select_weights(keys), R, COST)
        null.append(sl.stats(rb.loc[sl_])["sharpe"])
    p = (1 + sum(x >= st["sharpe"] for x in null)) / (n_null + 1)
    ok = st["n_obs"] >= 300 and st["sharpe"] >= 0.5 and st["net_return"] > 0 and st["max_dd"] >= -0.35 and p <= alpha
    st.update(p_value=p, alpha=alpha, verdict="PASSE" if ok else "REFUSÉE", null_mean=float(np.mean(null)), n_trades=0)
    info = dict(rotation=turn, brut_pb_jour=g, gain_unite=g / turn if turn else float("nan"), sharpe_brut=sl.stats(r0)["sharpe"],
                sharpe_frais_x2=sl.stats(r2)["sharpe"], v01_sharpe_net=sl.stats(v01)["sharpe"], v01_sharpe_brut=sl.stats(v01_0)["sharpe"],
                v01_rotation=t01, v01_brut_pb_jour=float(v01_0.mean() * 1e4))
    return dict(st=st, info=info)

def idea() -> sl.Idea:
    rule = open("signals/carte_volshock3.md").read().split("## Règle exacte")[1].split("## Hasard")[0] + inspect.getsource(select_weights)
    return sl.Idea("VOLSHOCK-03", "VOLSHOCK-01 + 6+6 cryptos + bande 40 %", "voir signals/carte_volshock3.md", "voir signals/carte_volshock3.md",
                   "Volume en dollars Binance, 30 cryptos", rule, si.build_volshock, rebal=REBAL, quantile=0.2, cost_bps=COST)

def record(stage: str, panel: dict) -> dict:
    i = idea(); sl._guards(i, stage)
    period = sl.DESIGN if stage == "conception" else sl.FINAL
    res = evaluate(panel, period, ALPHA_D if stage == "conception" else ALPHA_F)
    sl._append(dict(idea_id=i.id, stage=stage, period=f"{period[0]}..{period[1] or 'aujourd hui'}", spec_hash=i.spec_hash,
                    **{k: (round(v, 6) if isinstance(v, float) else v) for k, v in res["st"].items() if k in sl.COLS}))
    return res

def show(res: dict) -> str:
    s, i = res["st"], res["info"]
    return "\n".join([f"Sharpe net {s['sharpe']:.2f} · net {s['net_return']:+.1%} · pire baisse {s['max_dd']:.1%} · p {s['p_value']:.3f} (seuil {s['alpha']}) · jours {s['n_obs']} · {s['verdict']} · hasard moyen {s['null_mean']:.2f}",
        f"Rotation/jour {i['rotation']:.3f} (VOLSHOCK-01 : {i['v01_rotation']:.3f}) · gain brut {i['brut_pb_jour']:+.1f} pb/jour (VOLSHOCK-01 : {i['v01_brut_pb_jour']:+.1f}) · gain par unité échangée {i['gain_unite']:.1f} pb (coût 10)",
        f"Sharpe brut {i['sharpe_brut']:.2f} (VOLSHOCK-01 brut {i['v01_sharpe_brut']:.2f}, net {i['v01_sharpe_net']:.2f}) · frais x2 : Sharpe {i['sharpe_frais_x2']:.2f}"])
