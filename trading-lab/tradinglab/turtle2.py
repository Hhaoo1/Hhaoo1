"""TURTLE-02 : règle de tendance composée (signals/carte_turtle2.md, gelée avant le passage)."""
from __future__ import annotations

import hashlib

import numpy as np
import pandas as pd

from . import signal_lab as sl
from . import trend_bot as tb
from . import turtle_hist as th

IDEA_ID = "TURTLE-02"
EARLY = ["BTC", "LTC"]
LATE = ["ETH", "XRP", "BNB", "ADA", "XLM", "DOGE", "DASH", "XMR", "ETC", "BCH"]
SMA_N, TRAIL_ATR, STOP_ATR = 200, 3.0, 3.0
DD_STEPS = ((0.30, 0.0025), (0.15, 0.005))
BASE_RISK, MAX_PER_SIDE = 0.01, 3
DESIGN = ("2015-06-01", "2018-12-31")
FINAL = ("2024-01-01", None)
ALPHA = 0.05
SPEC = f"TURTLE-02|sma{SMA_N}|trail{TRAIL_ATR}|stop{STOP_ATR}|dd{DD_STEPS}|risk{BASE_RISK}|perside{MAX_PER_SIDE}|fee{th.FEE}|slip{th.SLIP}|fund{th.LONG_FUND_YR}"
SPEC_HASH = hashlib.sha256(SPEC.encode()).hexdigest()[:12]


def load() -> dict:
    import yfinance as yf
    out = {}
    d = yf.download([f"{c}-USD" for c in EARLY + LATE], start="2014-01-01", auto_adjust=True, progress=False)
    for c in EARLY + LATE:
        df = pd.DataFrame({"o": d["Open"][f"{c}-USD"], "h": d["High"][f"{c}-USD"], "l": d["Low"][f"{c}-USD"], "c": d["Close"][f"{c}-USD"]}).dropna()
        if len(df):
            out[c] = df
    return out


def indicators(df: pd.DataFrame) -> pd.DataFrame:
    ind = th.indicators(df)
    sma = df["c"].rolling(SMA_N).mean()
    e = ind["entry"].copy()
    e[(e == 1) & ~(df["c"] > sma)] = 0                       # long seulement au-dessus de la moyenne 200 j
    e[(e == -1) & ~(df["c"] < sma)] = 0
    ind["entry"] = e.where(sma.notna())
    return ind


def risk_fraction(dd: float) -> float:
    for lim, r in DD_STEPS:
        if dd >= lim:
            return r
    return BASE_RISK


def simulate(data: dict, rng=None, start=None, end=None):
    ind = {k: indicators(v) for k, v in data.items()}
    days = sorted(set().union(*[d.index for d in data.values()]))
    days = [d for d in days if (not start or d >= pd.Timestamp(start)) and (not end or d <= pd.Timestamp(end))]
    cash, pos, eqs, trades, peak = th.CAPITAL, {}, [], 0, th.CAPITAL      # pos[n] = [côté, unités, entrée, arrêt, risque, meilleur cours, ATR d'entrée]

    def close_pos(n, px):
        nonlocal cash
        s, u, e, *_ = pos.pop(n)
        px = px * (1 - th.SLIP) if s > 0 else px * (1 + th.SLIP)
        cash += s * u * (px - e) - u * px * th.FEE

    for d in days:
        cur = {n: data[n].loc[d] for n in data if d in data[n].index}
        cash -= sum(u * cur[n]["c"] for n, (s, u, *_r) in pos.items() if s > 0 and n in cur) * th.LONG_FUND_YR / 365
        for n in list(pos):                                                  # arrêt (initial ou suivi), vérifié avec le plus bas/haut du jour
            if n not in cur:
                continue
            s, u, e, stop, risk, best, atr0 = pos[n]
            r = cur[n]
            if s > 0 and r["l"] <= stop:
                close_pos(n, min(r["o"], stop))
            elif s < 0 and r["h"] >= stop:
                close_pos(n, max(r["o"], stop))
            else:                                                            # le cours de clôture fait progresser l'arrêt, jamais reculer
                best = max(best, r["c"]) if s > 0 else min(best, r["c"])
                trail = best - s * TRAIL_ATR * atr0
                pos[n][3] = max(stop, trail) if s > 0 else min(stop, trail)
                pos[n][5] = best
        for n in list(pos):
            if n in cur:
                i = ind[n].loc[d]
                if (pos[n][0] > 0 and i["xl"]) or (pos[n][0] < 0 and i["xs"]):
                    close_pos(n, cur[n]["c"])
        for n in cur:
            i = ind[n].loc[d]
            if n in pos or pd.isna(i["entry"]) or i["entry"] == 0 or pd.isna(i["atr"]):
                continue
            side = int(i["entry"])
            if rng is not None:
                side = 1 if rng.random() < 0.5 else -1
            if sum(1 for p in pos.values() if p[0] == side) >= MAX_PER_SIDE:
                continue
            c = cur[n]["c"]
            px = c * (1 + th.SLIP) if side > 0 else c * (1 - th.SLIP)
            eq = cash + sum(s * u * (cur[m]["c"] - e) for m, (s, u, e, *_r) in pos.items() if m in cur)
            peak = max(peak, eq)
            atr = float(i["atr"])
            if atr <= 0 or eq <= 0:
                continue
            units = min(risk_fraction(1 - eq / peak) * eq / (STOP_ATR * atr), tb.MAX_NOTIONAL * eq / px)
            risk = units * STOP_ATR * atr
            gross = sum(u * cur[m]["c"] for m, (_, u, *_r) in pos.items() if m in cur)
            open_risk = sum(p[4] for p in pos.values())
            if units * px < tb.bb.MIN_ORDER_USD or open_risk + risk > tb.MAX_RISK * eq + 1e-9 or gross + units * px > tb.MAX_GROSS * eq:
                continue
            cash -= units * px * th.FEE
            pos[n] = [side, units, px, px - side * STOP_ATR * atr, risk, px, atr]
            trades += 1
        eq = cash + sum(s * u * (cur[m]["c"] - e) for m, (s, u, e, *_r) in pos.items() if m in cur)
        peak = max(peak, eq)
        eqs.append((d, eq))
    return pd.Series(dict(eqs)).pct_change().dropna(), trades


