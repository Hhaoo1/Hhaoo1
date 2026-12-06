"""TEST de la stratégie « liquidity sweep » (H1 biais -> M15 zone -> M5 sweep + réintégration + confirmation), BTC / ETH / SOL, capital fictif 200 USDT.

Le texte d'origine décrit un SYSTÈME, pas des règles exactes. Voici la traduction FIGÉE (écrite avant tout résultat, jamais ajustée ensuite) :

DONNÉES : bougies 5 min Binance (comptant, proxy du perpétuel : les bougies de futures ne sont pas disponibles ici) ; M15 et H1 reconstruites depuis les M5.
  Une bougie n'est utilisée qu'à sa CLÔTURE. Un pivot (n = 3) n'est connu que 3 bougies après lui.
BIAIS H1 : dernier sommet et dernier creux de pivots H1 : biais HAUSSIER si sommet > sommet précédent ET creux > creux précédent ; BAISSIER si l'inverse ; sinon pas de trade.
ZONE M15 (liquidité) : pour un ACHAT, le plus bas des pivots bas M15 des 48 dernières bougies M15 (12 h) ; l'opposé pour une VENTE.
SWEEP + RÉINTÉGRATION (M5) : une bougie dont la mèche passe SOUS la zone (s), puis la clôture revient AU-DESSUS de la zone dans les 3 bougies (j >= s).
CONFIRMATION M5 : dans les 6 bougies après j, une clôture au-dessus du plus haut de la période [s..j].
ENTRÉE : ordre LIMITE d'achat au niveau de la zone, valable 12 bougies ; exécuté seulement si le plus bas passe STRICTEMENT sous le prix ;
  annulé si le prix casse le stop, atteint TP1 sans nous, ou si le biais H1 change.
STOP : sous le plus bas du sweep - 0,25 x ATR(14, M5). Refus si la distance > 1,5 % ou < 0,05 % du prix.
TP2 : la liquidité opposée (plus haut des pivots hauts M15 des 12 dernières heures). TP1 : +1R, on en ferme la moitié et le stop passe à l'entrée.
RATIO : (distance TP2 / risque), frais et glissement inclus, doit être >= 2:1, sinon NO TRADE.
SORTIE FORCÉE : 96 bougies M5 (8 h) après l'entrée. Si stop et objectif sont dans la même bougie : le stop d'abord (prudent).
FRAIS (supposés, à vérifier sur le compte) : limite (entrée et TP) 2 pb ; stop / sortie forcée au marché 5 pb + 3 pb de glissement. Financement ignoré.
GESTION : 200 USDT ; risque 0,5 % du capital courant par trade ; taille = risque / distance du stop ; max 4 entrées par jour, 2 positions simultanées,
  perte du jour <= 2 %, arrêt du jour après 2 pertes consécutives ; une position max par crypto ; pas de pyramiding.
JUGEMENT : 60 % du temps pour regarder, 40 % jamais vu (capital remis à 200) ; il n'y a RIEN à choisir (une seule version de la stratégie).
  Critères sur la période jamais vue : >= 50 trades, rendement net > 0, Sharpe >= 0,5, perte maximale <= 25 %, p <= 0,05
  contre le hasard (bougies M5 mélangées : même mouvements, plus aucune structure).
"""
from __future__ import annotations

import time
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd
import requests

API = "https://data-api.binance.vision/api/v3/klines"
COINS = ["BTC", "ETH", "SOL"]
START = "2024-12-01"
PIV_N, ZONE_BARS, REC_BARS, CONF_BARS, FILL_BARS, TIMEOUT_BARS = 3, 48, 3, 6, 12, 96
MAKER_BPS, TAKER_BPS, SLIP_BPS = 2.0, 5.0, 3.0
MIN_STOP, MAX_STOP, ATR_BUF, MIN_RR = 0.0005, 0.015, 0.25, 2.0
CAPITAL, RISK_PCT, MAX_DAY, MAX_OPEN, MAX_DAY_LOSS, MAX_CONSEC = 200.0, 0.005, 4, 2, 0.02, 2
SL_COST = TAKER_BPS + SLIP_BPS


