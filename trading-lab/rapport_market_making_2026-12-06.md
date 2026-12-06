# Market making sur Hyperliquid : MESURE (aucun ordre passé)

Modèle : ordre au meilleur prix des deux côtés, retard de vue 300 ms, frais maker supposé 1.5 pb (à vérifier), frais taker 4.5 pb. Gains en pb du prix **par exécution**, après frais maker. « mid » = on se défait du stock au prix du milieu (optimiste) ; « taker » = on s'en défait en traversant l'écart et en payant les frais taker.

## BTC : 0.4 h enregistrées, 35,092 transactions, écart médian 0.21 pb (sens vérifié : `A` = vente agressive)

| File d'attente | Exéc./heure | Écart encaissé | mid 1 s | mid 10 s | mid 60 s | taker 10 s | taker 60 s |
|---|---|---|---|---|---|---|---|
| derrière | 39890 | -2.01 | -4.54 | -5.42 | -3.01 | -10.19 | -7.76 |
| devant | 66473 | -1.22 | -3.46 | -3.98 | -2.55 | -8.74 | -7.29 |
| milieu | 41859 | -1.92 | -4.43 | -5.27 | -3.02 | -10.04 | -7.76 |

## ETH : 0.4 h enregistrées, 7,979 transactions, écart médian 0.70 pb (sens vérifié : `A` = vente agressive)

| File d'attente | Exéc./heure | Écart encaissé | mid 1 s | mid 10 s | mid 60 s | taker 10 s | taker 60 s |
|---|---|---|---|---|---|---|---|
| derrière | 7490 | -1.41 | -4.02 | -4.07 | -1.27 | -9.02 | -6.17 |
| devant | 16941 | -0.53 | -2.79 | -2.80 | -0.95 | -7.74 | -5.84 |
| milieu | 8271 | -1.28 | -3.87 | -3.88 | -1.17 | -8.83 | -6.07 |

## SOL : 0.4 h enregistrées, 4,663 transactions, écart médian 0.16 pb (sens vérifié : `A` = vente agressive)

| File d'attente | Exéc./heure | Écart encaissé | mid 1 s | mid 10 s | mid 60 s | taker 10 s | taker 60 s |
|---|---|---|---|---|---|---|---|
| derrière | 5874 | -1.81 | -4.32 | -3.06 | -3.99 | -7.85 | -8.72 |
| devant | 9244 | -1.20 | -3.56 | -2.81 | -3.11 | -7.59 | -7.84 |
| milieu | 6291 | -1.71 | -4.21 | -3.04 | -4.07 | -7.83 | -8.80 |

## DOGE : 0.4 h enregistrées, 791 transactions, écart médian 1.65 pb (sens vérifié : `A` = vente agressive)

| File d'attente | Exéc./heure | Écart encaissé | mid 1 s | mid 10 s | mid 60 s | taker 10 s | taker 60 s |
|---|---|---|---|---|---|---|---|
| derrière | 951 | -1.40 | -4.60 | -4.63 | -6.57 | -10.04 | -11.92 |
| devant | 1294 | -0.97 | -4.17 | -4.11 | -5.60 | -9.49 | -10.88 |
| milieu | 1021 | -1.30 | -4.49 | -4.44 | -6.12 | -9.85 | -11.46 |

## MEME : 0.4 h enregistrées, 422 transactions, écart médian 24.07 pb (sens vérifié : `A` = vente agressive)

| File d'attente | Exéc./heure | Écart encaissé | mid 1 s | mid 10 s | mid 60 s | taker 10 s | taker 60 s |
|---|---|---|---|---|---|---|---|
| derrière | 84 | +2.06 | -3.21 | -6.65 | -14.85 | -23.18 | -31.39 |
| devant | 899 | +9.67 | +6.56 | +6.81 | +5.18 | -9.75 | -11.45 |
| milieu | 158 | +4.39 | -1.17 | -3.98 | -7.61 | -20.51 | -24.17 |

## Sensibilité : gain à 10 s (sortie au mid), position « milieu », pb par exécution

| Crypto | latence 0 ms, frais 1,5 | latence 100 ms, frais 1,5 | latence 300 ms, frais 1,5 | latence 300 ms, frais 0 | latence 300 ms, rebate 0,3 |
|---|---|---|---|---|---|
| BTC | -2.54 | -4.86 | -5.27 | -3.77 | -3.47 |
| ETH | -3.54 | -3.18 | -3.88 | -2.38 | -2.08 |
| SOL | -3.15 | -2.88 | -3.04 | -1.54 | -1.24 |
| DOGE | -1.19 | -3.42 | -4.44 | -2.94 | -2.64 |
| MEME | -0.11 | -4.49 | -3.98 | -2.48 | -2.18 |


Lecture : une valeur positive dans « mid » avec « milieu » ou « derrière » serait un signe encourageant ; « taker » dit ce qui reste si on ne peut pas se défaire du stock gratuitement. Ceci n'est pas un conseil financier.
