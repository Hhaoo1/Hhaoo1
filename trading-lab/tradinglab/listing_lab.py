"""LIST-01 : dérive après la cotation d'une crypto sur Binance (comptant).
LIMITE ASSUMÉE : les annonces de cotation ne sont pas accessibles ; on teste donc l'événement « première bougie » (la cotation elle-même), pas l'effet d'annonce.
Univers SANS biais de survie : exchangeInfo contient aussi les paires suspendues (statut BREAK), dont beaucoup sont retirées.
RÈGLE GELÉE AVANT LE TEST : vente à découvert à l'OUVERTURE du 3e jour de bourse (J+2, J = jour de la première bougie), clôture à la clôture de J+31 (30 jours),
frais 20 pb par côté + coût de portage/emprunt 3 pb par jour tenu. Si la paire cesse de coter avant, sortie à la dernière clôture connue.
Conception : cotations 2019-02 -> 2023-12. Examen final unique : cotations 2024-01 -> aujourd'hui, seulement si la conception passe."""
from __future__ import annotations

import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
import requests

from . import signal_lab as sl

EXCH = "https://data-api.binance.vision/api/v3/exchangeInfo"
HOLD, SIDE_COST_BPS, CARRY_BPS_DAY = 30, 20.0, 3.0
DESIGN, FINAL = ("2019-02-01", "2023-12-31"), ("2024-01-01", None)
MIN_EVENTS, FRACTION = 50, 0.05
BAD = ("UP", "DOWN", "BULL", "BEAR")
STABLE = {"USDC", "BUSD", "TUSD", "USDP", "DAI", "FDUSD", "USDS", "EUR", "GBP", "TRY", "BRL", "AEUR", "UST", "USDSB", "PAX", "SUSD", "XUSD", "USD1", "RLUSD"}


def symbols() -> list[str]:
    d = requests.get(EXCH, params=dict(permissions="SPOT"), timeout=60).json()
    out = []
    for s in d["symbols"]:
        b = s["baseAsset"]
        if s["quoteAsset"] != "USDT" or b in STABLE or (len(b) > 4 and b.endswith(BAD)):
            continue
        out.append(b)
    return sorted(set(out))


def load(cache: str = ".cache_listing") -> dict[str, pd.DataFrame]:
    Path(cache).mkdir(exist_ok=True)
    now = int(time.time() * 1000)
    end = now - now % 86_400_000
    s_ms = int(pd.Timestamp("2019-01-01").timestamp() * 1000)

    def one(b):
        f = Path(cache) / f"{b}.csv.gz"
        if f.exists():
            return b, (pd.read_csv(f, index_col=0, parse_dates=True) if f.stat().st_size > 30 else pd.DataFrame())
        try:
            df = sl._daily(b + "USDT", s_ms, end)
        except RuntimeError:
            return b, pd.DataFrame()
        df = df[df.index < pd.Timestamp(end, unit="ms")] if len(df) else df
        df.to_csv(f)
        return b, df
    with ThreadPoolExecutor(4) as ex:
        return {b: df for b, df in ex.map(one, symbols()) if len(df)}


def events(data: dict, start, end) -> pd.DataFrame:
    """Un événement par crypto cotée dans [start, end] (première bougie, J) ; entrée à l'ouverture de J+2, sortie à la clôture de J+31 (ou dernière clôture). Rendement net d'une vente à découvert."""
    rows = []
    for b, df in data.items():
        L = df.index[0]
        if not (pd.Timestamp(start) <= L <= pd.Timestamp(end or "2100-01-01")) or len(df) < 3:
            continue
        o, c = df.o.to_numpy(), df.c.to_numpy()
        j = min(2 + HOLD - 1, len(df) - 1)
        days = j - 2 + 1
        ret = -(c[j] / o[2] - 1) - 2 * SIDE_COST_BPS / 1e4 - days * CARRY_BPS_DAY / 1e4
        rows.append((df.index[2], df.index[j] + pd.Timedelta(hours=1), b, float(ret), len(df) < 2 + HOLD))
    return pd.DataFrame(rows, columns=["entree", "sortie", "coin", "ret", "delisted_early"])


