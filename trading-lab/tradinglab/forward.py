"""Suivi quotidien EN ARGENT FICTIF : la seule façon de juger une piste avec des données qu'on n'a pas pu choisir après coup.

Ce que fait `python run_lab.py forward` (à lancer une fois par jour, après minuit UTC) :
 1. met à jour les prix et les taux de financement des 32 cryptos ;
 2. ENREGISTRE les bougies de 1 h, 15 min, 5 min et 1 min (l'API ne garde que les 5 000 dernières : sans enregistrement elles se perdent)
    ainsi que le financement heure par heure ;
 3. calcule la décision de `funding_xs(3, k=3, rebal=7)` pour demain et l'ajoute au journal des décisions ;
 4. calcule le gain/perte fictif des décisions déjà enregistrées et écrit un rapport.

Règles anti-triche :
 - le journal ne fait qu'AJOUTER des lignes (jamais de modification d'une ligne passée) ;
 - une décision enregistrée APRÈS la fin du jour qu'elle concerne est marquée « tardive » et ne compte pas dans la preuve ;
 - la règle de jugement est fixée ICI, avant d'avoir des résultats (voir JUDGEMENT).
"""
from __future__ import annotations

import json
import time
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

from . import backtest, hyperliquid_data as hl, multi_asset as ma

DIR = Path("forward")
COST_BPS = 10.0
STRATEGY = ma.funding_xs(3, 3, 7)
PAIRS = [("ETH", "BTC"), ("SOL", "ETH"), ("DOGE", "LTC"), ("ARB", "OP")]
# bougies enregistrées : intervalle -> nombre de cryptos (les plus liquides d'abord). Compressées pour rester légères dans git.
INTERVAL_COINS = {"1h": None, "15m": None, "5m": 5, "1m": 3}
MIN_DAYS_TO_JUDGE = 120
JUDGEMENT = ("Après %d jours de suivi à l'heure (décisions non tardives) : validée pour un TEST RÉEL TRÈS PETIT seulement si "
             "rendement net > 0, Sharpe > 0,5, pire baisse > -25 %% ET t-statistique de la moyenne quotidienne > 1,65 (p unilatéral < 0,05). "
             "Sinon : abandonnée. Cette règle ne change pas.") % MIN_DAYS_TO_JUDGE


# ----------------------------------------------------------------------------- données
def frozen_universe() -> list[str]:
    f = DIR / "universe.json"
    if f.exists():
        return json.loads(f.read_text())
    coins = hl.liquid_universe(70, "2024-01-01")
    DIR.mkdir(exist_ok=True)
    f.write_text(json.dumps(coins))
    return coins


def refresh_daily_cache(coins: list[str], cache: str | Path = DIR / "cache_daily") -> None:
    """Prix journaliers : on retélécharge tout (1 requête). Financement : on ajoute seulement les jours manquants.
    Le cache vit dans le dossier suivi (donc dans git) : une session cloud neuve n'a pas à tout retélécharger."""
    cache = Path(cache)
    cache.mkdir(parents=True, exist_ok=True)
    seed = Path(".cache_hl")
    for c in coins:
        for suffix in ("_px.csv", "_fu.csv"):
            if not (cache / f"{c}{suffix}").exists() and (seed / f"{c}{suffix}").exists():
                (cache / f"{c}{suffix}").write_bytes((seed / f"{c}{suffix}").read_bytes())
        hl.daily_close(c).to_csv(cache / f"{c}_px.csv")
        ff = cache / f"{c}_fu.csv"
        if ff.exists():
            old = pd.read_csv(ff, index_col=0, parse_dates=True).iloc[:, 0]
            new = hl.daily_funding(c, start=int(old.index[-1].timestamp() * 1000))
            merged = pd.concat([old[old.index < new.index[0]], new]) if len(new) else old
            merged = merged[~merged.index.duplicated(keep="last")].sort_index()
        else:
            merged = hl.daily_funding(c)
        merged.to_csv(ff)


def _append_csv(path: Path, df: pd.DataFrame, key: str) -> int:
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        old = pd.read_csv(path)
        df = pd.concat([old, df]).drop_duplicates(subset=key, keep="first")
    n_before = len(pd.read_csv(path)) if path.exists() else 0
    df.sort_values(key).to_csv(path, index=False)
    return len(df) - n_before


