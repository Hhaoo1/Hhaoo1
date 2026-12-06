"""PROCÉDURE DE NOUVEAUX SIGNAUX, appliquée par le code (voir signals/PROCEDURE.md pour le texte).

Une IDÉE est entièrement déclarée AVANT le test : hypothèse, mécanisme (qui nous paie et pourquoi), données, règle exacte, durée de détention, frais, critère d'arrêt.
Le code refuse :
  - de relancer une idée dont la règle a changé (l'empreinte `spec_hash` est enregistrée dans le registre) : une règle modifiée = une NOUVELLE idée, avec un nouvel identifiant ;
  - de lancer l'EXAMEN FINAL d'une idée qui n'a pas passé la CONCEPTION, ou de le lancer deux fois ;
  - d'oublier un essai : chaque exécution s'ajoute au registre `signals/ledger.csv` (ajout seulement) et le seuil de hasard est divisé par le nombre d'idées du lot.
Étapes : 1 CONCEPTION (période ancienne, aucun paramètre à choisir) -> 2 EXAMEN FINAL (période récente, une fois) -> 3 SUIVI FUTUR en argent fictif -> 4 test réel minuscule.

Moteur fourni ici : idées « classement de cryptos » (acheter les mieux classées, vendre les moins bien classées, position neutre), rééquilibrage tous les `rebal` jours.
Hasard : à chaque date de rééquilibrage, on MÉLANGE les scores entre les cryptos (même distribution, aucun lien avec l'avenir).
"""
from __future__ import annotations

import hashlib
import inspect
import time
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable

import numpy as np
import pandas as pd
import requests

LEDGER = Path("signals/ledger.csv")
API = "https://data-api.binance.vision/api/v3/klines"
COLS = ["trial", "timestamp", "idea_id", "stage", "period", "n_obs", "sharpe", "net_return", "max_dd", "t_stat", "p_value", "alpha", "verdict", "spec_hash"]
DESIGN = ("2020-10-01", "2023-12-31")        # conception : jamais regardée pour ces idées
FINAL = ("2024-01-01", None)                 # examen final : une seule fois par idée
MIN_COINS = 10


@dataclass
class Idea:
    id: str
    title: str
    hypothesis: str
    mechanism: str                            # qui nous paie, et pourquoi cela devrait durer
    data: str
    rule: str                                 # règle exacte, en mots
    build: Callable[[dict], pd.DataFrame]     # panel -> scores (plus haut = acheter), connus à la clôture du jour t
    rebal: int = 7
    quantile: float = 0.2
    cost_bps: float = 10.0
    kill: str = "Sharpe net < 0,5 ou rendement net <= 0 ou p > seuil : abandon, on ne retouche pas la règle."
    caveats: str = ""
    gate_fn: Callable | None = None           # idées « tireur d'élite » : (panel, scores aux dates, poids aux dates, rendements fantômes sans filtre) -> booléens aux dates
    beta_fn: Callable | None = None           # idées « bêta » : fonction panel -> bêtas (poids) ; sinon le bêta est -score
    scheme: str = "dollar"                    # "dollar" (neutre en dollars) ou "beta" (neutre en bêta : le score est -bêta)
    assets: tuple = ("BTC", "ETH")            # idées « overlay » : actif(s) détenus (portefeuille équipondéré)
    kind: str = "ranking"                     # "ranking" (classement), "event" (déclencheurs ; `rebal` = détention en bougies) ou "overlay" (taille de position ; `rebal` = jours entre rééquilibrages)

    @property
    def spec_hash(self) -> str:
        src = inspect.getsource(self.build)
        parts = [self.hypothesis, self.rule, str(self.rebal), str(self.quantile), str(self.cost_bps), src]
        if self.gate_fn is not None:
            parts.append(inspect.getsource(self.gate_fn))
        if self.beta_fn is not None:                            # source de la fonction de bêta ajoutée seulement si elle existe (empreintes d'origine inchangées)
            parts.append(inspect.getsource(self.beta_fn))
        if self.scheme != "dollar":
            parts.insert(0, "scheme=" + self.scheme)
        if self.assets != ("BTC", "ETH"):                       # actif différent du défaut = règle différente (défaut : empreintes d'origine inchangées)
            parts.insert(0, "assets=" + ",".join(self.assets))
        if self.kind != "ranking":                              # les idées « classement » gardent leur empreinte d'origine (registre déjà écrit)
            parts.insert(0, self.kind)
        return hashlib.sha256("|".join(parts).encode()).hexdigest()[:12]


