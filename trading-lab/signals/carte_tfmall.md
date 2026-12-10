# M15T-01 · TimesFM décide de tout (direction + risque), 20 cryptos, rééquilibrage hebdomadaire

Date : 2026-12-10 · Statut : carte gelée AVANT tout calcul. Demande de l'utilisateur : « donne-la à TimesFM de tout faire ». TimesFM ne fournit que des prévisions ; la règle ci-dessous transforme TOUT le signal en positions sans aucun autre ingrédient (pas de momentum, pas de filtre de tendance).

## Ce qui a déjà été vu (à lire avant de juger la période de conception)
- M15-D (TimesFM prévoit le prix à 24 h, décisions quotidiennes, 2021-06→2023-12) : refusée (Sharpe −2,89, avant frais −1,37).
- M15V-01 (TimesFM prévoit la volatilité hebdomadaire, 2021-10→2023-12) : refusée mais TimesFM meilleur en moyenne que EWMA (perte 0,317 contre 0,350, p = 0,29).
La période de conception 2021-10→2023-12 n'est donc PAS vierge pour TimesFM. L'examen final 2024→aujourd'hui n'a servi à aucun test TimesFM : c'est lui qui constitue l'examen propre. Seuil de conception durci à p ≤ 0,025 (3 essais TimesFM successifs).

## Hypothèse et mécanisme
Un modèle de fondation pourrait capter, sur 7 jours, un peu de direction et surtout la persistance de la volatilité. Le rapport prévision de rendement / prévision de risque (un « Sharpe prévu ») classe les cryptos ; acheter les meilleurs, vendre les pires, en pondérant par l'inverse du risque prévu, limite l'effet des cryptos très agitées. Mécanisme faible : aucune donnée de TimesFM n'est spécifique à la crypto. Le test sert à le vérifier.

## Données
Bougies 15 minutes Binance spot, 20 cryptos (BTC ETH BNB XRP ADA DOGE SOL LTC LINK AVAX DOT TRX ATOM ETC XLM BCH UNI NEAR FIL AAVE), déjà en cache. Série journalière : clôture = dernière bougie du jour UTC ; RV(d) = racine de la somme des carrés des rendements 15 minutes du jour. Les jours manquants (3 jours avec moins de 95 bougies) sont remplis par la valeur précédente (≤ 3 jours consécutifs), AVANT tout calcul : c'est la correction décidée après l'essai M15V-01.
Limites : cryptos survivantes ; spot Binance ; financement et emprunt des perpétuels ignorés (détention 7 jours : le financement pèse environ 0,1 à 0,2 % par semaine de position, non négligeable, non compté).

## Règle exacte
Chaque lundi 00:00 UTC, pour chaque crypto disposant de 128 jours d'historique :
1. Prévision de prix : TimesFM 2.5 (google/timesfm-2.5-200m-pytorch, sans entraînement), entrée = log des 128 dernières clôtures, horizon 7 jours ; R̂ = exp(prévision du jour 7 − dernière valeur) − 1.
2. Prévision de risque : TimesFM sur les 128 derniers log RV, horizon 7 ; σ̂ journalier = racine de la moyenne des exp(2 × prévision du jour i), i = 1..7.
3. Score = R̂ / (σ̂ × √7).
4. Acheter les 5 meilleurs scores, vendre les 5 pires. Poids d'une jambe ∝ 1/σ̂, normalisés pour que chaque côté pèse 0,5 de la valeur du compte (exposition brute 1, neutre en dollars).
5. Détention 7 jours : entrée à l'ouverture du lundi, sortie à l'ouverture du lundi suivant (puis nouvelle décision). Aucun arrêt intermédiaire.
Frais : 6,5 pb par côté (4,5 taker + 2 glissement) sur la rotation (somme des changements de poids en valeur absolue).
Réglages fixes de TimesFM : max_context 128, normalisation des entrées activée, symétrie par retournement désactivée, prévision médiane.
Aucun paramètre ne sera ajusté après avoir vu un résultat.

## Hasard
200 tirages : le score de chaque crypto est décalé circulairement d'au moins 8 semaines ; p = (1 + nombre de tirages au moins aussi bons en Sharpe) / 201.

## Périodes et critères
- CONCEPTION : lundis du 2021-10-11 au 2023-12-31 (non vierge, voir ci-dessus). Passe si : rendement net > 0 ; Sharpe net ≥ 0,5 (rendements hebdomadaires, annualisation √52) ; pire baisse ≥ −35 % ; p ≤ 0,025 ; ≥ 100 semaines.
- EXAMEN FINAL, une seule fois, seulement si la conception passe : 2024-01-01 → aujourd'hui, mêmes critères avec p ≤ 0,05.
- Robustesse exigée pour recommander : rendement net > 0 avec frais doublés ; avec exécution décalée d'un jour (entrée le mardi à l'ouverture) ; en retirant la crypto qui contribue le plus. Information (sans critère) : rendement moyen dans les semaines où le panier des 20 cryptos monte et dans celles où il baisse.

## Si ça passe
Consignes écrites complètes (étapes, tailles, limites) et suivi futur en argent fictif ≥ 120 jours avant toute autre étape. Si ça ne passe pas : résultat négatif annoncé tel quel, sans réglage a posteriori.
Ceci n'est pas un conseil financier ; simulation seulement.
