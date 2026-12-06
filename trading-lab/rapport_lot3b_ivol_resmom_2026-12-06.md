# Nouveau lot d'idées de signaux : procédure appliquée

6 idées déclarées avant le test · classement de ~30 cryptos Binance (comptant), 20 % achetés / 20 % vendus, 7 jours, frais 10 pb · CONCEPTION 2020-10 → 2023-12 · EXAMEN FINAL 2024-01 → aujourd'hui (une fois, seulement si la conception est passée) · seuil de hasard conception : 0,05 / 6 = 0.008

| Idée | Conception : Sharpe | Rendement | Pire baisse | p | Verdict | Examen final |
|---|---|---|---|---|---|---|
| IVOL-01 · Faible volatilité idiosyncratique, neutre en bêta | -0.17 | -41% | -81% | 0.432 | REFUSÉE | — |
| RESMOM-01 · Momentum résiduel à 28 jours, neutre en bêta | 1.69 | +491% | -27% | 0.001 | PASSE | Sharpe -0.11 · -13% · p = 0.265 → **REFUSÉE** |

## Cartes des idées

### IVOL-01 · Faible volatilité idiosyncratique, neutre en bêta
- Hypothèse : Les cryptos dont le risque PROPRE (hors marché BTC) est faible rapportent plus que celles dont le risque propre est fort.
- Mécanisme : Préférence pour la loterie et contraintes de levier : les actifs à risque propre élevé sont surpayés (Ang, Hodrick, Xing, Zhang 2006, actions, de mémoire). Distinct de LOWVOL-01 (refusée) : risque de marché retiré et bêta neutralisé.
- Règle : Risque propre 90 j = racine(variance - bêta^2 x variance de BTC) ; score = -risque propre ; 20 % les plus faibles en long, 20 % les plus forts en short ; pondération neutre en bêta (bêta 90 j) comme BAB-01 ; 7 jours ; frais 10 pb ; une seule fenêtre.
- Hasard moyen (Sharpe, conception) : -0.29 · limites : Proche de BAB-01 : à mesurer (corrélation). Biais de survie, comme BAB-01 : BABWIDE-01 a montré qu'il peut être fort sur ce type de panier.

### RESMOM-01 · Momentum résiduel à 28 jours, neutre en bêta
- Hypothèse : Les cryptos dont le rendement PROPRE des 28 derniers jours (retiré du bêta x rendement de BTC) est le plus fort continuent à surperformer la semaine suivante.
- Mécanisme : Le momentum brut contient surtout un pari sur le marché ; le résiduel isole la sous-réaction à l'information propre à la crypto (Blitz, Huij, Martens 2011, actions, de mémoire).
- Règle : Rendement résiduel 28 j = somme des (rendement - bêta 90 j x rendement de BTC) ; score = ce rendement ; 20 % les plus forts en long, 20 % les plus faibles en short ; pondération neutre en bêta ; 7 jours ; frais 10 pb ; une seule fenêtre (28).
- Hasard moyen (Sharpe, conception) : -0.29 · limites : XMOM-01 et HIGH90-01 (momentum brut) ont échoué à l'examen final : la version résiduelle est moins exposée au marché mais subit la même concurrence. Biais de survie.

## Registre des essais (ajout seulement)

25 essais enregistrés dans `signals/ledger.csv`.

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
- **BAB-01** : Parier contre le bêta, neutre en bêta — TESTÉE : PASSE conception (Sharpe 2,06) ET examen final (Sharpe 0,79, p 0,014) ; fragile (emprunt non inclus, 2026 négative) : suivi futur à mettre en place (rapport_bab_2026-12-06.md)
- **DOMROT-01** : Rotation BTC ↔ altcoins selon la force relative à 30 jours — TESTÉE : REFUSÉE à la conception (Sharpe 1,49 contre 1,21, mais p 0,020 > 0,0083) (rapport_domrot_2026-12-06.md)
- **IVOL-01** : Faible volatilité idiosyncratique (retirée de BTC), neutre en bêta — CARTE ÉCRITE (signals/cartes_lot3.md) : extension du moteur bêta à coder
- **RESMOM-01** : Momentum résiduel à 28 jours, neutre en bêta — CARTE ÉCRITE (signals/cartes_lot3.md) : extension du moteur bêta à coder
- **HIGH90-01** : Proximité du plus haut sur 90 jours — TESTÉE : passe la conception (Sharpe 1,73) puis REFUSÉE à l'examen final (Sharpe 0,23, p 0,098) (rapport_lot3a_high90_volrev_2026-12-06.md)
- **VOLREV-01** : Inversion de 7 jours conditionnée au volume — TESTÉE : REFUSÉE à la conception (Sharpe -0,52)
- **BABWIDE-01** : Réplication de BAB-01 sur l'univers large sans biais de survie — TESTÉE : REFUSÉE à la conception (Sharpe 0,57, pire baisse -47 %, p 0,085) ; l'univers sans survivants affaiblit fortement BAB-01 (rapport_babwide_2026-12-06.md)
- **HOUR-01** : Achat de BTC de 21 h à 23 h UTC — CARTE ÉCRITE (signals/cartes_lot3.md) : moteur horaire à coder ; plausibilité très faible (frais)

## Limites

- Biais de survie : seulement des cryptos qui existent encore ; il flatte surtout les idées qui achètent ce qui a bien tenu.
- Ventes à découvert via perpétuels : financement ignoré. Cryptos peu liquides : frais réels supérieurs à 10 pb.
- Prix de comptant Binance ; aucune exécution réelle.

Ceci n'est pas un conseil financier.

## Corrélation des rendements avec BAB-01 (descriptif, après les verdicts)

| Idée | Corrélation (2020-10 → aujourd'hui) |
|---|---|
| IVOL-01 | 0.25 |
| RESMOM-01 | 0.14 |

## Lecture (ajoutée après les verdicts)
- **IVOL-01** : refusée à la conception (Sharpe −0,17, −41 %, pire baisse −81 %, p 0,43). L'anomalie « faible risque propre » n'existe pas ici, alors que BAB-01 (faible bêta) avait passé : **l'effet de BAB-01, s'il existe, n'est pas un effet général de « faible risque »**, ce qui est cohérent avec la fragilité mise en évidence par BABWIDE-01 (survivantes). Corrélation de IVOL-01 avec BAB-01 : 0,25 (faible).
- **RESMOM-01** : passe la conception (Sharpe 1,69, +491 %, pire baisse −27 %, p 0,001 < 0,0083), puis **REFUSÉE à l'examen final** (Sharpe −0,11, −13 %, p 0,265). Idée close.
- Troisième idée de la famille momentum qui passe 2020-2023 et échoue ensuite (XMOM-01, HIGH90-01, RESMOM-01) : retirer le marché (version résiduelle) n'a pas évité l'érosion. Corrélation avec BAB-01 : 0,14.
