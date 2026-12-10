"""M15T-01 : TimesFM fournit direction ET risque ; positions hebdomadaires (carte : signals/carte_tfmall.md)."""
from __future__ import annotations
import hashlib, sys, time
from pathlib import Path
import numpy as np, pandas as pd

from tradinglab import m15_data, signal_lab as sl

CARD = Path(__file__).resolve().parents[1] / "signals" / "carte_tfmall.md"
CACHE = ".cache_m15"
CTX, H = 128, 7
DESIGN = ("2021-10-11", "2023-12-31")
FINAL = ("2024-01-01", None)
COST = 6.5
ANN = np.sqrt(52)


def daily_panel():
    cl, op, rv = {}, {}, {}
    for c in m15_data.COINS:
        d = pd.read_pickle(f"{CACHE}/{c}.pkl")
        r = np.log(d["c"]).diff()
        day = d.index.floor("D")
        n = r.groupby(r.index.floor("D")).count()
        rvd = np.sqrt((r ** 2).groupby(r.index.floor("D")).sum()).where(n >= 95)
        cl[c] = d["c"].groupby(day).last()
        op[c] = d["o"].groupby(day).first()
        rv[c] = rvd
    CL, OP, RV = pd.DataFrame(cl), pd.DataFrame(op), pd.DataFrame(rv)
    return CL.ffill(limit=3), OP.ffill(limit=3), RV.ffill(limit=3)      # jours manquants remplis (règle de la carte)


def mondays(idx, period):
    lo = pd.Timestamp(period[0], tz="UTC")
    hi = pd.Timestamp(period[1], tz="UTC") if period[1] else idx[-1]
    return [d for d in idx if d.weekday() == 0 and lo <= d <= hi and d + pd.Timedelta(days=7) <= idx[-1]]


def forecasts(CL, RV, mons, tag):
    path = f"{CACHE}/tfmall_{tag}.pkl"
    if Path(path).exists():
        return pd.read_pickle(path)
    import timesfm
    model = timesfm.TimesFM_2p5_200M_torch.from_pretrained("google/timesfm-2.5-200m-pytorch")
    model.compile(timesfm.ForecastConfig(max_context=CTX, max_horizon=H, normalize_inputs=True, use_continuous_quantile_head=True,
                                         force_flip_invariance=False, infer_is_positive=False, fix_quantile_crossing=True))
    lc, lr = np.log(CL), np.log(RV)
    R = pd.DataFrame(np.nan, index=mons, columns=CL.columns)
    S = R.copy()
    items = []
    for m in mons:
        pc = lc.loc[:m - pd.Timedelta(days=1)].iloc[-CTX:]
        pr = lr.loc[:m - pd.Timedelta(days=1)].iloc[-CTX:]
        for c in CL.columns:
            a, b = pc[c].values, pr[c].values
            if len(a) == CTX and np.isfinite(a).all() and np.isfinite(b).all():
                items.append((m, c, a.astype(np.float32), b.astype(np.float32)))
    t0 = time.time()
    for i in range(0, len(items), 160):
        bt = items[i:i + 160]
        pp, _ = model.forecast(horizon=H, inputs=[x[2] for x in bt])
        pv, _ = model.forecast(horizon=H, inputs=[x[3] for x in bt])
        for (m, c, a, b), fp, fv in zip(bt, pp, pv):
            R.loc[m, c] = float(np.exp(fp[H - 1] - a[-1]) - 1)
            S.loc[m, c] = float(np.sqrt(np.mean(np.exp(2 * fv[:H]))))
        print(f"{min(i + 160, len(items))}/{len(items)} · {time.time() - t0:.0f}s", flush=True)
    out = pd.concat({"R": R, "sig": S}, axis=1)
    out.to_pickle(path)
    return out


def weights(score, sig):
    T, N = score.shape
    W = np.zeros((T, N))
    for t in range(T):
        v = np.where(~np.isnan(score[t]) & ~np.isnan(sig[t]) & (sig[t] > 0))[0]
        if len(v) < 10:
            continue
        o = v[np.argsort(score[t, v], kind="stable")]
        for side, idx in ((-1, o[:5]), (1, o[-5:])):
            w = 1.0 / sig[t, idx]
            W[t, idx] = side * 0.5 * w / w.sum()
    return W


def weekly_returns(W, OP, mons, delay=0):
    ret = []
    for m in mons:
        a = OP.loc[m + pd.Timedelta(days=delay)].values
        b = OP.loc[m + pd.Timedelta(days=7 + delay)].values
        ret.append(np.nan_to_num(b / a - 1, nan=0.0))
    return np.array(ret)


def net_series(W, PR, mons, cost):
    prev = np.vstack([np.zeros((1, W.shape[1])), W[:-1]])
    turn = np.abs(W - prev).sum(1)
    return pd.Series((W * PR).sum(1) - turn * cost / 1e4, index=mons)


