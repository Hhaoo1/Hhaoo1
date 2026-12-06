# Rapport portage (comptant + perpétuel vendeur) : Hyperliquid + Yahoo

10 actifs · 1264 jours (2023-06-20 → 2026-12-04)

Frais : 10 pb comptant + 6 pb perpétuel à chaque entrée/sortie ; marge 25% ; rééquilibrage 1 %/an.

## Résultats (rendement annuel sur le capital engagé, marge comprise)

| Règle | Apprentissage | Jamais vu (40 %) | Pire baisse | Pire jour |
|---|---|---|---|---|
| BTC+ETH toujours en position | +13.9% | +5.0% | -0.6% | -0.32% |
| 10 actifs toujours en position | +10.9% | +2.9% | -3.1% | -0.31% |
| BTC+ETH si financement 7j > 5 %/an | +12.6% | +1.9% | -1.0% | -0.32% |
| BTC+ETH si financement 7j > 10 %/an | +10.8% | +0.5% | -0.8% | -0.38% |
| 10 actifs si financement 7j > 10 %/an | +10.4% | +0.9% | -0.7% | -0.28% |

## Données de contexte

- Financement moyen annualisé BTC/ETH sur toute la période : 14.0% ; sur les 12 derniers mois : 5.9%
- Écart-type quotidien comptant−perpétuel (risque de base) BTC : 0.09%
- Plus forte hausse en 30 jours (risque de liquidation de la jambe vendeuse) : {'BTC': 61.0, 'ETH': 70.0, 'SOL': 180.0, 'BNB': 95.0, 'LTC': 108.0, 'DOGE': 242.0, 'AVAX': 152.0, 'ATOM': 154.0, 'XRP': 442.0, 'LINK': 146.0}

## À lire avant d'y croire

- Le Sharpe très élevé est trompeur : il ne contient pas les risques qui n'ont pas eu lieu dans l'échantillon (panne ou faillite de la plateforme, liquidation, taux de financement négatif durable).
- Avec une marge de 25 %, une hausse de +20 % en quelques jours aurait liquidé la jambe vendeuse (BTC a fait +61 % en 30 jours). Une marge de 100 % divise le rendement par ~1,6.
- Ceci n'est pas un conseil financier ni fiscal.