def null_means(data: dict, n_events: int, start, end, n: int, seed: int = 5) -> list[float]:
    """Hasard : même nombre de ventes à découvert de 30 jours, mêmes frais, mais (crypto, date) tirées au hasard parmi les cryptos déjà cotées depuis plus de 60 jours."""
    pool = []
    for b, df in data.items():
        o, c = df.o.to_numpy(), df.c.to_numpy()
        for t in range(60, len(df) - HOLD - 1):
            if pd.Timestamp(start) <= df.index[t] <= pd.Timestamp(end or "2100-01-01"):
                pool.append(-(c[t + HOLD] / o[t + 1] - 1) - 2 * SIDE_COST_BPS / 1e4 - HOLD * CARRY_BPS_DAY / 1e4)
    pool = np.array(pool)
    rng = np.random.default_rng(seed)
    return [float(pool[rng.integers(0, len(pool), n_events)].mean()) for _ in range(n)]


def run_stage(idea: sl.Idea, data: dict, stage: str, n_null: int = 2000) -> dict:
    sl._guards(idea, stage)
    period = DESIGN if stage == "conception" else FINAL
    ev = events(data, *period)
    st_ = dict(n_obs=0, sharpe=0.0, net_return=0.0, max_dd=0.0, t_stat=0.0)
    if len(ev):
        daily = pd.DataFrame({"sortie": ev.sortie, "ret": ev.ret})
        pnl = (FRACTION * daily.ret).groupby(daily.sortie.dt.normalize()).sum()
        days = pd.date_range(ev.entree.min().normalize(), max(ev.sortie.max().normalize(), ev.entree.min().normalize() + pd.Timedelta(days=1)))
        st_ = sl.stats(pnl.reindex(days).fillna(0.0))
    null = null_means(data, max(len(ev), 1), *period, n_null)
    mean = float(ev.ret.mean()) if len(ev) else 0.0
    p = (1 + sum(x >= mean for x in null)) / (len(null) + 1)
    trimmed = float(ev.ret.sort_values().iloc[3:].mean()) if len(ev) > 10 else -1.0           # la moyenne sans les 3 pires (pour la vente à découvert) : un squeeze isolé ne doit pas tout décider
    t = float(mean / (ev.ret.std() / np.sqrt(len(ev)))) if len(ev) > 2 else 0.0
    ok = (len(ev) >= MIN_EVENTS and mean > 0 and trimmed > 0 and p <= 0.05 and st_["sharpe"] >= 0.5 and st_["max_dd"] >= -0.35)
    st_.update(t_stat=t, p_value=p, alpha=0.05, verdict="PASSE" if ok else "REFUSÉE", n_events=len(ev), mean_trade=mean, trimmed=trimmed,
               median_trade=float(ev.ret.median()) if len(ev) else 0.0, worst=float(ev.ret.min()) if len(ev) else 0.0, null_mean=float(np.mean(null)),
               early=int(ev.delisted_early.sum()) if len(ev) else 0)
    sl._append(dict(idea_id=idea.id, stage=stage, period=f"{period[0]}..{period[1] or 'aujourd hui'}", spec_hash=idea.spec_hash,
                    **{k: (round(v, 6) if isinstance(v, float) else v) for k, v in st_.items() if k in sl.COLS}))
    return st_


def wide_panel(data: dict | None = None) -> dict[str, pd.DataFrame]:
    """Panier large (toutes les paires USDT téléchargées, suspendues comprises) : clôtures et volumes en dollars, index = dates."""
    data = data if data is not None else load()
    return {k: pd.DataFrame({b: df[k] for b, df in data.items()}).sort_index() for k in ("c", "qv")}


# Actifs qui ne sont pas des cryptos « libres » (leur bêta contre BTC n'a pas de sens économique) : stablecoins / dérivés de stablecoins, or tokenisé, jetons enveloppés,
# actions et ETF tokenisés (symboles de 4 à 6 lettres finissant par B, ex. GOOGLB). Liste fixe déclarée avant le suivi ; à compléter à la main si de nouveaux apparaissent.
NONCRYPTO = {"BFUSD", "RWUSD", "U", "USDE", "USDS", "USD1", "FDUSD", "PYUSD", "RLUSD", "USDP", "PAXG", "XAUT", "WBTC", "WBETH", "WBNB", "STETH", "CBBTC", "BTCB", "ETHB"}


def is_noncrypto(base: str) -> bool:
    import re
    return base in NONCRYPTO or bool(re.fullmatch(r"[A-Z]{3,5}B", base)) and base not in {"BNB", "SHIB"}