def stats(r):
    sd = r.std()
    eq = (1 + r).cumprod()
    n = len(r)
    return dict(n_obs=n, sharpe=float(r.mean() / sd * ANN) if sd > 0 else 0.0, net_return=float(eq.iloc[-1] - 1),
                max_dd=float((eq / eq.cummax() - 1).min()), t_stat=float(r.mean() / (sd / np.sqrt(n))) if sd > 0 and n > 2 else 0.0)


def evaluate(period, tag, n_null=200):
    CL, OP, RV = daily_panel()
    mons = mondays(CL.index, period)
    F = forecasts(CL, RV, mons, tag)
    R, sig = F["R"].values, F["sig"].values
    score = R / (sig * np.sqrt(7))
    W = weights(score, sig)
    PR = weekly_returns(W, OP, mons)
    base = stats(net_series(W, PR, mons, COST))
    out = dict(base=base, rets=net_series(W, PR, mons, COST))
    out["cost2"] = stats(net_series(W, PR, mons, 2 * COST))
    out["delay"] = stats(net_series(W, weekly_returns(W, OP, mons, 1), mons, COST))
    contrib = pd.Series((W * PR).sum(0), index=CL.columns)
    best = contrib.idxmax()
    keep = [i for i, c in enumerate(CL.columns) if c != best]
    Wk = weights(score[:, keep], sig[:, keep])
    out["sans_meilleure"] = dict(coin=best, **stats(net_series(Wk, PR[:, keep], mons, COST)))
    rng = np.random.default_rng(5)
    nulls = []
    T = len(mons)
    for b in range(n_null):
        Sn = np.empty_like(score)
        for j in range(score.shape[1]):
            Sn[:, j] = np.roll(score[:, j], int(rng.integers(8, max(9, T - 8))))
        nulls.append(stats(net_series(weights(Sn, sig), PR, mons, COST))["sharpe"])
    out["null"] = nulls
    basket = pd.Series(PR.mean(1), index=mons)
    r = out["rets"]
    out["up_down"] = dict(up=float(r[basket > 0].mean()), down=float(r[basket <= 0].mean()), n_up=int((basket > 0).sum()), n_down=int((basket <= 0).sum()))
    return out


def spec_hash():
    return hashlib.sha256(CARD.read_bytes()).hexdigest()[:12]


def record(stage, period, o, p, alpha, ok):
    led = sl.read_ledger()
    mine = led[led.idea_id == "M15T-01"]
    if stage == "final":
        if mine[(mine.stage == "conception") & (mine.verdict == "PASSE")].empty:
            raise PermissionError("examen final réservé à une conception passée")
        if (mine.stage == "final").any():
            raise PermissionError("examen final possible une seule fois")
    elif (mine.stage == "conception").any():
        raise PermissionError("conception déjà exécutée")
    b = o["base"]
    sl._append(dict(idea_id="M15T-01", stage=stage, period=f"{period[0]}..{period[1] or 'aujourd hui'}", n_obs=b["n_obs"],
                    sharpe=round(b["sharpe"], 6), net_return=round(b["net_return"], 6), max_dd=round(b["max_dd"], 6),
                    t_stat=round(b["t_stat"], 6), p_value=round(p, 6), alpha=alpha, verdict="PASSE" if ok else "REFUSÉE", spec_hash=spec_hash()))


if __name__ == "__main__":
    stage = sys.argv[1]
    period = DESIGN if stage == "conception" else FINAL
    alpha = 0.025 if stage == "conception" else 0.05
    o = evaluate(period, "design" if stage == "conception" else "final")
    b = o["base"]
    p = (1 + sum(x >= b["sharpe"] for x in o["null"])) / (len(o["null"]) + 1)
    ok = b["sharpe"] >= 0.5 and b["net_return"] > 0 and b["max_dd"] >= -0.35 and p <= alpha and b["n_obs"] >= 100
    robust = dict(frais_x2=o["cost2"]["net_return"] > 0, retard_1_jour=o["delay"]["net_return"] > 0, sans_meilleure=o["sans_meilleure"]["net_return"] > 0)
    record(stage, period, o, p, alpha, ok)
    print(f"M15T-01 {stage} · {b['n_obs']} semaines")
    print(f"Sharpe {b['sharpe']:.2f} · rendement net {b['net_return']*100:.1f}% · pire baisse {b['max_dd']*100:.1f}% · t {b['t_stat']:.2f} · p {p:.4f} (seuil {alpha}) · hasard moyen {np.mean(o['null']):.2f}")
    print(f"frais x2 : {o['cost2']['net_return']*100:.1f}% · retard 1 jour : {o['delay']['net_return']*100:.1f}% · sans {o['sans_meilleure']['coin']} : {o['sans_meilleure']['net_return']*100:.1f}%")
    ud = o["up_down"]
    print(f"semaines où le panier monte ({ud['n_up']}) : {ud['up']*1e4:.1f} pb/semaine · où il baisse ({ud['n_down']}) : {ud['down']*1e4:.1f} pb/semaine")
    print("VERDICT :", "PASSE" if ok else "REFUSÉE", "| robustesse :", robust)
