# Lot 2 : six cartes d'idées (écrites AVANT tout calcul, aucune donnée regardée)

Date : 2026-12-06 · Statut de toutes les cartes : **À TESTER, rien n'a été exécuté** · Seuil de hasard du lot : 0,05 / 6 = **0,0083** (à appliquer à toutes les idées du lot ; le code applique aujourd'hui 0,05 seul aux moteurs « overlay » et « season » : à corriger avant de lancer).

## Idées écartées AVANT d'écrire une carte (et pourquoi)
- **Retour à la moyenne ETH/BTC et paires de cryptos** : déjà testé (31 cryptos/BTC, 4 échelles, NOTES.md) → refusé. Rouvrir serait un balayage déguisé.
- **Asymétrie (skewness) réalisée** : même famille que MAXLOT-01 (refusée) ; très corrélée, n'apporte pas d'information nouvelle.
- **Funding extrême comme signal contraire** : les données Hyperliquid depuis 2023 sont consommées par funding_xs et BASIS-01 : pas de passé vierge. Seul le suivi futur peut juger.
- **Effet de fin de mois, effet des « halvings »** : aucune source vérifiée trouvée ; un halving = 3 événements seulement (inutilisable statistiquement).
- **Flux de stablecoins, données en chaîne (on-chain), annonces** : indisponibles ici.

---

