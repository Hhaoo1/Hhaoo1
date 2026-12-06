# Flux d'ordres par bougie (delta acheteurs/vendeurs) : footprint allégé

20 cryptos Binance (comptant) · panier à poids égaux · frais supposés 10 pb par montant échangé · seuil de hasard corrigé : 0,05 / 4 = 0.0125

Limite : le delta est connu par BOUGIE, pas par niveau de prix : ni point de contrôle, ni déséquilibres par niveau.

| Échelle | Historique | Règles | Choisie à l'apprentissage | Sharpe appr. | Sharpe jamais vu (net) | avant frais | Acheter-garder | Rendement jamais vu | p (hasard) | Verdict |
|---|---|---|---|---|---|---|---|---|---|---|
| 1d | 1284 j | 11 | contrer(n=14) | 0.18 | -1.00 | -0.89 | -0.83 | -50% | 0.628 | ❌ |
| 4h | 1284 j | 11 | contrer(n=42) | 0.29 | -1.21 | -0.75 | -0.85 | -51% | 0.496 | ❌ |
| 1h | 1284 j | 11 | contrer(n=168) | 0.23 | -1.47 | -0.64 | -0.80 | -54% | 0.413 | ❌ |
| 15m | 553 j | 11 | suivre(n=192) | -2.40 | -3.03 | 1.30 | -0.59 | -38% | 0.017 | ❌ |

## Échelle 1d (2023-06-01 → 2026-12-05, 1284 bougies)

Pourquoi : Sharpe jamais vu -1.00 < 0.5 ; rendement net jamais vu <= 0 ; perte maximale -63% trop forte ; indiscernable du hasard (p = 0.628 > 0.0125 après correction)

- Règles à Sharpe positif sur la période jamais vue : 6 sur 11 (net) ; 6 avant frais.

