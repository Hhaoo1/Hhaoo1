"""FXV-01 : écart de financement Hyperliquid contre OKX (carte gelée : signals/carte_fxv.md). Étude de faisabilité (96 jours) ; aucun verdict de validation."""
from __future__ import annotations
import os, time
import numpy as np, pandas as pd, requests

CACHE = ".cache_fxv"; HL = "https://api.hyperliquid.xyz/info"; OKX = "https://www.okx.com/api/v5"
ENTRY, EXIT_, MAXH, SLOTS, W_LEG, LEG_COST = 0.20, 0.07, 30, 5, 0.2, 6.5e-4
S = requests.Session()

def universe(n=30) -> list[str]:
    meta, ctx = S.post(HL, json={"type": "metaAndAssetCtxs"}, timeout=30).json()
    vol = {m["name"]: float(c["dayNtlVlm"]) for m, c in zip(meta["universe"], ctx) if not m.get("isDelisted")}
    ins = S.get(f"{OKX}/public/instruments", params={"instType": "SWAP"}, timeout=30).json()["data"]
    okx = {i["instId"].split("-")[0] for i in ins if i["instId"].endswith("-USDT-SWAP") and i["state"] == "live"}
    return [c for c, _ in sorted(((c, v) for c, v in vol.items() if c in okx), key=lambda x: -x[1])[:n]]

def _day(ts_ms: pd.Series) -> pd.Series:      # un événement à 00:00 exactement appartient à la veille (la position doit exister avant)
    return pd.to_datetime(ts_ms - 1, unit="ms", utc=True).dt.floor("D").dt.tz_localize(None)

def hl_funding(coin, start_ms) -> pd.Series:
    rows, t = [], start_ms
    while True:
        d = S.post(HL, json={"type": "fundingHistory", "coin": coin, "startTime": t}, timeout=30).json()
        if not d: break
        rows += d; t = d[-1]["time"] + 1
        if len(d) < 500: break
        time.sleep(0.1)
    df = pd.DataFrame(rows)
    df["day"] = _day(df["time"]); return df.groupby("day")["fundingRate"].apply(lambda x: x.astype(float).sum())

def okx_funding(coin, start_ms) -> pd.Series:
    rows, after = [], None
    for _ in range(40):
        p = {"instId": f"{coin}-USDT-SWAP", "limit": 100}
        if after: p["after"] = after
        d = S.get(f"{OKX}/public/funding-rate-history", params=p, timeout=30).json().get("data", [])
        if not d: break
        rows += d; after = d[-1]["fundingTime"]
        if int(after) < start_ms: break
        time.sleep(0.12)
    df = pd.DataFrame(rows)
    df["t"] = df["fundingTime"].astype("int64"); df = df[df.t >= start_ms]
    df["day"] = _day(df["t"]); return df.groupby("day")["realizedRate"].apply(lambda x: x.astype(float).sum())

def hl_open(coin, start_ms) -> pd.Series:
    d = S.post(HL, json={"type": "candleSnapshot", "req": {"coin": coin, "interval": "1d", "startTime": start_ms, "endTime": int(time.time() * 1000)}}, timeout=30).json()
    return pd.Series({pd.Timestamp(x["t"], unit="ms"): float(x["o"]) for x in d})

def okx_open(coin, start_ms) -> pd.Series:
    rows, after = [], None
    for _ in range(10):
        p = {"instId": f"{coin}-USDT-SWAP", "bar": "1Dutc", "limit": 100}
        if after: p["after"] = after
        d = S.get(f"{OKX}/market/history-candles", params=p, timeout=30).json().get("data", [])
        if not d: break
        rows += d; after = d[-1][0]
        if int(after) < start_ms: break
        time.sleep(0.12)
    return pd.Series({pd.Timestamp(int(x[0]), unit="ms"): float(x[1]) for x in rows if int(x[0]) >= start_ms}).sort_index()

def load(start="2026-09-22") -> dict:
    os.makedirs(CACHE, exist_ok=True); f = f"{CACHE}/data.pkl"
    if os.path.exists(f): return pd.read_pickle(f)
    s_ms = int(pd.Timestamp(start, tz="UTC").timestamp() * 1000)
    coins = universe(); H, O, PH, PO = {}, {}, {}, {}
    for c in coins:
        for essai in range(4):
            try:
                H[c], O[c], PH[c], PO[c] = hl_funding(c, s_ms), okx_funding(c, s_ms), hl_open(c, s_ms), okx_open(c, s_ms)
                break
            except Exception as e:
                time.sleep(3 * (essai + 1))
                if essai == 3: print("échec", c, repr(e)[:80])
    d = dict(coins=[c for c in coins if c in H], H=pd.DataFrame(H), O=pd.DataFrame(O), PH=pd.DataFrame(PH), PO=pd.DataFrame(PO), at=time.time())
    pd.to_pickle(d, f); return d

