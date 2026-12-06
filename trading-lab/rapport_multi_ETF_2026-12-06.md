# Rapport multi-actifs : ETF réels

**Verdict : ❌ REFUSÉE**

20 actifs · 4256 jours (2010-01-05 → 2026-12-04) · 24 stratégies · frais 2.0 pb par achat/vente + 0,30 %/an d'emprunt sur les ventes à découvert

Une seule retenue (choisie sur les 60 % premiers jours) : `ts_trend(L=200,long)`

## Résultats

- Apprentissage : Sharpe 0.93 · rendement +57.8% · pire baisse -7%
- **Jamais vu (40 %)** : Sharpe 0.78 · rendement +37.6% · pire baisse -9%

## Le hasard seul

Sur 40 jeux aux jours mélangés, la même chasse a donné un Sharpe médian de 0.76 et un maximum de 1.42. Probabilité que ce soit du hasard : **0.46**.

## Pourquoi ce verdict

- indiscernable du hasard (p = 0.46 > 0.05)

## Pour information (ne sert PAS à choisir)

15 stratégies sur 24 ont un Sharpe positif sur la période jamais vue. Les 6 meilleures à l'apprentissage :

| Stratégie | Sharpe apprentissage | Sharpe jamais vu |
|---|---|---|
| `ts_trend(L=200,long)` | 0.93 | 0.78 |
| `ts_trend(L=100,long)` | 0.88 | 0.82 |
| `ts_trend(L=50,long)` | 0.76 | 0.90 |
| `ts_trend(L=200,long/short)` | 0.40 | 0.17 |
| `pairs(z=2.5,fenêtre=60)` | 0.39 | -0.13 |
| `xs_momentum(L=126,skip=21,rebal=21)` | 0.35 | -0.01 |

Même acceptée, une stratégie doit tourner 3 à 6 mois en argent fictif avant toute somme réelle. Ceci n'est pas un conseil financier.
