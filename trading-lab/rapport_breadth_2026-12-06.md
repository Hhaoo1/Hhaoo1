# Idée « taille de position » testée avec la procédure

## BREADTH-01 · Largeur de marché comme interrupteur sur BTC

- Hypothèse : Quand moins de 40 % des cryptos sont au-dessus de leur moyenne 50 jours, BTC est plus risqué ; rester en liquidités ces semaines-là améliore le rapport rendement/risque.
- Mécanisme : La participation étroite précède les retournements (idée classique sur actions) ; un marché porté par quelques actifs est fragile. TREND-01 (tendance de BTC+ETH) a échoué : on teste ici l'information de largeur, mais les deux se déclenchent dans les mêmes krachs.
- Règle (gelée avant le test) : Largeur = part des cryptos mesurables (>= 50 jours d'historique) avec clôture > moyenne 50 j ; exposition BTC = 1 si largeur >= 40 % ET >= 10 cryptos mesurables, sinon 0 (liquidités) ; mise à jour tous les 7 jours ; appliquée au rendement du lendemain ; frais 10 pb ; seuil 40 % fixé avant, aucune variante. Critères : Sharpe géré >= Sharpe BTC acheter-garder + 0,2 ; baisse maximale <= 0,8 x celle de la référence à exposition égale ; rendement net > 0 ; p <= 0,05 / 6 ; >= 300 jours.

| Étape | Période | Géré : Sharpe | rendement | pire baisse | Acheter-garder : Sharpe | rendement | pire baisse | Exposition moyenne | Réf. à exposition égale : pire baisse | rendement | Hasard (Sharpe) | p | Verdict |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Conception | 2019-01 → 2023-12 | 1.27 | +1009% | -55% | 1.06 | +1014% | -77% | 50% | -49% | +355% | 0.70 | 0.050 | **REFUSÉE** |
| Examen final | — | — | — | — | — | — | — | — | — | — | — | — | non lancé |

Limites : Corrélée à TREND-01 (refusée) ; biais de survie : le panier ne contient que des cryptos encore actives, la largeur historique est donc gonflée. Peu d'épisodes indépendants (~3 cycles). Le minimum de 10 cryptos a été ajouté pour les premières années (14 mesurables mi-2019) ; décision prise avant le test.

Registre : 15 essais dans `signals/ledger.csv`.

Ceci n'est pas un conseil financier.
