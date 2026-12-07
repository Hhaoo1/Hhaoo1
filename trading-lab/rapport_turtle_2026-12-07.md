# TURTLE-01 : la règle de tendance, long ET short, sur l'historique

Règle gelée : signals/carte_turtlehist.md.

| Étape | Période | Sharpe | Rendement | Pire baisse | Trades | Hasard (méd.) | p | Verdict |
|---|---|---|---|---|---|---|---|---|
| conception | 2019-01-01 → 2023-12-31 | 1.28 | +1295% | -57% | 187 | 1.15 | 0.115 | **REFUSÉE** |

## conception : mois haussiers contre mois baissiers du panier (descriptif)

- Mois où le panier monte : 34 mois, bot en moyenne +13.7% par mois
- Mois où le panier baisse ou stagne : 25 mois, bot en moyenne -3.8% par mois

| Année | Bot | Panier acheter-garder (mensuel égal-pondéré cumulé) |
|---|---|---|
| 2019 | +39% | +121% |
| 2020 | +13% | +212% |
| 2021 | +597% | +2034% |
| 2022 | -1% | -71% |
| 2023 | +28% | +181% |
## Lecture
- Refusée sur deux critères : pire baisse −57 % (seuil −35 %) et p = 0,115 (seuil 0,05) : choisir le sens (long/short) au hasard donnait un Sharpe médian de 1,15, presque autant que la règle (1,28). La direction n'est donc pas démontrée meilleure que le hasard.
- Examen final non lancé (règle). Essai n°31.
- Le panier annuel est un indicateur approximatif (moyenne mensuelle égal-pondérée, cryptos survivantes) ; il n'est pas un vrai « acheter et garder ».
- Hors verdict : mois haussiers +13,7 %/mois en moyenne, mois baissiers/stagnants −3,8 %/mois.
