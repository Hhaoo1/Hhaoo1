# TURTLE-02 : règle de tendance composée

Règle gelée : signals/carte_turtle2.md.

| Étape | Période | Sharpe | Rendement | Pire baisse | Trades | Hasard (méd.) | p | Verdict |
|---|---|---|---|---|---|---|---|---|
| conception | 2015-06-01 → 2018-12-31 | 1.88 | +76% | -6% | 62 | 1.03 | 0.005 | **PASSE** |
| final | 2024-01-01 → 2026-12-07 | 0.93 | +28% | -9% | 95 | -0.03 | 0.015 | **PASSE** |

## conception : mois haussiers contre mois baissiers du panier (descriptif)

- Mois où le panier monte : 26 mois, bot en moyenne +1.6% par mois
- Mois où le panier baisse ou stagne : 16 mois, bot en moyenne +0.6% par mois

| Année | Bot | Panier acheter-garder (mensuel égal-pondéré cumulé) |
|---|---|---|
| 2015 | +15% | +21% |
| 2016 | +18% | +70% |
| 2017 | +21% | +5711% |
| 2018 | +7% | -79% |

## final : mois haussiers contre mois baissiers du panier (descriptif)

- Mois où le panier monte : 19 mois, bot en moyenne +0.7% par mois
- Mois où le panier baisse ou stagne : 16 mois, bot en moyenne +1.0% par mois

| Année | Bot | Panier acheter-garder (mensuel égal-pondéré cumulé) |
|---|---|---|
| 2024 | +10% | +147% |
| 2025 | -1% | -7% |
| 2026 | +18% | -49% |

- Profit dans les deux sens (conception) : OUI (mois hausse 26 : +1.6% ; mois baisse/stagnation 16 : +0.6%)

- Profit dans les deux sens (final) : OUI (mois hausse 19 : +0.7% ; mois baisse/stagnation 16 : +1.0%)
## Lecture et limites (à lire avant tout enthousiasme)
- Passe les DEUX examens (essais n°32 et 33 du registre) : conception vierge 2015-2018 (Sharpe 1,88, p=0,005) et final 2024-2026 (Sharpe 0,93, p=0,015), et gagne en moyenne dans les mois haussiers ET baissiers du panier sur les deux périodes.
- Les 4 ajouts ont été choisis APRÈS avoir vu l'échec de TURTLE-01 (2019-2023) : le test sur 2015-2018 est vierge, mais le choix des ajouts n'est pas indépendant de ce que j'avais vu.
- Hasard (sens tiré au pile ou face, mêmes arrêts) : Sharpe médian 1,03 en conception : une grande part de l'effet vient de la structure (arrêts, filtre), pas de la prévision de la direction.
- Coûts probablement sous-estimés avant 2018 (glissement 2 pb pour BTC/LTC en 2015-2016 est irréaliste) ; vente à découvert sans coût d'emprunt ; 2 à 3 actifs avant fin 2017 ; cryptos survivantes ; données Yahoo.
- Le final n'est pas vierge (2024+ vue par d'autres idées, 30 derniers jours rejoués).
- Prochaine étape selon la procédure : suivi en direct en argent fictif (avec le même gel). Aucune ouverture d'argent réel : REGLE_DECISION.md (120 jours minimum) reste en vigueur.
