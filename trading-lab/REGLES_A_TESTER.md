# Règles à tester vous-même (simulation / compte démo seulement)

Ceci n'est pas un conseil financier. Ce sont les 3 règles qui ont passé les examens du laboratoire sur le passé. Aucune n'est prouvée sur le futur : testez-les en démo ou sur papier, jamais avec de l'argent réel avant plusieurs mois de suivi. Ne changez aucun paramètre après avoir vu un résultat : si vous voulez une variante, écrivez-la AVANT et comptez-la comme un nouvel essai.

## Règle 1 · TURTLE-02 (tendance, achat ET vente)
**Marchés :** BTC, ETH, SOL, BNB, XRP, DOGE, AVAX, LINK (contrats perpétuels). **Bougies :** journalières (clôture à 00:00 UTC). **Une seule décision par jour, à la clôture.**

1. **Direction autorisée** : calculez la moyenne des 200 dernières clôtures (SMA 200). Si la clôture est au-dessus → seuls les achats (long) sont permis. Si elle est en dessous → seules les ventes (short).
2. **Entrée** : long si la clôture dépasse le plus haut des 55 jours précédents ; short si elle passe sous le plus bas des 55 jours précédents (et direction autorisée). Ordre exécuté à l'ouverture suivante.
3. **Arrêt initial** : prix d'entrée − 3 × ATR(20) pour un long ; + 3 × ATR(20) pour un short. ATR(20) = moyenne sur 20 jours de max(haut−bas, |haut−clôture veille|, |bas−clôture veille|).
4. **Arrêt suivi** : après l'entrée, l'arrêt suit le meilleur cours de clôture (plus haut pour un long, plus bas pour un short) à 3 × ATR de distance ; il ne recule jamais.
5. **Sortie** : arrêt touché, OU clôture sous le plus bas des 20 jours précédents (long) / au-dessus du plus haut des 20 jours précédents (short).
6. **Taille d'une position** : risque = 1 % du compte (distance prix d'entrée − arrêt × quantité = 1 % du compte). Si la baisse depuis le plus haut du compte est ≥ 15 % : 0,5 % ; ≥ 30 % : 0,25 %.
7. **Limites** : valeur d'une position ≤ 50 % du compte ; risque ouvert total ≤ 6 % ; exposition brute ≤ 2× le compte ; au plus 3 positions longues et 3 courtes ; ordre minimal 10 $.
8. **Arrêt général** : si le compte perd 25 % depuis le départ, tout fermer et s'arrêter.
**Frais à compter :** 4,5 pb par ordre (preneur) + 2 pb de glissement ; financement réel des perpétuels (les acheteurs paient, les vendeurs reçoivent).
**Résultats du laboratoire :** conception 2015-2018 Sharpe 1,88, rendement +76 %, baisse −6 % ; examen 2024-2026 Sharpe 0,93, +28 %, baisse −8,5 % ; ≈ +9 %/an. Positive dans les mois de hausse comme de baisse.
**À savoir :** pas de position pendant de longues périodes (le bot est à 200 $ sans position depuis le départ) ; construit après l'échec de TURTLE-01 ; coûts avant 2018 sous-estimés.

## Règle 2 · BAB-01 (parier contre le bêta, neutre au marché)
**Marchés :** 30 cryptos (BTC sert de référence, exclu du classement) : ETH BNB XRP ADA DOGE LTC LINK DOT TRX ATOM XLM BCH ETC FIL ALGO NEAR AAVE SAND MANA AXS GRT SOL AVAX UNI VET EOS ICP THETA FTM. **Fréquence :** une fois par semaine (tous les 7 jours), à la clôture UTC.