def record_subdaily(coins: list[str], plan: dict = INTERVAL_COINS) -> dict:
    """Ajoute les nouvelles bougies (ouverture, haut, bas, clôture, volume, nombre d'échanges) et le financement horaire."""
    added = {}
    now = int(time.time() * 1000)
    for iv, top in plan.items():
        total = 0
        for c in (coins if top is None else coins[:top]):
            b = hl._post({"type": "candleSnapshot", "req": {"coin": c, "interval": iv, "startTime": 0, "endTime": now}})
            df = pd.DataFrame([{"t": x["t"], "o": x["o"], "h": x["h"], "l": x["l"], "c": x["c"], "v": x["v"], "n": x["n"]} for x in b[:-1]])
            total += _append_csv(DIR / "candles" / iv / f"{c}.csv.gz", df, "t")
        added[iv] = total
    total = 0
    for c in coins:                                   # financement heure par heure, depuis le dernier enregistré
        f = DIR / "funding_hourly" / f"{c}.csv.gz"
        start = int(pd.read_csv(f)["time"].max()) + 1 if f.exists() else now - 30 * 24 * 3600 * 1000
        rows = []
        while True:
            batch = hl._post({"type": "fundingHistory", "coin": c, "startTime": start})
            if not batch:
                break
            rows += batch
            if len(batch) < 500:
                break
            start = batch[-1]["time"] + 1
        if rows:
            total += _append_csv(f, pd.DataFrame(rows)[["time", "fundingRate", "premium"]], "time")
    added["funding_hourly"] = total
    return added


# ----------------------------------------------------------------------------- journal des décisions
def log_decisions(R: pd.DataFrame, F: pd.DataFrame, path: Path, now: datetime | None = None, W: pd.DataFrame | None = None) -> list:
    """Ajoute au journal la décision du dernier jour complet (et marque « tardives » celles qui manquaient).
    Ne modifie JAMAIS une ligne existante. Renvoie la liste des dates ajoutées."""
    now = now or datetime.now(timezone.utc)
    W = STRATEGY.weights(R, F) if W is None else W      # W : poids décidés par une autre stratégie (même journal, mêmes règles anti-triche)
    path.parent.mkdir(parents=True, exist_ok=True)
    old = pd.read_csv(path, index_col=0, parse_dates=True) if path.exists() else None
    last = R.index[-1]
    if old is None:
        todo = [last]                                    # premier jour : on part d'aujourd'hui, pas du passé
    else:
        todo = [d for d in R.index if d > old.index[-1]]
    added = []
    rows = []
    for d in todo:
        deadline = d + pd.Timedelta(days=2)              # la décision de la clôture du jour d doit être écrite avant la fin du jour d+1... en pratique : avant d+2 00:00 UTC
        late = bool(pd.Timestamp(now).tz_localize(None) >= deadline) if old is not None or d != last else False
        row = {"recorded_at": now.strftime("%Y-%m-%dT%H:%M:%SZ"), "late": late}
        row.update({c: float(W.loc[d, c]) for c in W.columns})
        rows.append((d, row))
        added.append(d)
    if rows:
        new = pd.DataFrame([r for _, r in rows], index=pd.DatetimeIndex([d for d, _ in rows], name="date"))
        out = new if old is None else pd.concat([old, new])
        out.to_csv(path)
    return added


def paper_pnl(R: pd.DataFrame, F: pd.DataFrame, path: Path):
    """Gain/perte fictif calculé UNIQUEMENT à partir des décisions enregistrées."""
    log = pd.read_csv(path, index_col=0, parse_dates=True)
    coins = [c for c in R.columns]
    Wl = log[coins].reindex(R.index).fillna(0.0)
    r = ma.run(Wl, R, COST_BPS, 0.0, F)
    first = log.index[0]
    r = r[r.index > first]                               # le premier jour qui travaille est le lendemain de la 1re décision
    price_only = ma.run(Wl, R, COST_BPS, 0.0, None)[lambda x: x.index > first]
    return r, price_only, log


def judge(r: pd.Series) -> tuple[str, dict]:
    n = len(r)
    m = backtest.metrics(r, periods=365)
    t = float(r.mean() / (r.std() / np.sqrt(n))) if n > 2 and r.std() > 0 else 0.0
    stats = dict(jours=n, sharpe=m.sharpe, rendement=m.total_return, pire_baisse=m.max_drawdown, t=t)
    if n < MIN_DAYS_TO_JUDGE:
        return f"trop tôt ({n}/{MIN_DAYS_TO_JUDGE} jours)", stats
    ok = m.total_return > 0 and m.sharpe > 0.5 and m.max_drawdown > -0.25 and t > 1.65
    return ("VALIDÉE pour un test réel très petit" if ok else "ABANDONNÉE"), stats


