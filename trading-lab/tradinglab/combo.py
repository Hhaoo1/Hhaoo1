"""PORTEFEUILLE-01 : combinaison à poids fixes de 3 briques déjà éprouvées (TURTLE-02, BAB-01, portage BTC+ETH).
Descriptif : les périodes d'examen final de TURTLE-02 et BAB-01 sont déjà consommées ; ceci n'est PAS un examen de passage."""
from __future__ import annotations
import numpy as np, pandas as pd

from . import signal_lab as sl, signal_ideas as si, turtle2, carry
from . import hyperliquid_data as hl

W_VOL = 90          # fenêtre de volatilité (jours)
REBAL = 7           # rééquilibrage hebdomadaire des poids


def streams() -> dict[str, pd.Series]:
    out = {}
    out["TURTLE-02"] = turtle2.simulate(turtle2.load(), None, "2019-01-01", None)[0]
    panel = sl.load_panel()
    S = si.BAB.build(panel).reindex(panel["c"].index)
    R = panel["c"].pct_change()
    out["BAB-01"] = sl.portfolio(S, R, si.BAB.rebal, si.BAB.quantile, si.BAB.cost_bps, "2019-01-01", None, -S)
    import yfinance as yf
    Rp, F = hl.download(coins=["BTC", "ETH"], log=lambda *_: None)
    px = yf.download(["BTC-USD", "ETH-USD"], start=str(Rp.index[0].date()), auto_adjust=True, progress=False)["Close"]
    px.columns = [c.replace("-USD", "") for c in px.columns]
    Rs = px.pct_change().reindex(Rp.index)[Rp.columns]
    ok = Rs.dropna(how="any").index
    out["PORTAGE"] = carry.pnl(carry.Rule("BTC+ETH", ["BTC", "ETH"], None), Rs.loc[ok], Rp.loc[ok], F.loc[ok])
    return {k: v.copy().tz_localize(None) if getattr(v.index, "tz", None) is not None else v for k, v in out.items()}


def combine(D: pd.DataFrame) -> pd.Series:
    vol = D.rolling(W_VOL).std().shift(1)
    w = (1 / vol).div((1 / vol).sum(axis=1), axis=0)
    wr = w.iloc[::REBAL].reindex(D.index).ffill()
    turn = wr.diff().abs().sum(axis=1).fillna(0)
    return (wr * D).sum(axis=1) - turn * 5 / 1e4        # 5 pb par unité de réallocation (les briques paient déjà leurs frais)


def summary(r: pd.Series) -> dict:
    r = r.dropna()
    eq = (1 + r).cumprod()
    return dict(jours=len(r), annuel=float(r.mean() * 365), sharpe=float(r.mean() / r.std() * np.sqrt(365)),
                pire_baisse=float((eq / eq.cummax() - 1).min()), total=float(eq.iloc[-1] - 1))


def main() -> str:
    s = streams()
    D = pd.DataFrame(s).dropna()
    comb = combine(D).dropna()
    D = D.loc[comb.index]
    rows = {k: summary(D[k]) for k in D.columns}
    rows["Égal 1/3 chacun"] = summary(D.mean(axis=1))
    rows["PORTEFEUILLE-01 (1/vol 90 j)"] = summary(comb)
    L = [f"Période commune : {D.index[0].date()} → {D.index[-1].date()} ({len(D)} jours)", "",
         "| Stratégie | Jours | Rend. annuel | Sharpe | Pire baisse | Total |", "|---|---|---|---|---|---|"]
    for k, v in rows.items():
        L.append(f"| {k} | {v['jours']} | {v['annuel']*100:+.1f} % | {v['sharpe']:.2f} | {v['pire_baisse']*100:.1f} % | {v['total']*100:+.1f} % |")
    L += ["", "Corrélations quotidiennes :", D.corr().round(2).to_string(), ""]
    y = pd.DataFrame({k: (1 + D[k]).groupby(D.index.year).prod() - 1 for k in D.columns})
    y["PORTEFEUILLE-01"] = (1 + comb).groupby(comb.index.year).prod() - 1
    L += ["Rendement par année :", (y * 100).round(1).to_string()]
    return "\n".join(L)


if __name__ == "__main__":
    print(main())
