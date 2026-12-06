# Nouveau lot d'idées de signaux : procédure appliquée

6 idées déclarées avant le test · classement de ~30 cryptos Binance (comptant), 20 % achetés / 20 % vendus, 7 jours, frais 10 pb · CONCEPTION 2020-10 → 2023-12 · EXAMEN FINAL 2024-01 → aujourd'hui (une fois, seulement si la conception est passée) · seuil de hasard conception : 0,05 / 6 = 0.008

| Idée | Conception : Sharpe | Rendement | Pire baisse | p | Verdict | Examen final |
|---|---|---|---|---|---|---|
| BAB-01 · Parier contre le bêta (neutre en bêta) | 2.06 | +927% | -21% | 0.001 | PASSE | Sharpe 0.79 · +57% · p = 0.014 → **PASSE** |

## Cartes des idées

### BAB-01 · Parier contre le bêta (neutre en bêta)
- Hypothèse : Les cryptos à faible bêta contre BTC ont un meilleur rendement ajusté du bêta que celles à fort bêta.
- Mécanisme : Les investisseurs sans levier cherchent du rendement en achetant les actifs à fort bêta, qui deviennent trop chers (Frazzini & Pedersen 2014 sur actions, de mémoire). Distinct de LOWVOL-01 (refusée) : le bêta est neutralisé, alors que LOWVOL-01 avait une jambe courte à bêta plus fort.
- Règle : Bêta 90 j contre BTC ; long les 20 % de bêtas les plus faibles, short les 20 % les plus forts ; part longue x bêta moyen long = part courte x bêta moyen court, longue + courte = 1 (exposition brute 1, bêta net 0) ; plancher de bêta 0,05 ; 7 jours ; frais 10 pb ; une seule fenêtre. Critères standard, p <= 0,05 / 6.
- Hasard moyen (Sharpe, conception) : -0.29 · limites : Bêta estimé (bruité) : le bêta réalisé de la période suivante peut différer. Biais de survie : les cryptos à fort bêta qui ont disparu manquent, ce qui flatte la jambe courte à bêta fort... en sens inverse de l'hypothèse (la jambe courte est trop belle, donc la règle est pénalisée) ; la jambe longue (bêta faible) survit mieux, ce qui la flatte.

## Registre des essais (ajout seulement)

17 essais enregistrés dans `signals/ledger.csv`.

## À tester ensuite (cartes à remplir avant de coder)

- **BASIS-01** : Prime du perpétuel (premium) comme prédicteur du lendemain — NON TESTÉE : trop proche de funding_xs et mêmes données Hyperliquid (depuis 2023) déjà consommées : pas de passé vierge. Seulement via le suivi futur.
- **LIQCASC-01** : Rebond après une chute brutale avec volume anormal (proxy de liquidations en cascade) — TESTÉE (voir rapport_liqcasc_2026-12-06.md)
- **VOLMGMT-01** : Exposition à BTC/ETH réduite quand la volatilité prévue monte (gestion par la volatilité) — TESTÉE (voir rapport_volmgmt_2026-12-06.md)
- **OI-01** : Variation de l'intérêt ouvert avec le prix — NON TESTABLE maintenant : historique d'intérêt ouvert indisponible (Binance futures bloqué, Hyperliquid = valeur du moment seulement) ; un instantané quotidien est enregistré depuis le suivi (forward/oi) pour tester dans quelques mois
- **SEASON-01** : Une seule hypothèse de saisonnalité déclarée (ex. week-end), pas un balayage des 168 heures — TESTÉE : effet lundi sur BTC (voir rapport_season_2026-12-06.md)
- **LIST-01** : Annonces de cotation / retrait de cryptos — TESTÉE sous forme réduite : dérive après la cotation elle-même (annonces indisponibles) (voir rapport_listing_2026-12-06.md)
- **XMOM-01** : Momentum transversal à 28 jours (long 20 % forts, short 20 % faibles) — TESTÉE : passe la conception (Sharpe 1,50, p 0,001) puis REFUSÉE à l'examen final (Sharpe -0,19) (rapport_lot2_xmom_rev7_2026-12-06.md)
- **REV7-01** : Retour à la moyenne à 7 jours — TESTÉE : REFUSÉE à la conception (Sharpe -0,60)
- **TREND-01** : BTC+ETH détenus seulement au-dessus de la moyenne 100 jours (taille de position) — TESTÉE : REFUSÉE à la conception (Sharpe 1,08 < 1,13 acheter-garder ; baisse -62 % contre -52 % à exposition égale)
- **BREADTH-01** : Largeur de marché (part des cryptos au-dessus de leur moyenne 50 j) comme interrupteur sur BTC — TESTÉE : REFUSÉE à la conception (Sharpe 1,27 contre 1,06, mais baisse -55 % contre -49 % à exposition égale ; p 0,050 > 0,0083)
- **BAB-01** : Parier contre le bêta, neutre en bêta — CARTE ÉCRITE : pondération neutre en bêta à coder + tester avant
- **DOMROT-01** : Rotation BTC ↔ altcoins selon la force relative à 30 jours — CARTE ÉCRITE : moteur de commutation à coder avant

## Limites

- Biais de survie : seulement des cryptos qui existent encore ; il flatte surtout les idées qui achètent ce qui a bien tenu.
- Ventes à découvert via perpétuels : financement ignoré. Cryptos peu liquides : frais réels supérieurs à 10 pb.
- Prix de comptant Binance ; aucune exécution réelle.

Ceci n'est pas un conseil financier.

## Vérifications après le verdict (descriptives, faites APRÈS les deux examens : elles ne changent pas le verdict, elles disent à quel point il est solide)

| Contrôle | Résultat |
|---|---|
| Bêta réalisé de la stratégie contre BTC | −0,01 (conception+final) : la neutralité en bêta tient |
| Exposition aux altcoins en général | portefeuille net acheteur : 66 % long / 34 % short ; bêta de 0,17 contre le panier d'altcoins équipondéré, corrélation 0,41. Sur l'examen final, Sharpe après retrait des bêtas BTC et altcoins : 0,94 (l'effet ne s'explique donc pas par le bêta altcoins) |
| Signal retardé d'un jour | Sharpe 1,61 contre 1,57 : pas d'anticipation du futur |
| Frais ×2 / ×4 (20 / 40 pb) sur l'examen final | Sharpe 0,73 / 0,60 : tient |
| **Coût d'emprunt de la jambe courte, examen final** | 0 % : Sharpe 0,79 · 30 %/an : **0,35, +17 %** · 60 %/an : **−0,09, −12 %** |
| Dépendance à une crypto (2020-10 → aujourd'hui) | la meilleure (XRP) = 20 % du total, la pire perd 7 % : pas de dépendance à une seule crypto |
| Par année | 2020 1,46 · 2021 3,36 · 2022 1,08 · 2023 1,01 · 2024 1,88 · 2025 1,75 · **2026 −1,96 (−29 %)** |
| Derniers 12 mois | 9 mois négatifs sur 12 |

Lecture : premier signal du registre à passer les DEUX examens, mais (1) l'emprunt de la jambe courte (cryptos peu liquides, 66 % long / 34 % court) n'est pas inclus et suffit à faire tomber le Sharpe de l'examen final sous 0,5 dès 30 %/an ; (2) l'année en cours est mauvaise (−29 %), comme le momentum avant lui : l'avantage s'érode ; (3) biais de survie : les cryptos disparues manquent. Verdict : **candidate pour le suivi futur en argent fictif, pas une stratégie prouvée.**