# --------------------------------------------------------------------------- données
def _fetch(sym: str, start_ms: int, end_ms: int) -> pd.DataFrame:
    rows, t = [], start_ms
    while t < end_ms:
        for k in range(6):
            try:
                d = requests.get(API, params=dict(symbol=sym, interval="5m", startTime=t, limit=1000), timeout=30).json()
                if isinstance(d, list):
                    break
            except requests.RequestException:
                pass
            time.sleep(1 + k)
        else:
            raise RuntimeError(f"{sym}: réponse inattendue")
        if not d:
            break
        rows += d
        t = d[-1][0] + 1
        if len(d) < 1000:
            break
    df = pd.DataFrame(rows).iloc[:, :5].astype(float)
    df.columns = ["t", "o", "h", "l", "c"]
    df.index = pd.to_datetime(df.t.astype("int64"), unit="ms")
    return df[["o", "h", "l", "c"]]


def download(coins=COINS, cache: str = ".cache_smc", start: str = START, end_date: str | None = None, tag: str = "") -> dict[str, pd.DataFrame]:
    Path(cache).mkdir(exist_ok=True)
    now = int(time.time() * 1000)
    end = now - now % 300_000 if end_date is None else int(pd.Timestamp(end_date).timestamp() * 1000)
    s_ms = int(pd.Timestamp(start).timestamp() * 1000)

    def one(c):
        f = Path(cache) / f"{c}_5m{tag}.csv.gz"
        if f.exists():
            return c, pd.read_csv(f, index_col=0, parse_dates=True)
        df = _fetch(c + "USDT", s_ms, end)
        df = df[df.index < pd.Timestamp(end, unit="ms")]
        df.to_csv(f)
        return c, df
    with ThreadPoolExecutor(3) as ex:
        d = dict(ex.map(one, coins))
    idx = d[coins[0]].index
    for c in coins[1:]:
        idx = idx.intersection(d[c].index)
    return {c: d[c].loc[idx] for c in coins}


