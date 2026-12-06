# Idée « taille de position » testée avec la procédure

## DOMROT-01 · Rotation BTC <-> altcoins selon la force relative à 30 jours

- Hypothèse : Si BTC a battu le panier équipondéré des autres cryptos sur 30 jours, détenir BTC la semaine suivante ; sinon détenir le panier d'altcoins.
- Mécanisme : Cycles de « saison des altcoins » : le capital se déplace par vagues et la force relative persiste (sous-réaction de la rotation). Aucun mécanisme prouvé.
- Règle (gelée avant le test) : Signal à la clôture t : rendement 30 j de BTC > moyenne des rendements 30 j des autres cryptos mesurables ? alors 100 % BTC, sinon 100 % panier équipondéré des autres (rééquilibré chaque jour, sans frais) ; décidé tous les 7 jours, appliqué au rendement du lendemain ; frais 10 pb par unité achetée et par unité vendue ; une seule fenêtre (30). Référence : 50 % BTC / 50 % panier. Critères : Sharpe >= référence + 0,2 ; net > 0 ; p <= 0,05 / 6 contre le signal décalé dans le temps ; >= 300 jours.

| Étape | Période | Géré : Sharpe | rendement | pire baisse | Acheter-garder : Sharpe | rendement | pire baisse | Exposition moyenne | Réf. à exposition égale : pire baisse | rendement | Hasard (Sharpe) | p | Verdict |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Conception | 2019-01 → 2023-12 | 1.49 | +7457% | -78% | 1.21 | +1995% | -80% | 51% | 0% | +0% | 1.09 | 0.020 | **REFUSÉE** |
| Examen final | — | — | — | — | — | — | — | — | — | — | — | — | non lancé |

Limites : Biais de survie : le panier d'altcoins ne contient que des cryptos encore actives et appartient à une période où elles sont apparues une à une (14 cryptos mesurables mi-2019) : il est FORTEMENT flatté, donc un résultat favorable aux altcoins serait suspect. Le rééquilibrage quotidien du panier n'a pas de frais (comme la référence). Peu d'épisodes indépendants (~3 cycles).

Registre : 18 essais dans `signals/ledger.csv`.

Ceci n'est pas un conseil financier.

## Lecture (ajoutée après le test ; les colonnes « Acheter-garder » = référence 50 % BTC / 50 % panier d'altcoins ; la colonne « Réf. à exposition égale » ne s'applique pas à une commutation et affiche 0)
- Conception 2019-2023 : commutation Sharpe 1,49 (+7457 %, pire baisse −78 %) ; BTC seul 1,06 (+1014 %) ; panier d'altcoins seul 1,22 (+2690 %, −84 %) ; référence 50/50 1,21 (+1995 %, −80 %).
- Critères : gain de Sharpe sur la référence +0,28 (≥ 0,2 : **atteint**) ; rendement net > 0 : atteint ; **p = 0,020 contre un seuil de 0,0083 : manqué** → REFUSÉE. Examen final non lancé.
- La pire baisse reste −78 % (aucune protection : c'est de la rotation, pas de la gestion du risque). Le panier d'altcoins est favorisé par le biais de survie ; le rendement de +7457 % n'est pas une promesse.
