# M15-LOT · Lot de 4 stratégies en bougies de 15 minutes sur 20 cryptos

Date : 2026-12-10 · Statut : carte gelée AVANT tout calcul de rendement. Demande de l'utilisateur : trouver une stratégie en 15 minutes, sur plusieurs cryptos (jusqu'à 20), avec règles écrites, test, puis consignes détaillées. On teste donc UN lot de 4 idées déclarées ici ; aucune autre variante ne sera essayée. Seuil de hasard corrigé pour 4 idées : p ≤ 0,05 / 4 = **0,0125** à la conception.

## Données
Binance spot (data-api.binance.vision), bougies 15 minutes (ouverture, plus haut, plus bas, clôture, volume en USDT), 2021-06-01 → aujourd'hui.
20 cryptos : BTC ETH BNB XRP ADA DOGE SOL LTC LINK AVAX DOT TRX ATOM ETC XLM BCH UNI NEAR FIL AAVE.
Limites connues : cryptos survivantes (choisies parce qu'elles existent encore et sont grandes) ; prix spot Binance utilisés comme proxy des perpétuels ; financement des perpétuels ignoré (petit sur des détentions de 4 à 8 heures, mais non nul) ; pas d'emprunt de la jambe courte comptabilisé.

## Exécution (identique pour les 4 idées)
- Décision à la clôture de la bougie t (seules les données jusqu'à la clôture t servent).
- Ordres exécutés à l'OUVERTURE de la bougie t+1.
- Rendement de chaque bougie = ouverture(s+1) / ouverture(s) − 1 pour la position détenue pendant s.
- Frais : 4,5 pb (taker) + glissement 2 pb = 6,5 pb par côté, appliqués à la rotation (somme des changements de poids en valeur absolue).
- Portefeuille : exposition brute 1 (somme des |poids| = 1). Idées A, B, D : neutres en dollars (0,5 acheté, 0,5 vendu). Idée C : directionnelle (chaque crypto reçoit +1/20 ou −1/20).
- Un actif entre dans le classement seulement s'il a au moins 500 bougies d'historique et une clôture valide.

## Les 4 idées
**A · MOM-24h** (momentum transversal). Toutes les 16 bougies (4 h) : score = rendement logarithmique des 96 dernières bougies (24 h). Acheter les 5 meilleurs, vendre les 5 pires, poids égaux. Mécanisme : sur-réaction lente de flux retail et de trend-followers en crypto (Liu-Tsyvinski-Wu 2022 documentent un momentum transversal sur des horizons de jours à semaines). Risque : la prime a pu disparaître, ou n'exister qu'à plus long horizon.

**B · REV-1h** (retour à la moyenne transversal). Toutes les 4 bougies (1 h) : score = − (rendement logarithmique des 4 dernières bougies). Acheter les 5 qui ont le plus baissé, vendre les 5 qui ont le plus monté. Mécanisme : rémunération de la fourniture de liquidité après des déséquilibres d'ordres (Lehmann 1990, Nagel 2012). Risque connu : rotation élevée donc frais lourds.

**C · TSMOM-24h** (momentum de série temporelle). Toutes les 16 bougies : pour chaque crypto, position +1/20 si le rendement des 96 dernières bougies est > 0, −1/20 sinon. Mécanisme : persistance de tendance de chaque actif (Moskowitz-Ooi-Pedersen 2012). Risque : directionnelle, donc exposée au marché entier.

**D · TimesFM-24h** (prévision par modèle de fondation). Toutes les 96 bougies (24 h) : pour chaque crypto, TimesFM 2.5 (200 M, poids Apache-2.0, google/timesfm-2.5-200m-pytorch) reçoit les 512 dernières clôtures ; score = médiane de la prévision à +96 bougies / dernière clôture − 1. Acheter les 5 meilleurs scores, vendre les 5 pires, détention 96 bougies. Mécanisme : faible (le modèle n'a pas été entraîné pour la crypto à 15 minutes) ; testé parce que demandé, compté comme essai. Réglages fixés : contexte 512, horizon 96, normalisation des entrées activée, symétrie par retournement activée, positivité des prix déclarée. Il faut au moins 512 bougies d'historique pour cette idée.
*Amendement du 2026-12-10, AVANT tout résultat :* D était d'abord prévue toutes les 8 h (horizon 32) ; mesure de vitesse sur ce processeur : 4 prévisions par seconde, soit ~4 h de calcul pour la conception. Elle passe à 24 h (≈19 000 prévisions). Aucun rendement n'avait été calculé à ce moment.

## Hasard (identique pour les 4)
200 tirages : le score de chaque crypto est décalé circulairement dans le temps d'un décalage aléatoire (au moins 30 jours) ; les tirages gardent la distribution de chaque score et détruisent le lien avec les prix. p = (1 + nombre de tirages au moins aussi bons en Sharpe) / 201.

## Périodes
- CONCEPTION : 2021-06-01 → 2023-12-31. Cette période n'est pas vierge en général (d'autres idées journalières l'ont utilisée), mais ces règles à 15 minutes n'ont jamais été regardées sur ces données.
- EXAMEN FINAL, une seule fois par idée, seulement si la conception passe : 2024-01-01 → aujourd'hui.

## Critères de passage (conception ET examen final)
Rendement net > 0 ; Sharpe net ≥ 0,5 (rendements quotidiens, annualisation √365) ; pire baisse ≥ −35 % ; p ≤ 0,0125 (conception) puis p ≤ 0,05 (final) ; ≥ 300 jours.
Conditions de robustesse, exigées en plus pour recommander l'idée (calculées sur la même période, sans nouveau réglage) : (1) rendement net > 0 avec frais doublés (13 pb par côté) ; (2) rendement net > 0 avec un retard d'une bougie (exécution à l'ouverture de t+2) ; (3) rendement net > 0 en retirant la crypto qui contribue le plus.
Un échec clôt l'idée ; on ne répare pas la règle.

## Ce qui sera livré
Si une idée passe tout : consignes écrites détaillées (règles exactes, tailles, limites de risque, arrêt général), à suivre d'abord en argent fictif. Si aucune ne passe : résultat négatif clairement annoncé, sans ajustement a posteriori.
Aucun conseil financier ; démo/simulation seulement.
