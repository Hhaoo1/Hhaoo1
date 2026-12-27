"""CANDLE-01 : bougies de retournement (doji, marteau/étoile filante, avalement) avec confirmation. Carte gelée : signals/carte_bougies.md."""
from __future__ import annotations
import numpy as np, pandas as pd
from . import signal_lab as sl

def build_candles(p):
    """Déclencheur +1 (achat) / -1 (vente) lu à la CLÔTURE du jour t : figure sur P = t-1, confirmée par la clôture de t. Tout est connu à la clôture de t."""
    o, h, l, c = p["o"], p["h"], p["l"], p["c"]
    body, rng = (c - o).abs(), h - l
    up, lo = h - np.maximum(o, c), np.minimum(o, c) - l
    ok = rng > 0
    doji = ok & (body <= 0.10 * rng)
    hammer = ok & (body > 0) & (lo >= 2 * body) & (up <= body)
    star = ok & (body > 0) & (up >= 2 * body) & (lo <= body)
    bull_eng = (c > o) & (c.shift(1) < o.shift(1)) & (o <= c.shift(1)) & (c >= o.shift(1))
    bear_eng = (c < o) & (c.shift(1) > o.shift(1)) & (o >= c.shift(1)) & (c <= o.shift(1))
    down = c < c.shift(5)
    upx = c > c.shift(5)
    bull_P = down & (doji | hammer | bull_eng)
    bear_P = upx & (doji | star | bear_eng)
    bull = bull_P.shift(1, fill_value=False) & (c > h.shift(1))
    bear = bear_P.shift(1, fill_value=False) & (c < l.shift(1))
    return bull.astype(float) - bear.astype(float)

CANDLE = sl.Idea("CANDLE-01", "Bougies de retournement avec confirmation",
                 "Après un doji, un marteau/étoile filante ou un avalement, confirmé par la clôture suivante, le prix repart dans le sens du retournement.",
                 "voir signals/carte_bougies.md", "Bougies journalières Binance, 30 cryptos",
                 "Voir signals/carte_bougies.md (règle exacte).", build_candles, rebal=7, cost_bps=10.0, kind="event")

def run(stage: str, n_null: int = 200) -> str:
    panel = sl.load_panel()
    res = sl.run_stage(CANDLE, panel, stage, batch_size=2, n_null=n_null)
    period = sl.EVENT_DESIGN if stage == "conception" else sl.EVENT_FINAL
    tr = sl.event_trades(CANDLE.build(panel).reindex(panel["c"].index), panel, CANDLE.rebal, CANDLE.cost_bps, *period)
    L = [f"{stage} {period[0]}..{period[1] or 'aujourd hui'} : Sharpe {res['sharpe']:.2f} · net {res['net_return']:+.1%} · pire baisse {res['max_dd']:.1%} · p {res['p_value']:.3f} (seuil {res['alpha']}) · jours {res['n_obs']} · trades {res['n_trades']} · {res['verdict']} · hasard moyen {res['null_mean']:.2f}"]
    if len(tr):
        L.append(f"{len(tr)} trades · net moyen par trade {tr.ret.mean():+.2%} · gagnants {(tr.ret > 0).mean():.0%}")
        for s, name in ((1, "achats"), (-1, "ventes")):
            t = tr[tr.sens == s]
            if len(t):
                L.append(f"  {name} : {len(t)} trades, net moyen {t.ret.mean():+.2%}, gagnants {(t.ret > 0).mean():.0%}")
        L.append("par crypto : " + ", ".join(f"{k} {v}" for k, v in tr.coin.value_counts().head(8).items()))
    return "\n".join(L)
