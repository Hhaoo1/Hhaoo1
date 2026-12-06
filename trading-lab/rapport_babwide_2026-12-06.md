# Nouveau lot d'idées de signaux : procédure appliquée

6 idées déclarées avant le test · classement de ~30 cryptos Binance (comptant), 20 % achetés / 20 % vendus, 7 jours, frais 10 pb · CONCEPTION 2020-10 → 2023-12 · EXAMEN FINAL 2024-01 → aujourd'hui (une fois, seulement si la conception est passée) · seuil de hasard conception : 0,05 / 6 = 0.008

| Idée | Conception : Sharpe | Rendement | Pire baisse | p | Verdict | Examen final |
|---|---|---|---|---|---|---|
| BABWIDE-01 · Réplication de BAB-01 sur l'univers large sans biais de survie | 0.57 | +59% | -47% | 0.085 | REFUSÉE | — |

## Cartes des idées

### BABWIDE-01 · Réplication de BAB-01 sur l'univers large sans biais de survie
- Hypothèse : L'effet BAB-01 (bêta faible long / bêta fort court, neutre en bêta) tient aussi sur les cryptos liquides de Binance, y compris celles disparues ou suspendues.
- Mécanisme : Identique à BAB-01 ; on retire le biais de survie et on élargit le panier (30 -> jusqu'à 60 par date). Vérification, pas un test indépendant : mêmes périodes, les 30 cryptos de BAB-01 sont comprises.
- Règle : Règle de BAB-01 appliquée à cet univers : bêta 90 j contre BTC, long 20 % faibles / short 20 % forts, pondération neutre en bêta, 7 jours, 10 pb ; BTC exclu. Sensibilité 30 pb déclarée au rapport (sans changer le verdict). Conception 2020-10..2023-12, examen final 2024-01.. ; p <= 0,05 / 6.
- Hasard moyen (Sharpe, conception) : -0.19 · limites : Une crypto qui cesse de coter garde un poids jusqu'au prochain rééquilibrage mais son rendement n'est plus observé (0) : la perte de la dernière cotation à la suspension n'est pas comptée (favorable à une jambe longue qui disparaît, défavorable à une jambe courte qui disparaît). Vendre à découvert des cryptos moyennement liquides n'est souvent pas possible ou coûte un emprunt élevé : non inclus.

## Registre des essais (ajout seulement)

19 essais enregistrés dans `signals/ledger.csv`.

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
- **BABWIDE-01** : Réplication de BAB-01 sur l'univers large sans biais de survie — CARTE ÉCRITE (signals/cartes_lot3.md) : chargeur d'univers large à coder ; pas un test indépendant
- **HOUR-01** : Achat de BTC de 21 h à 23 h UTC — CARTE ÉCRITE (signals/cartes_lot3.md) : moteur horaire à coder ; plausibilité très faible (frais)

## Limites

- Biais de survie : seulement des cryptos qui existent encore ; il flatte surtout les idées qui achètent ce qui a bien tenu.
- Ventes à découvert via perpétuels : financement ignoré. Cryptos peu liquides : frais réels supérieurs à 10 pb.
- Prix de comptant Binance ; aucune exécution réelle.

Ceci n'est pas un conseil financier.

## Informations complémentaires (après le verdict ; ne le changent pas)

- Taille moyenne de l'univers classé : 56 cryptos ; cryptos distinctes ayant été classées : 471.

| Période | Sharpe 10 pb | Sharpe 30 pb | Rendement 10 pb | Corrélation avec BAB-01 (30 cryptos) |
|---|---|---|---|---|
| Conception | 0.57 | 0.44 | +59% | 0.63 |
| Examen final | -2.04 | -2.18 | -87% | 0.47 |

## Lecture (ajoutée après le test)
- **Verdict : REFUSÉE à la conception** (Sharpe 0,57 ≥ 0,5 mais pire baisse −47 % pour un seuil de −35 %, et p = 0,085 pour un seuil de 0,0083). L'examen final officiel n'a pas été lancé ; les chiffres « Examen final » du tableau ci-dessus sont **descriptifs** (calculés pour comparer avec BAB-01, pas un examen) : Sharpe −2,04, −87 %.
- **Comparaison avec BAB-01** : conception 2,06 → 0,57 ; période récente +0,79 → −2,04. Corrélation des rendements entre les deux : 0,63 (conception), 0,47 (récent) : ce n'est pas la même stratégie, mais ce n'est pas un test indépendant non plus.
- **Où se perd l'argent (descriptif)** : sur l'univers large, c'est la jambe LONGUE (cryptos à faible bêta) qui perd (2025 : −61 % ; 2026 : −74 %). Dans cet univers, les cryptos à faible bêta contre BTC sont souvent des cryptos qui s'endorment et glissent (peu de volume, désintérêt, retraits), pas des « valeurs défensives ». La jambe courte (bêta fort) rapporte en 2022, 2025, 2026 mais ne compense pas.
- **Conséquence pour BAB-01 : à prendre au sérieux.** Le panier de 30 cryptos de BAB-01 ne contient que des cryptos encore actives et réputées (XRP, TRX, LTC…) : leur jambe longue « faible bêta » est un panier de survivantes solides. L'écart entre les deux univers est exactement la mesure du biais de survie. **Le résultat historique de BAB-01 est donc probablement surestimé** ; seul le suivi futur en argent fictif (déjà en cours, sur les 30 mêmes cryptos) dira ce qu'il vaut. Il ne peut pas non plus être « sauvé » en changeant d'univers a posteriori.
- **Limites du test** : une crypto qui cesse de coter garde son poids jusqu'au prochain rééquilibrage mais son rendement n'est plus compté (la dernière chute avant suspension n'est pas observée) ; 30 des cryptos tenues ont disparu pendant la période récente. Cela biaise dans les deux sens (jambe longue qui disparaît : perte non comptée → favorable ; jambe courte qui disparaît : gain non compté → défavorable), mais ne peut pas expliquer −87 %.
