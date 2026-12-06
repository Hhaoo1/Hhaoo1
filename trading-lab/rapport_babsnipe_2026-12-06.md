# BABSNIPE-01 : BAB-01 en « tireur d'élite » — REFUSÉE à la conception

- Hypothèse : BAB-01 rapporte surtout quand l'écart de bêta est grand, que BTC est calme et que la stratégie fonctionne ; en attendant l'alignement on évite les semaines dangereuses ou sans substance.
- Règle : Voir signals/carte_babsnipe.md : poids de BAB-01 appliqués seulement si vent ET soleil ET direction sont vrais ; sinon à plat ; frais 10 pb sur chaque variation ; >= 25 semaines actives ; Sharpe >= 0,5 et >= celui de BAB-01 sans filtre + 0,2 ; p <= 0,05 contre le même nombre de semaines actives tirées au hasard.
- Limites : Données de BAB-01 déjà vues : ce n'est pas un examen vierge ; un succès ne vaut qu'une autorisation de suivi futur. Peu de semaines actives. Mêmes biais que BAB-01 (survie, emprunt non inclus).

| Étape | Semaines actives / total | Tireur : Sharpe | rendement | pire baisse | BAB-01 sans filtre : Sharpe | rendement | pire baisse | Hasard (Sharpe moyen) | p | Verdict |
|---|---|---|---|---|---|---|---|---|---|---|
| Conception 2020-10 → 2023-12 | 24 / 169 | 0.27 | +8% | -21% | 2.06 | +927% | -21% | 0.75 | 0.802 | **REFUSÉE** |
| Examen final 2024 → | — | — | — | — | — | — | — | — | — | non lancé |

## Contrôle complémentaire : même règle sur l'univers large sans biais de survie (descriptif, non inscrit au registre)

| Période | Semaines actives / total | Tireur : Sharpe | rendement | BABWIDE sans filtre : Sharpe | rendement |
|---|---|---|---|---|---|
| 2020-10 → 2023-12 | 23 / 169 | -0.77 | -27% | 0.57 | +59% |
| 2024 → aujourd'hui | 12 / 153 | -0.20 | -5% | -2.04 | -87% |

Registre : 26 lignes dans `signals/ledger.csv`.

Ceci n'est pas un conseil financier.


## Lecture (ajoutée après le verdict)
- **Le tireur tire trop peu et mal** : 24 semaines actives sur 169 (14 %). Sharpe 0,27 contre 2,06 pour BAB-01 sans filtre ; tirer 24 semaines AU HASARD donne en moyenne un Sharpe de 0,75 : le tireur fait **moins bien que le hasard** (p = 0,80 : 80 % des tirages au hasard le battent). Examen final non lancé (la règle l'interdit après un échec).
- **Contrôle sur l'univers large** (descriptif) : le filtre aggrave aussi (Sharpe −0,77 contre 0,57 en conception) et ne sauve rien sur la période récente de BABWIDE (−0,20 contre −2,04, mais 12 semaines actives seulement : un seul point de moins de dégâts, pas un signal).
- **Pourquoi (descriptif, après coup, sans nouvelle règle)** — rendement hebdomadaire moyen de BAB-01 sans filtre, conception :

| Condition | Quand VRAIE | Quand FAUSSE | Part du temps vraie |
|---|---|---|---|
| Vent (écart de bêta grand) | +2,00 % | +1,21 % | 54 % |
| **Soleil (BTC calme)** | **+0,81 %** | **+2,59 %** | 54 % |
| Direction (stratégie en forme) | +2,19 % | +0,49 % | 67 % |
| Les trois ensemble | +0,55 % | +1,81 % | 14 % |

  Le vent et la direction vont dans le sens prévu ; **le soleil va à l'envers de l'hypothèse** : BAB-01 gagnait PLUS quand BTC était agité. Mon raisonnement (« la jambe courte est écrasée en panique ») ne s'est pas vérifié sur ce panier. Je ne retire PAS le soleil pour « réparer » : ce serait choisir une règle en regardant les résultats (BABSNIPE-02 contaminée). Si on veut explorer « vent + direction », ce ne peut être que sur le futur.
