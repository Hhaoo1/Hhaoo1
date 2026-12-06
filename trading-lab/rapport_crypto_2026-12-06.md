# Rapport multi-actifs : 12 cryptos

**Verdict : ❌ REFUSÉE**

12 actifs · 3312 jours (2017-11-10 → 2026-12-04) · 24 stratégies · frais 10.0 pb par achat/vente + 10.00 %/an d'emprunt sur les ventes à découvert

Une seule retenue (choisie sur les 60 % premiers jours) : `ts_trend(L=50,long)`

## Résultats

- Apprentissage : Sharpe 1.35 · rendement +1396.3% · pire baisse -46%
- **Jamais vu (40 %)** : Sharpe 0.88 · rendement +127.3% · pire baisse -36%

## Le hasard seul

Sur 40 jeux aux jours mélangés, la même chasse a donné un Sharpe médian de 0.69 et un maximum de 1.70. Probabilité que ce soit du hasard : **0.37**.

## Pourquoi ce verdict

- perte maximale -36% pire que -25%
- indiscernable du hasard (p = 0.37 > 0.05)

## Pour information (ne sert PAS à choisir)

7 stratégies sur 24 ont un Sharpe positif sur la période jamais vue. Les 6 meilleures à l'apprentissage :

| Stratégie | Sharpe apprentissage | Sharpe jamais vu |
|---|---|---|
| `ts_trend(L=50,long)` | 1.35 | 0.88 |
| `ts_trend(L=100,long)` | 1.08 | 0.85 |
| `ts_trend(L=200,long)` | 0.98 | 0.65 |
| `ts_trend(L=50,long/short)` | 0.93 | 0.58 |
| `ts_trend(L=100,long/short)` | 0.55 | 0.61 |
| `ts_trend(L=200,long/short)` | 0.38 | 0.41 |

Même acceptée, une stratégie doit tourner 3 à 6 mois en argent fictif avant toute somme réelle. Ceci n'est pas un conseil financier.
