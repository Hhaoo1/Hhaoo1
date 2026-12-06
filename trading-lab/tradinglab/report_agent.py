"""Agent Rapport : un résumé honnête, en français."""
from __future__ import annotations

from .test_agent import Verdict


def _fmt(m) -> str:
    return (f"Sharpe {m.sharpe:.2f} · rendement {m.total_return:+.1%} · "
            f"pire baisse {m.max_drawdown:.0%} · {m.n_trades} transactions · gagnantes {m.hit_rate:.0%}")


def render(symbol: str, verdict: Verdict, risk_managed=None, paused_days: int = 0, cost_bps_side: float = 2.0) -> str:
    s = verdict.selection
    lines = [
        f"# Rapport du laboratoire : {symbol}", "",
        f"**Verdict : {'✅ ACCEPTÉE pour le test en argent fictif' if verdict.accepted else '❌ REFUSÉE'}**", "",
        f"Stratégies testées : {s.n_candidates} · une seule retenue : `{s.strategy.name}`",
        f"Frais comptés : {cost_bps_side} points de base par côté, à l'entrée et à la sortie.", "",
        "## Résultats", "",
        f"- Apprentissage (60 % des données) : {_fmt(s.train)}",
        f"- **Jamais vu (40 %)** : {_fmt(s.test)}",
    ]
    if risk_managed is not None:
        lines.append(f"- Après gestion du risque (sans levier, coupe-circuit, {paused_days} jours coupés) : {_fmt(risk_managed)}")
    lines += ["", "## Le hasard seul", "",
              f"Sur {len(verdict.null_scores)} jeux de données mélangés (aucune vraie régularité), la même chasse a donné "
              f"un Sharpe médian de {sorted(verdict.null_scores)[len(verdict.null_scores)//2]:.2f} et un maximum de "
              f"{max(verdict.null_scores):.2f}. Probabilité que le résultat soit dû au hasard : **{verdict.p_value:.2f}**.",
              "", "## Pourquoi ce verdict", ""]
    lines += [f"- {r}" for r in verdict.reasons]
    lines += ["", "## Suite obligatoire", "",
              "Même une stratégie acceptée ici n'est PAS prouvée : elle doit d'abord tourner 3 à 6 mois en argent fictif. "
              "Ne mettez que de petites sommes, sans levier, et seulement ce que vous acceptez de perdre. "
              "Ceci n'est pas un conseil financier."]
    return "\n".join(lines)