Toutes les règles (information ; le choix s'est fait sur la colonne « appr. » seule) :

| Règle | Appr. | Jamais vu | Jamais vu avant frais | Trades |
|---|---|---|---|---|
| contrer(n=14) | 0.18 | -1.00 | -0.89 | 554 |
| contrer(n=7) | 0.16 | -0.62 | -0.41 | 1089 |
| absorption(z=1.5) | 0.16 | -0.72 | -0.31 | 916 |
| divergence(n=7) | -0.16 | -1.16 | -0.71 | 2489 |
| contrer(n=3) | -0.31 | -1.15 | -0.72 | 2126 |
| suivre(n=14) | -0.34 | 0.77 | 0.89 | 554 |
| suivre(n=3) | -0.39 | 0.30 | 0.72 | 2126 |
| suivre(n=7) | -0.48 | 0.20 | 0.41 | 1089 |
| absorption(z=2.5) | -0.54 | 0.24 | 0.47 | 199 |
| divergence(n=14) | -1.17 | 0.05 | 0.32 | 1690 |
| divergence(n=3) | -1.29 | 0.06 | 0.69 | 3805 |

Sharpe jamais vu de la règle choisie, crypto par crypto (information, pas un choix) : BTC -0.2, ETH -0.0, SOL 1.1, XRP -1.2, DOGE -1.0, ADA -1.0, AVAX -0.6, LINK 0.4, LTC -0.8, BNB -1.3, TRX -0.8, DOT -0.6, NEAR -1.4, ATOM -1.5, UNI 0.3, AAVE -1.1, ARB 0.3, OP -0.0, APT -0.9, SUI -0.8

## Échelle 4h (2023-06-01 → 2026-12-06, 7706 bougies)

Pourquoi : Sharpe jamais vu -1.21 < 0.5 ; rendement net jamais vu <= 0 ; perte maximale -65% trop forte ; indiscernable du hasard (p = 0.496 > 0.0125 après correction)

- Règles à Sharpe positif sur la période jamais vue : 1 sur 11 (net) ; 5 avant frais.

Toutes les règles (information ; le choix s'est fait sur la colonne « appr. » seule) :

| Règle | Appr. | Jamais vu | Jamais vu avant frais | Trades |
|---|---|---|---|---|
| contrer(n=42) | 0.29 | -1.21 | -0.75 | 2667 |
| contrer(n=18) | -0.33 | -1.19 | -0.21 | 5478 |
| absorption(z=2.5) | -0.41 | -1.38 | -0.16 | 1512 |
| suivre(n=42) | -0.91 | 0.30 | 0.75 | 2667 |
| contrer(n=6) | -1.00 | -2.97 | -0.78 | 12269 |
| suivre(n=18) | -1.02 | -0.77 | 0.21 | 5478 |
| divergence(n=42) | -1.68 | -1.58 | -0.49 | 8219 |
| absorption(z=1.5) | -2.15 | -3.68 | -0.97 | 8042 |
| suivre(n=6) | -2.20 | -1.41 | 0.78 | 12269 |
| divergence(n=18) | -2.72 | -0.59 | 1.12 | 13554 |
| divergence(n=6) | -2.90 | -2.30 | 0.90 | 22991 |

Sharpe jamais vu de la règle choisie, crypto par crypto (information, pas un choix) : BTC -0.6, ETH 0.1, SOL -0.9, XRP -0.7, DOGE -1.4, ADA -1.2, AVAX 0.1, LINK 0.2, LTC -0.2, BNB -0.2, TRX -1.5, DOT -0.2, NEAR -0.9, ATOM -0.8, UNI -0.7, AAVE -1.3, ARB 0.7, OP -1.1, APT -0.4, SUI -1.0

## Échelle 1h (2023-06-01 → 2026-12-06, 30827 bougies)

Pourquoi : Sharpe jamais vu -1.47 < 0.5 ; rendement net jamais vu <= 0 ; perte maximale -67% trop forte ; indiscernable du hasard (p = 0.413 > 0.0125 après correction)

- Règles à Sharpe positif sur la période jamais vue : 0 sur 11 (net) ; 5 avant frais.

Toutes les règles (information ; le choix s'est fait sur la colonne « appr. » seule) :

| Règle | Appr. | Jamais vu | Jamais vu avant frais | Trades |
|---|---|---|---|---|
| contrer(n=168) | 0.23 | -1.47 | -0.64 | 4566 |
| suivre(n=168) | -1.26 | -0.19 | 0.64 | 4566 |
| contrer(n=48) | -1.43 | -3.07 | -0.82 | 13290 |
| suivre(n=48) | -1.81 | -1.43 | 0.82 | 13290 |
| divergence(n=168) | -2.61 | -2.65 | -0.59 | 16842 |
| contrer(n=12) | -3.84 | -5.98 | -0.07 | 35369 |
| absorption(z=2.5) | -3.94 | -4.65 | 0.15 | 4688 |
| divergence(n=48) | -5.13 | -4.91 | -0.24 | 35457 |
| suivre(n=12) | -5.81 | -5.84 | 0.07 | 35369 |
| absorption(z=1.5) | -7.98 | -11.65 | -0.86 | 31199 |
| divergence(n=12) | -8.91 | -9.62 | 0.22 | 71772 |

Sharpe jamais vu de la règle choisie, crypto par crypto (information, pas un choix) : BTC -1.1, ETH -0.8, SOL -0.2, XRP -0.7, DOGE -1.2, ADA -1.6, AVAX -0.3, LINK 0.2, LTC -0.6, BNB -0.5, TRX -2.1, DOT 0.0, NEAR -0.8, ATOM 0.2, UNI -1.0, AAVE -1.3, ARB 0.0, OP -1.6, APT 0.3, SUI -0.9

## Échelle 15m (2025-06-01 → 2026-12-06, 53135 bougies)

Pourquoi : Sharpe d'apprentissage <= 0 ; Sharpe jamais vu -3.03 < 0.5 ; rendement net jamais vu <= 0 ; perte maximale -40% trop forte ; indiscernable du hasard (p = 0.017 > 0.0125 après correction)

- Règles à Sharpe positif sur la période jamais vue : 0 sur 11 (net) ; 5 avant frais.

Toutes les règles (information ; le choix s'est fait sur la colonne « appr. » seule) :

| Règle | Appr. | Jamais vu | Jamais vu avant frais | Trades |
|---|---|---|---|---|
| suivre(n=192) | -2.40 | -3.03 | 1.30 | 9984 |
| contrer(n=192) | -3.83 | -5.61 | -1.30 | 9984 |
| suivre(n=64) | -7.27 | -8.66 | 0.26 | 22003 |
| contrer(n=64) | -7.66 | -9.18 | -0.26 | 22003 |
| divergence(n=192) | -7.97 | -10.83 | -0.43 | 29467 |
| divergence(n=64) | -14.66 | -18.52 | 1.28 | 53785 |
| absorption(z=2.5) | -14.99 | -16.94 | -2.22 | 5388 |
| contrer(n=16) | -15.60 | -19.41 | 0.80 | 52670 |
| suivre(n=16) | -16.69 | -20.99 | -0.80 | 52670 |
| divergence(n=16) | -34.51 | -39.38 | 0.01 | 113697 |
| absorption(z=1.5) | -41.09 | -47.01 | -0.50 | 54703 |

Sharpe jamais vu de la règle choisie, crypto par crypto (information, pas un choix) : BTC -2.8, ETH -0.6, SOL -2.7, XRP 0.0, DOGE 1.4, ADA -1.5, AVAX -2.8, LINK -1.5, LTC 1.2, BNB -2.8, TRX -1.3, DOT -2.4, NEAR -1.1, ATOM -0.2, UNI 1.3, AAVE -0.1, ARB -1.2, OP -0.6, APT -3.4, SUI -0.1

Ceci n'est pas un conseil financier.