# --------------------------------------------------------------------------- données
def _daily(sym: str, start_ms: int, end_ms: int, interval: str = "1d") -> pd.DataFrame:
    rows, t = [], start_ms
    while t < end_ms:
        for k in range(6):
            try:
                d = requests.get(API, params=dict(symbol=sym, interval=interval, startTime=t, limit=1000), timeout=30).json()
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
    df = pd.DataFrame(rows)
    if df.empty:
        return df
    df = df[[0, 1, 2, 3, 4, 5, 7, 9]].astype(float)
    df.columns = ["t", "o", "h", "l", "c", "v", "qv", "tb"]
    df.index = pd.to_datetime(df.t.astype("int64"), unit="ms")
    return df.drop(columns="t")


COINS = ["BTC", "ETH", "BNB", "XRP", "ADA", "DOGE", "LTC", "LINK", "DOT", "TRX", "ATOM", "XLM", "BCH", "ETC", "FIL", "ALGO", "NEAR",
         "AAVE", "SAND", "MANA", "AXS", "GRT", "SOL", "AVAX", "UNI", "VET", "EOS", "ICP", "THETA", "FTM"]


def load_panel(coins=COINS, cache: str = ".cache_signals", start: str = "2019-01-01") -> dict[str, pd.DataFrame]:
    """Panel quotidien Binance (comptant). BIAIS : seulement des cryptos qui existent encore aujourd'hui (survie) ; chacune apparaît à sa date de cotation."""
    Path(cache).mkdir(exist_ok=True)
    now = int(time.time() * 1000)
    end = now - now % 86_400_000
    s_ms = int(pd.Timestamp(start).timestamp() * 1000)

    def one(c):
        f = Path(cache) / f"{c}_1d.csv.gz"
        if f.exists():
            return c, pd.read_csv(f, index_col=0, parse_dates=True)
        try:
            df = _daily(c + "USDT", s_ms, end)
        except RuntimeError:
            return c, pd.DataFrame()
        df = df[df.index < pd.Timestamp(end, unit="ms")] if len(df) else df
        df.to_csv(f)
        return c, df
    with ThreadPoolExecutor(4) as ex:
        d = {c: df for c, df in ex.map(one, coins) if len(df)}
    return {k: pd.DataFrame({c: df[k] for c, df in d.items()}) for k in ("o", "h", "l", "c", "v", "qv", "tb")}


def load_hourly(coins=("BTC", "ETH", "SOL"), cache: str = ".cache_signals", start: str = "2022-01-01") -> dict[str, pd.DataFrame]:
    """Bougies horaires Binance (comptant) : ouverture, plus haut, plus bas, clôture, volume. Bougies terminées seulement."""
    Path(cache).mkdir(exist_ok=True)
    now = int(time.time() * 1000)
    end = now - now % 3_600_000
    s_ms = int(pd.Timestamp(start).timestamp() * 1000)

    def one(c):
        f = Path(cache) / f"{c}_1h.csv.gz"
        if f.exists():
            return c, pd.read_csv(f, index_col=0, parse_dates=True)
        df = _daily(c + "USDT", s_ms, end, "1h")
        df = df[df.index < pd.Timestamp(end, unit="ms")]
        df.to_csv(f)
        return c, df
    with ThreadPoolExecutor(3) as ex:
        d = dict(ex.map(one, coins))
    idx = d[coins[0]].index
    for c in coins[1:]:
        idx = idx.intersection(d[c].index)
    return {k: pd.DataFrame({c: d[c][k].loc[idx] for c in coins}) for k in ("o", "h", "l", "c", "v")}


