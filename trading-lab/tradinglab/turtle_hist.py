"""TURTLE-01 : test historique de la règle de la démo de tendance (signals/carte_turtlehist.md, gelée avant le passage)."""
from __future__ import annotations

import hashlib
import json
import time
import urllib.request

import numpy as np
import pandas as pd

from . import signal_lab as sl
from . import trend_bot as tb

IDEA_ID = "TURTLE-01"
PAIRS = ["BTC", "ETH", "SOL", "BNB", "XRP", "DOGE", "AVAX", "LINK"]
DESIGN = ("2019-01-01", "2023-12-31")
FINAL = ("2024-01-01", None)
FEE, SLIP = 4.5e-4, 2e-4
LONG_FUND_YR = 0.0876
CAPITAL = 200.0
ALPHA = 0.05
SPEC = f"TURTLE-01|{','.join(PAIRS)}|55/20|atr20x2|risk1|cap50|tot6|gross2|fee{FEE}|slip{SLIP}|fund{LONG_FUND_YR}|null200"
SPEC_HASH = hashlib.sha256(SPEC.encode()).hexdigest()[:12]


def load() -> dict:
    out = {}
    for p in PAIRS:
        rows, t = [], int(pd.Timestamp("2018-01-01").timestamp() * 1000)
        while True:
            u = f"https://data-api.binance.vision/api/v3/klines?symbol={p}USDT&interval=1d&limit=1000&startTime={t}"
            for k in range(5):
                try:
                    d = json.loads(urllib.request.urlopen(u, timeout=30).read()); break
                except Exception:
                    time.sleep(2 ** k); d = []
            if not d:
                break
            rows += d
            t = d[-1][0] + 86_400_000
            if len(d) < 1000:
                break
        df = pd.DataFrame(rows).iloc[:, [0, 1, 2, 3, 4]].astype(float)
        df.columns = ["t", "o", "h", "l", "c"]
        df.index = pd.to_datetime(df.t, unit="ms").dt.normalize()
        out[p] = df[~df.index.duplicated()]
    return out


def indicators(df: pd.DataFrame) -> pd.DataFrame:
    """Même définition que trend_bot.signals, calculée pour toutes les dates à la fois."""
    h, l, c = df["h"], df["l"], df["c"]
    pc = c.shift(1)
    tr = pd.concat([h - l, (h - pc).abs(), (l - pc).abs()], axis=1).max(axis=1)
    hi, lo = h.shift(1).rolling(tb.ENTRY_N).max(), l.shift(1).rolling(tb.ENTRY_N).min()
    entry = pd.Series(0, index=df.index)
    entry[c > hi] = 1
    entry[c < lo] = -1
    return pd.DataFrame({"entry": entry.where(hi.notna()), "xl": c < l.shift(1).rolling(tb.EXIT_N).min(), "xs": c > h.shift(1).rolling(tb.EXIT_N).max(),
                         "atr": tr.rolling(tb.ATR_N).mean()})


def simulate(data: dict, rng=None, start=None, end=None) -> tuple[pd.Series, int]:
    ind = {k: indicators(v) for k, v in data.items()}
    days = sorted(set().union(*[d.index for d in data.values()]))
    if start:
        days = [d for d in days if d >= pd.Timestamp(start)]
    if end:
        days = [d for d in days if d <= pd.Timestamp(end)]
    cash, pos, eqs, trades = CAPITAL, {}, [], 0                    # pos[n] = [côté, unités, entrée, arrêt, risque]

    def close_pos(n, px, side):
        nonlocal cash
        s, u, e, _, _ = pos.pop(n)
        px = px * (1 - SLIP) if s > 0 else px * (1 + SLIP)
        cash += s * u * (px - e) - u * px * FEE

    for d in days:
        cur = {n: data[n].loc[d] for n in data if d in data[n].index}
        cash -= sum(u * cur[n]["c"] for n, (s, u, *_r) in pos.items() if s > 0 and n in cur) * LONG_FUND_YR / 365
        for n in list(pos):                                         # arrêts
            if n not in cur:
                continue
            s, _, _, stop, _ = pos[n]
            r = cur[n]
            if s > 0 and r["l"] <= stop:
                close_pos(n, min(r["o"], stop), s)
            elif s < 0 and r["h"] >= stop:
                close_pos(n, max(r["o"], stop), s)
        for n in list(pos):                                         # sortie de canal 20 jours
            if n in cur:
                i = ind[n].loc[d]
                if (pos[n][0] > 0 and i["xl"]) or (pos[n][0] < 0 and i["xs"]):
                    close_pos(n, cur[n]["c"], pos[n][0])
        for n in cur:                                               # entrées à la clôture
            i = ind[n].loc[d]
            if n in pos or pd.isna(i["entry"]) or i["entry"] == 0 or pd.isna(i["atr"]):
                continue
            side = int(i["entry"])
            if rng is not None:
                side = 1 if rng.random() < 0.5 else -1
            c = cur[n]["c"]
            px = c * (1 + SLIP) if side > 0 else c * (1 - SLIP)
            eq = cash + sum(s * u * (cur[m]["c"] - e) for m, (s, u, e, _, _) in pos.items() if m in cur)
            gross = sum(u * cur[m]["c"] for m, (_, u, *_r) in pos.items() if m in cur)
            units, risk = tb.size_entry(eq, px, float(i["atr"]), sum(p[4] for p in pos.values()), gross)
            if units <= 0:
                continue
            cash -= units * px * FEE
            pos[n] = [side, units, px, px - side * tb.STOP_ATR * float(i["atr"]), risk]
            trades += 1
        eqs.append((d, cash + sum(s * u * (cur[m]["c"] - e) for m, (s, u, e, _, _) in pos.items() if m in cur)))
    eq = pd.Series(dict(eqs))
    return eq.pct_change().dropna(), trades


