# Notes de projet (décisions à ne pas perdre)

## À faire, validé par l'utilisateur (2026-12-06)
**Suivi quotidien en argent fictif de `funding_xs(fenêtre=3, k=3, rebal=7)` sur les 32 cryptos Hyperliquid.**
- Chaque jour : mise à jour des données (prix + financement), décision de la stratégie, gain/perte fictif, résumé, courbe cumulée.
- But : obtenir 3 à 6 mois de données VRAIMENT nouvelles, qu'on n'a pas pu choisir après coup.
- Pourquoi : sur l'historique (déc. 2023 → déc. 2026) la stratégie a Sharpe 0,95 hors échantillon mais p = 0,09 (> 0,05) ;
  perdante en 2024 (-27 %) et 2025 (-13 %), gagnante en 2026 (+51 %) : dépend peut-être d'un régime.
- Le suivi se construit APRÈS le dernier test demandé (stratégie mesurée en BTC + filtre « intérieur des bougies du BTC »).

## Règles du projet
- Argent fictif d'abord. Pas de levier. Jamais plus que ce qu'on accepte de perdre.
- Le juge (60 % choix / 40 % jamais vu / comparaison au hasard) ne se modifie pas après avoir vu un résultat.
- Toute variante testée est déclarée AVANT de regarder les résultats, et on les rapporte toutes.

## Résultats du test « chaque crypto contre le BTC » (2026-12-06)
- 31 cryptos/BTC, échelles 1 j, 4 h, 1 h, 15 min, règles déclarées à l'avance (retour à la moyenne, tendance, haut→bas), seuil corrigé 0,05/4.
- AUCUNE échelle validée : 1 j p = 0,17 ; 4 h p = 0,08 ; 1 h p = 0,04 (non corrigé, et seulement 208 jours) ; 15 min p = 0,43 (52 jours).
- Le meilleur cas à 1 h (COMP/BTC, Sharpe 3,4) est isolé : le panier des 31 paires avec la même règle fait Sharpe 0,24 à 10 pb et devient négatif à 20 pb.
- Limite d'Hyperliquid : l'API ne renvoie que les 5 000 dernières bougies par échelle (4 h : 2,3 ans ; 1 h : 7 mois ; 15 min : 7 semaines ; 1 min : 4 jours).
  => pour juger les petites échelles, il faut ENREGISTRER les bougies soi-même, jour après jour.