def report(R, F, path: Path, recorded: dict | None = None) -> str:
    r, price_only, log = paper_pnl(R, F, path)
    ontime = log.index[~log["late"].astype(bool)]
    r_on = r[r.index > ontime[0]] if len(ontime) else r.iloc[:0]
    verdict, st = judge(r_on) if len(r_on) else ("aucun jour encore", dict(jours=0, sharpe=0, rendement=0, pire_baisse=0, t=0))
    last = log.iloc[-1]
    coins = [c for c in R.columns]
    longs = [c for c in coins if last[c] > 0]
    shorts = [c for c in coins if last[c] < 0]
    eq = (1 + r).cumprod()
    L = [f"# Suivi quotidien en argent fictif : funding_xs(3, k=3, rebal=7), {len(coins)} cryptos", "",
         f"Début du suivi : {log.index[0].date()} · dernier jour de données : {R.index[-1].date()} · décisions enregistrées : {len(log)} "
         f"(dont {int(log['late'].astype(bool).sum())} tardives, non comptées comme preuve)", "",
         f"**État : {verdict}**", "",
         f"- Jours de suivi à l'heure : {st['jours']} · rendement fictif {st['rendement']:+.1%} · Sharpe {st['sharpe']:.2f} · pire baisse {st['pire_baisse']:.1%} · t = {st['t']:+.2f}",
         f"- Positions décidées pour demain : ACHAT {longs or '—'} · VENTE {shorts or '—'}"]
    if len(r):
        f_part = float((r - price_only).sum())
        L += [f"- Depuis le début (frais {COST_BPS:.0f} pb inclus) : prix + frais {price_only.sum():+.1%}, financement {f_part:+.1%}",
              "", "## Les 7 derniers jours", "", "| Jour | Gain/perte fictif |", "|---|---|"]
        L += [f"| {d.date()} | {v:+.2%} |" for d, v in r.tail(7).items()]
    if recorded:
        L += ["", "## Données enregistrées aujourd'hui (nouvelles bougies)", "",
              ", ".join(f"{k} : +{v}" for k, v in recorded.items())]
    L += ["", "## Règle de jugement (fixée avant les résultats)", "", JUDGEMENT, "",
          "Attendu d'après l'historique (non fiable) : Sharpe ~0,9 mais perdante en 2024 et 2025. Ceci n'est pas un conseil financier."]
    return "\n".join(L)