def basket_monthly(data: dict, start, end=None) -> pd.Series:
    px = pd.DataFrame({n: d["c"] for n, d in data.items()}).loc[start:end]
    m = px.resample("ME").last()
    return m.pct_change().mean(axis=1).dropna()


def stage(data: dict, which: str, n_null: int = 200, record: bool = True) -> dict:
    start, end = DESIGN if which == "conception" else FINAL
    led = sl.read_ledger()
    if len(led) and ((led.idea_id == IDEA_ID) & (led.stage == which)).any():
        raise RuntimeError(f"{IDEA_ID} / {which} : déjà exécuté (registre).")
    r, n_tr = simulate(data, None, start, end)
    s = sl.stats(r)
    null = [sl.stats(simulate(data, np.random.default_rng(100 + b), start, end)[0])["sharpe"] for b in range(n_null)]
    p = float((np.array(null) >= s["sharpe"]).mean() + 1 / (n_null + 1))
    ok = s["net_return"] > 0 and s["sharpe"] >= 0.5 and s["max_dd"] >= -0.35 and p <= ALPHA and n_tr >= 30
    mon = (1 + r).resample("ME").prod() - 1
    bk = basket_monthly(data, start, end).reindex(mon.index)
    up, dn = mon[bk > 0], mon[bk <= 0]
    yr = pd.DataFrame({"bot": (1 + r).groupby(r.index.year).prod() - 1, "panier": (1 + bk).groupby(bk.index.year).prod() - 1})
    res = dict(stage=which, start=start, end=end or str(r.index[-1].date()), **s, p=p, n_trades=n_tr, null_median=float(np.median(null)),
               up_months=len(up), up_mean=float(up.mean()) if len(up) else float("nan"), dn_months=len(dn),
               dn_mean=float(dn.mean()) if len(dn) else float("nan"), years=yr, verdict="PASSE" if ok else "REFUSÉE")
    if record:
        sl._append(dict(idea_id=IDEA_ID, stage=which, period=f"{start}..{end or ''}", n_obs=s["n_obs"], sharpe=s["sharpe"], net_return=s["net_return"],
                        max_dd=s["max_dd"], t_stat=s["t_stat"], p_value=p, alpha=ALPHA, verdict=res["verdict"], spec_hash=SPEC_HASH))
    return res


def report(res: list[dict]) -> str:
    L = ["# TURTLE-01 : la règle de tendance, long ET short, sur l'historique", "", "Règle gelée : signals/carte_turtlehist.md.", "",
         "| Étape | Période | Sharpe | Rendement | Pire baisse | Trades | Hasard (méd.) | p | Verdict |", "|---|---|---|---|---|---|---|---|---|"]
    for x in res:
        L.append(f"| {x['stage']} | {x['start']} → {x['end']} | {x['sharpe']:.2f} | {x['net_return']:+.0%} | {x['max_dd']:.0%} | {x['n_trades']} | "
                 f"{x['null_median']:.2f} | {x['p']:.3f} | **{x['verdict']}** |")
    for x in res:
        L += ["", f"## {x['stage']} : mois haussiers contre mois baissiers du panier (descriptif)", "",
              f"- Mois où le panier monte : {x['up_months']} mois, bot en moyenne {x['up_mean']:+.1%} par mois",
              f"- Mois où le panier baisse ou stagne : {x['dn_months']} mois, bot en moyenne {x['dn_mean']:+.1%} par mois", "",
              "| Année | Bot | Panier acheter-garder (mensuel égal-pondéré cumulé) |", "|---|---|---|"]
        L += [f"| {y} | {row.bot:+.0%} | {row.panier:+.0%} |" for y, row in x["years"].iterrows()]
    return "\n".join(L)


def main(n_null: int = 200) -> str:
    data = load()
    res = [stage(data, "conception", n_null)]
    if res[0]["verdict"] == "PASSE":
        res.append(stage(data, "final", n_null))
    return report(res)