## Suivi à construire (argent fictif)
1. `funding_xs(fenêtre=3, k=3, rebal=7)` sur les 32 cryptos (voir plus haut).
2. Enregistrement quotidien des bougies 1 h / 15 min / 1 min de toutes les cryptos (pour avoir un vrai historique des petites échelles dans 6 mois).
3. Hypothèse à tester UNIQUEMENT sur données futures : `retour(n=240, z=1.5)` à 1 h, panier des 31 paires/BTC (aujourd'hui : Sharpe 0,24 à 10 pb, donc pas encore crédible).

## Arbitrage triangulaire (2026-12-06)
- Hyperliquid comptant : seulement 14 triangles possibles (HYPE en USDC/USDE/USDT0/USDH, BTC et ETH en USDC/USDH...), 2 à 3 assez liquides.
- Mesure en direct 3 min (60 tours) : écart brut meilleur = -3,3 pb AVANT frais, jamais positif. L'écart entre acheteur et vendeur dépasse déjà l'écart de prix.
- Les perpétuels sont tous cotés en dollars : pas de triangle possible entre perpétuels.
- Piste non testée : arbitrage ENTRE plateformes (nécessite des comptes et des fonds sur chacune, délais de transfert).

## Chasse aux triangles sur toute une plateforme (2026-12-06, 4 min, 146 relevés)
- 1 388 paires -> 3 350 triangles (données publiques, lecture seule, aucun ordre).
- Piège trouvé et corrigé : les gros écarts (+48 pb) venaient de carnets quasi vides (0,01 SOL au meilleur prix, sous le minimum d'ordre de 100 THB).
  Le scanner vérifie maintenant le montant minimum d'ordre de chaque jambe.
- Triangles ENTRE CRYPTOS SEULES exécutables (1 420) : meilleur écart brut médian +1,7 pb, max +3,9 pb ; il en faut > 22,5 pb (7,5 pb de frais/jambe) ou > 30 pb (10 pb/jambe).
- Seuls des triangles via une monnaie nationale (THB surtout) dépassent les frais, pour des montants de 60 à ~1 000 $ -> gain de l'ordre de quelques centimes à 1 $ par boucle, avant délai/concurrence.
- Frais d'échange supposés (10 pb standard, 7,5 pb avec réduction) : à vérifier ; le seuil de rentabilité des triangles entre cryptos serait ~1,3 pb/jambe (niveau teneur de marché).

## Suivi quotidien : EN PLACE (2026-12-06)
- `python run_lab.py forward` : met à jour les données, enregistre les bougies (1 h et 15 min : 32 cryptos ; 5 min : 5 ; 1 min : 3) + financement horaire,
  ajoute la décision du jour au journal `forward/decisions.csv` (ajout seulement, décisions tardives marquées), écrit `forward/rapport.md`.
- Règle de jugement FIXÉE : après 120 jours à l'heure, validée pour un test réel très petit seulement si rendement net > 0, Sharpe > 0,5, pire baisse > -25 % et t > 1,65. Sinon abandonnée.
- 1re décision (clôture du 2026-12-05) : ACHAT MEME, APE, BIGTIME ; VENTE BTC, ETH, COMP.

## Écart de prix Hyperliquid (perpétuel) vs Binance (comptant), 4 min, 32 cryptos
- Cryptos principales (BTC, ETH, SOL, XRP...) : quelques pb, très en dessous des frais (14,5 pb à l'ouverture, 29 aller-retour, hypothèses).
- MEME, BIGTIME : perpétuel 1 à 1,4 % sous le comptant, MAIS financement ~ -900 %/an : l'écart est le prix du financement, pas un arbitrage.
- PISTE À TESTER (non faite) : « portage inversé » = acheter le perpétuel + vendre le comptant à découvert quand le financement est extrêmement négatif.
  Obstacles : emprunt de la crypto sur Binance (disponibilité, intérêts), carnets Binance très minces (28 à 86 $ au meilleur prix acheteur), marges sur deux plateformes.
  Note : `funding_xs` achète déjà ces cryptos (version non couverte).

## Flux d'ordres par bougie (footprint allégé), 2026-12-06 : REFUSÉ
- Footprint complet impossible ici : archives Binance bloquées (403), API des transactions ~349 000/h pour BTC (6 min pour 1 h de données). Hyperliquid : 10 dernières transactions seulement.
- Version testée : delta par bougie (volume acheté au marché, fourni par les bougies Binance), 20 cryptos, 1d/4h/1h/15m, 11 règles, même juge, frais 10 pb. Aucune échelle validée.
- Observation NON validée : « suivre le delta » sur de longues fenêtres (~1 semaine) est positif AVANT frais sur les 4 échelles sur la période jamais vue (+0,6 à +1,3), mais cette période est baissière (acheter-garder -0,6 à -0,9) donc c'est peut-être juste une position vendeuse ; et l'apprentissage choisissait « contrer ». Régime dépendant. Ne pas retester sur les mêmes données.
- Footprint complet (par niveau de prix) : seulement possible en enregistrant les transactions en direct (processus continu), pas fait.

## Vrai footprint : ENREGISTREMENT EN PLACE (2026-12-06)
- `python run_lab.py footprint` : transactions Binance (comptant) BTC, ETH, SOL, regroupées par bougie de 5 min et par niveau de prix (tranches de 2 pb), achats/ventes agressifs et nombre de transactions.
  Rattrapage sans trou (reprise à l'identifiant de la dernière transaction, état dans forward/footprint/state.json), bougies complètes seulement, ajout seulement.
- Rattrapage rapide (BTC : ~6 h de données en 10 min), donc un passage quotidien suffit. ~50 à 100 Ko compressés par crypto et par jour.
- Démarrage : 2026-12-06 00:00 UTC. Rien n'est testé : on attend au moins 3 à 6 mois avant de juger.
- Règles à déclarer AVANT de regarder les données (à écrire dans ce fichier avant le premier test) : déséquilibres par niveau, absorption, point de contrôle, divergence.

## Portage inversé (simulation), 2026-12-06 : PASSE LE JUGE MAIS FRAGILE, NON VALIDÉ
- Règle déclarée : perpétuel acheté + comptant Binance vendu à découvert quand le financement moyen 7 j < -X %/an (X choisi parmi 50/100/200). Emprunt SUPPOSÉ 30 %/an (réel privé, non vérifié).
- Verdict du juge : ✅ (Sharpe jamais vu 1,76, +8,8 % sur ~430 jours, pire baisse -0,9 %, p = 0,005).
- MAIS : 92 % du gain vient de 3 cryptos (MEME 62 %), sans elles Sharpe -0,55 ; emprunt à 100 %/an => +0,4 % ; univers biaisé (cryptos liquides aujourd'hui) ; taille ignorée (28 à 86 $ de profondeur sur MEME/BIGTIME) ; hausse de +102 % en 7 j pendant une position.
- À FAIRE avant d'y croire : lire le vrai taux d'emprunt et la disponibilité (compte Binance requis, non possible ici) ; suivi en direct comme funding_xs. Ne pas ajuster la règle sur ces mêmes données.

## Suivi quotidien du PORTAGE INVERSÉ : EN PLACE (2026-12-06)
- Lancé par `python run_lab.py forward` (après funding_xs). Journal en ajout seulement : forward/reverse_carry/decisions.csv ; rapport : forward/reverse_carry/rapport.md ; en cas de panne : forward/reverse_carry/erreur.txt (le suivi principal n'est pas bloqué).
- Règle de décision fixée : financement 7 j < -50 %/an, poids égaux (plancher 3), univers figé (cryptos Hyperliquid empruntables sur Binance, 29). Emprunt SUPPOSÉ 30 %/an.
- Jugement fixé : 120 jours à l'heure ET >= 20 jours en position ; net > 0, Sharpe > 0,5, baisse max > -25 %, t > 1,65 ; ET net > 0 avec emprunt 60 %/an ; ET net > 0 sans la crypto la plus gagnante. Sinon abandonné (ou « non concluant » s'il y a trop peu de jours en position).
- 1re décision (clôture du 2026-12-05) : en position sur MEME seulement (33 %).

## Market making : MESURE faite (25 min, 2026-12-06), NÉGATIVE
- Enregistrement en direct Hyperliquid (websocket) : flux `bbo` (meilleur prix, ~12/s sur BTC) + `trades`. Le flux `l2Book` ne pousse que toutes les ~12 s : inutilisable. Sens : `A` = agresseur vendeur (vérifié sur les données).
- Modèle : ordres au meilleur prix, retard de vue 300 ms, 3 hypothèses de file d'attente, gain à 1/10/60 s, frais maker supposé 1,5 pb.
- BTC/ETH/SOL/DOGE : écart médian 0,2 à 1,7 pb < frais ; gain par exécution négatif (-2 à -5 pb) même sortie au mid ; il faudrait latence 0 ET frais <= 0 pour être autour de 0.
- MEME : écart 24 pb ; positif seulement en tête de file d'attente (irréaliste) ; négatif en « milieu » et « derrière » (sélection adverse).
- LIMITES : 25 min, un seul créneau, une seule session ; file d'attente inconnue ; frais réels non vérifiés ; sortie du stock simplifiée. Données : ~1,5 Mo / 25 min (trop lourd pour un suivi permanent dans git).
- Conclusion : pas de market making pour un particulier ici. À rouvrir seulement avec frais maker <= 0 (rebate) vérifiés ET latence < 50 ms.

## Stratégie « liquidity sweep » (H1 biais -> M15 zone -> M5 sweep + confirmation), BTC/ETH/SOL : REFUSÉE (2026-12-06)
- Texte d'origine traduit en règles exactes AVANT résultat (en-tête de smc_lab.py), une seule version, rien à choisir. 2 ans de M5 Binance (comptant, proxy).
- Résultat : 355 setups en 2 ans, jamais vu 122 trades, -21 % (200 USDT -> ~158), Sharpe -3,35, p = 0,72 (pire que le hasard, bougies mélangées).
- Avant frais : -0,06 R par trade (aucun avantage) ; frais+glissement : -0,29 R par trade (stop moyen 0,41 % du prix). Achats/ventes : écart dans le bruit.
- Un 1er run n'avait que des achats (bug de signe en miroir : stop divisé par un prix négatif). Corrigé + test, relancé : même conclusion. Le texte d'origine n'était pas modifié.
- Non fait : exécution DEMO/testnet (clés d'API de démonstration + processus continu). Inutile tant que l'historique est négatif avant frais.

## Suivi quotidien de la stratégie « liquidity sweep » : EN PLACE (2026-12-06, 19h34 UTC)
- Lancé par `python run_lab.py forward`. Règles EXACTEMENT celles de smc_lab.py, aucune retouche permise. Journal en ajout seulement : forward/smc/trades.csv ; rapport : forward/smc/rapport.md ; bougies M5 enregistrées : forward/smc/bars ; panne : forward/smc/erreur.txt.
- Seuls les setups TERMINÉS (stop / objectif / 8 h écoulées) dont le signal est postérieur au début du suivi sont comptés. Les règles ne regardent que le passé (test de troncature), donc détecter après coup = décider en direct.
- Jugement fixé : 120 jours ET >= 50 trades ; rendement net > 0, Sharpe > 0,5, baisse max > -25 %, t > 1,65 ; sinon abandonnée. Si validée : alors seulement un test DÉMO (testnet) avec clés de démonstration.
- Attendu : refusée (historique -21 % jamais vu ; -0,06 R avant frais). PAS une exécution démo/testnet.

## Amélioration du « liquidity sweep » (2026-12-06) : AUCUNE AMÉLIORATION RETENUE
- Protocole : conception sur 2022-01 -> 2024-11 (jamais regardé ; 60 % choix / 40 % vérification), examen final UNIQUE sur 2024-12 -> 2026-12 (déjà vu avec la version d'origine). 12 variantes déclarées d'avance (stop minimal 0,05/0,4/0,7 %, R/R 2/3, zone 48/96).
- Choisie : stop >= 0,7 %, R/R >= 3, zone 48. Vérification : 41 trades, +0,5 %, Sharpe 0,15, p = 0,27. Examen final : 32 trades, +0,2 %, Sharpe 0,06, p = 0,28. Refusée (trop peu de trades, aucune différence avec le hasard).
- Constat clé : le gain brut moyen par trade est ~0 R pour TOUTES les variantes (-0,07 à +0,05). Élargir le stop supprime les frais (la perte) mais ne crée aucun avantage : on passe de très négatif à ~0. Version d'origine sur 2024-12 -> 2026-12 (capital remis à 200 au début) : 339 trades, -44 %.
- Ne pas retester d'autres variantes sur ces données (elles sont toutes consommées). Le suivi futur reste la version d'origine, inchangée.

## Procédure de nouveaux signaux : EN PLACE (2026-12-06)
- Texte : signals/PROCEDURE.md. Code : signal_lab.py (moteur + registre ajout seulement signals/ledger.csv + interdictions appliquées par le code), signal_ideas.py (cartes d'idées + liste à tester ensuite).
- Le code refuse : règle modifiée sous le même identifiant, examen final sans conception réussie, examen final deux fois. Le seuil de hasard est divisé par le nombre d'idées du lot.
- Lot 1 (5 idées, classement de 30 cryptos, conception 2020-10..2023-12, final 2024-01..aujourd'hui) :
  MAXLOT-01 refusée, LOWVOL-01 refusée, VOLSHOCK-01 refusée, TAKER-01 passe la conception (Sharpe 1,0, p 0,00995) puis REFUSÉE à l'examen final (Sharpe 0,24, p 0,08) = retour à la moyenne.
  ILLIQ-01 : Sharpe 1,89, +480 %, p 0,005, mais perte maximale -37 % (seuil -35 %) => REFUSÉE par la règle écrite. Non retestée, non « réparée ». Suspecte : coûts réels bien supérieurs à 10 pb sur les cryptos illiquides, bulle 2021, biais de survie.
- Ne pas rouvrir ces idées en retouchant les paramètres. Prochaines cartes : voir BACKLOG dans signal_ideas.py.

## Carte du BACKLOG : LIQCASC-01 (rebond après chute brutale à volume anormal), 2026-12-06 : REFUSÉE
- BASIS-01 (1re du BACKLOG) NON testée : trop proche de funding_xs et mêmes données Hyperliquid (depuis 2023) déjà consommées => pas de passé vierge (filtre de plausibilité de la procédure).
- LIQCASC-01 : bougies horaires BTC/ETH/SOL Binance ; déclencheur |mouvement| >= 3 écarts-types ET volume >= 3 x médiane ; entrée ouverture t+1, sortie t+6 h ; frais 8 pb par côté ; règle gelée avant le test.
- Conception 2022-01..2024-11 : 952 trades, -0,20 % net par trade (= environ -0,04 % brut + 0,16 % de frais), Sharpe -1,05, p = 0,22. Examen final non lancé (interdit par le code après un échec).
- Moteur « événements » ajouté à signal_lab.py (kind="event"), empreintes des 5 idées précédentes inchangées (vérifié par test).

## Carte du BACKLOG : VOLMGMT-01 (exposition BTC+ETH gérée par la volatilité), 2026-12-06 : REFUSÉE
- Taille de position, pas un signal de direction. Règle gelée : exposition = min(1, 0,5 / volatilité annualisée 30 j du portefeuille 50/50), mise à jour tous les 7 jours, pas de levier, frais 10 pb.
- Comparaison équitable fixée dans la carte : acheter-garder ET acheter-garder à EXPOSITION MOYENNE ÉGALE (sinon la perte maximale baisse rien qu'en détenant moins).
- Conception 2019-2023 : Sharpe géré 1,21 contre 1,13 (gain 0,08 < 0,2), pire baisse -68 % contre -64 % pour la référence à exposition égale (PIRE, pas meilleure), p = 0,12. Examen final non lancé.
- Lecture : en crypto la volatilité monte au moment du krach (krach de mars 2020 brutal) ou le marché baissier 2022 est lent : la réduction arrive trop tard. Le rendement de +1089 % est celui d'un marché haussier, pas un avantage.

## Cartes du BACKLOG : OI-01 et SEASON-01, 2026-12-06
- OI-01 NON testable : historique d'intérêt ouvert indisponible (fapi.binance.com bloqué ; Hyperliquid ne donne que la valeur du moment). Pas de test inventé : instantané quotidien enregistré (`tradinglab/oi_rec.py`, forward/oi/snapshots.csv, 179 marchés, ajouté au suivi quotidien). Test possible après plusieurs mois ; la règle devra être déclarée avant.
- SEASON-01 : UN seul jour déclaré avant le test, d'après la littérature (Caporale & Plastun) et non d'après les données : lundi UTC, long BTC dimanche->lundi. Hasard = 1000 tirages de jours au hasard (mêmes frais).
- Conception 2019-2023 : Sharpe 0,41, +47 %, pire baisse -50 %, lundi +0,43 % contre +0,16 % les autres jours, p = 0,21 => REFUSÉE (la différence est dans le bruit : 1 jour sur 7). Examen final non lancé. On n'essaie pas un autre jour (balayage interdit).
- Registre : 9 essais, 0 idée validée. LIST-01 reste sans données.

## Carte du BACKLOG : LIST-01 (dérive après cotation), 2026-12-06 : REFUSÉE
- Réduite : les annonces sont inaccessibles, on teste la cotation elle-même (première bougie). Univers sans biais de survie : exchangeInfo contient 217 paires suspendues (BREAK) en plus des 536 actives ; 725 cryptos USDT téléchargées (UP/DOWN/stables exclues).
- Règle gelée : vente à découvert à l'ouverture de J+2, sortie clôture J+31, frais 20 pb par côté + 3 pb/jour de portage, 5 % du capital par position. Conception : cotations 2019-02..2023-12.
- Résultat : 390 événements ; la vente gagne dans 68 % des cas (médiane +18 %) mais la moyenne est +0,1 % : quelques squeezes énormes (GMT/STEPN x19 en 30 jours = -1872 %, YFI -465 %) effacent tout. Sans les 3 pires : +7 %. Sharpe 0,01, pire baisse -94 %. Meilleur que le hasard (p 0,002 : vendre un altcoin au hasard perd -26 % en moyenne sur la période) mais refusée par la règle. Examen final non lancé.
- Lecture : « les nouvelles cotations baissent le plus souvent » est vrai, mais le gain est plafonné (100 %) et la perte ne l'est pas, avec un emprunt introuvable sur ces coins en pratique (hypothèse de portage déjà optimiste).
- Registre : 10 essais, 0 validée. BACKLOG : plus de carte testable (OI-01 attend des données ; BASIS-01 non testable sur passé vierge).

## Lot 2 d'idées (cartes seulement), 2026-12-06
- 6 cartes écrites avant tout calcul dans `signals/cartes_lot2.md` : XMOM-01, REV7-01, TREND-01, BREADTH-01, BAB-01, DOMROT-01. Seuil du lot 0,05/6 = 0,0083. Rien n'a été testé.
- Écartées d'emblée (déjà testées / données consommées / indisponibles) : paires ETH/BTC, asymétrie, funding contraire, effets de calendrier de fin de mois et halvings, on-chain.
- À faire avant tout test : appliquer le seuil du lot aux moteurs overlay/season ; coder BAB (poids neutres en bêta) et la commutation, avec tests plantés. Les citations (Liu-Tsyvinski-Wu, Frazzini-Pedersen, Jegadeesh) sont de mémoire : à vérifier avant de s'y fier.

## Lot 2 : XMOM-01 et REV7-01 testées, 2026-12-06 (seuil du lot 0,05/6 = 0,0083)
- REV7-01 : conception Sharpe -0,60, -61 %, p 0,68 => REFUSÉE (le contraire du retour à la moyenne n'est pas une hypothèse déclarée : on ne l'inverse pas).
- XMOM-01 : conception 2020-10..2023-12 Sharpe 1,50, +312 %, pire baisse -19 %, p 0,001 => PASSE ; examen final 2024-01.. : Sharpe -0,19, -19 %, p 0,29 => REFUSÉE. L'idée est close.
- Décomposition par année (descriptive, après coup, ne change pas le verdict) : 2021 Sharpe 2,61 (+204 %) ; 2022 0,64 ; 2023 0,78 ; 2024 0,37 ; 2025 -0,08 ; 2026 -1,06. La conception reposait surtout sur 2021 ; l'avantage s'est érodé ensuite (idée connue, capital qui l'arbitre ?). Biais de survie favorable au momentum dans toutes les périodes.
- Registre : 12 essais, 0 idée validée. Restent TREND-01, BREADTH-01, BAB-01, DOMROT-01 (seuil du lot à appliquer aux moteurs overlay/commutation).

## Lot 2 : TREND-01 (BTC+ETH au-dessus de la moyenne 100 jours), 2026-12-06 : REFUSÉE
- Moteur overlay : le seuil du lot (0,05/6) s'applique désormais via batch_size (test ajouté). Anciennes entrées du registre inchangées.
- Conception 2019-2023 : exposition moyenne 55 %, Sharpe géré 1,08 contre 1,13 pour acheter-garder (gain exigé +0,2) ; pire baisse -62 % contre -52 % pour la référence à exposition égale 55 % (PIRE que de détenir moins sans signal) ; rendement +846 % contre +1469 % ; p 0,19. Examen final non lancé.
- Lecture : la moyenne 100 jours sort après les chutes (retard) et rentre après les rebonds ; en crypto les hausses rapides sont coupées. Même conclusion que pour VOLMGMT-01 : le filtre ne bat pas la simple réduction de taille.
- Registre : 13 essais, 0 validée. Restent BREADTH-01, BAB-01, DOMROT-01.

## Lot 2 : BREADTH-01 (largeur de marché → BTC), 2026-12-06 : REFUSÉE
- Moteur overlay étendu : champ `assets` de l'idée (BTC seul ici ; empreintes des autres idées inchangées, vérifié). Décision prise avant le test : >= 10 cryptos mesurables sinon liquidités (14 mesurables mi-2019).
- Conception 2019-2023 : exposition moyenne 50 %, Sharpe géré 1,27 contre 1,06 pour BTC acheter-garder (gain +0,21, critère +0,2 satisfait), mais pire baisse -55 % contre -49 % pour la référence à exposition égale (critère : <= 80 % de celle-ci, non satisfait) ; rendement +1009 % contre +1014 % ; p 0,050 contre seuil 0,0083. Examen final non lancé.
- Lecture : le gain de Sharpe vient surtout de la sortie du marché 2022 ; la protection contre les chutes brutales n'est pas meilleure que de détenir 50 % en permanence. Même verdict que TREND-01 et VOLMGMT-01 : les trois filtres de risque testés ne battent pas la simple réduction de taille.
- Registre : 14 essais, 0 validée. Restent BAB-01, DOMROT-01 (nouveau code).

## Lot 2 : BAB-01 (parier contre le bêta, neutre en bêta), 2026-12-06 : PASSE conception ET examen final (première du registre)
- Moteur ajouté : pondération neutre en bêta (`scheme="beta"`, plancher 0,05), testée AVANT le test réel : bêta net = 0 exactement, exposition brute 1, effet planté accepté, bruit refusé. Empreintes des anciennes idées inchangées.
- Règle gelée : bêta 90 j contre BTC (BTC exclu), long 20 % bêtas faibles / short 20 % forts, 7 jours, 10 pb. Seuil du lot 0,0083.
- Conception 2020-10..2023-12 : Sharpe 2,06, +927 %, pire baisse -21 %, p 0,001 → PASSE. Examen final 2024-01.. (une fois) : Sharpe 0,79, +57 %, p 0,014 → PASSE.
- Vérifications post-hoc (descriptives) : bêta BTC réalisé ≈ 0 ; pas d'anticipation (signal retardé : 1,61) ; frais ×4 : 0,60 sur l'examen final ; pas de dépendance à une crypto. MAIS : emprunt de la jambe courte non inclus : 30 %/an → Sharpe final 0,35 ; 60 % → -0,09 ; 2026 : -29 % (9 mois négatifs sur 12) ; biais de survie.
- Statut : candidate pour le suivi futur en argent fictif (étape 5 de la procédure). Pas de capital réel, pas de déclaration de « stratégie validée ». À faire : tracker quotidien avec emprunt à 30 % et 60 % en sensibilité, jugement après 120 jours.
- Registre : 17 lignes (BAB-01 en compte 2 ; les décomptes « 12, 13, 14 essais » des entrées précédentes étaient sous-estimés de 1 : lignes réelles dans signals/ledger.csv). 1 idée a passé les deux examens (sous réserve).

## Suivi futur BAB-01 en argent fictif, 2026-12-06
- `tradinglab/forward_bab.py` branché sur `forward` (donc sur la tâche quotidienne, 4e suivi après funding_xs, portage inversé, liquidity sweep). Départ figé : clôture 2026-12-05 (forward/bab/start.json). Décisions en ajout seulement (forward/bab/decisions.csv), tous les 7 jours, calculées avec les seuls prix connus ; prix dans forward/bab/prices.csv.gz.
- Tests : le résultat du suivi est identique au moteur de test historique sur le même panier (à 1e-12), jamais de réécriture du passé, décision indépendante des prix futurs, ajout des seuls jours manquants.
- Rapport : forward/bab/rapport.md avec trois lignes (emprunt de la jambe courte 0 / 30 / 60 %/an). Jugement possible à partir de 120 jours : sans emprunt Sharpe >= 0,5, net > 0, DD >= -35 %, t > 1,65 ; et on regarde si le rendement reste positif à 30 %.
- Première décision (clôture 2026-12-05) : long TRX, ATOM, ALGO, XLM, MANA ; short DOGE, FIL, NEAR, AXS, UNI.
- Démo sur un échangeur (testnet) : pas fait. Il faudrait des clés de démo créées par l'utilisateur ; les prix et la profondeur d'un testnet ne sont pas ceux du marché réel, donc ce n'est pas un meilleur test que le papier ; utile seulement pour tester la plomberie des ordres.

## Lot 2 : DOMROT-01 (rotation BTC <-> altcoins), 2026-12-06 : REFUSÉE
- Moteur « commutation » ajouté (kind="switch", frais sur chaque unité achetée et vendue, hasard = signal décalé dans le temps), testé avant : comptabilité exacte, effet planté accepté, bruit refusé, signal sans anticipation.
- Conception 2019-2023 : Sharpe 1,49 (+7457 %, pire baisse -78 %) contre 1,21 pour la référence 50/50 (gain +0,28 ≥ 0,2) ; p 0,020 > seuil du lot 0,0083 → REFUSÉE. Examen final non lancé. BTC seul 1,06, panier altcoins seul 1,22.
- Biais de survie du panier d'altcoins : résultat favorable aux altcoins = suspect de toute façon.
- Lot 2 terminé : XMOM-01 refusée (final), REV7-01 refusée, TREND-01 refusée, BREADTH-01 refusée, BAB-01 PASSE (suivi futur en cours), DOMROT-01 refusée. Registre : 19 lignes.

## Lot 3 d'idées (cartes seulement), 2026-12-06
- 6 cartes dans `signals/cartes_lot3.md` : IVOL-01, RESMOM-01, HIGH90-01, VOLREV-01, BABWIDE-01, HOUR-01. Rien n'a été testé. Seuil du lot 0,05/6.
- Orientation tirée du lot 2 : seul BAB-01 (neutre en bêta) a passé ; les filtres de risque échouent ; le momentum brut s'érode.
- BABWIDE-01 = vérification de BAB-01 sur 60 cryptos liquides par date, suspendues comprises (sans biais de survie) ; PAS un test indépendant (mêmes périodes, 30 cryptos incluses).
- HOUR-01 : fenêtre 21-23 h UTC tirée d'une analyse praticienne non revue par des pairs (Quantpedia) ; les articles revus par des pairs trouvent des effets horaires non persistants ; 20 pb de frais par jour rendent l'idée presque certainement non rentable.
- Les citations académiques (Ang et al. 2006, Blitz et al. 2011, George & Hwang 2004, Llorente et al. 2002) sont de mémoire : à vérifier avant de s'y fier.

## Lot 3 : BABWIDE-01 (BAB-01 sur l'univers large sans biais de survie), 2026-12-06 : REFUSÉE
- Univers : 60 cryptos de plus fort volume en dollars (moyenne 30 j, connu à t) parmi 725 paires USDT, suspendues comprises ; 471 cryptos distinctes classées ; règle de BAB-01 inchangée. Test unitaire : univers = top volume, sans lecture du futur.
- Conception 2020-10..2023-12 : Sharpe 0,57, +59 %, pire baisse -47 % (> 35 %), p 0,085 (> 0,0083) → REFUSÉE. Examen final officiel non lancé. À 30 pb : Sharpe 0,44.
- Descriptif (non examen) sur la période récente : Sharpe -2,04, -87 % ; la jambe longue (faible bêta) perd (-61 % en 2025, -74 % en 2026) : sur l'univers large le faible bêta = cryptos qui s'éteignent.
- **Impact sur BAB-01 : le biais de survie explique probablement une grande partie de son résultat (2,06 → 0,57).** Statut de BAB-01 : reste en suivi futur (30 cryptos, règle gelée) mais la confiance baisse : ne pas lui accorder de capital, ni même de démo sur échangeur, avant les 120 jours ET la mise en place d'un suivi parallèle sur l'univers large (à décider).
- Le suivi futur actuel de BAB-01 utilise les 30 mêmes cryptos : il hérite du biais de survie pour le choix de l'univers (liste figée aujourd'hui, mais composée de cryptos connues comme survivantes) ; seule la jambe courte/longue du FUTUR est vraiment hors échantillon.

## Lot 3 : HIGH90-01 et VOLREV-01, 2026-12-06 (seuil du lot 0,0083)
- VOLREV-01 : conception Sharpe -0,52, -50 %, p 0,63 → REFUSÉE.
- HIGH90-01 : conception 2020-10..2023-12 Sharpe 1,73, +384 %, pire baisse -27 %, p 0,001 → PASSE ; examen final 2024-01.. Sharpe 0,23, +8 %, p 0,098 → REFUSÉE. Close.
- Descriptif : corrélation 0,53 avec XMOM-01 ; même érosion (2026 : -19 %). Le momentum/proximité-du-plus-haut passe la conception à cause du marché haussier 2020-2021 puis ne tient pas.
- Registre : 24 lignes. Seule BAB-01 est passée sur deux examens, et BABWIDE-01 (sans biais de survie) l'a fortement affaiblie.
- Restent du lot 3 : IVOL-01, RESMOM-01 (extension du moteur bêta), HOUR-01 (moteur horaire, plausibilité très faible).

## Lot 3 : IVOL-01 et RESMOM-01, 2026-12-06 (seuil du lot 0,0083)
- Moteur bêta étendu : champ `beta_fn` (bêta fourni séparément du score) ; empreintes inchangées pour les idées existantes (BAB-01 vérifiée par test) ; tests plantés (effet planté accepté, bruit refusé), sans anticipation, poids neutres en bêta.
- IVOL-01 : Sharpe -0,17, -41 %, p 0,43 → REFUSÉE. Corrélation 0,25 avec BAB-01.
- RESMOM-01 : conception Sharpe 1,69, +491 %, p 0,001 → PASSE ; examen final Sharpe -0,11, -13 %, p 0,265 → REFUSÉE. Corrélation 0,14 avec BAB-01.
- Lecture : trois idées « momentum » (XMOM-01, HIGH90-01, RESMOM-01) passent 2020-2023 et échouent ensuite ; le faible risque propre n'existe pas (IVOL-01), donc BAB-01 n'est pas une preuve de « l'anomalie du faible risque » : encore une raison de se méfier de lui.
- Registre : 27 lignes. Restent du lot 3 : HOUR-01.

## Suivi parallèle BAB-01 sur l'univers large (forward/babwide), 2026-12-06
- `tradinglab/forward_babwide.py` branché sur `forward` (5e suivi). Règle gelée = BABWIDE-01 : univers à chaque date = 60 cryptos de plus fort volume en dollars (moyenne 30 j) parmi les candidates (top 120 par volume 24 h + celles déjà suivies, BTC toujours) ; mêmes paramètres que BAB-01. Sensibilités : frais 10/30 pb, emprunt 0/30/60 %. Comparaison automatique avec BAB-01 (30 cryptos) sur les jours communs.
- Tests : identique au moteur de test historique (1e-12), décisions en ajout seulement, univers = top volume sans lecture du futur, cryptos disparues gardées (dernier prix) sans être redemandées indéfiniment, nouvelle crypto avec historique rempli.
- **Défaut d'univers trouvé au premier tour et corrigé AVANT tout rendement** : exchangeInfo contient des actions/ETF tokenisés (GOOGLB, QQQB, NVDAB, ... 100+ symboles se terminant par B), de l'or tokenisé (PAXG, XAUT), des stablecoins (BFUSD, RWUSD, U, USDE...) et des jetons enveloppés (WBTC, WBETH). Leur bêta contre BTC est sans sens et dominait la jambe longue de la première décision. Exclusion fixe `listing_lab.is_noncrypto` (liste + motif 3-5 lettres + B, SHIB et BNB exceptés). Dossier forward/babwide effacé et relancé (0 jour de rendement perdu) ; départ : clôture 2026-12-05 ; 119 cryptos stockées.
- Impact sur le test historique BABWIDE-01 (vérifié, descriptif) : retirer ces actifs ne change pas le verdict (conception Sharpe 0,57 → 0,57 ; période récente -2,04 → -2,14). Le test BABWIDE-01 reste REFUSÉ et son univers de test contenait déjà un peu de PAXG (or) en période récente : noté.
- Première décision : long ALGO, JST, INIT, HBAR, PROM, MUB, MMT, KAVA, STRK, ZEC, TRUMP, TRX (6,1 % chacun) ; short FIL, APT, ETHFI, FET, PUMP, PENGU, MARSCOIN, TIA, TAO, UNI, XPL, ZRO (2,2 % chacun). Beaucoup de cryptos peu liquides dans la jambe longue (frais réels > 10 pb probables) : voir la ligne 30 pb du rapport.

## BABSNIPE-01 (BAB-01 « tireur d'élite »), 2026-12-06 : REFUSÉE
- Carte gelée avant le test (`signals/carte_babsnipe.md`) : trois conditions auto-calibrées par médianes glissantes (vent = écart de bêta, soleil = BTC calme, direction = stratégie fantôme positive sur 28 j) toutes vraies, sinon poids à zéro ; critères : >= 25 semaines actives, Sharpe >= 0,5 ET >= BAB-01 sans filtre + 0,2, p <= 0,05 contre le même nombre de semaines tirées au hasard.
- Nouveau moteur « gate » (poids appliqués seulement si une porte est ouverte, stratégie fantôme sans filtre, frais sur chaque variation de poids) testé avant : comptabilité exacte, porte sans anticipation, effet planté accepté, bruit refusé.
- Conception : 24 semaines actives sur 169, Sharpe 0,27 (+8 %) contre 2,06 pour BAB-01 sans filtre ; hasard moyen 0,75 ; p 0,80 → REFUSÉE. Sur l'univers large (descriptif) : pire aussi.
- Descriptif : « soleil » va à l'envers de l'hypothèse (BAB-01 gagne plus quand BTC est agité : +2,59 % par semaine contre +0,81 %). Pas de BABSNIPE-02 sur ces données (règle choisie en regardant les résultats = contaminée) ; seule voie : une version déclarée et suivie sur le futur.
- BAB-01 lui-même n'est pas modifié ; les deux suivis futurs continuent.

## Règle de décision (Version 1), 2026-12-06
- `signals/REGLE_DECISION.md` gelée, empreinte dans `signals/REGLE_DECISION.sha256` (test + `python run_lab.py decision`). Étapes : 0 argent fictif ; 2 démo testnet si au moins UN suivi passe ET (pour BAB-01) l'univers large n'est pas perdant ; 3 très petit réel si au moins DEUX suivis (corrélation < 0,5) passent, 30 jours de démo sans écart de coûts, lecture des vrais frais/emprunts par l'utilisateur, montant que l'utilisateur accepte de perdre en totalité ; arrêt automatique à -25 % du montant alloué.
- Première date de verdict : 2027-04-04 (suivis du 2026-12-05) ; liquidity sweep : 2027-04-05.
- Interdits : modifier une règle en cours, retirer un suivi mauvais, ajouter un suivi et le compter avant 120 jours, décider avant la date, compter des jours avec trous de données.

## Suivi du PORTAGE SIMPLE BTC+ETH (6e suivi), 2026-12-06
- `tradinglab/forward_carry.py` : comptant Binance + perpétuel Hyperliquid vendu, 50/50 BTC et ETH, toujours en position (règle de carry.py, gelée), frais d'entrée une fois, usure 1 %/an, capital engagé affiché à marge 25 % et 100 %. Journal forward/carry/daily.csv (ajout seulement), départ forward/carry/start.json (2026-12-05). Branché sur `forward` après le portage inversé (utilise son comptant).
- Règle de jugement (gelée) : 120 jours ; net > 0 aux deux marges, pire baisse > -5 %, t > 1,65. Tests : base nulle quand comptant = perpétuel, frais d'entrée une seule fois, journal en ajout seulement, verdict PASSE avec financement positif stable et ÉCHOUE avec financement négatif.
- Aperçu rétro (descriptif, non écrit au journal) sur les 90 derniers jours : +4,7 %/an (marge 25 %), +2,9 %/an (marge 100 %).
- Règle de décision v1 inchangée (empreinte intacte) : ce suivi est un 6e suivi qui ne compte qu'après ses propres 120 jours (2027-04-04) ; la table de `decision` l'affiche à part.
- Processus complet pour plus tard : signals/PROCESSUS_PORTAGE.md.

## Bot de portage en MODE TEST, 2026-12-06 (à la demande de l'utilisateur)
- `tradinglab/carry_bot.py` + `python run_lab.py carrybot [--mode dry|testnet] [--capital 200] [--confirm-testnet]`. Une plateforme (Hyperliquid) : UBTC/UETH au comptant acheté + BTC/ETH perpétuel vendu, 50/50, levier 1x (marge 100 %), réserve de 0,3 % pour frais/glissement (bug trouvé par test : sans réserve la 2e jambe était refusée).
- Entrée si financement 30 j annualisé > frais aller-retour amortis (0,23 %) et 7 j > 0. Sorties : moyenne 7 j négative 14 jours de suite, marge < 50 %, perte de 25 % (arrête et crée un fichier STOP). Rééquilibrage si écart > 5 %.
- Frais utilisés : barème de base officiel lu par l'API `userFees` (preneur 4,5 pb perpétuel, 7 pb comptant). Mesuré le même jour : écarts d'achat-vente 0,1 à 0,35 pb.
- Sécurités codées : aucun mode réel, aucune fonction de retrait/transfert, testnet exige HL_ACCOUNT + HL_API_SECRET (clé agent de démo) + --confirm-testnet. Mode dry = aucun ordre, données publiques en lecture.
- Non exécuté ici : l'adaptateur testnet (réseau testnet non autorisé, pas de clé, SDK non installé). Testés : logique, papier, état, arrêts (10 tests, total 110). Essai à blanc sur données réelles : 199,87 $ après frais d'entrée de 0,115 $.
- ATTENTION règle de décision v1 : « aucune démo avant le verdict » (2027-04-04). Le bot n'est branché sur aucune tâche planifiée ; le lancer en testnet avant est une décision explicite de l'utilisateur, à consigner ici.
- Bot de portage branché sur la tâche quotidienne (2026-12-06) : `forward.run()` appelle `carry_bot.run("dry", 200.0)` (mode écrit en dur, test dédié), erreurs dans forward/carry_bot/erreur.txt ; le prompt de la tâche lit le journal et signale un éventuel fichier STOP. Premier passage planifié : 2026-12-07 01:17 UTC. Le bot est un essai de mécanique, il ne compte pas pour la règle de décision.

## Bot BAB-01 en SIMULATION, 2026-12-06
- `tradinglab/bab_bot.py` + `python run_lab.py babbot` : exécute en papier, sur les perpétuels Hyperliquid, les décisions GELÉES du suivi BAB-01 (forward/bab/decisions.csv). Aucun signal recalculé, aucun mode testnet ni réel, aucune clé. Branché sur le suivi quotidien après le bot de portage ; erreurs dans forward/bab_bot/erreur.txt.
- Coûts réels ajoutés : remplissage au meilleur prix du carnet (demi-écart médian mesuré 0,54 pb sur 24 cryptos, max 6,8 pb pour AXS/ALGO), frais preneur 4,5 pb, financement horaire réel (acheteur paie, vendeur reçoit), ordre minimal supposé 10 $ (à vérifier), brut 1x de 200 $.
- Constat important : 6 des 30 cryptos de la liste n'ont PAS de perpétuel actif sur Hyperliquid (MANA, GRT, VET, EOS, THETA, FTM ; FTM retirée). Leur poids reste en espèces et rompt la neutralité en bêta (premier passage : 13,8 % non exécuté, MANA étant dans les achats). Cela n'invalide pas BAB-01 mais signale qu'une exécution réelle sur cette plateforme n'est pas identique à la règle testée ; restreindre le classement à l'univers négociable = autre règle = nouvelle idée (BABHL-01), jamais en silence.
- Premier passage dans le dépôt : décision du 2026-12-05, 9 positions, brut 172 $, net +48 $, frais 0,078 $. Essai de mécanique : ne compte pas pour la règle de décision.

## Incident 2026-12-07 : les tâches planifiées ne peuvent pas pousser
- Le suivi quotidien (01:17 UTC) et le footprint (03:41 UTC) ont tourné mais leur `git push` a été refusé (403 : le dépôt n'est pas dans les sources autorisées de la tâche planifiée). Leurs commits sont restés dans des conteneurs temporaires, donc perdus.
- Réparation du jour : le suivi a été relancé à la main depuis la session principale (06:06 UTC) et poussé ; les décisions sont rattrapées par construction (journaux en ajout seulement, calculés à partir des prix connus). Le footprint du 7 décembre n'a pas été rattrapé (état dans forward/footprint/state.json inchangé : il reprendra au même point).
- Correction annexe : `bab_bot` et `carry_bot` réessayent maintenant après une erreur 429 (trop de requêtes), qui avait coupé un passage du bot BAB-01.

## Défaut corrigé : archive des bougies M5 du liquidity sweep, 2026-12-07
- Symptôme : le rapport affichait « nouvelles bougies M5 : -18078 ». Cause : `record_bars` convertissait l'index en millisecondes en supposant une précision en nanosecondes ; avec pandas 3 (précision en millisecondes) les horodatages étaient divisés par 10^6 une fois de trop (ex. 1793993 au lieu de 1793993000000). Trois bougies voisines partageaient la même clé, donc le 2e passage en a supprimé environ les deux tiers (8641 lignes -> 2632 par crypto).
- Impact : AUCUN sur le jugement. L'archive est un simple enregistrement ; la stratégie et le journal des trades (trades.csv, 0 trade) utilisent les bougies téléchargées à chaque passage, jamais cette archive.
- Correction : horodatage en ms indépendant de la précision de l'index (+ test pour ms/us/ns). Les 3 fichiers corrompus ont été supprimés et réécrits proprement depuis le téléchargement du jour : 8640 bougies par crypto (2026-11-07 -> 2026-12-07), clés uniques. Les anciens fichiers restent dans l'historique git (commits 167912b, 768c5ae).

## Carte CARRYWIDE-01 (portage élargi), 2026-12-07
- `signals/carte_carrywide.md` écrite, NON testée. Deux constats avant tout test : (1) volume 24 h du comptant Hyperliquid quasi nul (UBTC 97 $, UETH 0 $, USOL 888 $, UAVAX 0 $) : le portage sur UNE plateforme n'est pas élargissable, et même BTC/ETH y reposent sur des cotes de teneurs de marché ; correction à mes affirmations précédentes sur l'écart du comptant UBTC (profondeur affichée mesurée, mais presque aucun échange réel). (2) « 10 actifs toujours en position » a déjà été mesuré, moins bon que BTC+ETH (+2,9 % contre +5,0 % sur la partie jamais vue) : données consommées, donc seul un suivi futur est propre.
- Règle déclarée : 6 plus liquides sur Binance comptant (30 j) avec perpétuel Hyperliquid, poids égaux, réévaluation mensuelle, deux plateformes, 120 jours, comparée au portage simple.

## ETFTREND-01 (tendance mensuelle, 5 ETF), 2026-12-07
- Carte gelée et moteur testé avant le premier passage (commit 4bd34bf). Un seul passage par étape, inscrit au registre (essais 27 et 28).
- Conception 2005-10 → 2009-12 (inclut 2008) : Sharpe 1,20 contre 0,58 pour garder les 5 actifs, pire baisse −17 % contre −37 %, p = 0,004 → PASSE. Examen final 2010 → 2026 : Sharpe 0,87 contre 0,95, rendement +143 % contre +299 %, pire baisse −12 % contre −23 %, p = 0,40 (indiscernable du hasard) → REFUSÉE.
- Lecture : la règle réduit la pire baisse (environ de moitié) mais ne bat pas le B&H en rendement ni en Sharpe, et son timing n'est pas distinguable du hasard hors de la crise de 2008. C'est un réducteur de risque, pas une source de profit supplémentaire. L'examen final n'était pas vierge (chasse ETF antérieure). Règle non modifiée ; rapport_etftrend_2026-12-07.md.

## BAB-02 : deux variantes suivies sur le futur, 2026-12-07
- Mesure préalable (descriptive, règle BAB-01 inchangée) : le financement réel d'Hyperliquid n'aide pas BAB-01 : −1,3 %/an net (jambe longue −3,7 %, courte +2,4 %, couverture 68 % du poids). Sharpe 0,71 → 0,66 sur 2023-07 → 2026-12. Mon hypothèse « le financement est un vent arrière » est donc réfutée (petit vent contraire). Aucune règle changée à cause de ce chiffre.
- `signals/carte_bab2.md` gelée avant tout suivi : BAB2-A (rééquilibrage 14 jours), BAB2-C (univers négociable sur Hyperliquid : 24 des 30 cryptos, liste figée dans forward/bab2/hl_universe.json ; absents : MANA, GRT, VET, EOS, THETA, FTM). Signal inchangé. Aucun test historique (données BAB-01 consommées).
- `tradinglab/forward_bab2.py` (journaux en ajout seulement forward/bab2/<A|C>/decisions.csv, rapport forward/bab2/rapport.md), branché sur `forward`, erreurs dans forward/bab2/erreur.txt. Jugement après 120 jours : mêmes critères que BAB-01 avec t > 1,96 (deux variantes) ET Sharpe ≥ celui de BAB-01 + 0,2 sur les mêmes jours ET net > 0 à 30 % d'emprunt. Départ 2026-12-06. Ne compte pas pour REGLE_DECISION v1.
- Bugs trouvés par les tests avant le premier passage : forme du masque d'univers (DataFrame), statistiques sur série vide, dossier de départ non créé au premier lancement.

## Sources externes branchées, 2026-12-07
- Hôtes autorisés (lecture seule, sans clé de trading) : pro-api.coinmarketcap.com (la liste des cryptos, y compris inactives, marche sans clé ; le reste exige une clé valide : celle enregistrée est refusée, « 10_perc_off_yearly_cmc » fourni ensuite est un code de réduction, pas une clé), api.bybit.com (BLOQUÉ par pays depuis cet environnement : 403), www.okx.com (OK), api.coingecko.com (OK, ping).
- Première mesure OKX contre Hyperliquid (financement des perpétuels, 95 jours communs, 2026-09 → 2026-12 ; OKX n'en donne pas plus loin) : BTC OKX 5,1 %/an contre HL 8,2 % (écart −3,1 %/an, corrélation journalière 0,39) ; ETH 3,2 % contre 7,3 % (−4,0 %, 0,61) ; SOL 2,8 % contre 5,5 % (−2,6 %, 0,60). Sur les 30 derniers jours : BTC 3,5 % contre 6,6 %, ETH 0,7 % contre 4,4 %, SOL 1,2 % contre 1,4 %. Lecture : le financement d'Hyperliquid est plus élevé que celui d'OKX d'environ 3 %/an sur cette période ; un écart de cette taille, avant frais et avant le coût de la marge sur deux plateformes, ne pèse pas lourd. Mesure descriptive, non écrite au registre.
- CoinGecko (API publique, sans clé) : l'historique est limité aux 365 derniers jours (erreur 10012 pour `days=max`, 2026-12-07). Impossible de reconstruire un univers sans biais de survie sur 2020-2026 avec ce plan ; la vérification du biais reste BABWIDE-01 (725 paires USDT de Binance, suspendues comprises ; conception Sharpe 0,57, derniers mois −2,14). Correction à mon message précédent : je présentais CoinGecko comme source de cryptos disparues avec historique ; ce n'est pas le cas en gratuit. Un historique complet demande un plan payant (CoinGecko ou CoinMarketCap), non souscrit.

- 2026-12-07 TOM-01 (tournant du mois, SPY) : conception REFUSÉE (Sharpe 0,50, p=0,054 > 0,05). Final non lancé. Essai n°29 au registre. Pas de réglage a posteriori.
- 2026-12-07 XCTRY-01 (momentum 17 ETF pays, données vierges) : conception REFUSÉE (Sharpe 0,04, pire baisse -72 %, p=0,064). Final non lancé. Essai n°30. Note: sl.stats annualise en 365 jours (TOM-01 corrigé ~0,42, verdict inchangé).
- 2026-12-07 TREND-DEMO : bot de suivi de tendance en simulation (Turtle 55/20, arrêt 2 ATR, risque 1 %/position, plafond 6 %), 8 perpétuels HL, 200 $ fictifs, branché sur forward.py (erreurs -> forward/trend_bot/erreur.txt), commande run_lab.py trendbot. Hors règle v1, démo d'observation. Compare toujours au panier acheter-garder. 1er passage : aucune cassure (tous les actifs à 10-16 % du bas de leur canal 55 j).
- 2026-12-07 TURTLE-01 (règle de la démo de tendance sur 2019-2023, long+short) : conception REFUSÉE (Sharpe 1,28 mais pire baisse -57 %, p=0,115 ; hasard du sens médian 1,15). Mois haussiers +13,7 %, mois baissiers -3,8 %. Final non lancé. Essai n°31. La démo de tendance continue en observation, sans validation.
- 2026-12-07 TURTLE-02 (règle composée : filtre SMA200, arrêt suivi 3 ATR, frein de baisse, plafond 3/côté) : conception vierge 2015-2018 PASSE (Sharpe 1,88, DD -6 %, p=0,005) et final 2024-2026 PASSE (Sharpe 0,93, DD -9 %, p=0,015). Gagne dans les mois haussiers et baissiers. Essais 32-33. Limites : ajouts choisis après l'échec de TURTLE-01, coûts 2015-2017 sous-estimés, final non vierge. Suite : suivi en direct fictif.
- 2026-12-07 MM-01 (market making simulé, flux HL 60 min) : conception REFUSÉE (net -23,78 $, 2114 exécutions, sélection adverse -3,3 pb vs capture +0,3 pb). Limite : carnet peu fréquent (cotations périmées) -> surestime la sélection adverse. Final non lancé. Essai n°34. Idée de suite : MM-02 avec flux bbo continu.
- 2026-12-07 turtle2_bot : TURTLE-02 branché en simulation (200 $ fictifs, 8 perpétuels HL, forward/turtle2_bot/, commande run_lab.py turtle2bot, erreurs -> erreur.txt) à côté de trend_bot (règle simple, pour comparer). Suivi 120 jours minimum avant toute idée d'argent réel. 1er passage : aucune cassure fraîche, 0 position.

## 2026-12-10 · lot M15 + TimesFM
- M15-A/B/C/D (15 minutes, 20 cryptos, conception 2021-06→2023-12) : toutes refusées (essais 35 à 38). B a un gain avant frais (+31 pb/jour) mais ~7× inférieur aux frais taker.
- M15V-01 (TimesFM prévoit la volatilité) : refusée (essai 39) ; meilleur que EWMA en moyenne (QLIKE 0,317 vs 0,350) mais p = 0,29 ; 80 semaines seulement à cause de 3 jours manquants (non corrigé : règle gelée).
- TimesFM 2.5 installé dans le conteneur (pip, hôtes Hugging Face autorisés dans l'environnement). Rapport : rapport_m15_2026-12-10.md.
- M15T-01 (TimesFM direction + risque, hebdomadaire, 20 cryptos) : refusée (essai 40) : Sharpe −0,30, p 0,63 ; pas d'examen final.

## 2026-12-10 · PORTEFEUILLE-01 (combinaison)
- Combinaison à 1/3 de TURTLE-02, BAB-01, portage BTC+ETH (descriptif, pas un examen) : 2023-05→2026-12, +13,1 %/an, Sharpe 1,49, pire baisse −6,4 % ; corrélations ≈ 0. La règle 1/vol (82 % au portage) abandonnée. BAB-01 −29 % en 2026, fragile (biais de survie).
- Suivi : `python3 run_lab.py portefeuille` (somme des journaux des 3 bots). Consignes : PORTEFEUILLE01_CONSIGNES.md.

## 2026-12-27 : contrôleur en lecture seule
Ajout de tradinglab/controleur.py, run_controleur.py, controleur/. Observe et signale (intégrité des règles, STOP/erreurs, limites des bots, fraîcheur, prix BTC). Aucune règle ni position modifiée ; aucun apprentissage qui change une stratégie.

## 2026-12-27 : auditeur backtest contre simulation
Ajout de tradinglab/auditeur.py et controleur/backtest_ref.json (figé, antérieur au suivi). Section ajoutée au rapport du contrôleur. Lecture seule.

## 2026-12-27 : REGIME-01 (bot par régime)
Carte gelée puis conception : REFUSÉE (Sharpe 0,04, net -12 %, p 0,72 ; momentum seul 1,50, 50/50 0,81). Pas d examen final. Détails : rapport_regime_2026-12-27.md.

## 2026-12-27 : CANDLE-01 (bougies de retournement avec confirmation)
Carte gelée puis conception : REFUSÉE (Sharpe 0,04, p 0,30, 1479 trades, net moyen +0,12 % par trade, achats nuls, ventes +0,33 %). Exposition brute moyenne 1,9x non plafonnée (limite du moteur, non corrigée). Pas d examen final. Rapport : rapport_bougies_2026-12-27.md.

## 2026-12-27 : VOLSHOCK-02 (levier extrêmes + bande sur VOLSHOCK-01)
Carte gelée puis conception : REFUSÉE (Sharpe 0,54 mais pire baisse -68 % et p 0,112). Rotation 0,127 -> 0,083 ; gain par unité 13,5 -> 120 pb. Pas d examen final. Rapport : rapport_volshock2_2026-12-27.md.

## 2026-12-27 : VOLSHOCK-03 (6+6 cryptos, bande 40 %)
Conception : REFUSÉE (Sharpe 0,10, net -11 %, pire baisse -59,5 %, p 0,307). Sharpe brut 0,16 = celui de VOLSHOCK-01 : le gain de VOLSHOCK-02 venait de la concentration. Famille VOLSHOCK close. Rapport : rapport_volshock3_2026-12-27.md.

## 2026-12-27 : lot GAINBRUT (LEAD-01, DBETA-01)
Conception : LEAD-01 REFUSÉE (gain brut -1,3 pb par transaction), DBETA-01 REFUSÉE (Sharpe brut 0,12). Aucun gain avant frais trouvé. Pas d examen final. Rapport : rapport_gainbrut_2026-12-27.md.

## 2026-12-27 : FXV-01 (écart de financement Hyperliquid contre OKX)
Carte gelée puis faisabilité 96 jours : +1,54 % net (≈6 %/an), Sharpe 0,87, baisse -3,3 % ; frais x2 +0,41 %, retard 1 j -0,81 % ; persistance corr 0,47. Aucun verdict de validation. Suivi futur forward/fxv à partir du 2026-12-28 (run_fxv.py). Rapport : rapport_fxv_2026-12-27.md.

## 2026-12-27 : STABLE-01 (offre de stablecoins -> exposition BTC)
Conception 2019-2023 : REFUSÉE (Sharpe 1,25 contre 1,06 acheter-garder, +0,19 < 0,2 ; baisse 0,86 x ; p 0,13). Pas d examen final. Rapport : rapport_stable_2026-12-27.md. DefiLlama (stablecoins.llama.fi) ajouté à l environnement.

## 2026-12-27 : STABLE-02 (ETH) et STABLE-03 (SOL), offre de stablecoins de la chaîne
Conception : ETH Sharpe 1,06 contre 1,09, p 0,23, REFUSÉE ; SOL Sharpe 0,92 contre 0,26, p 0,095 (alpha 0,025), REFUSÉE. Pas d examen final. Rapport : rapport_stable2_2026-12-27.md.

## 2026-12-27 : rendement des stablecoins (descriptif)
3 à 5 %/an (Aave 3,1-3,6, sUSDS 3,8, sUSDe 4,8, Maple 4,9) contre bon du Trésor 13 sem. 3,77 % (12 mois). Pas de supériorité au sans-risque. yields.llama.fi ajouté à l environnement. Rapport : rapport_rendement_stable_2026-12-27.md.

## 2026-12-27 : YIELDROT-01 (rotation de prêt de stablecoins)
PASSE conception (12,45% contre 6,92% moyenne, p 0,002) ET final (4,97% contre 3,14% moyenne et 3,82% bon du Trésor, p 0,002), 11 pools survivants, frais supposés 0,10%. Limites : survivants, risque non mesuré. Rapport : rapport_yieldrot_2026-12-27.md.
