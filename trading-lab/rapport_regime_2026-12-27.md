# REGIME-01 : bot par régime (conception 2020-10-01 → 2023-12-31)

Carte gelée avant calcul : `signals/carte_regime.md`. Registre : essai 41. Examen final NON lancé (la conception est refusée).

| | Sharpe | Rendement net | Pire baisse |
|---|---|---|---|
| **REGIME-01 (bascule)** | **0,04** | **−12,0 %** | **−57,2 %** |
| (a) toujours momentum (XMOM-01) | 1,50 | +312,4 % | −19,2 % |
| (b) toujours retour à la moyenne (REV7-01) | −0,60 | −61,2 % | −77,0 % |
| (c) 50/50 permanent | 0,81 | +54,4 % | −23,3 % |
| (d) 50/50 sauf crise | 0,58 | +28,2 % | −22,5 % |

- Hasard (étiquettes de régime décalées) : Sharpe moyen 0,33 ; p = 0,719 (seuil 0,05). La bascule fait moins bien que des étiquettes aléatoires.
- Seuil exigé : meilleure technique simple + 0,2 = 1,70. Atteint : 0,04.
- Temps passé : tendance 46 %, oscillation 47 %, crise 7 %.
- Momentum quand le régime dit « tendance » : Sharpe 1,46 (contre 1,50 sans régime) → le régime n'améliore pas le momentum.
- Retour à la moyenne quand le régime dit « oscillation » : Sharpe −1,32 → même dans le régime censé lui convenir, il perd.
- Mettre les jours de crise en espèces dégrade le 50/50 (0,81 → 0,58).
- Information : frais ×2 −29,1 % ; retard d'un jour +9,5 % ; sans AXS −33,3 %.

Lecture : l'idée « choisir la technique selon le régime » n'ajoute rien dans cette définition. Le seul rendement vient du momentum, déjà refusé à l'examen final (XMOM-01, Sharpe −0,19 en 2024→). Aucun réglage a posteriori ; un autre découpage de régimes serait une nouvelle carte.
Ceci n'est pas un conseil financier.