def simulate(d: dict, cost_mult=1.0, delay=0, start_day=None):
    H, O, PH, PO = d["H"], d["O"], d["PH"], d["PO"]
    days = H.index.intersection(O.index).intersection(PH.index).intersection(PO.index).sort_values()
    days = days[:-1]                                           # le dernier jour n'a pas d'ouverture du lendemain
    spread = (H.reindex(days).fillna(0.0) - O.reindex(days).fillna(0.0))
    e = spread.rolling(7).sum().shift(1) * 365 / 7             # connu à l'ouverture du jour, jours d-7..d-1
    rH = PH.pct_change().shift(-1).reindex(days); rO = PO.pct_change().shift(-1).reindex(days)    # open(d+1)/open(d) - 1
    pos, pend, out = {}, {}, []
    for k, day in enumerate(days):
        if start_day is not None and day < start_day:
            continue
        cost = fund = px = 0.0
        # sorties
        for c in list(pos):
            ec = e.loc[day, c]; dr, ed = pos[c]
            if pd.isna(ec) or abs(ec) < EXIT_ or np.sign(ec) != dr or (day - ed).days >= MAXH:
                cost += W_LEG * 4 * LEG_COST * cost_mult; del pos[c]
        # entrées différées (exécutées aujourd'hui, décidées il y a `delay` jours)
        if delay:
            for c, (dr, due) in list(pend.items()):
                if day >= due and len(pos) < SLOTS and c not in pos and abs(e.loc[day, c]) >= EXIT_:
                    pos[c] = (dr, day); cost += W_LEG * 4 * LEG_COST * cost_mult / 2; del pend[c]   # moitié du coût d'aller-retour à l'entrée
        # nouvelles entrées
        cand = e.loc[day].dropna(); cand = cand[(cand.abs() >= ENTRY) & ~cand.index.isin(list(pos))]
        for c in cand.abs().sort_values(ascending=False).index:
            if len(pos) + (len(pend) if delay else 0) >= SLOTS: break
            dr = int(np.sign(cand[c]))
            if delay: pend[c] = (dr, day + pd.Timedelta(days=delay))
            else: pos[c] = (dr, day); cost += W_LEG * 4 * LEG_COST * cost_mult / 2
        # gains du jour (position ouverte à l'ouverture du jour, jusqu'à l'ouverture suivante)
        for c, (dr, ed) in pos.items():
            fund += W_LEG * dr * spread.loc[day, c]
            r1, r2 = rH.loc[day, c], rO.loc[day, c]
            px += W_LEG * dr * (-(r1 if not pd.isna(r1) else 0.0) + (r2 if not pd.isna(r2) else 0.0))
        out.append(dict(day=day, fund=fund, px=px, cost=cost, n=len(pos), net=fund + px - cost))
    return (pd.DataFrame(out).set_index("day") if out else pd.DataFrame(columns=["fund", "px", "cost", "n", "net"])), e, dict(pos)

def stats(df: pd.DataFrame) -> dict:
    r = df["net"]; eq = (1 + r).cumprod(); sd = r.std()
    return dict(jours=len(r), net=float(eq.iloc[-1] - 1), annuel=float(r.mean() * 365), sharpe=float(r.mean() / sd * np.sqrt(365)) if sd > 0 else float("nan"),
                dd=float((eq / eq.cummax() - 1).min()), fund=float(df.fund.sum()), px=float(df.px.sum()), cost=float(df.cost.sum()),
                investi=float((df.n > 0).mean()), n_moy=float(df.n.mean()))

def persistence(d: dict) -> dict:
    H, O = d["H"], d["O"]
    days = H.index.intersection(O.index).sort_values()
    sp = (H.reindex(days).fillna(0) - O.reindex(days).fillna(0))
    a, b = [], []
    for s in range(0, len(days) - 14 + 1, 7):
        w1, w2 = sp.iloc[s:s + 7].sum(), sp.iloc[s + 7:s + 14].sum()
        a += list(w1.values); b += list(w2.values)
    a, b = np.array(a), np.array(b); m = ~(np.isnan(a) | np.isnan(b))
    big = m & (np.abs(a) * 365 / 7 >= ENTRY)
    return dict(corr=float(np.corrcoef(a[m], b[m])[0, 1]), n=int(m.sum()), n_grand=int(big.sum()),
                signe_conserve=float((np.sign(a[big]) == np.sign(b[big])).mean()) if big.sum() else float("nan"),
                suivant_annuel_moy=float((np.sign(a[big]) * b[big]).mean() * 365 / 7) if big.sum() else float("nan"))
