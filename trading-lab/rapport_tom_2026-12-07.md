# TOM-01 : effet « tournant du mois » sur SPY (2026-12-07)

Règle gelée avant le passage (commit 83da98a) : SPY détenu la dernière séance du mois et les 3 premières du suivant, espèces sinon, 2 pb par côté.

| Étape | Période | Sharpe | Rendement | Pire baisse | p (hasard) | Verdict |
|---|---|---|---|---|---|---|
| conception | 1993-02-01..2009-12-31 | 0.50 | +71% | -19% | 0.054 | **REFUSÉE** |

Seuil p ≤ 0,05 manqué de peu (0,054). L'examen final n'a PAS été lancé (règle : seulement si la conception passe). Aucun réglage a posteriori : un autre calendrier serait une nouvelle idée.
Limite : SPY déjà utilisé avant, l'examen final n'aurait pas été vierge.
