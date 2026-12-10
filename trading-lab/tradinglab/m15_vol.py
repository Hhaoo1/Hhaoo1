"""M15V-01 : TimesFM prévoit-il la volatilité hebdomadaire mieux que 3 méthodes simples ? (carte : signals/carte_tfmvol.md)"""
from __future__ import annotations
import hashlib, sys, time
from pathlib import Path
import numpy as np, pandas as pd

from tradinglab import m15_data, signal_lab as sl

CARD = Path(__file__).resolve().parents[1] / "signals" / "carte_tfmvol.md"
CTX, H = 128, 7
DESIGN = ("2021-10-11", "2023-12-31")
FINAL = ("2024-01-01", None)
ALPHA = 0.05 / 3
CACHE = ".cache_m15"


def daily_rv() -> pd.DataFrame:
    cols = {}
    for c in m15_data.COINS:
        df = pd.read_pickle(f"{CACHE}/{c}.pkl")["c"]
        r = np.log(df).diff()
        sq = (r ** 2).groupby(r.index.floor("D"))
        rv = np.sqrt(sq.sum())
        n = r.groupby(r.index.floor("D")).count()
        cols[c] = rv.where(n >= 95)
    return pd.DataFrame(cols)


def mondays(rv: pd.DataFrame, period) -> list[pd.Timestamp]:
    lo = pd.Timestamp(period[0], tz="UTC")
    hi = pd.Timestamp(period[1], tz="UTC") if period[1] else rv.index[-1]
    return [d for d in rv.index if d.weekday() == 0 and lo <= d <= hi and d + pd.Timedelta(days=6) <= rv.index[-1]]


def baselines(rv: pd.DataFrame, mons: list) -> dict[str, pd.DataFrame]:
    sq = rv ** 2
    ew = sq.copy()
    lam = 0.94
    for i in range(len(sq)):
        if i == 0:
            continue
        prev = ew.iloc[i - 1]
        ew.iloc[i] = lam * prev.fillna(sq.iloc[i]) + (1 - lam) * sq.iloc[i]
    out = {"naive": [], "ewma": [], "mean28": [], "target": []}
    for m in mons:
        past = sq.loc[:m - pd.Timedelta(days=1)]
        out["naive"].append(past.iloc[-7:].mean(skipna=False))
        out["mean28"].append(past.iloc[-28:].mean(skipna=False))
        out["ewma"].append(ew.loc[:m - pd.Timedelta(days=1)].iloc[-1])
        out["target"].append(sq.loc[m:m + pd.Timedelta(days=6)].mean(skipna=False))
    return {k: pd.DataFrame(v, index=mons) for k, v in out.items()}


def tfm_forecast(rv: pd.DataFrame, mons: list, tag: str) -> pd.DataFrame:
    path = f"{CACHE}/tfmvol_{tag}.pkl"
    if Path(path).exists():
        return pd.read_pickle(path)
    import torch, timesfm
    model = timesfm.TimesFM_2p5_200M_torch.from_pretrained("google/timesfm-2.5-200m-pytorch")
    model.compile(timesfm.ForecastConfig(max_context=CTX, max_horizon=H, normalize_inputs=True, use_continuous_quantile_head=True,
                                         force_flip_invariance=False, infer_is_positive=False, fix_quantile_crossing=True))
    lrv = np.log(rv)
    res = pd.DataFrame(np.nan, index=mons, columns=rv.columns)
    items = []
    for m in mons:
        past = lrv.loc[:m - pd.Timedelta(days=1)].iloc[-CTX:]
        for c in rv.columns:
            w = past[c].values
            if len(w) == CTX and np.isfinite(w).all():
                items.append((m, c, w.astype(np.float32)))
    t0 = time.time()
    for i in range(0, len(items), 160):
        b = items[i:i + 160]
        pt, _ = model.forecast(horizon=H, inputs=[x[2] for x in b])
        for (m, c, _), f in zip(b, pt):
            res.loc[m, c] = float(np.mean(np.exp(2 * f[:H])))
        print(f"{min(i + 160, len(items))}/{len(items)} · {time.time() - t0:.0f}s", flush=True)
    res.to_pickle(path)
    return res


