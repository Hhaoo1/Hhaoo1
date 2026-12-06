# Rapport du laboratoire : /tmp/claude-0/s/607846931619/scratchpad/SPY.csv

**Verdict : ❌ REFUSÉE**

Stratégies testées : 52 · une seule retenue : `gap_follow(z=1.0,long)`
Frais comptés : 2.0 points de base par côté, à l'entrée et à la sortie.

## Résultats

- Apprentissage (60 % des données) : Sharpe 0.41 · rendement +8.7% · pire baisse -5% · 117 transactions · gagnantes 61%
- **Jamais vu (40 %)** : Sharpe -0.28 · rendement -7.9% · pire baisse -16% · 86 transactions · gagnantes 56%
- Après gestion du risque (sans levier, coupe-circuit, 0 jours coupés) : Sharpe -0.41 · rendement -8.7% · pire baisse -15% · 86 transactions · gagnantes 56%

## Le hasard seul

Sur 40 jeux de données mélangés (aucune vraie régularité), la même chasse a donné un Sharpe médian de -0.29 et un maximum de 0.65. Probabilité que le résultat soit dû au hasard : **0.49**.

## Pourquoi ce verdict

- Sharpe hors échantillon -0.28 < 0.5
- rendement net hors échantillon <= 0 (après frais)
- indiscernable du hasard (p = 0.49 > 0.05)

## Suite obligatoire

Même une stratégie acceptée ici n'est PAS prouvée : elle doit d'abord tourner 3 à 6 mois en argent fictif. Ne mettez que de petites sommes, sans levier, et seulement ce que vous acceptez de perdre. Ceci n'est pas un conseil financier.
