# Idée « saisonnalité » : un seul jour déclaré

## SEASON-01 · Effet lundi sur le bitcoin

- Hypothèse : Le bitcoin rapporte plus le lundi (UTC) que les autres jours.
- Mécanisme / source : Littérature : Caporale & Plastun (2017-2019) trouvent des rendements du lundi plus élevés sur BTC seulement, effet jugé fragile (10 % de signification chez certains auteurs, contesté par d'autres ; pas d'effet sur LTC/XRP/DASH). Mécanisme proposé : afflux de capitaux frais en début de semaine après le week-end à faible volume. Aucun mécanisme prouvé.
- Règle (gelée avant le test) : UN SEUL jour déclaré : lundi UTC. Long BTC de la clôture du dimanche à la clôture du lundi, sinon rien. Frais 10 pb à chaque changement d'exposition. Choix du lundi fixé AVANT le test, d'après la littérature, sans regarder les données.
- Arrêt : Sharpe < 0,5, rendement net <= 0, baisse maximale < -35 % ou p > 0,05 face à 1000 tirages de jours au hasard : abandon ; on n'essaie PAS un autre jour (ce serait un balayage).

| Étape | Période | Sharpe | rendement net | pire baisse | rendement moyen du lundi | des autres jours | Hasard (Sharpe moyen) | p | Verdict |
|---|---|---|---|---|---|---|---|---|---|
| Conception | 2019-01 → 2023-12 | 0.41 | +47% | -50% | +0.434% | +0.157% | 0.07 | 0.209 | **REFUSÉE** |
| Examen final | — | — | — | — | — | — | — | — | non lancé |

Limites : La conception (2019-2023) recouvre une partie de l'échantillon des articles qui ont signalé l'effet : une réussite ici serait partiellement circulaire, d'où l'examen final 2024+. Tout jour unique parmi 7 a une chance sur 7 d'être le meilleur par hasard.

Registre : 9 essais dans `signals/ledger.csv`.

Ceci n'est pas un conseil financier.