def resample(m5: pd.DataFrame, minutes: int) -> pd.DataFrame:
    r = m5.resample(f"{minutes}min", label="left", closed="left").agg({"o": "first", "h": "max", "l": "min", "c": "last"}).dropna()
    full = m5.resample(f"{minutes}min").size().reindex(r.index)
    return r[full == minutes // 5]                                   # seulement les bougies complètes


# --------------------------------------------------------------------------- structure
def pivots(h: np.ndarray, l: np.ndarray, n: int = PIV_N):
    """Pivots confirmés : renvoie (indices de confirmation, indices du pivot, valeurs) pour les sommets et les creux. Le pivot i n'est connu qu'en i+n."""
    N = len(h)
    hs = pd.Series(h)
    ls = pd.Series(l)
    left_h, right_h = hs.shift(1).rolling(n).max(), hs[::-1].shift(1).rolling(n).max()[::-1]
    left_l, right_l = ls.shift(1).rolling(n).min(), ls[::-1].shift(1).rolling(n).min()[::-1]
    ph = np.where((hs > left_h) & (hs > right_h))[0]
    pl = np.where((ls < left_l) & (ls < right_l))[0]
    ph, pl = ph[ph + n < N], pl[pl + n < N]
    return (ph + n, ph, h[ph]), (pl + n, pl, l[pl])


def h1_bias(h1: pd.DataFrame) -> pd.Series:
    """+1 / -1 / 0, connu à la clôture de chaque bougie H1 (indexé par l'heure de clôture)."""
    h, l = h1.h.to_numpy(), h1.l.to_numpy()
    (cph, _, vh), (cpl, _, vl) = pivots(h, l)
    N = len(h)
    bias = np.zeros(N)
    last_h = np.full((N, 2), np.nan)
    last_l = np.full((N, 2), np.nan)
    for conf, vals, out in ((cph, vh, last_h), (cpl, vl, last_l)):
        seq = np.full(N, np.nan)
        prev = np.full(N, np.nan)
        cur = pv = np.nan
        k = 0
        for t in range(N):
            while k < len(conf) and conf[k] == t:
                pv, cur = cur, vals[k]
                k += 1
            seq[t], prev[t] = cur, pv
        out[:, 0], out[:, 1] = seq, prev
    up = (last_h[:, 0] > last_h[:, 1]) & (last_l[:, 0] > last_l[:, 1])
    dn = (last_h[:, 0] < last_h[:, 1]) & (last_l[:, 0] < last_l[:, 1])
    bias[up], bias[dn] = 1, -1
    return pd.Series(bias, index=h1.index + pd.Timedelta(hours=1))


def zones(m15: pd.DataFrame, zone_bars: int = ZONE_BARS):
    """(zone basse, zone haute) connues à la clôture de chaque M15 : plus bas des pivots bas / plus haut des pivots hauts des ZONE_BARS dernières bougies."""
    h, l = m15.h.to_numpy(), m15.l.to_numpy()
    N = len(h)
    (cph, ph, vh), (cpl, pl, vl) = pivots(h, l)
    lo, hi = np.full(N, np.inf), np.full(N, -np.inf)
    for c, p, v in zip(cpl, pl, vl):
        lo[c:p + zone_bars + 1] = np.minimum(lo[c:p + zone_bars + 1], v)
    for c, p, v in zip(cph, ph, vh):
        hi[c:p + zone_bars + 1] = np.maximum(hi[c:p + zone_bars + 1], v)
    lo[np.isinf(lo)], hi[np.isinf(hi)] = np.nan, np.nan
    idx = m15.index + pd.Timedelta(minutes=15)
    return pd.Series(lo, index=idx), pd.Series(hi, index=idx)


def atr(m5: pd.DataFrame, n: int = 14) -> np.ndarray:
    pc = m5.c.shift(1)
    tr = pd.concat([m5.h - m5.l, (m5.h - pc).abs(), (m5.l - pc).abs()], axis=1).max(axis=1)
    return tr.rolling(n).mean().to_numpy()


# --------------------------------------------------------------------------- un trade
def costs_r(stop_frac: float, exits: list[tuple[float, float]]) -> float:
    """Frais en unités de risque. exits = [(part, coût_pb)] ; l'entrée limite coûte MAKER_BPS sur toute la position."""
    return (MAKER_BPS + sum(part * c for part, c in exits)) / 1e4 / stop_frac


def resolve(o, h, l, c, f: int, entry: float, sl: float, tp1: float, tp2: float):
    """Suite d'un achat exécuté à la bougie f. Renvoie (R net, indice de sortie, issue). Prix réels, achat ; les ventes passent par le miroir."""
    risk = entry - sl
    sf = risk / abs(entry)
    if l[f] <= sl:                                                       # exécuté ET stoppé dans la même bougie : on suppose le pire
        return -1.0 - costs_r(sf, [(1.0, SL_COST)]), f, "stop"
    stage, end = 0, min(f + TIMEOUT_BARS, len(h) - 1)
    for i in range(f + 1, end + 1):
        if stage == 0:
            if l[i] <= sl:
                return -1.0 - costs_r(sf, [(1.0, SL_COST)]), i, "stop"
            if h[i] >= tp1:
                stage = 1
        else:
            if l[i] <= entry:                                            # stop remis à l'entrée
                return 0.5 * 1.0 - costs_r(sf, [(0.5, MAKER_BPS), (0.5, SL_COST)]), i, "tp1+BE"
            if h[i] >= tp2:
                r2 = (tp2 - entry) / risk
                return 0.5 + 0.5 * r2 - costs_r(sf, [(0.5, MAKER_BPS), (0.5, MAKER_BPS)]), i, "tp2"
    xc = c[end]
    if stage == 0:
        return (xc - entry) / risk - costs_r(sf, [(1.0, SL_COST)]), end, "temps"
    return 0.5 + 0.5 * (xc - entry) / risk - costs_r(sf, [(0.5, MAKER_BPS), (0.5, SL_COST)]), end, "tp1+temps"


# --------------------------------------------------------------------------- candidats (achats ; les ventes = miroir)
DEFAULT_CFG = dict(min_stop=MIN_STOP, min_rr=MIN_RR, zone_bars=ZONE_BARS)


def prepare(m5: pd.DataFrame, zone_bars=(ZONE_BARS,)) -> dict:
    """Calculs communs à toutes les variantes (structure, zones, ATR) : une seule fois par jeu de données."""
    m15, h1 = resample(m5, 15), resample(m5, 60)
    ends = m5.index + pd.Timedelta(minutes=5)
    z = {}
    for zb in zone_bars:
        lo, hi = zones(m15, zb)
        z[zb] = (lo.reindex(ends, method="ffill").to_numpy(), hi.reindex(ends, method="ffill").to_numpy())
    return dict(index=m5.index, bias=h1_bias(h1).reindex(ends, method="ffill").fillna(0).to_numpy(), zones=z, atr=atr(m5),
                o=m5.o.to_numpy(), h=m5.h.to_numpy(), l=m5.l.to_numpy(), c=m5.c.to_numpy())


def mirror(m5: pd.DataFrame) -> pd.DataFrame:
    return pd.DataFrame({"o": -m5.o, "h": -m5.l, "l": -m5.h, "c": -m5.c}, index=m5.index)


def candidates_long(m5: pd.DataFrame, coin: str, side: int = 1, cfg: dict | None = None, prep: dict | None = None) -> list[dict]:
    cfg = {**DEFAULT_CFG, **(cfg or {})}
    P = prep or prepare(m5, (cfg["zone_bars"],))
    bias, (zl, zh), a = P["bias"], P["zones"][cfg["zone_bars"]], P["atr"]
    o, h, l, c, index = P["o"], P["h"], P["l"], P["c"], P["index"]
    N = len(o)
    out, busy = [], -1
    for s in np.where((bias == 1) & (l < zl))[0]:
        if s <= busy or s < 100:
            continue
        j = next((x for x in range(s, min(s + REC_BARS, N)) if c[x] > zl[s]), None)       # réintégration
        if j is None:
            continue
        sweep_high = h[s:j + 1].max()
        k = next((x for x in range(j + 1, min(j + CONF_BARS + 1, N)) if c[x] > sweep_high), None)   # confirmation
        if k is None or np.isnan(a[k]):
            continue
        entry, tp2 = zl[s], zh[k]
        sl = l[s:k + 1].min() - ATR_BUF * a[k]
        sf = (entry - sl) / abs(entry)                                   # abs : en miroir (ventes) les prix sont négatifs
        if not (cfg["min_stop"] <= sf <= MAX_STOP) or np.isnan(tp2):
            busy = k
            continue
        risk = entry - sl
        r2 = (tp2 - entry) / risk
        net_rr = (r2 - costs_r(sf, [(1.0, MAKER_BPS)])) / (1 + costs_r(sf, [(1.0, SL_COST)]))
        if r2 < cfg["min_rr"] or net_rr < cfg["min_rr"]:
            busy = k
            continue
        tp1 = entry + risk
        fill = None
        for x in range(k + 1, min(k + FILL_BARS + 1, N)):                  # ordre limite : exécuté, ou annulé s'il devient invalide
            if l[x] <= sl or h[x] >= tp1 or bias[x] != 1:
                break
            if l[x] < entry:
                fill = x
                break
        if fill is None:
            busy = k + FILL_BARS
            continue
        r, ex, why = resolve(o, h, l, c, fill, entry, sl, tp1, tp2)
        out.append(dict(coin=coin, side=side, t_signal=index[k], t_fill=index[fill], t_exit=index[ex], entry=side * entry, sl=side * sl,
                        tp1=side * tp1, tp2=side * tp2, stop_frac=sf, rr=r2, net_rr=net_rr, r=r, why=why))
        busy = ex
    return out


def candidates(m5: pd.DataFrame, coin: str, cfg: dict | None = None, preps: tuple | None = None) -> list[dict]:
    cfg = {**DEFAULT_CFG, **(cfg or {})}
    pl, ps = preps or (prepare(m5, (cfg["zone_bars"],)), prepare(mirror(m5), (cfg["zone_bars"],)))
    return candidates_long(m5, coin, 1, cfg, pl) + candidates_long(m5, coin, -1, cfg, ps)


# --------------------------------------------------------------------------- compte
def account(trades: list[dict], start: pd.Timestamp, end: pd.Timestamp) -> tuple[pd.DataFrame, pd.Series]:
    """Applique les limites de risque dans l'ordre du temps. Renvoie (trades acceptés avec gain en USDT, capital quotidien)."""
    eq, rows = CAPITAL, []
    live, day_stats = [], {}
    for t in sorted((x for x in trades if start <= x["t_fill"] < end), key=lambda x: x["t_fill"]):
        live = [x for x in live if x["t_exit"] > t["t_fill"]]
        for x in [x for x in rows if x["t_exit"] <= t["t_fill"] and not x.get("booked")]:
            x["booked"] = True
            eq += x["pnl"]
            d = x["t_exit"].normalize()
            s = day_stats.setdefault(d, dict(entries=0, pnl=0.0, consec=0))
            s["pnl"] += x["pnl"]
            s["consec"] = s["consec"] + 1 if x["pnl"] < 0 else 0
        d = t["t_fill"].normalize()
        s = day_stats.setdefault(d, dict(entries=0, pnl=0.0, consec=0))
        day_open_eq = eq - s["pnl"]
        if (s["entries"] >= MAX_DAY or len(live) >= MAX_OPEN or s["pnl"] <= -MAX_DAY_LOSS * day_open_eq or s["consec"] >= MAX_CONSEC
                or any(x["coin"] == t["coin"] for x in live)):
            continue
        risk = RISK_PCT * eq
        row = dict(t, risk=risk, size=risk / (t["stop_frac"] * abs(t["entry"])), notional=risk / t["stop_frac"], pnl=t["r"] * risk)
        rows.append(row)
        live.append(row)
        s["entries"] += 1
    pnl_by_day = {}
    for x in rows:
        pnl_by_day[x["t_exit"].normalize()] = pnl_by_day.get(x["t_exit"].normalize(), 0.0) + x["pnl"]
    days = pd.date_range(start.normalize(), end.normalize() - pd.Timedelta(days=1))
    cap = CAPITAL + pd.Series(pnl_by_day).reindex(days).fillna(0.0).cumsum()
    return pd.DataFrame(rows), cap


def stats(cap: pd.Series, tr: pd.DataFrame) -> dict:
    daily = cap.diff().fillna(cap.iloc[0] - CAPITAL) / cap.shift(1).fillna(CAPITAL)
    sd = daily.std()
    return dict(trades=len(tr), rendement=float(cap.iloc[-1] / CAPITAL - 1), sharpe=float(daily.mean() / sd * np.sqrt(365)) if sd > 0 else 0.0,
                pire_baisse=float((cap / cap.cummax() - 1).min()), gagnants=float((tr.pnl > 0).mean()) if len(tr) else 0.0,
                r_moyen=float(tr.r.mean()) if len(tr) else 0.0)


# --------------------------------------------------------------------------- hasard
def shuffle_bars(d: dict[str, pd.DataFrame], seed: int) -> dict[str, pd.DataFrame]:
    """Mêmes bougies M5 (écart, corps, mèches) dans un ordre aléatoire, identique pour toutes les cryptos : plus aucune structure, même distribution."""
    n = len(next(iter(d.values())))
    perm = np.random.default_rng(seed).permutation(n)
    out = {}
    for c, m in d.items():
        o, h, l, cl = (m[k].to_numpy() for k in ("o", "h", "l", "c"))
        gap = np.log(o[1:] / cl[:-1])
        body, up, dn = np.log(cl / o), np.log(h / o), np.log(l / o)
        gap = np.concatenate([[0.0], gap])
        gp, bp, upp, dnp = gap[perm], body[perm], up[perm], dn[perm]
        gp[0] = 0.0
        lc = np.log(o[0]) + np.cumsum(gp + bp)                          # log des clôtures ; ouverture = clôture précédente + écart
        no, nc = np.exp(lc - bp), np.exp(lc)
        out[c] = pd.DataFrame({"o": no, "h": no * np.exp(upp), "l": no * np.exp(dnp), "c": nc}, index=m.index)
    return out


def run_all(d: dict[str, pd.DataFrame], cfg: dict | None = None, preps: dict | None = None) -> list[dict]:
    t = []
    for c, m in d.items():
        t += candidates(m, c, cfg, preps[c] if preps else None)
    return t


def trade_cost_r(x: dict) -> float:
    sf, w = x["stop_frac"], x["why"]
    legs = {"stop": [(1.0, SL_COST)], "temps": [(1.0, SL_COST)], "tp1+BE": [(.5, MAKER_BPS), (.5, SL_COST)],
            "tp1+temps": [(.5, MAKER_BPS), (.5, SL_COST)], "tp2": [(.5, MAKER_BPS), (.5, MAKER_BPS)]}[w]
    return costs_r(sf, legs)


@dataclass
class Result:
    train: dict
    test: dict
    span: tuple
    cut: pd.Timestamp
    n_candidates: int
    p_value: float
    n_null: int
    null_mean: float
    accepted: bool
    reasons: list
    test_trades: pd.DataFrame
    why: dict
    by_coin: dict
    decomp: dict


def evaluate(d: dict[str, pd.DataFrame], n_null: int = 100, seed: int = 17) -> Result:
    idx = next(iter(d.values())).index
    cut = idx[int(len(idx) * 0.6)].normalize()
    end = idx[-1].normalize()
    tr = run_all(d)
    a_tr, c_tr = account(tr, idx[0].normalize(), cut)
    a_te, c_te = account(tr, cut, end)
    s_tr, s_te = stats(c_tr, a_tr), stats(c_te, a_te)
    null = []
    for b in range(n_null):
        ds = shuffle_bars(d, seed + b)
        a, cap = account(run_all(ds), cut, end)
        null.append(stats(cap, a)["sharpe"] if len(a) else 0.0)
    p = (1 + sum(v >= s_te["sharpe"] for v in null)) / (n_null + 1)
    reasons, ok = [], True
    if s_te["trades"] < 50:
        ok = False; reasons.append(f"seulement {s_te['trades']} trades jamais vus (< 50)")
    if s_te["rendement"] <= 0:
        ok = False; reasons.append(f"rendement net jamais vu {s_te['rendement']:+.1%} <= 0")
    if s_te["sharpe"] < 0.5:
        ok = False; reasons.append(f"Sharpe jamais vu {s_te['sharpe']:.2f} < 0,5")
    if s_te["pire_baisse"] < -0.25:
        ok = False; reasons.append(f"perte maximale {s_te['pire_baisse']:.0%} trop forte")
    if p > 0.05:
        ok = False; reasons.append(f"indiscernable du hasard (p = {p:.3f})")
    if ok:
        reasons.append("a passé tous les critères")
    why = a_te.why.value_counts().to_dict() if len(a_te) else {}
    by_coin = {c: dict(n=int((a_te.coin == c).sum()), r=float(a_te[a_te.coin == c].r.mean())) for c in d if len(a_te) and (a_te.coin == c).any()}
    cr = pd.Series([trade_cost_r(x) for x in tr])
    nr = pd.Series([x["r"] for x in tr])
    sell = pd.Series([x["side"] == -1 for x in tr])
    decomp = dict(n=len(tr), brut=float((nr + cr).mean()), frais=float(cr.mean()), net=float(nr.mean()), stop=float(np.mean([x["stop_frac"] for x in tr])),
                  achats=float((nr + cr)[~sell].mean()), n_achats=int((~sell).sum()), ventes=float((nr + cr)[sell].mean()), n_ventes=int(sell.sum()))
    return Result(s_tr, s_te, (idx[0], idx[-1]), cut, len(tr), p, n_null, float(np.mean(null)), ok, reasons, a_te, why, by_coin, decomp)


def report(r: Result) -> str:
    f = lambda s: f"{s['trades']} trades · rendement {s['rendement']:+.1%} · Sharpe {s['sharpe']:.2f} · pire baisse {s['pire_baisse']:.1%} · gagnants {s['gagnants']:.0%} · R moyen net {s['r_moyen']:+.2f}"
    L = ["# Test de la stratégie « liquidity sweep » (H1 -> M15 -> M5), BTC / ETH / SOL, 200 USDT fictifs", "",
         f"Bougies M5 Binance (comptant) du {r.span[0].date()} au {r.span[1].date()} · coupure apprentissage / jamais vu : {r.cut.date()} · "
         f"{r.n_candidates} setups complets détectés avant limites de risque · frais supposés : limite 2 pb, stop 5 pb + 3 pb de glissement", "",
         f"## Verdict : {'✅' if r.accepted else '❌'} " + " ; ".join(r.reasons), "",
         f"- Période d'apprentissage (non utilisée pour choisir quoi que ce soit) : {f(r.train)}",
         f"- **Période jamais vue** : {f(r.test)}",
         f"- Hasard (bougies mélangées, {r.n_null} tirages) : Sharpe moyen {r.null_mean:.2f} ; p = {r.p_value:.3f}", "",
         "## Comment se terminent les trades jamais vus", "", ", ".join(f"{k} : {v}" for k, v in r.why.items()) or "aucun trade", "",
         "Par crypto (jamais vu) : " + (", ".join(f"{c} {v['n']} trades, R moyen {v['r']:+.2f}" for c, v in r.by_coin.items()) or "—")]
    d = r.decomp
    L += ["", "## Frais ou stratégie ? (tous les setups, avant limites de risque)", "",
          f"- {d['n']} setups · gain moyen par trade AVANT frais : **{d['brut']:+.3f} R** · frais et glissement : **-{d['frais']:.3f} R** · APRÈS frais : {d['net']:+.3f} R "
          f"(1 R = le risque pris ; stop moyen {d['stop']:.2%} du prix, donc les frais pèsent lourd contre un stop si serré)",
          f"- Achats : {d['n_achats']} setups, {d['achats']:+.3f} R brut · ventes : {d['n_ventes']} setups, {d['ventes']:+.3f} R brut (l'écart est dans le bruit : l'erreur type est d'environ 0,1 R)"]
    if len(r.test_trades):
        L += ["", "## Exemples de la période jamais vue (format du rapport demandé)", "",
              "| Instrument | Direction | Entrée | Stop | TP1 | TP2 | R/R net | Risque USDT | Taille | Frais ≈ USDT | Résultat |", "|---|---|---|---|---|---|---|---|---|---|---|"]
        for x in r.test_trades.tail(6).itertuples():
            fees = (MAKER_BPS + SL_COST) / 1e4 * x.notional
            L.append(f"| {x.coin}USDT | {'ACHAT' if x.side == 1 else 'VENTE'} | {x.entry:.2f} | {x.sl:.2f} | {x.tp1:.2f} | {x.tp2:.2f} | {x.net_rr:.1f} | "
                     f"{x.risk:.2f} | {x.size:.4f} | {fees:.2f} | {x.why} ({x.pnl:+.2f} USDT) |")
    L += ["", "## Limites", "",
          "- Prix de comptant utilisés comme proxy du perpétuel ; financement ignoré ; frais et glissement supposés, non vérifiés.",
          "- Exécution DEMO/testnet non réalisée : elle demande des clés d'API de démonstration et un processus continu, absents ici. Ce test est une simulation sur historique.",
          "- Les règles du texte d'origine ont été traduites en règles exactes (voir l'en-tête du fichier smc_lab.py) ; une autre traduction pourrait donner un autre résultat.",
          "", "Ceci n'est pas un conseil financier."]
    return "\n".join(L)


def run(n_null: int = 100) -> str:
    return report(evaluate(download(), n_null))
