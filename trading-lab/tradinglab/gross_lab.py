"""Lot GAINBRUT : LEAD-01 et DBETA-01 (cartes gelées : signals/carte_gainbrut.md)."""
from __future__ import annotations
import inspect
import numpy as np, pandas as pd
from . import signal_lab as sl

ALPHA_D, ALPHA_F, MIN_MARGIN = 0.05 / 2, 0.05, 2.0

# ------------------------------------------------------------------ DBETA-01
def build_dbeta(p):
    """Score = bêta baissier - bêta haussier (régression sur BTC, 180 jours, >= 40 jours par côté). Plus haut = acheter. BTC exclu."""
    r = p["c"].pct_change(); rb = r["BTC"]
    X = pd.DataFrame({c: rb for c in r.columns})
    valid = r.notna() & X.notna()
    def beta(mask):
        m = mask & valid
        x, y = X.where(m, 0.0), r.where(m, 0.0)
        n = m.astype(float).rolling(180).sum()
        sx, sy = x.rolling(180).sum(), y.rolling(180).sum()
        sxy, sxx = (x * y).rolling(180).sum(), (x * x).rolling(180).sum()
        b = (sxy - sx * sy / n) / (sxx - sx * sx / n)
        return b.where(n >= 40)
    down = pd.DataFrame({c: rb < 0 for c in r.columns}); up = pd.DataFrame({c: rb > 0 for c in r.columns})
    S = beta(down) - beta(up)
    S["BTC"] = np.nan
    return S

DBETA = sl.Idea("DBETA-01", "Prime du bêta baissier moins haussier", "voir signals/carte_gainbrut.md", "voir signals/carte_gainbrut.md",
                "Clôtures quotidiennes Binance, 30 cryptos", "voir signals/carte_gainbrut.md", build_dbeta, rebal=7, quantile=0.2, cost_bps=10.0)

def run_dbeta(panel, stage, n_null=200):
    sl._guards(DBETA, stage)
    period = sl.DESIGN if stage == "conception" else sl.FINAL
    alpha = ALPHA_D if stage == "conception" else ALPHA_F
    c = panel["c"]; S = DBETA.build(panel).reindex(c.index); R = c.pct_change()
    r = sl.portfolio(S, R, 7, 0.2, 10.0, *period)
    st = sl.stats(r)
    null = sl.null_sharpes(S, R, 7, 0.2, 10.0, *period, n=n_null)
    dates = S.index[::7]
    W = sl.weights_from_scores(S.loc[dates], 0.2).reindex(S.index).ffill().fillna(0.0).shift(1).fillna(0.0)
    sl_ = slice(*period)
    g = sl.portfolio(S, R, 7, 0.2, 0.0, *period); turn = float(W.diff().abs().sum(axis=1).loc[sl_].mean())
    gain_u = float(g.mean() * 1e4) / turn if turn else float("nan")
    p = (1 + sum(x >= st["sharpe"] for x in null)) / (len(null) + 1)
    ok = (st["n_obs"] >= 300 and st["sharpe"] >= 0.5 and st["net_return"] > 0 and st["max_dd"] >= -0.35 and p <= alpha and gain_u >= MIN_MARGIN * 10.0)
    st.update(p_value=p, alpha=alpha, verdict="PASSE" if ok else "REFUSÉE", null_mean=float(np.mean(null)), n_trades=0)
    sl._append(dict(idea_id=DBETA.id, stage=stage, period=f"{period[0]}..{period[1] or 'aujourd hui'}", spec_hash=DBETA.spec_hash,
                    **{k: (round(v, 6) if isinstance(v, float) else v) for k, v in st.items() if k in sl.COLS}))
    info = dict(sharpe_brut=sl.stats(g)["sharpe"], brut_pb_jour=float(g.mean() * 1e4), rotation=turn, gain_unite=gain_u, marge=gain_u / 10.0)
    return st, info

# ------------------------------------------------------------------ LEAD-01
HOLD, Z, WIN, COST_UNIT, W_LEG = 4, 1.5, 168, 6.5, 0.5

def hourly():
    from . import m15_lab
    O, C = m15_lab.panel()
    cnt = C.notna().resample("1h").sum()
    O1 = O.resample("1h").first().where(cnt >= 4); C1 = C.resample("1h").last().where(cnt >= 4)
    return O1, C1

def lead_signal(C1: pd.DataFrame, O1: pd.DataFrame) -> pd.Series:
    """s = +1 / -1 à la clôture de l'heure t si |rendement horaire de BTC| >= 1,5 écart-type (168 h précédentes, heure t exclue), sinon 0."""
    b = C1["BTC"] / O1["BTC"] - 1
    sd = b.shift(1).rolling(WIN).std()
    z = b / sd
    return np.sign(b).where(z.abs() >= Z, 0.0).fillna(0.0)

def lead_forward(C1, O1) -> pd.Series:
    """Écart alt-panier moins BTC de l'ouverture de t+1 à la clôture de t+4 (connu seulement après coup, utilisé pour le gain)."""
    alts = [c for c in C1.columns if c != "BTC"]
    ra = (C1[alts].shift(-HOLD) / O1[alts].shift(-1) - 1).mean(axis=1)
    rb = C1["BTC"].shift(-HOLD) / O1["BTC"].shift(-1) - 1
    return ra - rb