def stage(data: dict, which: str, n_null: int = 200, record: bool = True) -> dict:
    start, end = DESIGN if which == "conception" else FINAL
    led = sl.read_ledger()
    if len(led) and ((led.idea_id == IDEA_ID) & (led.stage == which)).any():
        raise RuntimeError(f"{IDEA_ID} / {which} : déjà exécuté (registre).")
    r, n_tr = simulate(data, None, start, end)
    s = sl.stats(r)
    null = [sl.stats(simulate(data, np.random.default_rng(300 + b), start, end)[0])["sharpe"] for b in range(n_null)]
    p = float((np.array(null) >= s["sharpe"]).mean() + 1 / (n_null + 1))
    mon = (1 + r).resample("ME").prod() - 1
    bk = th.basket_monthly(data, start, end).reindex(mon.index)
    up, dn = mon[bk > 0], mon[bk <= 0]
    both = len(up) >= 12 and len(dn) >= 12 and up.mean() > 0 and dn.mean() > 0
    ok = s["net_return"] > 0 and s["sharpe"] >= 0.5 and s["max_dd"] >= -0.35 and p <= ALPHA and n_tr >= 30 and both
    yr = pd.DataFrame({"bot": (1 + r).groupby(r.index.year).prod() - 1, "panier": (1 + bk).groupby(bk.index.year).prod() - 1})
    res = dict(stage=which, start=start, end=end or str(r.index[-1].date()), **s, p=p, n_trades=n_tr, null_median=float(np.median(null)),
               up_months=len(up), up_mean=float(up.mean()) if len(up) else float("nan"), dn_months=len(dn),
               dn_mean=float(dn.mean()) if len(dn) else float("nan"), both=both, years=yr, verdict="PASSE" if ok else "REFUSÉE")
    if record:
        sl._append(dict(idea_id=IDEA_ID, stage=which, period=f"{start}..{end or ''}", n_obs=s["n_obs"], sharpe=s["sharpe"], net_return=s["net_return"],
                        max_dd=s["max_dd"], t_stat=s["t_stat"], p_value=p, alpha=ALPHA, verdict=res["verdict"], spec_hash=SPEC_HASH))
    return res


def report(res: list[dict]) -> str:
    txt = th.report(res).replace("TURTLE-01 : la règle de tendance, long ET short, sur l'historique", "TURTLE-02 : règle de tendance composée").replace(
        "signals/carte_turtlehist.md", "signals/carte_turtle2.md")
    for x in res:
        txt += f"\n\n- Profit dans les deux sens ({x['stage']}) : {'OUI' if x['both'] else 'NON'} (mois hausse {x['up_months']} : {x['up_mean']:+.1%} ; mois baisse/stagnation {x['dn_months']} : {x['dn_mean']:+.1%})"
    return txt


def main(n_null: int = 200) -> str:
    data = load()
    res = [stage(data, "conception", n_null)]
    if res[0]["verdict"] == "PASSE":
        res.append(stage(data, "final", n_null))
    return report(res)
