# Idée « taille de position » testée avec la procédure

## TREND-01 · Suivi de tendance BTC+ETH (taille de position)

- Hypothèse : Détenir BTC+ETH seulement quand leur indice est au-dessus de sa moyenne 100 jours réduit la perte maximale sans détruire le rendement.
- Mécanisme : Les tendances crypto durent (marchés baissiers longs, hausses auto-entretenues) : c'est de la gestion du risque, pas de la prédiction fine. VOLMGMT-01 a échoué car la volatilité réagit trop tard ; ici on teste la tendance.
- Règle (gelée avant le test) : Exposition 1 si l'indice du portefeuille > moyenne mobile 100 jours (clôture t), sinon 0 ; mise à jour tous les 7 jours ; appliquée au rendement du lendemain ; frais 10 pb par changement ; une seule fenêtre (100). Critères : Sharpe géré >= Sharpe acheter-garder + 0,2 ; baisse maximale <= 0,8 x celle de la référence à exposition égale ; rendement net > 0 ; p <= 0,05 / 6 (lot 2) ; >= 300 jours.

| Étape | Période | Géré : Sharpe | rendement | pire baisse | Acheter-garder : Sharpe | rendement | pire baisse | Exposition moyenne | Réf. à exposition égale : pire baisse | rendement | Hasard (Sharpe) | p | Verdict |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Conception | 2019-01 → 2023-12 | 1.08 | +846% | -62% | 1.13 | +1469% | -76% | 55% | -52% | +556% | 0.79 | 0.187 | **REFUSÉE** |
| Examen final | — | — | — | — | — | — | — | — | — | — | — | — | non lancé |

Limites : 2019-2023 ne contient qu'environ 3 cycles : peu d'épisodes indépendants, donc statistiquement fragile même en cas de réussite. Un seul épisode de krach bien évité suffit à faire passer le critère de baisse.

Registre : 14 essais dans `signals/ledger.csv`.

Ceci n'est pas un conseil financier.
