"""Enregistrement du VRAI footprint : chaque transaction Binance (comptant), regroupée par bougie de 5 minutes et par niveau de prix.

Pour chaque (bougie, niveau de prix) on garde : quantité achetée au marché, quantité vendue au marché, nombre de transactions de chaque sens.
Niveau de prix = tranche géométrique de 2 pb (indice = floor(ln(prix) / 0.0002)) : même finesse relative pour toutes les cryptos.
Sens : le champ `m` de Binance dit « l'acheteur est le teneur de marché » ; m = vrai => l'agresseur VEND.

Rattrapage sans trou : on reprend à l'identifiant de la dernière transaction déjà enregistrée (état dans forward/footprint/state.json).
Seules les bougies COMPLÈTES sont écrites ; la bougie en cours est re-téléchargée au passage suivant. L'API rend environ 10 fois plus vite
que le temps réel, donc un passage quotidien rattrape la journée entière. Les fichiers sont en ajout seulement, par crypto et par jour (UTC).
"""
from __future__ import annotations

import json
import math
import time
from pathlib import Path

import numpy as np
import pandas as pd
import requests

API = "https://data-api.binance.vision/api/v3/aggTrades"
DIR = Path("forward/footprint")
BAR_MS = 300_000
STEP = 0.0002
COINS = ["BTC", "ETH", "SOL"]


def http_fetch(sym: str, params: dict) -> list:
    for k in range(8):
        try:
            r = requests.get(API, params={"symbol": sym, "limit": 1000, **params}, timeout=30)
            if r.status_code in (418, 429):
                time.sleep(int(r.headers.get("Retry-After", 10)) + 1)
                continue
            d = r.json()
            if isinstance(d, list):
                return d
        except requests.RequestException:
            pass
        time.sleep(1 + k)
    raise RuntimeError(f"{sym}: réponse inattendue de l'API")


def _batch(d: list) -> tuple[pd.DataFrame, dict]:
    a = np.fromiter((x["a"] for x in d), dtype=np.int64, count=len(d))
    T = np.fromiter((x["T"] for x in d), dtype=np.int64, count=len(d))
    p = np.fromiter((float(x["p"]) for x in d), dtype=float, count=len(d))
    q = np.fromiter((float(x["q"]) for x in d), dtype=float, count=len(d))
    sell = np.fromiter((x["m"] for x in d), dtype=bool, count=len(d))
    df = pd.DataFrame({"bar": T // BAR_MS, "bucket": np.floor(np.log(p) / STEP).astype(np.int64),
                       "buy_q": np.where(sell, 0.0, q), "sell_q": np.where(sell, q, 0.0),
                       "buy_n": (~sell).astype(np.int64), "sell_n": sell.astype(np.int64)})
    g = df.groupby(["bar", "bucket"], as_index=False).sum()
    last = pd.Series(a).groupby(T // BAR_MS).max().to_dict()
    return g, last


def collect(sym: str, last_id: int | None, start_ms: int, deadline: float, fetch=http_fetch, now_ms=lambda: int(time.time() * 1000)):
    """Renvoie (barres COMPLÈTES agrégées, dernier identifiant inclus). Lit depuis last_id (ou start_ms au tout premier passage)."""
    parts, bar_last, n_calls = [], {}, 0
    params = {"fromId": last_id + 1} if last_id is not None else {"startTime": start_ms}
    while True:
        d = fetch(sym, params)
        n_calls += 1
        if d:
            g, last = _batch(d)
            parts.append(g)
            for b, v in last.items():
                bar_last[b] = max(bar_last.get(b, 0), v)
            params = {"fromId": d[-1]["a"] + 1}
        if len(d) < 1000 or time.time() > deadline:
            break
    if not parts:
        return pd.DataFrame(), last_id
    df = pd.concat(parts).groupby(["bar", "bucket"], as_index=False).sum()
    bars = sorted(bar_last)
    if len(bars) < 2:
        return pd.DataFrame(), last_id
    df = df[df.bar < bars[-1]]                       # la dernière bougie est peut-être incomplète : on la retélécharge la prochaine fois
    return df, int(bar_last[bars[-2]])


def _flush(coin: str, df: pd.DataFrame) -> int:
    n = 0
    df = df.assign(day=pd.to_datetime(df.bar * BAR_MS, unit="ms").dt.strftime("%Y-%m-%d"))
    for day, g in df.groupby("day"):
        f = DIR / coin / f"{day}.csv.gz"
        f.parent.mkdir(parents=True, exist_ok=True)
        g = g.drop(columns="day")
        if f.exists():
            g = pd.concat([pd.read_csv(f), g])
        g.sort_values(["bar", "bucket"]).to_csv(f, index=False)
        n += len(g)
    return n


def run(coins=COINS, max_minutes: float = 120.0, fetch=http_fetch) -> str:
    from concurrent.futures import ThreadPoolExecutor
    DIR.mkdir(parents=True, exist_ok=True)
    sf = DIR / "state.json"
    state = json.loads(sf.read_text()) if sf.exists() else {}
    deadline = time.time() + max_minutes * 60
    today = int(pd.Timestamp.now("UTC").normalize().timestamp() * 1000)

    def one(c):
        df, last = collect(c + "USDT", state.get(c), today, deadline, fetch)
        return c, df, last
    with ThreadPoolExecutor(len(coins)) as ex:
        out = list(ex.map(one, coins))
    lines = []
    for c, df, last in out:
        if df.empty:
            lines.append(f"{c}: rien de nouveau")
            continue
        _flush(c, df)
        state[c] = last
        sf.write_text(json.dumps(state, indent=1))     # l'état n'avance qu'après l'écriture des données
        t0, t1 = pd.to_datetime(df.bar.min() * BAR_MS, unit="ms"), pd.to_datetime((df.bar.max() + 1) * BAR_MS, unit="ms")
        lines.append(f"{c}: {df.bar.nunique()} bougies de 5 min ({t0} → {t1} UTC), {len(df)} niveaux, "
                     f"{df.buy_n.sum() + df.sell_n.sum():,} transactions")
    return "\n".join(lines)


# --------------------------------------------------------------------------- lecture
def load(coin: str, days: list[str] | None = None) -> pd.DataFrame:
    fs = sorted((DIR / coin).glob("*.csv.gz"))
    if days:
        fs = [f for f in fs if f.name[:10] in days]
    if not fs:
        return pd.DataFrame()
    df = pd.concat(pd.read_csv(f) for f in fs)
    df["time"] = pd.to_datetime(df.bar * BAR_MS, unit="ms")
    df["price"] = np.exp((df.bucket + 0.5) * STEP)
    return df


def bar_stats(df: pd.DataFrame, ratio: float = 3.0, min_q: float = 0.0) -> pd.DataFrame:
    """Par bougie : delta, point de contrôle (prix le plus échangé), nombre de niveaux en déséquilibre acheteur / vendeur (rapport >= ratio)."""
    def one(g):
        vol = g.buy_q + g.sell_q
        poc = g.price.iloc[int(np.argmax(vol.to_numpy()))]
        buy_imb = int(((g.buy_q >= ratio * g.sell_q) & (g.buy_q > min_q)).sum())
        sell_imb = int(((g.sell_q >= ratio * g.buy_q) & (g.sell_q > min_q)).sum())
        return pd.Series({"volume": vol.sum(), "delta": g.buy_q.sum() - g.sell_q.sum(), "poc": poc,
                          "niveaux": len(g), "desequilibres_achat": buy_imb, "desequilibres_vente": sell_imb})
    return df.groupby("time").apply(one)