## XMOM-01 · Momentum transversal à 4 semaines
- **Hypothèse** : les cryptos qui ont le plus monté sur 28 jours continuent à surperformer la semaine suivante ; les plus faibles continuent à sous-performer. Acheter les 20 % les plus hauts, vendre les 20 % les plus bas.
- **Mécanisme** : sous-réaction à l'information et attention qui s'étale (investisseurs particuliers qui suivent les gagnants). Documenté sur crypto : Liu, Tsyvinski & Wu (2022), momentum à 1–4 semaines (**à re-vérifier dans l'article avant le test** : je cite de mémoire).
- **Ce qui peut le faire disparaître** : capital qui l'arbitre ; retournements brutaux (« momentum crashes ») après des krachs.
- **Données** : panel Binance comptant quotidien (30 cryptos, déjà en cache). Biais de survie : flatte le momentum (on n'a que les gagnantes durables).
- **Règle** : score = rendement sur 28 jours (clôture t-28 → t) ; paniers 20 %/20 % ; rééquilibrage 7 jours ; frais 10 pb ; **une seule variante** (28 jours).
- **Moteur** : « classement » existant. **Conception** 2020-10 → 2023-12 ; examen final 2024-01 →.
- **Arrêt** : critères standard (Sharpe ≥ 0,5, net > 0, DD ≥ −35 %, p ≤ 0,0083).
- **Plausibilité** : concurrence élevée (idée très connue) ; probabilité a priori de passer : faible à moyenne.

## REV7-01 · Retour à la moyenne à 1 semaine
- **Hypothèse** : les cryptos qui ont le plus monté sur 7 jours sous-performent la semaine suivante ; les plus faibles rebondissent. Acheter les plus faibles, vendre les plus fortes.
- **Mécanisme** : pression d'achat/vente temporaire de détail et de liquidité (les teneurs de marché sont payés pour absorber) ; documenté sur actions à 1 semaine/1 mois (Jegadeesh 1990 ; Lehmann 1990).
- **Remarque d'honnêteté** : XMOM-01 (28 j) et REV7-01 (7 j) portent sur deux horizons ; si les deux « passaient », il faudrait expliquer pourquoi sans se raconter une histoire a posteriori. Les deux comptent dans le seuil du lot.
- **Règle** : score = −(rendement 7 jours) ; mêmes paniers 20 %/20 % ; rééquilibrage 7 jours ; frais 10 pb ; une seule variante.
- **Moteur** : « classement ». **Périodes** : comme XMOM-01.
- **Arrêt** : critères standard ; p ≤ 0,0083.
- **Plausibilité** : le rééquilibrage hebdomadaire laisse peu de marge face à 10 pb de frais ; a priori faible.

## TREND-01 · Suivi de tendance de BTC/ETH (taille de position)
- **Hypothèse** : détenir BTC+ETH seulement quand leur prix est au-dessus de sa moyenne 100 jours, sinon rester en liquidités, réduit la perte maximale sans détruire le rendement.
- **Mécanisme** : les tendances crypto durent (marchés baissiers longs, hausses auto-entretenues) ; c'est de la gestion du risque, pas de la prédiction fine. VOLMGMT-01 a échoué parce que la volatilité réagit trop tard ; ici on teste la tendance.
- **Règle** : exposition 1 si clôture du portefeuille 50/50 > moyenne mobile 100 jours (clôture t), sinon 0 ; mise à jour tous les 7 jours ; frais 10 pb ; une seule fenêtre (100).
- **Moteur** : « overlay » existant. Comparaison à l'acheter-garder ET à l'acheter-garder à exposition moyenne égale ; Sharpe géré ≥ acheter-garder + 0,2 ; DD ≤ 0,8 × celui de la référence à exposition égale ; p ≤ 0,0083 (rotation de l'exposition). **Conception** 2019-2023 ; final 2024 →.
- **Plausibilité** : très connue, peu de coût de capacité ; le risque est la période 2019-2023 (un marché haussier et un krach) : peu d'épisodes indépendants (≈ 3 cycles) ; a priori moyenne, mais statistiquement fragile quoi qu'il arrive.

## BREADTH-01 · Largeur de marché comme interrupteur sur BTC
- **Hypothèse** : quand moins de 40 % des 30 cryptos sont au-dessus de leur moyenne 50 jours, BTC est plus risqué ; rester en liquidités ces semaines-là améliore le rapport rendement/risque.
- **Mécanisme** : la participation étroite précède les retournements (idée classique sur actions) ; un marché porté par quelques actifs est fragile.
- **Règle** : largeur = part des cryptos disponibles à la date t avec clôture > moyenne 50 j ; exposition BTC = 1 si largeur ≥ 40 %, sinon 0 ; mise à jour 7 jours ; frais 10 pb ; **seuil 40 % fixé ici**, aucune variante.
- **Moteur** : « overlay » (actif = BTC seul : nécessite un petit changement du code pour choisir l'actif ; à faire AVANT le test, sans regarder les résultats). Mêmes critères que TREND-01.
- **Plausibilité** : très corrélée à TREND-01 (les deux se déclenchent dans les mêmes krachs) ; si les deux passent, ce n'est probablement qu'une seule découverte. A priori faible à moyenne.

## BAB-01 · « Parier contre le bêta » (long bêta faible, short bêta fort), neutre en bêta
- **Hypothèse** : les cryptos à faible bêta contre BTC ont un meilleur rendement ajusté du bêta que celles à fort bêta.
- **Mécanisme** : les investisseurs sans levier cherchent le rendement en achetant les actifs à fort bêta, qui deviennent trop chers (Frazzini & Pedersen, 2014, sur actions). Distinct de LOWVOL-01 (refusée) car on neutralise le bêta : LOWVOL-01 était biaisée par un bêta plus fort sur la jambe courte.
- **Règle** : bêta = pente de la régression du rendement quotidien de la crypto sur celui de BTC, sur 90 jours ; jambe longue = 20 % de bêtas les plus faibles, jambe courte = 20 % les plus forts ; poids de chaque jambe divisés par son bêta moyen (somme des bêtas longs = somme des bêtas courts) ; 7 jours ; frais 10 pb.
- **Moteur** : « classement » **avec pondération neutre en bêta : à ajouter au code et à tester (test unitaire planté) AVANT le test réel.**
- **Plausibilité** : BTC exclu du panier ; biais de survie flatte les fort-bêta durables ; a priori faible à moyenne.

## DOMROT-01 · Rotation BTC ↔ altcoins selon la force relative à 30 jours
- **Hypothèse** : si BTC a battu le panier équipondéré des autres cryptos sur 30 jours, détenir BTC la semaine suivante ; sinon détenir le panier d'altcoins.
- **Mécanisme** : cycles de « saison des altcoins » : le capital se déplace par vagues ; la force relative persiste (sous-réaction de la rotation).
- **Règle** : comparer rendement 30 j de BTC et moyenne des rendements 30 j des autres cryptos (clôture t) ; détenir le gagnant 7 jours ; frais 10 pb ; une seule fenêtre (30).
- **Moteur** : à ajouter : série long-seulement « commutation » ; référence = moitié BTC/moitié panier (acheter-garder). Critère : Sharpe ≥ référence + 0,2 et net > 0 ; hasard = commutation décalée dans le temps ; p ≤ 0,0083.
- **Plausibilité** : un seul paramètre binaire ; peu d'indépendance (cycles lents) ; biais de survie sur le panier d'altcoins (le panier est composé de survivantes) : **fortement favorable aux altcoins**, donc un résultat positif en faveur des altcoins serait suspect.

---

## Ordre proposé de test (justifié par le coût de mise en œuvre, pas par l'espérance de gain)
1. XMOM-01, REV7-01 (moteur prêt) · 2. TREND-01 (moteur prêt) · 3. BREADTH-01 (petite extension) · 4. BAB-01, DOMROT-01 (nouveau moteur + test unitaire d'abord).
Avant le lancement : appliquer le seuil du lot (0,0083) à tous les moteurs.