def qlike(real: np.ndarray, pred: np.ndarray) -> np.ndarray:
    ratio = real / pred
    return ratio - np.log(ratio) - 1


def evaluate(period, tag: str) -> dict:
    from scipy import stats as st
    rv = daily_rv()
    mons = mondays(rv, period)
    B = baselines(rv, mons)
    B["timesfm"] = tfm_forecast(rv, mons, tag)
    tgt = B["target"]
    ok = tgt.notna()
    for k in ("naive", "ewma", "mean28", "timesfm"):
        ok &= B[k].notna() & (B[k] > 0)
    ok &= tgt > 0
    res, loss = {}, {}
    for k in ("timesfm", "naive", "ewma", "mean28"):
        p = B[k].where(ok)
        c = (tgt.where(ok) / p).stack().mean()               # constante d'étalonnage propre à la méthode
        loss[k] = pd.DataFrame(qlike(tgt.where(ok).values, (p * c).values), index=mons, columns=tgt.columns)
        res[k] = float(np.nanmean(loss[k].values))
    out = dict(n_weeks=int(ok.any(axis=1).sum()), n_obs=int(ok.values.sum()), qlike=res)
    for k in ("naive", "ewma", "mean28"):
        d = (loss[k] - loss["timesfm"]).mean(axis=1, skipna=True).dropna()
        t = d.mean() / (d.std() / np.sqrt(len(d)))
        out[f"vs_{k}"] = dict(t=float(t), p=float(1 - st.t.cdf(t, len(d) - 1)), diff=float(d.mean()))
    out["pass"] = (out["n_weeks"] >= 100 and all(out[f"vs_{k}"]["p"] <= ALPHA and res["timesfm"] < res[k] for k in ("naive", "ewma", "mean28")))
    return out


def spec_hash() -> str:
    return hashlib.sha256(CARD.read_bytes()).hexdigest()[:12]


def record(stage: str, period, o: dict, alpha: float) -> None:
    led = sl.read_ledger()
    mine = led[led.idea_id == "M15V-01"]
    if stage == "final":
        if mine[(mine.stage == "conception") & (mine.verdict == "PASSE")].empty:
            raise PermissionError("examen final réservé à une conception passée")
        if (mine.stage == "final").any():
            raise PermissionError("examen final possible une seule fois")
    elif (mine.stage == "conception").any():
        raise PermissionError("conception déjà exécutée")
    t = min(o[f"vs_{k}"]["t"] for k in ("naive", "ewma", "mean28"))
    p = max(o[f"vs_{k}"]["p"] for k in ("naive", "ewma", "mean28"))
    sl._append(dict(idea_id="M15V-01", stage=stage, period=f"{period[0]}..{period[1] or 'aujourd hui'}", n_obs=o["n_weeks"], sharpe=0.0,
                    net_return=0.0, max_dd=0.0, t_stat=round(t, 6), p_value=round(p, 6), alpha=alpha,
                    verdict="PASSE" if o["pass"] else "REFUSÉE", spec_hash=spec_hash()))


if __name__ == "__main__":
    stage = sys.argv[1]
    period = DESIGN if stage == "conception" else FINAL
    alpha = ALPHA
    o = evaluate(period, "design" if stage == "conception" else "final")
    record(stage, period, o, alpha)
    print(f"M15V-01 {stage} · {o['n_weeks']} semaines · {o['n_obs']} observations")
    print("perte QLIKE moyenne (plus bas = mieux) :", {k: round(v, 4) for k, v in o["qlike"].items()})
    for k in ("naive", "ewma", "mean28"):
        v = o[f"vs_{k}"]
        print(f"TimesFM vs {k}: écart de perte {v['diff']:+.4f} · t {v['t']:.2f} · p {v['p']:.4f} (seuil {ALPHA:.4f})")
    print("VERDICT :", "PASSE" if o["pass"] else "REFUSÉE")