# --------------------------------------------------------------------------- moteur
BETA_FLOOR = 0.05


def weights_from_scores(S: pd.DataFrame, q: float, beta: pd.DataFrame | None = None) -> pd.DataFrame:
    """Achète les `q` mieux classées (0,5 du capital au total), vend à découvert les `q` moins bien classées (0,5), poids égaux ; à plat si < MIN_COINS cryptos."""
    n = S.notna().sum(axis=1)
    rank = S.rank(axis=1, method="first")                          # 1 = moins bien classée
    k = np.maximum(3, np.rint(q * n)).clip(upper=n // 2)
    long_ = rank.gt((n - k).to_numpy()[:, None]) & S.notna()
    short = rank.le(k.to_numpy()[:, None]) & S.notna()
    ok = (n >= MIN_COINS).astype(float)
    if beta is None:
        W = long_.astype(float).div(k, axis=0) * 0.5 - short.astype(float).div(k, axis=0) * 0.5
    else:                                                          # neutre en bêta : (part longue) x (bêta moyen long) = (part courte) x (bêta moyen court), longue + courte = 1
        b = beta.clip(lower=BETA_FLOOR)
        bl = b.where(long_).mean(axis=1)
        bs = b.where(short).mean(axis=1)
        a = (bs / (bl + bs)).fillna(0.5)
        W = long_.astype(float).div(k, axis=0).mul(a, axis=0) - short.astype(float).div(k, axis=0).mul(1 - a, axis=0)
    return W.mul(ok, axis=0).fillna(0.0)


def portfolio(S: pd.DataFrame, R: pd.DataFrame, rebal: int, q: float, cost_bps: float, start=None, end=None, beta: pd.DataFrame | None = None) -> pd.Series:
    dates = S.index[::rebal]
    W = weights_from_scores(S.loc[dates], q, None if beta is None else beta.reindex(S.index).loc[dates]).reindex(S.index).ffill().fillna(0.0)
    Wl = W.shift(1).fillna(0.0)                                     # décidé à la clôture t, gagné à partir du jour t+1
    r = (Wl * R).sum(axis=1) - Wl.diff().abs().sum(axis=1).fillna(0.0) * cost_bps / 1e4
    return r.loc[start:end]


def stats(r: pd.Series) -> dict:
    sd = r.std()
    eq = (1 + r).cumprod()
    n = len(r)
    return dict(n_obs=n, sharpe=float(r.mean() / sd * np.sqrt(365)) if sd > 0 else 0.0, net_return=float(eq.iloc[-1] - 1),
                max_dd=float((eq / eq.cummax() - 1).min()), t_stat=float(r.mean() / (sd / np.sqrt(n))) if sd > 0 and n > 2 else 0.0)


def null_sharpes(S, R, rebal, q, cost_bps, start, end, n=200, seed=3, beta=None) -> list[float]:
    """Hasard : à chaque date de rééquilibrage, un classement ALÉATOIRE des cryptos disponibles (équivalent à mélanger les scores entre cryptos)."""
    out = []
    dates = S.index[::rebal]
    valid = S.loc[dates].notna()
    for b in range(n):
        keys = pd.DataFrame(np.random.default_rng(seed + b).random(valid.shape), index=dates, columns=S.columns).where(valid)
        out.append(stats(portfolio(keys.reindex(S.index).ffill(), R, rebal, q, cost_bps, start, end, beta))["sharpe"])
    return out


# --------------------------------------------------------------------------- registre
def read_ledger() -> pd.DataFrame:
    return pd.read_csv(LEDGER) if LEDGER.exists() else pd.DataFrame(columns=COLS)


def _append(row: dict) -> None:
    led = read_ledger()
    LEDGER.parent.mkdir(parents=True, exist_ok=True)
    row = dict(row, trial=len(led) + 1, timestamp=datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"))
    pd.concat([led, pd.DataFrame([row])])[COLS].to_csv(LEDGER, index=False)


def _guards(idea: Idea, stage: str) -> None:
    led = read_ledger()
    mine = led[led.idea_id == idea.id]
    if len(mine) and (mine.spec_hash != idea.spec_hash).any():
        raise ValueError(f"{idea.id}: la règle a changé depuis le premier essai. Une règle modifiée est une NOUVELLE idée : donnez-lui un nouvel identifiant.")
    if stage == "final":
        if mine[(mine.stage == "conception") & (mine.verdict == "PASSE")].empty:
            raise PermissionError(f"{idea.id}: l'examen final est réservé aux idées qui ont passé la conception.")
        if (mine.stage == "final").any():
            raise PermissionError(f"{idea.id}: l'examen final n'est possible qu'UNE fois.")


def _finish(idea: Idea, stage: str, period, st: dict, null: list, alpha: float, min_obs: int = 300, min_trades: int = 0, n_trades: int = 0) -> dict:
    p = (1 + sum(x >= st["sharpe"] for x in null)) / (len(null) + 1)
    ok = (st["sharpe"] >= 0.5 and st["net_return"] > 0 and st["max_dd"] >= -0.35 and p <= alpha and st["n_obs"] >= min_obs and n_trades >= min_trades)
    st.update(p_value=p, alpha=alpha, verdict="PASSE" if ok else "REFUSÉE", null_mean=float(np.mean(null)), n_trades=n_trades)
    _append(dict(idea_id=idea.id, stage=stage, period=f"{period[0]}..{period[1] or 'aujourd hui'}", spec_hash=idea.spec_hash,
                 **{k: (round(v, 6) if isinstance(v, float) else v) for k, v in st.items() if k in COLS}))
    return st


def run_stage(idea: Idea, panel: dict, stage: str, batch_size: int = 1, n_null: int = 200) -> dict:
    """stage = "conception" ou "final". Écrit au registre ; applique les interdictions de la procédure."""
    if idea.kind == "event":
        return run_event_stage(idea, panel, stage, batch_size, n_null)
    if idea.kind == "overlay":
        return run_overlay_stage(idea, panel, stage, n_null, batch_size)
    if idea.kind == "gate":
        return run_gate_stage(idea, panel, stage, n_null, batch_size)
    if idea.kind == "switch":
        return run_switch_stage(idea, panel, stage, n_null, batch_size)
    if idea.kind == "season":
        return run_season_stage(idea, panel, stage, n_null)
    _guards(idea, stage)
    period = DESIGN if stage == "conception" else FINAL
    S = idea.build(panel).reindex(panel["c"].index)
    R = panel["c"].pct_change()
    beta = None
    if idea.scheme == "beta":
        beta = idea.beta_fn(panel).reindex(index=S.index, columns=S.columns) if idea.beta_fn is not None else -S
    # idées « bêta » : sans beta_fn le score est -bêta (bêta faible = acheter) ; le bêta sert à pondérer les deux jambes
    r = portfolio(S, R, idea.rebal, idea.quantile, idea.cost_bps, period[0], period[1], beta)
    null = null_sharpes(S, R, idea.rebal, idea.quantile, idea.cost_bps, period[0], period[1], n_null, beta=beta)
    return _finish(idea, stage, period, stats(r), null, 0.05 / max(1, batch_size))


# --------------------------------------------------------------------------- idées « événements »
EVENT_DESIGN = ("2022-01-01", "2024-11-30")
EVENT_FINAL = ("2024-12-01", None)
EVENT_FRACTION = 0.2                      # part du capital engagée par trade
MIN_EVENT_TRADES = 50


def event_trades(trig: pd.DataFrame, panel: dict, hold: int, cost_bps: float, start=None, end=None) -> pd.DataFrame:
    """Déclencheur lu à la CLÔTURE de la bougie t ; entrée à l'OUVERTURE de t+1 ; sortie à la clôture de t+hold ; une position à la fois par crypto.
    Rendement net = sens x (sortie / entrée - 1) - 2 x frais."""
    o, c = panel["o"], panel["c"]
    rows = []
    for coin in trig.columns:
        tv, ov, cv, idx = trig[coin].fillna(0).to_numpy(), o[coin].to_numpy(), c[coin].to_numpy(), trig.index
        busy = -1
        for t in np.where(tv != 0)[0]:
            if t <= busy or t + hold >= len(tv):
                continue
            side = tv[t]
            ret = side * (cv[t + hold] / ov[t + 1] - 1) - 2 * cost_bps / 1e4
            rows.append((idx[t + 1], idx[t + hold] + pd.Timedelta(hours=1), coin, int(side), float(ret)))
            busy = t + hold
    df = pd.DataFrame(rows, columns=["entree", "sortie", "coin", "sens", "ret"])
    if len(df):
        df = df[(df.entree >= pd.Timestamp(start or "1970-01-01")) & (df.entree <= pd.Timestamp(end or "2100-01-01") + pd.Timedelta(days=1))]
    return df


def trades_to_daily(df: pd.DataFrame, start, end) -> pd.Series:
    days = pd.date_range(pd.Timestamp(start).normalize(), pd.Timestamp(end or df.sortie.max()).normalize())
    if df.empty:
        return pd.Series(0.0, index=days)
    pnl = (EVENT_FRACTION * df.ret).groupby(df.sortie.dt.normalize()).sum()
    return pnl.reindex(days).fillna(0.0)


def run_event_stage(idea: Idea, panel: dict, stage: str, batch_size: int = 1, n_null: int = 200) -> dict:
    _guards(idea, stage)
    period = EVENT_DESIGN if stage == "conception" else EVENT_FINAL
    trig = idea.build(panel).reindex(panel["c"].index)
    tr = event_trades(trig, panel, idea.rebal, idea.cost_bps, *period)
    r = trades_to_daily(tr, period[0], period[1] or panel["c"].index[-1])
    st = stats(r)
    null = []
    for b in range(n_null):                                          # hasard : mêmes déclencheurs décalés dans le temps (rotation circulaire par crypto)
        rng = np.random.default_rng(11 + b)
        n = len(trig)
        sh = pd.DataFrame({c: np.roll(trig[c].to_numpy(), int(rng.integers(n // 20, n - n // 20))) for c in trig.columns}, index=trig.index)
        rs = trades_to_daily(event_trades(sh, panel, idea.rebal, idea.cost_bps, *period), period[0], period[1] or panel["c"].index[-1])
        null.append(stats(rs)["sharpe"])
    return _finish(idea, stage, period, st, null, 0.05 / max(1, batch_size), min_obs=300, min_trades=MIN_EVENT_TRADES, n_trades=len(tr))


# --------------------------------------------------------------------------- idées « taille de position » (overlay)
OVERLAY_DESIGN = ("2019-01-01", "2023-12-31")
OVERLAY_FINAL = ("2024-01-01", None)
OVERLAY_ASSETS = ("BTC", "ETH")
MIN_SHARPE_GAIN, MAX_DD_RATIO = 0.2, 0.8


def overlay_returns(exposure: pd.Series, r: pd.Series, rebal: int, cost_bps: float):
    """Exposition décidée à la clôture t (les dates de rééquilibrage seulement, tenue entre-temps), appliquée au rendement de t+1. Frais sur chaque changement d'exposition."""
    e = exposure.iloc[::rebal].reindex(exposure.index).ffill().fillna(0.0)
    el = e.shift(1).fillna(0.0)
    return el * r - el.diff().abs().fillna(el.abs()) * cost_bps / 1e4, el


def run_overlay_stage(idea: Idea, panel: dict, stage: str, n_null: int = 200, batch_size: int = 1) -> dict:
    """Compare la version gérée à (a) acheter-garder et (b) acheter-garder à EXPOSITION MOYENNE ÉGALE (sinon la baisse maximale serait plus petite rien qu'en détenant moins).
    Critères : Sharpe géré >= Sharpe acheter-garder + 0,2 ; baisse maximale <= 0,8 x celle du portefeuille à exposition constante égale ; rendement net > 0 ; p <= 0,05 contre une
    exposition de même distribution mais décalée dans le temps (rotation circulaire) ; >= 300 jours."""
    _guards(idea, stage)
    period = OVERLAY_DESIGN if stage == "conception" else OVERLAY_FINAL
    R = panel["c"][list(idea.assets)].pct_change().mean(axis=1)                  # 50 % / 50 %, rééquilibré chaque jour, sans frais (référence)
    e = idea.build(panel).reindex(R.index)
    r, el = overlay_returns(e, R, idea.rebal, idea.cost_bps)
    sl_ = slice(period[0], period[1])
    r, bh, el = r.loc[sl_], R.loc[sl_], el.loc[sl_]
    st, st_bh = stats(r), stats(bh)
    const = bh * float(el.mean())                                                    # même exposition moyenne, constante, sans frais
    st_c = stats(const)
    alpha = 0.05 / max(1, batch_size)
    null = []
    for b in range(n_null):
        rng = np.random.default_rng(23 + b)
        sh = pd.Series(np.roll(e.to_numpy(), int(rng.integers(len(e) // 20, len(e) - len(e) // 20))), index=e.index)
        null.append(stats(overlay_returns(sh, R, idea.rebal, idea.cost_bps)[0].loc[sl_])["sharpe"])
    p = (1 + sum(x >= st["sharpe"] for x in null)) / (n_null + 1)
    ok = (st["n_obs"] >= 300 and st["net_return"] > 0 and st["sharpe"] >= st_bh["sharpe"] + MIN_SHARPE_GAIN
          and abs(st["max_dd"]) <= MAX_DD_RATIO * abs(st_c["max_dd"]) and p <= alpha)
    st.update(p_value=p, alpha=alpha, verdict="PASSE" if ok else "REFUSÉE", null_mean=float(np.mean(null)), n_trades=0,
              bh_sharpe=st_bh["sharpe"], bh_return=st_bh["net_return"], bh_dd=st_bh["max_dd"], const_dd=st_c["max_dd"], const_return=st_c["net_return"],
              const_sharpe=st_c["sharpe"], mean_exposure=float(el.mean()))
    _append(dict(idea_id=idea.id, stage=stage, period=f"{period[0]}..{period[1] or 'aujourd hui'}", spec_hash=idea.spec_hash,
                 **{k: (round(v, 6) if isinstance(v, float) else v) for k, v in st.items() if k in COLS}))
    return st


# --------------------------------------------------------------------------- idées « saisonnalité » (UN seul jour déclaré)
SEASON_ASSET = "BTC"


def run_season_stage(idea: Idea, panel: dict, stage: str, n_null: int = 1000) -> dict:
    """Position longue sur BTC pendant les jours déclarés seulement (exposition décidée la veille, frais 10 pb par changement d'exposition).
    Hasard : mêmes nombres de jours choisis AU HASARD parmi tous les jours (permutation des étiquettes de jour, mêmes frais) : p = part des tirages au moins aussi bons.
    Critères : Sharpe >= 0,5 ; rendement net > 0 ; baisse maximale >= -35 % ; p <= 0,05 ; >= 300 jours."""
    _guards(idea, stage)
    period = DESIGN_SEASON if stage == "conception" else FINAL_SEASON
    R = panel["c"][SEASON_ASSET].pct_change()
    e = idea.build(panel).reindex(R.index).astype(float)
    sl_ = slice(period[0], period[1])
    r = overlay_returns(e, R, 1, idea.cost_bps)[0].loc[sl_]
    ev = e.loc[sl_]
    null = []
    for b in range(n_null):
        rng = np.random.default_rng(101 + b)
        pick = np.zeros(len(ev))
        pick[rng.choice(len(ev), int(ev.sum()), replace=False)] = 1.0
        null.append(stats(overlay_returns(pd.Series(pick, index=ev.index), R.loc[sl_], 1, idea.cost_bps)[0])["sharpe"])
    st = stats(r)
    p = (1 + sum(x >= st["sharpe"] for x in null)) / (n_null + 1)
    other = R.loc[sl_].shift(-1)[ev == 0].dropna()
    mine = R.loc[sl_].shift(-1)[ev == 1].dropna()
    st.update(p_value=p, alpha=0.05, null_mean=float(np.mean(null)), n_trades=int(len(mine)), day_mean=float(mine.mean()), other_mean=float(other.mean()))
    ok = st["n_obs"] >= 300 and st["sharpe"] >= 0.5 and st["net_return"] > 0 and st["max_dd"] >= -0.35 and p <= 0.05
    st["verdict"] = "PASSE" if ok else "REFUSÉE"
    _append(dict(idea_id=idea.id, stage=stage, period=f"{period[0]}..{period[1] or 'aujourd hui'}", spec_hash=idea.spec_hash,
                 **{k: (round(v, 6) if isinstance(v, float) else v) for k, v in st.items() if k in COLS}))
    return st


DESIGN_SEASON = ("2019-01-01", "2023-12-31")
FINAL_SEASON = ("2024-01-01", None)


# --------------------------------------------------------------------------- idées « commutation » BTC <-> panier d'altcoins
def switch_returns(sig: pd.Series, r_btc: pd.Series, r_alt: pd.Series, rebal: int, cost_bps: float) -> pd.Series:
    """sig = 1 : tout en BTC ; 0 : tout dans le panier d'altcoins équipondéré (rééquilibré chaque jour, sans frais, comme la référence). Décidé à la clôture t, mis à jour tous les `rebal` jours,
    appliqué au rendement de t+1. Frais : cost_bps sur chaque unité achetée ET sur chaque unité vendue (une bascule complète = 2 unités)."""
    e = sig.iloc[::rebal].reindex(sig.index).ffill().fillna(1.0)
    el = e.shift(1).fillna(1.0)
    return el * r_btc + (1 - el) * r_alt - el.diff().abs().fillna(0.0) * 2 * cost_bps / 1e4


def run_switch_stage(idea: Idea, panel: dict, stage: str, n_null: int = 400, batch_size: int = 1) -> dict:
    """Critères : Sharpe >= Sharpe de la référence 50 % BTC / 50 % panier d'altcoins + 0,2 ; rendement net > 0 ; p <= 0,05 / lot contre le même signal décalé dans le temps (rotation) ; >= 300 jours."""
    _guards(idea, stage)
    period = OVERLAY_DESIGN if stage == "conception" else OVERLAY_FINAL
    c = panel["c"]
    R = c.pct_change()
    r_btc, r_alt = R["BTC"], R.drop(columns="BTC").mean(axis=1)
    sig = idea.build(panel).reindex(c.index)
    sl_ = slice(period[0], period[1])
    r = switch_returns(sig, r_btc, r_alt, idea.rebal, idea.cost_bps).loc[sl_]
    ref = (0.5 * r_btc + 0.5 * r_alt).loc[sl_]
    st, st_ref = stats(r), stats(ref)
    alpha = 0.05 / max(1, batch_size)
    null = []
    for b in range(n_null):
        rng = np.random.default_rng(31 + b)
        sh = pd.Series(np.roll(sig.to_numpy(), int(rng.integers(len(sig) // 20, len(sig) - len(sig) // 20))), index=sig.index)
        null.append(stats(switch_returns(sh, r_btc, r_alt, idea.rebal, idea.cost_bps).loc[sl_])["sharpe"])
    p = (1 + sum(x >= st["sharpe"] for x in null)) / (n_null + 1)
    ok = st["n_obs"] >= 300 and st["net_return"] > 0 and st["sharpe"] >= st_ref["sharpe"] + MIN_SHARPE_GAIN and p <= alpha
    e = sig.iloc[::idea.rebal].reindex(sig.index).ffill().loc[sl_]
    st.update(p_value=p, alpha=alpha, verdict="PASSE" if ok else "REFUSÉE", null_mean=float(np.mean(null)), n_trades=int((e.diff().abs() > 0).sum()),
              bh_sharpe=st_ref["sharpe"], bh_return=st_ref["net_return"], bh_dd=st_ref["max_dd"], const_dd=0.0, const_return=0.0, const_sharpe=0.0, mean_exposure=float(e.mean()),
              btc_sharpe=stats(r_btc.loc[sl_])["sharpe"], alt_sharpe=stats(r_alt.loc[sl_])["sharpe"])
    _append(dict(idea_id=idea.id, stage=stage, period=f"{period[0]}..{period[1] or 'aujourd hui'}", spec_hash=idea.spec_hash,
                 **{k: (round(v, 6) if isinstance(v, float) else v) for k, v in st.items() if k in COLS}))
    return st


# --------------------------------------------------------------------------- idées « tireur d'élite » (stratégie existante appliquée seulement quand des conditions sont alignées)
MIN_ACTIVE_WEEKS = 25


def weights_to_returns(Wd: pd.DataFrame, R: pd.DataFrame, cost_bps: float, index: pd.Index) -> pd.Series:
    """Poids décidés à la clôture des dates de Wd, tenus jusqu'au rééquilibrage suivant, gagnés à partir du lendemain ; frais sur chaque variation de poids."""
    W = Wd.reindex(index).ffill().fillna(0.0)
    Wl = W.shift(1).fillna(0.0)
    return (Wl * R).sum(axis=1) - Wl.diff().abs().sum(axis=1).fillna(0.0) * cost_bps / 1e4


def run_gate_stage(idea: Idea, panel: dict, stage: str, n_null: int = 1000, batch_size: int = 1, record: bool = True) -> dict:
    if record:
        _guards(idea, stage)
    period = DESIGN if stage == "conception" else FINAL
    c = panel["c"]
    R = c.pct_change()
    S = idea.build(panel).reindex(c.index)
    B = idea.beta_fn(panel).reindex(index=S.index, columns=S.columns) if idea.beta_fn is not None else -S
    dates = S.index[::idea.rebal]
    W = weights_from_scores(S.loc[dates], idea.quantile, B.loc[dates])
    r_u = weights_to_returns(W, R, idea.cost_bps, c.index)                                   # stratégie fantôme sans filtre
    g = idea.gate_fn(panel, S.loc[dates], W, B.loc[dates], r_u).reindex(dates).fillna(False).astype(bool)
    r_g = weights_to_returns(W.mul(g.astype(float), axis=0), R, idea.cost_bps, c.index)
    sl_ = slice(period[0], period[1])
    st, st_u = stats(r_g.loc[sl_]), stats(r_u.loc[sl_])
    in_p = (dates >= pd.Timestamp(period[0])) & (dates <= pd.Timestamp(period[1] or "2100-01-01"))
    n_active, n_weeks = int(g[in_p].sum()), int(in_p.sum())
    null = []
    gv = g.to_numpy()
    for b in range(n_null):
        perm = np.random.default_rng(41 + b).permutation(gv)
        null.append(stats(weights_to_returns(W.mul(perm.astype(float), axis=0), R, idea.cost_bps, c.index).loc[sl_])["sharpe"])
    p = (1 + sum(x >= st["sharpe"] for x in null)) / (n_null + 1)
    alpha = 0.05 / max(1, batch_size)
    ok = (st["n_obs"] >= 300 and n_active >= MIN_ACTIVE_WEEKS and st["sharpe"] >= 0.5 and st["sharpe"] >= st_u["sharpe"] + MIN_SHARPE_GAIN
          and st["net_return"] > 0 and st["max_dd"] >= -0.35 and p <= alpha)
    st.update(p_value=p, alpha=alpha, verdict="PASSE" if ok else "REFUSÉE", null_mean=float(np.mean(null)), n_trades=n_active, n_weeks=n_weeks,
              u_sharpe=st_u["sharpe"], u_return=st_u["net_return"], u_dd=st_u["max_dd"])
    if record:
        _append(dict(idea_id=idea.id, stage=stage, period=f"{period[0]}..{period[1] or 'aujourd hui'}", spec_hash=idea.spec_hash,
                     **{k: (round(v, 6) if isinstance(v, float) else v) for k, v in st.items() if k in COLS}))
    return st
