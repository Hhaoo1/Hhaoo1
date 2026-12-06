# Nouveau lot d'idées de signaux : procédure appliquée

5 idées déclarées avant le test · classement de ~30 cryptos Binance (comptant), 20 % achetés / 20 % vendus, 7 jours, frais 10 pb · CONCEPTION 2020-10 → 2023-12 · EXAMEN FINAL 2024-01 → aujourd'hui (une fois, seulement si la conception est passée) · seuil de hasard conception : 0,05 / 5 = 0.010

| Idée | Conception : Sharpe | Rendement | Pire baisse | p | Verdict | Examen final |
|---|---|---|---|---|---|---|
| MAXLOT-01 · Effet loterie (MAX) | -0.47 | -57% | -80% | 0.622 | REFUSÉE | — |
| LOWVOL-01 · Faible volatilité | -0.25 | -44% | -77% | 0.473 | REFUSÉE | — |
| VOLSHOCK-01 · Choc de volume | 0.04 | -18% | -60% | 0.279 | REFUSÉE | — |
| ILLIQ-01 · Prime d'illiquidité | 1.89 | +480% | -37% | 0.005 | REFUSÉE | — |
| TAKER-01 · Pression acheteuse agressive | 1.00 | +143% | -34% | 0.010 | PASSE | Sharpe 0.24 · +8% · p = 0.080 → **REFUSÉE** |

## Cartes des idées

### MAXLOT-01 · Effet loterie (MAX)
- Hypothèse : Les cryptos qui ont eu une très forte hausse sur un jour récent sont surévaluées par des acheteurs qui cherchent le gros coup ; les moins « loterie » rapportent plus.
- Mécanisme : Des particuliers surpaient des actifs à rendement extrême possible (préférence pour la loterie). On est payés pour prendre l'autre côté. Documenté sur actions (Bali, Cakici, Whitelaw 2011) et crypto (étude à vérifier).
- Règle : Score = - max des rendements quotidiens sur 30 jours ; long les 20 % les plus hauts, short les 20 % les plus bas ; 7 jours.
- Hasard moyen (Sharpe, conception) : -0.31

### LOWVOL-01 · Faible volatilité
- Hypothèse : Les cryptos peu volatiles ont un meilleur rendement ajusté du risque que les très volatiles.
- Mécanisme : Les investisseurs sans levier surpaient les actifs très volatils pour monter en risque : le très volatil est surévalué.
- Règle : Score = - écart-type des rendements sur 60 jours ; mêmes paniers ; 7 jours.
- Hasard moyen (Sharpe, conception) : -0.30 · limites : Neutre en dollars mais pas en bêta : la jambe courte (très volatile) a un bêta plus fort.

### VOLSHOCK-01 · Choc de volume
- Hypothèse : Un volume brusquement très supérieur à sa normale signale une attention excessive ; ces cryptos sous-performent ensuite.
- Mécanisme : L'attention de détail pousse le prix au-dessus de sa valeur ; la correction suit. Effet d'attention documenté (Barber-Odean, Gervais-Kaniel-Mingelgrin).
- Règle : Score = - log(volume moyen 7 j / volume moyen 90 j) ; mêmes paniers ; 7 jours.
- Hasard moyen (Sharpe, conception) : -0.31 · limites : Direction déclarée d'avance (volume haut = vendre) ; certaines études crypto trouvent l'inverse : l'idée peut échouer dans ce sens.

### ILLIQ-01 · Prime d'illiquidité
- Hypothèse : Les cryptos les moins liquides rapportent plus en compensation de la difficulté à les échanger.
- Mécanisme : Le marché paie ceux qui acceptent de détenir ce qui se vend mal (Amihud 2002).
- Règle : Score = moyenne sur 30 j de |rendement| / volume en dollars ; long les plus illiquides, short les plus liquides ; 7 jours.
- Hasard moyen (Sharpe, conception) : -0.31 · limites : Les cryptos illiquides ont des coûts réels bien plus élevés que 10 pb : le résultat sera optimiste. Capacité minuscule.

### TAKER-01 · Pression acheteuse agressive
- Hypothèse : Les cryptos où les acheteurs frappent plus souvent au marché que les vendeurs continuent à monter sur la semaine suivante.
- Mécanisme : Le flux informé s'étale dans le temps ; on le suit. (Le test précédent sur le delta par bougie était négatif aux heures et aux minutes : ici l'échelle et la forme sont différentes.)
- Règle : Score = moyenne sur 7 j de 2 x (volume acheteur agressif / volume) - 1 ; mêmes paniers ; 7 jours.
- Hasard moyen (Sharpe, conception) : -0.31 · limites : Partiellement contaminée : j'avais regardé le delta par bougie (conclusion : sans signal fiable).

## Registre des essais (ajout seulement)

6 essais enregistrés dans `signals/ledger.csv`.

## À tester ensuite (cartes à remplir avant de coder)

- **BASIS-01** : Prime du perpétuel (premium) comme prédicteur du lendemain — premium horaire déjà enregistré (forward/funding_hourly) : attendre quelques mois
- **LIQCASC-01** : Rebond après une chute brutale avec volume anormal (proxy de liquidations en cascade) — bougies M5 déjà téléchargées 2022-2026 ; règle à déclarer
- **VOLMGMT-01** : Exposition à BTC/ETH réduite quand la volatilité prévue monte (gestion par la volatilité) — prix seulement ; c'est de la taille de position, pas un avantage de direction
- **OI-01** : Variation de l'intérêt ouvert avec le prix — historique d'intérêt ouvert indisponible ici : commencer à l'enregistrer
- **SEASON-01** : Une seule hypothèse de saisonnalité déclarée (ex. week-end), pas un balayage des 168 heures — prix seulement ; fort risque de hasard si on balaie
- **LIST-01** : Annonces de cotation / retrait de cryptos — calendrier d'annonces indisponible via les sources publiques utilisées

## Limites

- Biais de survie : seulement des cryptos qui existent encore ; il flatte surtout les idées qui achètent ce qui a bien tenu.
- Ventes à découvert via perpétuels : financement ignoré. Cryptos peu liquides : frais réels supérieurs à 10 pb.
- Prix de comptant Binance ; aucune exécution réelle.

Ceci n'est pas un conseil financier.
