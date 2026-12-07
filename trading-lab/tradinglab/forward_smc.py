"""Suivi quotidien en argent fictif de la stratégie « liquidity sweep » (H1 biais -> M15 zone -> M5 sweep + confirmation), BTC / ETH / SOL.

LES RÈGLES NE CHANGENT PAS : ce sont exactement celles de `smc_lab.py` (en-tête du fichier), testées sur l'historique (résultat : refusée, -21 % sur la période
jamais vue). Ce suivi les confronte au FUTUR. Une règle qu'on ajuste après avoir vu des résultats ne prouve plus rien : aucun réglage n'est permis ici.

Chaque jour (via `python run_lab.py forward`) :
  1. on enregistre les nouvelles bougies M5 (ajout seulement) et on relit les 30 derniers jours pour avoir l'historique de structure nécessaire ;
  2. on détecte les setups TERMINÉS (stop, objectif, ou 8 h écoulées) dont le signal est postérieur au début du suivi ;
  3. on les ajoute au journal `trades.csv` (ajout seulement, jamais de modification) ;
  4. on applique les limites de risque (200 USDT, 0,5 % par trade, 4 entrées/jour, 2 positions, arrêt après 2 pertes, -2 %/jour) et on écrit le rapport.
Les règles sont déterministes et n'utilisent que le passé (vérifié par test de troncature), donc détecter un setup après coup donne la même décision qu'en direct.
Limite : ce n'est PAS une exécution démo/testnet (clés d'API de démonstration et processus continu requis) : les ordres limites sont supposés exécutés
seulement si le prix passe strictement en dessous / au-dessus, frais et glissement supposés comme dans smc_lab.py.
"""
from __future__ import annotations

import json
import time
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

from . import forward, smc_lab as sm

DIR = Path("forward/smc")
WARM_DAYS = 30
MIN_DAYS_TO_JUDGE = 120
MIN_TRADES_TO_JUDGE = 50
COLS = ["coin", "side", "t_signal", "t_fill", "t_exit", "entry", "sl", "tp1", "tp2", "stop_frac", "rr", "net_rr", "r", "why"]
JUDGEMENT = ("Après %d jours de suivi ET au moins %d trades : validée pour un TEST DÉMO (testnet) seulement si rendement net > 0, Sharpe > 0,5, "
             "pire baisse > -25 %% ET t-statistique de la moyenne quotidienne > 1,65. Sinon : abandonnée. Aucune règle de la stratégie ne change.") % (MIN_DAYS_TO_JUDGE, MIN_TRADES_TO_JUDGE)


def fetch_recent(coins=sm.COINS) -> dict[str, pd.DataFrame]:
    now = int(time.time() * 1000)
    end = now - now % 300_000
    out = {}
    for c in coins:
        df = sm._fetch(c + "USDT", end - WARM_DAYS * 86_400_000, end)
        out[c] = df[df.index < pd.Timestamp(end, unit="ms")]
    idx = out[coins[0]].index
    for c in coins[1:]:
        idx = idx.intersection(out[c].index)
    return {c: out[c].loc[idx] for c in coins}


def record_bars(d: dict[str, pd.DataFrame]) -> int:
    n = 0
    for c, m in d.items():
        ms = (m.index - pd.Timestamp("1970-01-01")) // pd.Timedelta(milliseconds=1)        # millisecondes quelle que soit la précision de l'index (pandas 3 : ms ou us)
        df = m.reset_index(drop=True).assign(t=ms.to_numpy())
        n += forward._append_csv(DIR / "bars" / f"{c}_5m.csv.gz", df[["t", "o", "h", "l", "c"]], "t")
    return n


def final_only(trades: list[dict], last_bar: pd.Timestamp) -> list[dict]:
    """Seulement les trades dont l'issue ne peut plus changer : stop / objectif atteints, ou 96 bougies écoulées (sinon la sortie forcée serait prématurée)."""
    full = pd.Timedelta(minutes=5 * sm.TIMEOUT_BARS)
    return [x for x in trades if x["t_exit"] <= last_bar and (x["why"] in ("stop", "tp2", "tp1+BE") or x["t_exit"] - x["t_fill"] >= full)]


