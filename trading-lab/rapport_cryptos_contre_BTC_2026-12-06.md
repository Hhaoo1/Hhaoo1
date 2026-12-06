# Chaque crypto contre le BTC, de la grande à la petite bougie

31 cryptos contre le BTC · frais supposés 10 pb par montant échangé · seuil de hasard corrigé : 0,05 / 4 = 0.0125

| Échelle | Historique | Candidats | Meilleur (choisi à l'apprentissage) | Sharpe appr. | Sharpe jamais vu | Rendement jamais vu | p (hasard) | Verdict |
|---|---|---|---|---|---|---|---|---|
| 1d | 1079 j | 157 | LTC/BTC · retour(n=10,z=1.5) | 1.95 | 0.78 | +14% | 0.168 | ❌ |
| 4h | 833 j | 363 | LTC/BTC · haut→bas retour(n=90,z=2.5) | 2.31 | 0.90 | +4% | 0.079 | ❌ |
| 1h | 208 j | 385 | COMP/BTC · retour(n=240,z=1.5) | 3.78 | 3.43 | +50% | 0.040 | ❌ |
| 15m | 52 j | 218 | SUI/BTC · retour(n=288,z=2.5) | 8.94 | -1.18 | -1% | 0.426 | ❌ |

## Échelle 1d (2023-12-23 → 2026-12-05, 1079 bougies)

Pourquoi : indiscernable du hasard (p = 0.168 > 0.0125 après correction)

- Candidats avec un Sharpe positif sur la période jamais vue : **62** sur 157 (sur des données mélangées : **72** en moyenne, donc c'est ce que le hasard donne).
- Avant frais, 78 sont positifs : les frais mangent peu du gain.

5 meilleurs à l'apprentissage (information, ne sert pas à choisir) :

| Crypto/BTC | Règle | Appr. | Jamais vu |
|---|---|---|---|
| LTC/BTC | retour(n=10,z=1.5) | 1.95 | 0.78 |
| JUP/BTC | retour(n=10,z=1.5) | 1.77 | -0.53 |
| TRX/BTC | retour(n=90,z=1.5) | 1.53 | -0.83 |
| INJ/BTC | retour(n=30,z=2.5) | 1.43 | -0.65 |
| LTC/BTC | retour(n=90,z=1.5) | 1.27 | 1.28 |

## Échelle 4h (2024-08-25 → 2026-12-05, 4998 bougies)

Pourquoi : indiscernable du hasard (p = 0.079 > 0.0125 après correction)

- Candidats avec un Sharpe positif sur la période jamais vue : **129** sur 363 (sur des données mélangées : **134** en moyenne, donc c'est ce que le hasard donne).
- Avant frais, 206 sont positifs : les frais mangent une grande part du gain.

5 meilleurs à l'apprentissage (information, ne sert pas à choisir) :

| Crypto/BTC | Règle | Appr. | Jamais vu |
|---|---|---|---|
| LTC/BTC | haut→bas retour(n=90,z=2.5) | 2.31 | 0.90 |
| LTC/BTC | haut→bas retour(n=90,z=1.5) | 1.51 | -0.39 |
| APT/BTC | haut→bas retour(n=90,z=2.5) | 1.48 | 0.45 |
| DOGE/BTC | tendance(n=90) | 1.45 | -2.05 |
| BCH/BTC | retour(n=90,z=2.5) | 1.39 | -1.06 |

## Échelle 1h (2026-05-11 → 2026-12-06, 4998 bougies)

Pourquoi : historique trop court pour juger (208 jours < 300) ; indiscernable du hasard (p = 0.040 > 0.0125 après correction)

- Candidats avec un Sharpe positif sur la période jamais vue : **128** sur 385 (sur des données mélangées : **85** en moyenne, donc c'est ce que le hasard donne).
- Avant frais, 236 sont positifs : les frais mangent une grande part du gain.

5 meilleurs à l'apprentissage (information, ne sert pas à choisir) :

| Crypto/BTC | Règle | Appr. | Jamais vu |
|---|---|---|---|
| COMP/BTC | retour(n=240,z=1.5) | 3.78 | 3.43 |
| kPEPE/BTC | haut→bas retour(n=240,z=1.5) | 3.08 | -2.08 |
| APT/BTC | retour(n=72,z=2.5) | 2.97 | 1.31 |
| APE/BTC | haut→bas retour(n=72,z=2.5) | 2.56 | 1.28 |
| COMP/BTC | retour(n=24,z=2.5) | 2.46 | 0.23 |

## Échelle 15m (2026-10-15 → 2026-12-06, 4998 bougies)

Pourquoi : historique trop court pour juger (52 jours < 300) ; Sharpe jamais vu -1.18 < 0.5 ; rendement net jamais vu <= 0 ; indiscernable du hasard (p = 0.426 > 0.0125 après correction)

- Candidats avec un Sharpe positif sur la période jamais vue : **53** sur 218 (sur des données mélangées : **44** en moyenne, donc c'est ce que le hasard donne).
- Avant frais, 128 sont positifs : les frais mangent une grande part du gain.

5 meilleurs à l'apprentissage (information, ne sert pas à choisir) :

| Crypto/BTC | Règle | Appr. | Jamais vu |
|---|---|---|---|
| SUI/BTC | retour(n=288,z=2.5) | 8.94 | -1.18 |
| SUI/BTC | retour(n=960,z=1.5) | 8.64 | -3.82 |
| ADA/BTC | retour(n=288,z=2.5) | 6.78 | 2.27 |
| DOGE/BTC | retour(n=288,z=2.5) | 6.40 | 0.44 |
| AVAX/BTC | retour(n=960,z=1.5) | 5.69 | -4.03 |

Ceci n'est pas un conseil financier.


## Contrôle supplémentaire sur l'échelle de 1 heure (règle `retour(n=240, z=1.5)` appliquée à TOUTES les paires)

| Frais | Panier des 31 paires, apprentissage | Panier, jamais vu | Paires positives (jamais vu) |
|---|---|---|---|
| 10 pb | Sharpe -0,48 | 0,24 (+1 %) | 14 sur 31 |
| 20 pb | -2,01 | -0,93 (-3 %) | 8 sur 31 |
| 40 pb | -5,06 | -3,25 (-9 %) | 4 sur 31 |

Sans COMP, le panier des 30 autres paires a un Sharpe de -0,24 sur la période jamais vue. Le bon résultat de COMP/BTC (Sharpe 3,4) est donc un cas isolé, pas un effet général : c'est ce que donne le choix du meilleur parmi 385 candidats.
