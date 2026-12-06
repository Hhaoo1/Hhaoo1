"""PORTAGE INVERSÉ (simulation) : ACHETER le contrat perpétuel (Hyperliquid) + VENDRE À DÉCOUVERT le comptant (Binance, marge).

Quand le financement est très NÉGATIF, ce sont les vendeurs du perpétuel qui paient les acheteurs : l'acheteur du perpétuel touche.
Le prix s'annule (neutre), il reste le financement reçu, MOINS : l'intérêt d'emprunt de la crypto vendue à découvert, les frais, et le risque de base.

Gain du jour par crypto en position = Rperp - Rcomptant - F - emprunt/jour      (F > 0 : l'acheteur paie ; F < 0 : l'acheteur touche)
Frais : 10 pb comptant + 6 pb perpétuel à chaque entrée ET chaque sortie.  Capital engagé = 1 + 25 % de marge (comme le portage normal).

LIMITE MAJEURE : le taux d'emprunt réel de Binance est PRIVÉ (il faut un compte), je ne peux pas le lire. Je le suppose et je montre la sensibilité :
  cas de référence 30 %/an ; autres cas 10 %, 60 %, 100 %.  Je ne peux pas non plus vérifier que la crypto est empruntable en quantité.

Règle déclarée à l'avance : une crypto est EN POSITION si son financement moyen des 7 derniers jours (décidé à la clôture, appliqué le lendemain)
est SOUS -X %/an, X dans {50, 100, 200}. Poids égaux entre les cryptos en position, avec un plancher de 3 (au plus 1/3 du capital par crypto).
Jugement : 60 % choix de X / 40 % jamais vu ; le hasard = mêmes positions décalées dans le temps (rotation circulaire par crypto) ;
critères : rendement net > 0, Sharpe >= 0,5, baisse maximale >= -25 %, p <= 0,05.
"""
from __future__ import annotations

import time
from dataclasses import dataclass

import numpy as np
import pandas as pd
import requests

from . import flow_lab, hyperliquid_data as hl

SPOT_FEE_BPS, PERP_FEE_BPS, MARGIN, PERIODS = 10.0, 6.0, 0.25, 365
THRESHOLDS = (0.50, 1.00, 2.00)
WINDOW, MIN_DIVISOR = 7, 3
BORROW_BASE = 0.30
BORROW_CASES = (0.10, 0.30, 0.60, 1.00)


def positions(F: pd.DataFrame, x: float) -> pd.DataFrame:
    on = (F.rolling(WINDOW).mean() * PERIODS < -x).astype(float)       # connu à la clôture du jour t
    n = on.sum(axis=1).clip(lower=MIN_DIVISOR)
    return on.div(n, axis=0)


def pnl(W: pd.DataFrame, Rperp: pd.DataFrame, Rspot: pd.DataFrame, F: pd.DataFrame, borrow: float = BORROW_BASE, parts: bool = False):
    Wl = W.shift(1).fillna(0.0)                                          # décidé à la clôture t, gagné le jour t+1
    basis = (Wl * (Rperp - Rspot)).sum(axis=1)
    fund = (Wl * (-F)).sum(axis=1)
    fees = Wl.diff().abs().fillna(Wl.abs()).sum(axis=1) * (SPOT_FEE_BPS + PERP_FEE_BPS) / 1e4
    loan = Wl.sum(axis=1) * borrow / PERIODS
    net = (basis + fund - fees - loan) / (1 + MARGIN)
    if parts:
        return net, dict(base=basis.sum(), financement=fund.sum(), frais=-fees.sum(), emprunt=-loan.sum(), cap=1 + MARGIN)
    return net


def _sh(r: pd.Series) -> float:
    sd = r.std()
    return float(r.mean() / sd * np.sqrt(PERIODS)) if sd and sd > 0 else 0.0


def spot_returns(coins: list[str], start: str, end: pd.Timestamp) -> pd.DataFrame:
    out = {}
    s_ms = int(pd.Timestamp(start).timestamp() * 1000)
    e_ms = int(end.timestamp() * 1000) + 86400000
    for c in coins:
        sym = c[1:] + "USDT" if c.startswith("k") and c[1:].isupper() else c + "USDT"
        try:
            out[c] = flow_lab._fetch(sym, "1d", s_ms, e_ms).c
        except Exception:
            continue
    return pd.DataFrame(out).pct_change()


def margin_ok(coins: list[str]) -> list[str]:
    info = requests.get("https://data-api.binance.vision/api/v3/exchangeInfo", timeout=60).json()["symbols"]
    ok = {s["symbol"] for s in info if s["status"] == "TRADING" and s.get("isMarginTradingAllowed")}
    return [c for c in coins if (c[1:] if c.startswith("k") and c[1:].isupper() else c) + "USDT" in ok]


