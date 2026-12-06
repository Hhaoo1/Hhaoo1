# Nouveau lot d'idées de signaux : procédure appliquée

6 idées déclarées avant le test · classement de ~30 cryptos Binance (comptant), 20 % achetés / 20 % vendus, 7 jours, frais 10 pb · CONCEPTION 2020-10 → 2023-12 · EXAMEN FINAL 2024-01 → aujourd'hui (une fois, seulement si la conception est passée) · seuil de hasard conception : 0,05 / 6 = 0.008

| Idée | Conception : Sharpe | Rendement | Pire baisse | p | Verdict | Examen final |
|---|---|---|---|---|---|---|
| HIGH90-01 · Proximité du plus haut sur 90 jours | 1.73 | +384% | -27% | 0.001 | PASSE | Sharpe 0.23 · +8% · p = 0.098 → **REFUSÉE** |
| VOLREV-01 · Inversion de 7 jours conditionnée au volume | -0.52 | -50% | -67% | 0.629 | REFUSÉE | — |

## Cartes des idées

### HIGH90-01 · Proximité du plus haut sur 90 jours
- Hypothèse : Les cryptos proches de leur plus haut des 90 derniers jours continuent à surperformer ; celles loin de leur plus haut sous-performent.
- Mécanisme : Ancrage sur le plus haut récent : les investisseurs sous-réagissent aux bonnes nouvelles quand le prix approche un repère (George & Hwang 2004, actions, de mémoire).
- Règle : Score = clôture / plus haut des clôtures sur 90 jours ; long 20 % les plus hauts, short 20 % les plus bas ; neutre en dollars ; 7 jours ; frais 10 pb ; une seule fenêtre.
- Hasard moyen (Sharpe, conception) : -0.32 · limites : Très corrélé à XMOM-01 (refusée à l'examen final). Biais de survie qui flatte les cryptos proches de leurs plus hauts. Neutre en dollars, pas en bêta.

### VOLREV-01 · Inversion de 7 jours conditionnée au volume
- Hypothèse : Les mouvements de 7 jours à volume inhabituellement élevé s'inversent ; ceux à volume faible se prolongent.
- Mécanisme : Un mouvement à fort volume vient de demande de liquidité que les teneurs de marché absorbent puis revendent ; à faible volume c'est de l'information qui se diffuse (Llorente, Michaely, Saar, Wang 2002, actions, de mémoire).
- Règle : Choc = log(volume 7 j / volume 90 j) ; score = -(rendement 7 j) si choc > 0, sinon +(rendement 7 j) ; 20 %/20 % ; neutre en dollars ; 7 jours ; frais 10 pb ; une seule paire de fenêtres (7 / 90).
- Hasard moyen (Sharpe, conception) : -0.32 · limites : REV7-01 (non conditionnée) et VOLSHOCK-01 (volume seul) ont été refusées. Neutre en dollars, pas en bêta.

## Registre des essais (ajout seulement)

22 essais enregistrés dans `signals/ledger.csv`.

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
- **HIGH90-01** : Proximité du plus haut sur 90 jours — CARTE ÉCRITE (signals/cartes_lot3.md) : moteur prêt
- **VOLREV-01** : Inversion de 7 jours conditionnée au volume — CARTE ÉCRITE (signals/cartes_lot3.md) : moteur prêt
- **BABWIDE-01** : Réplication de BAB-01 sur l'univers large sans biais de survie — TESTÉE : REFUSÉE à la conception (Sharpe 0,57, pire baisse -47 %, p 0,085) ; l'univers sans survivants affaiblit fortement BAB-01 (rapport_babwide_2026-12-06.md)
- **HOUR-01** : Achat de BTC de 21 h à 23 h UTC — CARTE ÉCRITE (signals/cartes_lot3.md) : moteur horaire à coder ; plausibilité très faible (frais)

## Limites

- Biais de survie : seulement des cryptos qui existent encore ; il flatte surtout les idées qui achètent ce qui a bien tenu.
- Ventes à découvert via perpétuels : financement ignoré. Cryptos peu liquides : frais réels supérieurs à 10 pb.
- Prix de comptant Binance ; aucune exécution réelle.

Ceci n'est pas un conseil financier.

## Lecture (ajoutée après les verdicts)
- **VOLREV-01** : refusée à la conception (Sharpe −0,52, −50 %, p 0,63). Le conditionnement par le volume n'a rien sauvé de REV7-01.
- **HIGH90-01** : passe la conception (Sharpe 1,73, +384 %, pire baisse −27 %, p 0,001 < 0,0083), puis **REFUSÉE à l'examen final** (Sharpe 0,23, +8 %, p 0,098). Idée close.
- Descriptif après coup : corrélation des rendements avec XMOM-01 = 0,53 (0,52 en conception, 0,55 en final) : c'est en bonne partie le même pari que le momentum brut, et le même schéma d'érosion : Sharpe par année 2020 4,44 · 2021 2,09 · 2022 0,91 · 2023 1,16 · 2024 0,61 · 2025 0,80 · **2026 −0,99 (−19 %)**.
- Deux idées de la famille « momentum » ont passé une conception facile (2020-2021, marché haussier) puis échoué à l'examen final : la conception 2020-10..2023-12 contient un marché haussier extrême qui flatte toute idée de suivi de tendance ; les cryptos plus récentes ne le confirment pas.
