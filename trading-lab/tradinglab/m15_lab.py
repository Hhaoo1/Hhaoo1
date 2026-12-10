"""M15-LOT : quatre idées en bougies de 15 minutes sur 20 cryptos (carte : signals/carte_m15.md, gelée avant calcul).

Exécution : décision à la clôture de la bougie t ; ordres à l'ouverture de t+1 ; détention k bougies ;
frais 4,5 pb + glissement 2 pb par côté sur la rotation. Rendements agrégés par jour (date d'entrée, UTC).
"""
from __future__ import annotations

import hashlib
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from tradinglab import m15_data
from tradinglab import signal_lab as sl

CARD = Path(__file__).resolve().parents[1] / "signals" / "carte_m15.md"
COST_BPS = 6.5
MIN_HIST = 500
DESIGN = ("2021-06-01", "2023-12-31")
FINAL = ("2024-01-01", None)
ALPHA_DESIGN = 0.05 / 4
ALPHA_FINAL = 0.05
IDEAS = {
    "M15-A": dict(k=16, kind="rank", title="MOM-24h"),
    "M15-B": dict(k=4, kind="rank", title="REV-1h"),
    "M15-C": dict(k=16, kind="sign", title="TSMOM-24h"),
    "M15-D": dict(k=96, kind="rank", title="TimesFM-24h"),
}


def spec_hash(idea: str) -> str:
    return hashlib.sha256((CARD.read_text() + idea).encode()).hexdigest()[:12]


# ---------------------------------------------------------------- données
def panel(end_ms: int | None = None) -> tuple[pd.DataFrame, pd.DataFrame]:
    d = m15_data.load_all(end_ms)
    start = min(df.index[0] for df in d.values())
    last = max(df.index[-1] for df in d.values())
    grid = pd.date_range(start, last, freq="15min")
    O = pd.DataFrame({c: df["o"].reindex(grid) for c, df in d.items()})
    C = pd.DataFrame({c: df["c"].reindex(grid) for c, df in d.items()})
    return O, C


def decision_positions(n: int, k: int) -> np.ndarray:
    return np.arange(k, n - k - 3, k)


def raw_scores(C: pd.DataFrame, idea: str) -> pd.DataFrame:
    if idea == "M15-A" or idea == "M15-C":
        s = np.log(C / C.shift(96))
    elif idea == "M15-B":
        s = -np.log(C / C.shift(4))
    else:
        raise ValueError(idea)
    age = C.notna().cumsum()
    return s.where(age >= MIN_HIST)


def period_returns(O: pd.DataFrame, pos: np.ndarray, k: int, delay: int = 0) -> pd.DataFrame:
    """Rendement de détention de l'ouverture (p+1+delay) à l'ouverture (p+1+delay+k)."""
    a = O.values[pos + 1 + delay]
    b = O.values[pos + 1 + delay + k]
    r = b / a - 1
    return pd.DataFrame(np.nan_to_num(r, nan=0.0), index=O.index[pos + 1 + delay], columns=O.columns)


def weights(S: np.ndarray, kind: str) -> np.ndarray:
    T, N = S.shape
    W = np.zeros_like(S, dtype=float)
    valid = ~np.isnan(S)
    if kind == "sign":
        W[valid] = np.where(S[valid] > 0, 1.0, -1.0)
        return W / 20.0
    for t in range(T):
        v = np.where(valid[t])[0]
        if len(v) < 10:
            continue
        order = v[np.argsort(S[t, v], kind="stable")]
        W[t, order[:5]] = -0.1
        W[t, order[-5:]] = 0.1
    return W


def daily_returns(W: np.ndarray, PR: pd.DataFrame, cost_bps: float) -> pd.Series:
    prev = np.vstack([np.zeros((1, W.shape[1])), W[:-1]])
    turn = np.abs(W - prev).sum(axis=1)
    r = (W * PR.values).sum(axis=1) - turn * cost_bps / 1e4
    s = pd.Series(r, index=PR.index)
    return s.groupby(s.index.floor("D")).sum()


def stats(r: pd.Series) -> dict:
    sd = r.std()
    eq = (1 + r).cumprod()
    n = len(r)
    return dict(n_obs=n, sharpe=float(r.mean() / sd * np.sqrt(365)) if sd > 0 else 0.0, net_return=float(eq.iloc[-1] - 1),
                max_dd=float((eq / eq.cummax() - 1).min()), t_stat=float(r.mean() / (sd / np.sqrt(n))) if sd > 0 and n > 2 else 0.0)


