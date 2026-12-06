"""Agent Portage (cash-and-carry) : acheter le comptant ET vendre le contrat perpétuel du même actif.

Le prix s'annule (on est « neutre »), il reste le financement : si le taux est positif, le vendeur
du perpétuel touche ce que paient les acheteurs. Ce n'est pas une prédiction du marché, c'est un loyer.

Modèle (volontairement prudent) :
  gain du jour = Σ poids × ( rendement comptant − rendement perpétuel + financement )
  frais        = 10 pb comptant + 6 pb perpétuel, à chaque entrée ET chaque sortie ; + 1 %/an de rééquilibrage
  capital      = 1 + 25 % de marge bloquée pour le perpétuel (la marge ne rapporte rien)
Limites : le comptant vient de Yahoo, le perpétuel d'Hyperliquid (écart de base non nul, mesuré plus bas).
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

SPOT_FEE_BPS = 10.0
PERP_FEE_BPS = 6.0
REBALANCE_BPS_YEAR = 100.0
MARGIN = 0.25
PERIODS = 365


@dataclass
class Rule:
    name: str
    coins: list
    min_annual_funding: float | None   # None = toujours en position ; sinon seuil (ex. 0.10 = 10 %/an)
    window: int = 7


def weights(rule: Rule, F: pd.DataFrame) -> pd.DataFrame:
    cols = [c for c in rule.coins if c in F.columns]
    W = pd.DataFrame(0.0, index=F.index, columns=F.columns)
    if rule.min_annual_funding is None:
        W[cols] = 1.0 / len(cols)
        return W
    avg = F[cols].rolling(rule.window).mean() * PERIODS          # connu à la clôture du jour t
    W[cols] = (avg > rule.min_annual_funding).astype(float) / len(cols)
    return W


def pnl(rule: Rule, Rspot: pd.DataFrame, Rperp: pd.DataFrame, F: pd.DataFrame) -> pd.Series:
    """Rendement quotidien net, sur le capital engagé (marge incluse)."""
    W = weights(rule, F)
    Wl = W.shift(1).fillna(0.0)                                   # décidé à la clôture t, gagné le jour t+1
    gross = (Wl * (Rspot - Rperp + F)).sum(axis=1)
    fees = Wl.diff().abs().fillna(Wl.iloc[0].abs()).sum(axis=1) * (SPOT_FEE_BPS + PERP_FEE_BPS) / 1e4
    drag = Wl.sum(axis=1) * REBALANCE_BPS_YEAR / 1e4 / PERIODS
    return (gross - fees - drag) / (1 + MARGIN)


def summary(r: pd.Series) -> dict:
    r = r.dropna()
    eq = (1 + r).cumprod()
    sd = r.std()
    return dict(jours=len(r), rendement_annuel=float(r.mean() * PERIODS), sharpe=float(r.mean() / sd * np.sqrt(PERIODS)) if sd > 0 else 0.0,
                pire_baisse=float((eq / eq.cummax() - 1).min()), pire_jour=float(r.min()),
                total=float(eq.iloc[-1] - 1))


def default_rules(coins: list) -> list[Rule]:
    majors = [c for c in ("BTC", "ETH") if c in coins]
    return [Rule("BTC+ETH toujours en position", majors, None),
            Rule(f"{len(coins)} actifs toujours en position", coins, None),
            Rule("BTC+ETH si financement 7j > 5 %/an", majors, 0.05),
            Rule("BTC+ETH si financement 7j > 10 %/an", majors, 0.10),
            Rule(f"{len(coins)} actifs si financement 7j > 10 %/an", coins, 0.10)]


def run_study(coins=("BTC", "ETH", "SOL", "BNB", "LTC", "DOGE", "AVAX", "ATOM", "XRP", "LINK")) -> str:
    """Télécharge comptant (Yahoo) + perpétuel/financement (Hyperliquid) et renvoie le rapport en texte."""
    import yfinance as yf
    from . import hyperliquid_data as hl
    Rp, F = hl.download(coins=list(coins), log=lambda *_: None)
    px = yf.download([f"{c}-USD" for c in Rp.columns], start=str(Rp.index[0].date()), auto_adjust=True, progress=False)["Close"]
    px.columns = [c.replace("-USD", "") for c in px.columns]
    Rs = px.pct_change().reindex(Rp.index)[Rp.columns]
    ok = Rs.dropna(how="any").index
    Rs, Rp, F = Rs.loc[ok], Rp.loc[ok], F.loc[ok]
    cut = int(len(Rs) * 0.6)
    P = (1 + Rp).cumprod()
    rally = ((P / P.rolling(31).min() - 1).max() * 100).round(0)
    L = ["# Rapport portage (comptant + perpétuel vendeur) : Hyperliquid + Yahoo", "",
         f"{len(Rp.columns)} actifs · {len(Rs)} jours ({Rs.index[0].date()} → {Rs.index[-1].date()})", "",
         f"Frais : {SPOT_FEE_BPS:.0f} pb comptant + {PERP_FEE_BPS:.0f} pb perpétuel à chaque entrée/sortie ; marge {MARGIN:.0%} ; rééquilibrage {REBALANCE_BPS_YEAR/100:.0f} %/an.", "",
         "## Résultats (rendement annuel sur le capital engagé, marge comprise)", "",
         "| Règle | Apprentissage | Jamais vu (40 %) | Pire baisse | Pire jour |", "|---|---|---|---|---|"]
    for ru in default_rules(list(Rp.columns)):
        r = pnl(ru, Rs, Rp, F)
        a, b, c = summary(r.iloc[10:cut]), summary(r.iloc[cut:]), summary(r.iloc[10:])
        L.append(f"| {ru.name} | {a['rendement_annuel']:+.1%} | {b['rendement_annuel']:+.1%} | {c['pire_baisse']:.1%} | {c['pire_jour']:.2%} |")
    L += ["", "## Données de contexte", "",
          f"- Financement moyen annualisé BTC/ETH sur toute la période : {F[['BTC','ETH']].mean().mean()*365:.1%} ; sur les 12 derniers mois : {F[['BTC','ETH']].iloc[-365:].mean().mean()*365:.1%}",
          f"- Écart-type quotidien comptant−perpétuel (risque de base) BTC : {(Rs['BTC']-Rp['BTC']).std():.2%}",
          f"- Plus forte hausse en 30 jours (risque de liquidation de la jambe vendeuse) : {rally.to_dict()}", "",
          "## À lire avant d'y croire", "",
          "- Le Sharpe très élevé est trompeur : il ne contient pas les risques qui n'ont pas eu lieu dans l'échantillon (panne ou faillite de la plateforme, liquidation, taux de financement négatif durable).",
          "- Avec une marge de 25 %, une hausse de +20 % en quelques jours aurait liquidé la jambe vendeuse (BTC a fait +61 % en 30 jours). Une marge de 100 % divise le rendement par ~1,6.",
          "- Ceci n'est pas un conseil financier ni fiscal."]
    return "\n".join(L)