def start_time() -> pd.Timestamp:
    f = DIR / "start.json"
    if not f.exists():
        DIR.mkdir(parents=True, exist_ok=True)
        f.write_text(json.dumps({"start": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S")}))
    return pd.Timestamp(json.loads(f.read_text())["start"])


def log_trades(trades: list[dict], now: datetime | None = None) -> int:
    """Ajoute au journal les setups nouveaux (clé : crypto, sens, instant du signal). Ne modifie jamais une ligne existante."""
    now = now or datetime.now(timezone.utc)
    path = DIR / "trades.csv"
    old = pd.read_csv(path) if path.exists() else pd.DataFrame(columns=["recorded_at"] + COLS)
    key = lambda df: set(zip(df.coin, df.side, df.t_signal.astype(str)))
    seen = key(old) if len(old) else set()
    rows = [dict(recorded_at=now.strftime("%Y-%m-%dT%H:%M:%SZ"), **{k: x[k] for k in COLS}) for x in trades
            if (x["coin"], x["side"], str(x["t_signal"])) not in seen]
    if rows:
        path.parent.mkdir(parents=True, exist_ok=True)
        pd.concat([old, pd.DataFrame(rows)]).to_csv(path, index=False)
    return len(rows)


def load_trades() -> list[dict]:
    path = DIR / "trades.csv"
    if not path.exists():
        return []
    df = pd.read_csv(path, parse_dates=["t_signal", "t_fill", "t_exit"])
    return df[COLS].to_dict("records")


def judge(cap: pd.Series, tr: pd.DataFrame) -> tuple[str, dict]:
    days = len(cap)
    s = sm.stats(cap, tr) if len(tr) else dict(trades=0, rendement=0.0, sharpe=0.0, pire_baisse=0.0, gagnants=0.0, r_moyen=0.0)
    daily = cap.diff().fillna(cap.iloc[0] - sm.CAPITAL) / cap.shift(1).fillna(sm.CAPITAL)
    t = float(daily.mean() / (daily.std() / np.sqrt(len(daily)))) if len(daily) > 2 and daily.std() > 0 else 0.0
    s.update(jours=days, t=t)
    if days < MIN_DAYS_TO_JUDGE or s["trades"] < MIN_TRADES_TO_JUDGE:
        return f"trop tôt ({days}/{MIN_DAYS_TO_JUDGE} jours, {s['trades']}/{MIN_TRADES_TO_JUDGE} trades)", s
    ok = s["rendement"] > 0 and s["sharpe"] > 0.5 and s["pire_baisse"] > -0.25 and t > 1.65
    return ("VALIDÉE pour un test démo (testnet)" if ok else "ABANDONNÉE"), s


def report(trades: list[dict], start: pd.Timestamp, last_bar: pd.Timestamp, added: int = 0, n_bars: int = 0) -> str:
    end = last_bar.normalize() + pd.Timedelta(days=1)
    mine = [x for x in trades if x["t_signal"] >= start]
    acc, cap = sm.account(mine, start.normalize(), end)
    verdict, st = judge(cap, acc)
    L = ["# Suivi quotidien en argent fictif : stratégie « liquidity sweep » (H1/M15/M5), BTC / ETH / SOL, 200 USDT", "",
         f"Début du suivi : {start:%Y-%m-%d %H:%M} UTC · dernière bougie : {last_bar:%Y-%m-%d %H:%M} UTC · setups terminés enregistrés : {len(mine)} "
         f"(acceptés après limites de risque : {len(acc)}) · nouveaux aujourd'hui : {added} · nouvelles bougies M5 : {n_bars}", "",
         f"**État : {verdict}**", "",
         f"- {st['jours']} jours · {st['trades']} trades · capital {cap.iloc[-1]:.2f} USDT ({st['rendement']:+.1%}) · Sharpe {st['sharpe']:.2f} · "
         f"pire baisse {st['pire_baisse']:.1%} · gagnants {st['gagnants']:.0%} · R moyen net {st['r_moyen']:+.2f} · t = {st['t']:+.2f}"]
    if len(acc):
        L += ["", "## Les 5 derniers trades", "", "| Crypto | Sens | Entrée | Stop | Issue | Gain USDT |", "|---|---|---|---|---|---|"]
        for x in acc.tail(5).itertuples():
            L.append(f"| {x.coin}USDT | {'ACHAT' if x.side == 1 else 'VENTE'} | {x.entry:.2f} | {x.sl:.2f} | {x.why} | {x.pnl:+.2f} |")
    L += ["", "## Règle de jugement (fixée avant les résultats)", "", JUDGEMENT, "",
          "Attendu d'après l'historique : refusée (-21 % sur la période jamais vue, avant frais aucun avantage). Ce suivi vérifie si le futur dit autre chose. "
          "Ce n'est pas une exécution démo/testnet. Ceci n'est pas un conseil financier."]
    return "\n".join(L)


def run() -> str:
    DIR.mkdir(parents=True, exist_ok=True)
    start = start_time()
    d = fetch_recent()
    n_bars = record_bars(d)
    last = d[sm.COINS[0]].index[-1] + pd.Timedelta(minutes=5)                 # fin de la dernière bougie complète
    found = final_only(sm.run_all(d), last)
    added = log_trades([x for x in found if x["t_signal"] >= start])
    text = report(load_trades(), start, d[sm.COINS[0]].index[-1], added, n_bars)
    (DIR / "rapport.md").write_text(text)
    return text