def period_mask(idx: pd.DatetimeIndex, period) -> np.ndarray:
    lo = pd.Timestamp(period[0], tz="UTC")
    hi = pd.Timestamp(period[1], tz="UTC") + pd.Timedelta(days=1) if period[1] else pd.Timestamp.max.tz_localize("UTC")
    return (idx >= lo) & (idx < hi)


# ---------------------------------------------------------------- évaluation d'une idée sur une période
def evaluate(idea: str, O: pd.DataFrame, S_dec: pd.DataFrame, pos: np.ndarray, period, n_null: int = 200, cols=None) -> dict:
    cfg = IDEAS[idea]
    k = cfg["k"]
    cols = list(cols or O.columns)
    ent = O.index[pos + 1]
    m = period_mask(ent, period)
    Sx = S_dec[cols].values[m]
    posm = pos[m]
    PR = period_returns(O[cols], posm, k)
    W = weights(Sx, cfg["kind"])
    base = stats(daily_returns(W, PR, COST_BPS))
    out = dict(base=base, rets=daily_returns(W, PR, COST_BPS))
    out["cost2"] = stats(daily_returns(W, PR, 2 * COST_BPS))
    out["delay"] = stats(daily_returns(W, period_returns(O[cols], posm, k, delay=1), COST_BPS))
    contrib = pd.Series((W * PR.values).sum(axis=0), index=cols)
    best = contrib.idxmax()
    keep = [c for c in cols if c != best]
    Wk = weights(S_dec[keep].values[m], cfg["kind"])
    out["sans_meilleure"] = dict(coin=best, **stats(daily_returns(Wk, period_returns(O[keep], posm, k), COST_BPS)))
    # hasard : décalage circulaire du score de chaque crypto (>= 30 jours)
    rng = np.random.default_rng(11)
    per_day = 96 // k
    nulls = []
    T = len(Sx)
    for b in range(n_null):
        Sn = np.empty_like(Sx)
        for j in range(Sx.shape[1]):
            Sn[:, j] = np.roll(Sx[:, j], int(rng.integers(30 * per_day, max(30 * per_day + 1, T - 30 * per_day))))
        nulls.append(stats(daily_returns(weights(Sn, cfg["kind"]), PR, COST_BPS))["sharpe"])
    out["null"] = nulls
    out["n_periods"] = int(m.sum())
    return out


def verdict(base: dict, null: list, alpha: float, min_obs: int = 300) -> tuple[float, bool]:
    p = (1 + sum(x >= base["sharpe"] for x in null)) / (len(null) + 1)
    ok = base["sharpe"] >= 0.5 and base["net_return"] > 0 and base["max_dd"] >= -0.35 and p <= alpha and base["n_obs"] >= min_obs
    return p, ok


def robust(res: dict) -> dict:
    return dict(frais_x2=res["cost2"]["net_return"] > 0, retard_1_bougie=res["delay"]["net_return"] > 0,
                sans_meilleure=res["sans_meilleure"]["net_return"] > 0)


def record(idea: str, stage: str, period, base: dict, p: float, alpha: float, ok: bool) -> None:
    led = sl.read_ledger()
    mine = led[led.idea_id == idea]
    if stage == "final":
        if mine[(mine.stage == "conception") & (mine.verdict == "PASSE")].empty:
            raise PermissionError(f"{idea}: examen final réservé aux idées qui ont passé la conception.")
        if (mine.stage == "final").any():
            raise PermissionError(f"{idea}: examen final possible UNE seule fois.")
    elif (mine.stage == "conception").any():
        raise PermissionError(f"{idea}: conception déjà exécutée (une seule exécution par règle).")
    sl._append(dict(idea_id=idea, stage=stage, period=f"{period[0]}..{period[1] or 'aujourd hui'}", n_obs=base["n_obs"],
                    sharpe=round(base["sharpe"], 6), net_return=round(base["net_return"], 6), max_dd=round(base["max_dd"], 6),
                    t_stat=round(base["t_stat"], 6), p_value=round(p, 6), alpha=alpha, verdict="PASSE" if ok else "REFUSÉE",
                    spec_hash=spec_hash(idea)))


if __name__ == "__main__":
    print("utiliser run_m15.py")