def lead_trades(sig: np.ndarray, fwd: np.ndarray, idx: pd.DatetimeIndex):
    rows, busy = [], -1
    for t in np.where(sig != 0)[0]:
        if t <= busy or t + HOLD >= len(sig) or np.isnan(fwd[t]):
            continue
        gross = W_LEG * sig[t] * fwd[t]
        rows.append((idx[t + HOLD], gross, gross - 2.0 * COST_UNIT / 1e4))
        busy = t + HOLD
    return pd.DataFrame(rows, columns=["sortie", "brut", "net"])

def to_daily(tr: pd.DataFrame, start, end, col):
    days = pd.date_range(pd.Timestamp(start, tz="UTC").normalize(), pd.Timestamp(end or tr.sortie.max(), tz="UTC") if end else tr.sortie.max().normalize())
    if tr.empty:
        return pd.Series(0.0, index=days)
    return tr.groupby(tr.sortie.dt.normalize())[col].sum().reindex(days).fillna(0.0)

LEAD = sl.Idea("LEAD-01", "Diffusion en retard d'un choc BTC", "voir signals/carte_gainbrut.md", "voir signals/carte_gainbrut.md",
               "Bougies 15 min Binance, 20 cryptos, agrégées en 1 h", "voir signals/carte_gainbrut.md\n" + inspect.getsource(lead_trades),
               lead_signal, rebal=HOLD, cost_bps=COST_UNIT)

def run_lead(stage, n_null=500):
    sl._guards(LEAD, stage)
    period = sl.DESIGN if stage == "conception" else sl.FINAL
    start, end = ("2021-06-01", "2023-12-31") if stage == "conception" else ("2024-01-01", None)
    alpha = ALPHA_D if stage == "conception" else ALPHA_F
    O1, C1 = hourly()
    sig = lead_signal(C1, O1); fwd = lead_forward(C1, O1)
    idx = C1.index
    msk = (idx >= pd.Timestamp(start, tz="UTC")) & ((idx <= pd.Timestamp(end, tz="UTC")) if end else True)
    s_arr, f_arr = sig.to_numpy(), fwd.to_numpy()
    def daily(arr, col):
        tr = lead_trades(arr, f_arr, idx)
        tr = tr[(tr.sortie >= pd.Timestamp(start, tz="UTC")) & ((tr.sortie <= pd.Timestamp(end, tz="UTC") + pd.Timedelta(days=1)) if end else True)]
        return tr, to_daily(tr, start, end, col)
    tr, rn = daily(s_arr, "net"); _, rg = daily(s_arr, "brut")
    st = sl.stats(rn)
    null = []
    for b in range(n_null):
        rng = np.random.default_rng(901 + b)
        sh = np.roll(s_arr, int(rng.integers(WIN, len(s_arr) - WIN)))
        _, r = daily(sh, "net"); null.append(sl.stats(r)["sharpe"])
    p = (1 + sum(x >= st["sharpe"] for x in null)) / (n_null + 1)
    gain_u = float(tr.brut.mean()) * 1e4 / 2.0 if len(tr) else float("nan")      # pb du capital par unité échangée (2 unités par transaction)
    ok = (st["n_obs"] >= 300 and len(tr) >= 100 and st["sharpe"] >= 0.5 and st["net_return"] > 0 and st["max_dd"] >= -0.35
          and p <= alpha and gain_u >= MIN_MARGIN * COST_UNIT)
    st.update(p_value=p, alpha=alpha, verdict="PASSE" if ok else "REFUSÉE", null_mean=float(np.mean(null)), n_trades=len(tr))
    sl._append(dict(idea_id=LEAD.id, stage=stage, period=f"{period[0]}..{period[1] or 'aujourd hui'}", spec_hash=LEAD.spec_hash,
                    **{k: (round(v, 6) if isinstance(v, float) else v) for k, v in st.items() if k in sl.COLS}))
    info = dict(sharpe_brut=sl.stats(rg)["sharpe"], trades=len(tr), brut_trade_pb=float(tr.brut.mean() * 1e4) if len(tr) else float("nan"),
                net_trade_pb=float(tr.net.mean() * 1e4) if len(tr) else float("nan"), gain_unite=gain_u, marge=gain_u / COST_UNIT,
                gagnants=float((tr.brut > 0).mean()) if len(tr) else float("nan"))
    return st, info

def show(name, st, info):
    a = f"{name} : Sharpe net {st['sharpe']:.2f} · net {st['net_return']:+.1%} · pire baisse {st['max_dd']:.1%} · p {st['p_value']:.3f} (seuil {st['alpha']}) · jours {st['n_obs']} · trades {st['n_trades']} · {st['verdict']} · hasard moyen {st['null_mean']:.2f}"
    b = " · ".join(f"{k} {v:.2f}" if isinstance(v, float) else f"{k} {v}" for k, v in info.items())
    return a + "\n   brut/marge : " + b