@dataclass
class Result:
    n_coins: int
    span: tuple
    days: int
    x_best: float
    train_sharpe: float
    test_sharpe: float
    test_return: float
    test_dd: float
    p_value: float
    table: pd.DataFrame
    sens: pd.DataFrame
    parts: dict
    time_in_pos: float
    worst_up: float
    accepted: bool
    reasons: list


def _rotate(W: pd.DataFrame, rng) -> pd.DataFrame:
    n = len(W)
    return pd.DataFrame({c: np.roll(W[c].to_numpy(), int(rng.integers(n // 10, n - n // 10))) for c in W.columns}, index=W.index)


def evaluate(Rperp, Rspot, F, n_null: int = 200, seed: int = 4, borrow: float = BORROW_BASE) -> Result:
    cut = int(len(Rperp) * 0.6)
    warm = WINDOW + 2
    rows = []
    for x in THRESHOLDS:
        r = pnl(positions(F, x), Rperp, Rspot, F, borrow)
        rows.append((x, _sh(r.iloc[warm:cut]), _sh(r.iloc[cut:]), float((1 + r.iloc[cut:]).prod() - 1)))
    t = pd.DataFrame(rows, columns=["seuil", "sharpe_appr", "sharpe_jamais_vu", "rendement_jamais_vu"])
    best = t.sort_values("sharpe_appr", ascending=False).iloc[0]
    W = positions(F, best.seuil)
    r = pnl(W, Rperp, Rspot, F, borrow)
    test = r.iloc[cut:]
    eq = (1 + test).cumprod()
    dd = float((eq / eq.cummax() - 1).min())
    null = []
    for b in range(n_null):
        Ws = _rotate(W, np.random.default_rng(seed + b))
        null.append(_sh(pnl(Ws, Rperp, Rspot, F, borrow).iloc[cut:]))
    p = (1 + sum(v >= best.sharpe_jamais_vu for v in null)) / (n_null + 1)
    sens = []
    for bc in BORROW_CASES:
        rr = pnl(W, Rperp, Rspot, F, bc)
        sens.append((bc, _sh(rr.iloc[cut:]), float((1 + rr.iloc[cut:]).prod() - 1)))
    _, parts = pnl(W, Rperp, Rspot, F, borrow, parts=True)
    # risque de la jambe vendeuse : plus forte hausse du comptant en 7 jours pendant une position
    up7 = (1 + Rspot).rolling(7).apply(np.prod, raw=True) - 1
    inpos = (W.shift(1).fillna(0) > 0)
    worst_up = float(up7.where(inpos).max().max())
    reasons, accepted = [], True
    if len(test) < 200:
        accepted = False; reasons.append(f"période jamais vue trop courte ({len(test)} jours)")
    if best.sharpe_appr <= 0:
        accepted = False; reasons.append("Sharpe d'apprentissage <= 0")
    if best.sharpe_jamais_vu < 0.5:
        accepted = False; reasons.append(f"Sharpe jamais vu {best.sharpe_jamais_vu:.2f} < 0,5")
    if eq.iloc[-1] - 1 <= 0:
        accepted = False; reasons.append("rendement net jamais vu <= 0")
    if dd < -0.25:
        accepted = False; reasons.append(f"perte maximale {dd:.0%} trop forte")
    if p > 0.05:
        accepted = False; reasons.append(f"indiscernable du hasard (p = {p:.3f})")
    if accepted:
        reasons.append("a passé tous les critères (avec le taux d'emprunt SUPPOSÉ)")
    return Result(Rperp.shape[1], (Rperp.index[0], Rperp.index[-1]), len(Rperp), float(best.seuil), float(best.sharpe_appr),
                  float(best.sharpe_jamais_vu), float(eq.iloc[-1] - 1), dd, p, t,
                  pd.DataFrame(sens, columns=["emprunt_an", "sharpe", "rendement"]), parts,
                  float((W.iloc[cut:].sum(axis=1) > 0).mean()), worst_up, accepted, reasons)


def report(r: Result) -> str:
    L = ["# Portage inversé (simulation) : acheter le perpétuel + vendre le comptant à découvert", "",
         f"{r.n_coins} cryptos présentes sur Hyperliquid ET empruntables sur Binance (marge) · {r.days} jours ({r.span[0].date()} → {r.span[1].date()}) · "
         f"frais {SPOT_FEE_BPS:.0f}+{PERP_FEE_BPS:.0f} pb entrée et sortie · taux d'emprunt SUPPOSÉ {BORROW_BASE:.0%}/an (réel inconnu)", "",
         f"## Verdict : {'✅' if r.accepted else '❌'} " + " ; ".join(r.reasons), "",
         f"Seuil choisi à l'apprentissage : financement 7 j sous -{r.x_best:.0%}/an · Sharpe appr. {r.train_sharpe:.2f} · "
         f"**Sharpe jamais vu {r.test_sharpe:.2f}** · rendement jamais vu {r.test_return:+.1%} · pire baisse {r.test_dd:.1%} · p (hasard) {r.p_value:.3f}", "",
         "| Seuil | Sharpe appr. | Sharpe jamais vu | Rendement jamais vu |", "|---|---|---|---|"]
    L += [f"| -{a.seuil:.0%}/an | {a.sharpe_appr:.2f} | {a.sharpe_jamais_vu:.2f} | {a.rendement_jamais_vu:+.1%} |" for a in r.table.itertuples()]
    p = r.parts
    L += ["", "## D'où vient le gain (somme des jours, avant division par le capital engagé, toute la période)", "",
          f"- Financement reçu : {p['financement']:+.1%} · Écart de prix perpétuel/comptant : {p['base']:+.1%} · Frais : {p['frais']:+.1%} · Intérêt d'emprunt : {p['emprunt']:+.1%}", "",
          f"## Sensibilité au taux d'emprunt (période jamais vue, règle choisie)", "", "| Emprunt | Sharpe | Rendement |", "|---|---|---|"]
    L += [f"| {a.emprunt_an:.0%}/an | {a.sharpe:.2f} | {a.rendement:+.1%} |" for a in r.sens.itertuples()]
    L += ["", "## À lire avant d'y croire", "",
          f"- Temps en position sur la période jamais vue : {r.time_in_pos:.0%} des jours.",
          f"- Plus forte hausse du comptant en 7 jours pendant une position : {r.worst_up:+.0%} (la jambe vendue à découvert perd, avec marge limitée = liquidation possible).",
          "- Taux d'emprunt, disponibilité de la crypto à emprunter et frais réels : NON vérifiés (privés ou supposés).",
          "- Profondeur : sur MEME et BIGTIME, le meilleur prix acheteur Binance ne portait que 28 à 86 $ lors de ma mesure. La simulation ignore la taille et l'impact.",
          "- Deux plateformes = marge sur chacune, et risque que l'une ferme ou gèle les retraits.", "",
          "Ceci n'est pas un conseil financier."]
    return "\n".join(L)


def robustness(Rp, Rs, F, x: float, borrow: float = BORROW_BASE) -> str:
    """Contrôles faits APRÈS le verdict : ils ne changent ni le choix ni le verdict, ils disent si le résultat est fragile."""
    cut = int(len(Rp) * 0.6)
    W = positions(F, x)
    Wl = W.shift(1).fillna(0)
    contrib = (Wl * (Rp - Rs - F - borrow / PERIODS)).iloc[cut:].sum().sort_values(ascending=False)
    top = list(contrib.head(3).index)
    k = [c for c in Rp.columns if c not in top]
    t3 = pnl(positions(F[k], x), Rp[k], Rs[k], F[k], borrow).iloc[cut:]
    lag = pnl(W.shift(1).fillna(0), Rp, Rs, F, borrow).iloc[cut:]
    full = pnl(W, Rp, Rs, F, borrow)
    yr = full.groupby(full.index.year).apply(lambda r: (1 + r).prod() - 1)
    days = (Wl.iloc[cut:] > 0).sum().sort_values(ascending=False).head(4)
    share = contrib.head(3).sum() / contrib.sum() if contrib.sum() > 0 else float("nan")
    return "\n".join(["", "## Robustesse (contrôles faits après le verdict, qui ne le changent pas)", "",
        f"- Trois cryptos font {share:.0%} du gain jamais vu : " + ", ".join(f"{c} {v:+.1%}" for c, v in contrib.head(3).items()) + ".",
        f"- Sans ces trois cryptos : Sharpe jamais vu {_sh(t3):.2f}, rendement {(1 + t3).prod() - 1:+.1%}.",
        f"- Avec un jour de retard à l'exécution : Sharpe {_sh(lag):.2f}, rendement {(1 + lag).prod() - 1:+.1%}.",
        "- Rendement par année (règle choisie) : " + ", ".join(f"{y} {v:+.1%}" for y, v in yr.items()) + ".",
        "- Jours en position (période jamais vue) : " + ", ".join(f"{c} {n}" for c, n in days.items()) + ".",
        "- Biais de sélection : l'univers est « les cryptos liquides AUJOURD'HUI et empruntables aujourd'hui » ; les cryptos disparues ne sont pas dedans."])


def run(n_null: int = 200) -> str:
    coins = hl.liquid_universe(70, "2024-01-01")
    coins = margin_ok(coins)
    Rp, F = hl.download(coins, first_funding_before="2024-01-01", log=lambda *_: None)
    Rs = spot_returns(list(Rp.columns), str(Rp.index[0].date()), Rp.index[-1]).reindex(Rp.index)
    keep = [c for c in Rp.columns if c in Rs.columns and Rs[c].notna().mean() > 0.95]
    Rp, Rs, F = Rp[keep], Rs[keep].fillna(0.0), F[keep]
    r = evaluate(Rp, Rs, F, n_null)
    return report(r) .replace("\nCeci n'est pas un conseil financier.", robustness(Rp, Rs, F, r.x_best) + "\n\nCeci n'est pas un conseil financier.")