def run(record: bool = True) -> str:
    coins = frozen_universe()
    refresh_daily_cache(coins)
    recorded = record_subdaily(coins) if record else None
    ma.configure(PAIRS, 365)
    R, F = hl.download(coins, cache=str(DIR / "cache_daily"), first_funding_before="2024-01-01", log=lambda *_: None)
    log_decisions(R, F, DIR / "decisions.csv")
    text = report(R, F, DIR / "decisions.csv", recorded)
    (DIR / "rapport.md").write_text(text)
    try:                                              # une panne de ce second suivi ne doit pas casser le premier
        from . import forward_rc
        forward_rc.run(R, F, coins)
    except Exception as e:                            # noqa: BLE001
        (DIR / "reverse_carry").mkdir(parents=True, exist_ok=True)
        (DIR / "reverse_carry" / "erreur.txt").write_text(f"{datetime.now(timezone.utc):%Y-%m-%d %H:%M} UTC : {type(e).__name__}: {e}\n")
    try:                                              # suivi du portage simple BTC+ETH (utilise le comptant téléchargé par le portage inversé)
        from . import forward_carry
        spot = pd.read_csv(DIR / "reverse_carry" / "spot_daily.csv.gz", index_col=0, parse_dates=True)
        forward_carry.run(R, F, spot)
    except Exception as e:                            # noqa: BLE001
        (DIR / "carry").mkdir(parents=True, exist_ok=True)
        (DIR / "carry" / "erreur.txt").write_text(f"{datetime.now(timezone.utc):%Y-%m-%d %H:%M} UTC : {type(e).__name__}: {e}\n")
    try:                                              # troisième suivi : stratégie « liquidity sweep » (règles fixes)
        from . import forward_smc
        forward_smc.run()
    except Exception as e:                            # noqa: BLE001
        (DIR / "smc").mkdir(parents=True, exist_ok=True)
        (DIR / "smc" / "erreur.txt").write_text(f"{datetime.now(timezone.utc):%Y-%m-%d %H:%M} UTC : {type(e).__name__}: {e}\n")
    try:                                              # quatrième suivi : BAB-01 (neutre en bêta), argent fictif
        from . import forward_bab
        forward_bab.run()
    except Exception as e:                            # noqa: BLE001
        (DIR / "bab").mkdir(parents=True, exist_ok=True)
        (DIR / "bab" / "erreur.txt").write_text(f"{datetime.now(timezone.utc):%Y-%m-%d %H:%M} UTC : {type(e).__name__}: {e}\n")
    try:                                              # cinquième suivi : BAB-01 sur l'univers large (sans biais de survie)
        from . import forward_babwide
        forward_babwide.run()
    except Exception as e:                            # noqa: BLE001
        (DIR / "babwide").mkdir(parents=True, exist_ok=True)
        (DIR / "babwide" / "erreur.txt").write_text(f"{datetime.now(timezone.utc):%Y-%m-%d %H:%M} UTC : {type(e).__name__}: {e}\n")
    try:                                              # instantané quotidien de l'intérêt ouvert (pour OI-01 : aucun historique public disponible ici)
        from . import oi_rec
        oi_rec.run()
    except Exception as e:                            # noqa: BLE001
        (DIR / "oi").mkdir(parents=True, exist_ok=True)
        (DIR / "oi" / "erreur.txt").write_text(f"{datetime.now(timezone.utc):%Y-%m-%d %H:%M} UTC : {type(e).__name__}: {e}\n")
    try:                                              # variantes BAB2-A (14 jours) et BAB2-C (univers négociable) : suivi futur en argent fictif, règles gelées (signals/carte_bab2.md)
        from . import forward_bab2
        forward_bab2.run()
    except Exception as e:                            # noqa: BLE001
        (DIR / "bab2").mkdir(parents=True, exist_ok=True)
        (DIR / "bab2" / "erreur.txt").write_text(f"{datetime.now(timezone.utc):%Y-%m-%d %H:%M} UTC : {type(e).__name__}: {e}\n")
    try:                                              # bot de portage en SIMULATION seulement (mode "dry" écrit en dur : aucun ordre, aucune clé)
        from . import carry_bot
        carry_bot.run("dry", 200.0)
    except Exception as e:                            # noqa: BLE001
        (DIR / "carry_bot").mkdir(parents=True, exist_ok=True)
        (DIR / "carry_bot" / "erreur.txt").write_text(f"{datetime.now(timezone.utc):%Y-%m-%d %H:%M} UTC : {type(e).__name__}: {e}\n")
    try:                                              # bot BAB-01 en SIMULATION (exécute en papier les décisions gelées du suivi BAB-01 ; aucun ordre)
        from . import bab_bot
        bab_bot.run(200.0)
    except Exception as e:                            # noqa: BLE001
        (DIR / "bab_bot").mkdir(parents=True, exist_ok=True)
        (DIR / "bab_bot" / "erreur.txt").write_text(f"{datetime.now(timezone.utc):%Y-%m-%d %H:%M} UTC : {type(e).__name__}: {e}\n")
    try:                                              # bot de suivi de tendance en SIMULATION (démo d'observation ; aucun ordre, aucune clé)
        from . import trend_bot
        trend_bot.run(200.0)
    except Exception as e:                            # noqa: BLE001
        (DIR / "trend_bot").mkdir(parents=True, exist_ok=True)
        (DIR / "trend_bot" / "erreur.txt").write_text(f"{datetime.now(timezone.utc):%Y-%m-%d %H:%M} UTC : {type(e).__name__}: {e}\n")
    try:                                              # bot TURTLE-02 en SIMULATION (règle composée testée ; suivi en direct fictif, aucun ordre)
        from . import turtle2_bot
        turtle2_bot.run(200.0)
    except Exception as e:                            # noqa: BLE001
        (DIR / "turtle2_bot").mkdir(parents=True, exist_ok=True)
        (DIR / "turtle2_bot" / "erreur.txt").write_text(f"{datetime.now(timezone.utc):%Y-%m-%d %H:%M} UTC : {type(e).__name__}: {e}\n")
    return text
