# Rapport multi-actifs : Hyperliquid (contrats perpétuels)

**Verdict : ❌ REFUSÉE**

14 actifs · 1254 jours (2023-07-01 → 2026-12-05) · 32 stratégies · frais 6.0 pb par achat/vente + 0.00 %/an d'emprunt sur les ventes à découvert

Une seule retenue (choisie sur les 60 % premiers jours) : `xs_reversal(L=2,rebal=5)`

## Résultats

- Apprentissage : Sharpe 1.63 · rendement +56.4% · pire baisse -12%
- **Jamais vu (40 %)** : Sharpe -0.73 · rendement -16.8% · pire baisse -33%

## Le hasard seul

Sur 40 jeux aux jours mélangés, la même chasse a donné un Sharpe médian de -0.22 et un maximum de 1.32. Probabilité que ce soit du hasard : **0.78**.

## Pourquoi ce verdict

- Sharpe hors échantillon -0.73 < 0.5
- rendement net hors échantillon <= 0 (après frais)
- perte maximale -33% pire que -25%
- indiscernable du hasard (p = 0.78 > 0.05)

## D'où vient le gain (période jamais vue)

- Prix et frais seuls : -18.4% (somme des rendements quotidiens)
- Financement touché ou payé : +1.9%

## Pour information (ne sert PAS à choisir)

17 stratégies sur 32 ont un Sharpe positif sur la période jamais vue. Les 6 meilleures à l'apprentissage :

| Stratégie | Sharpe apprentissage | Sharpe jamais vu |
|---|---|---|
| `xs_reversal(L=2,rebal=5)` | 1.63 | -0.73 |
| `xs_reversal(L=1,rebal=5)` | 1.33 | -0.44 |
| `xs_momentum(L=252,skip=21,rebal=21)` | 0.87 | 0.64 |
| `xs_momentum(L=252,skip=21,rebal=5)` | 0.76 | 0.30 |
| `xs_momentum(L=63,skip=21,rebal=5)` | 0.54 | -1.00 |
| `pairs(z=2.0,fenêtre=120)` | 0.34 | 1.03 |

Même acceptée, une stratégie doit tourner 3 à 6 mois en argent fictif avant toute somme réelle. Ceci n'est pas un conseil financier.