1. Pour chaque crypto, calculez son **bêta sur 90 jours contre BTC** = covariance(rendements journaliers crypto, rendements BTC) / variance(rendements BTC).
2. Classez les cryptos par bêta. **Achetez les 20 % de bêtas les plus faibles** (6 cryptos), **vendez les 20 % de bêtas les plus forts** (6 cryptos), poids égaux dans chaque jambe.
3. Réglez les deux jambes pour que **(part achetée × bêta moyen acheté) = (part vendue × bêta moyen vendu)**, avec part achetée + part vendue = 1 (exposition brute 1× le compte, bêta net zéro). Plancher de bêta : 0,05.
4. Détenez 7 jours, puis recommencez. Si moins de 10 cryptos sont disponibles, restez à plat.
**Frais à compter :** 10 pb par côté sur la rotation ; en plus l'emprunt de la jambe vendue et le financement (non comptés dans le test : à ajouter).
**Résultats du laboratoire :** conception 2020-2023 Sharpe 2,06 ; examen 2024-2026 Sharpe 0,79 (+57 %, baisse −33,5 %).
**À savoir :** brique fragile. Testée sur 60 cryptos sans survivants, le Sharpe tombe à 0,57 et l'essai est refusé : une bonne partie du résultat vient du fait que l'on a choisi des cryptos qui ont survécu. L'année 2026 est à −29 %. En démo, seules 24 de ces 30 cryptos ont un contrat perpétuel sur Hyperliquid.

## Règle 3 · Portage BTC+ETH (loyer du financement, neutre en prix)
**Marchés :** BTC et ETH, 50 % chacun du capital engagé.

1. Achetez du BTC et de l'ETH **au comptant** (montant X).
2. Vendez en **contrat perpétuel** le même montant X de chaque (levier 1×, marge 100 % de X ou 25 % si vous acceptez plus de risque de liquidation).
3. Le prix se compense : ce qui reste est le **financement** payé par les acheteurs du perpétuel aux vendeurs, toutes les heures. Gardez la position tant que le financement annuel moyen reste positif (sortir si négatif 14 jours de suite).
4. Contrôle : si le perpétuel et le comptant s'écartent de plus de 5 %, ou si la marge tombe sous 50 % du minimum, rééquilibrez ou fermez.
5. **Arrêt général** : perte de 25 % du montant alloué → fermer les deux jambes.
**Frais à compter :** 10 pb comptant + 6 pb perpétuel à chaque entrée et sortie ; rééquilibrage ≈ 1 %/an.
**Résultats du laboratoire :** ≈ +10 %/an sur 2023-2026 avec très peu de baisse (−0,7 %) ; financement récent 6,4 %/an.
**À savoir :** le Sharpe très élevé est trompeur : il ne contient pas les risques rares (liquidation de la jambe vendue en cas de hausse brutale, panne ou faillite d'une plateforme, financement durablement négatif).

## Répartition et contrôle
Un tiers du capital fictif par règle (ex. 3 × 200 $). Pas de rééquilibrage manuel entre les règles sans l'écrire d'abord. Si le total perd 15 %, arrêtez tout et notez pourquoi.
Mélange à parts égales, 2023-05 → 2026-12 : ≈ +13 %/an, Sharpe 1,49, baisse maximale −6,4 % ; corrélations entre règles ≈ 0. (Descriptif, parts choisies après coup.)

## Comment les tester honnêtement
1. **Papier ou compte démo (testnet) uniquement.** Notez chaque décision AVANT de voir le prix suivant (date, heure, ordre).
2. **Au moins 120 jours.** Un mois ne prouve rien.
3. **Notez tous les frais et le financement réels**, pas ceux supposés.
4. **Ne changez rien en cours de route.**
5. **Jugez** sur : rendement net > 0, Sharpe > 0,5, pire baisse moins de −25 %, et chaque règle séparément. Si une règle échoue, elle est abandonnée, pas « réglée ».
6. **Comparez** toujours à : ne rien faire, et à acheter-garder les mêmes cryptos.
7. Avant tout argent réel : montant dont la perte totale est sans conséquence, et seulement après des mois de suivi positif.

*Code complet dans le dépôt : `tradinglab/turtle2.py`, `turtle2_bot.py`, `bab_bot.py`, `carry.py`, `carry_bot.py` ; règles détaillées : `TURTLE2_REGLES_ET_CODE.md`, `signals/cartes_lot2.md`, `PORTEFEUILLE01_CONSIGNES.md`.*
