# M15V-01 · TimesFM prévoit-il la volatilité des cryptos mieux que les méthodes simples ?

Date : 2026-12-10 · Statut : carte gelée AVANT tout calcul. Idée demandée par l'utilisateur après le refus de M15-D (TimesFM prévoyant le prix). Nouvel identifiant, nouvelle question.

## Hypothèse et mécanisme
La volatilité (taille des mouvements, sans direction) est persistante et se prévoit mieux que le prix (grappes de volatilité, Engle 1982 ; Corsi 2009, modèle HAR). Un modèle de fondation de séries temporelles pourrait capter cette persistance sans réglage. Hypothèse : **TimesFM prévoit la volatilité de la semaine suivante avec une erreur plus faible que 3 méthodes simples.**
IMPORTANT : une prévision de volatilité ne donne pas de direction ; elle ne peut pas, seule, produire un profit. Son utilité attendue est de doser le risque (taille des positions, arrêts). Cette carte teste la qualité de la prévision (étape V-1). Une étape V-2 (dosage du risque) n'est déclarée que conditionnellement, plus bas.

## Données
Bougies 15 minutes Binance spot, 20 cryptos (BTC ETH BNB XRP ADA DOGE SOL LTC LINK AVAX DOT TRX ATOM ETC XLM BCH UNI NEAR FIL AAVE), déjà téléchargées pour M15-LOT (jamais utilisées pour la volatilité).
Volatilité réalisée journalière RV(d) = racine de la somme des carrés des rendements logarithmiques 15 minutes du jour UTC d (96 bougies). Série d'entrée : log RV(d).
Limites : cryptos survivantes ; spot Binance ; les jours avec bougie manquante sont exclus.

## Ce qui est prévu (cible)
À chaque lundi 00:00 UTC, pour chaque crypto : σ_réel = racine de la moyenne de RV(d)² sur les 7 jours suivants (lundi à dimanche). Une observation par crypto et par semaine ; chevauchement nul.

## Les 4 prévisions comparées (toutes calculées avec les données jusqu'au dimanche 23:59 UTC)
1. **TimesFM 2.5** (200 M, google/timesfm-2.5-200m-pytorch, sans entraînement) : entrée = les 128 derniers log RV(d) ; horizon 7 jours ; σ̂ = racine de la moyenne des exp(2 × prévision du jour i). Réglages fixes : normalisation des entrées activée, symétrie par retournement désactivée, positivité non déclarée, prévision médiane.
2. **EWMA** (RiskMetrics, λ = 0,94) sur RV(d)².
3. **Naïve** : σ̂ = racine de la moyenne des RV(d)² de la semaine précédente.
4. **Moyenne 28 jours** : σ̂ = racine de la moyenne des RV(d)² des 28 derniers jours.
Étalonnage : chaque prévision est multipliée par une constante propre (rapport moyen cible/prévision sur l'échantillon testé) pour que la comparaison ne dépende pas d'un biais de niveau (le médian du log est biaisé vers le bas). Une seule constante par méthode, même traitement pour toutes.

## Mesure et critères
Perte QLIKE par observation : L = σ_réel² / σ̂² − ln(σ_réel² / σ̂²) − 1 (standard pour comparer des prévisions de variance, Patton 2011).
Test (Diebold-Mariano) : pour chaque semaine, moyenne sur les cryptos de L(méthode simple) − L(TimesFM) ; t-stat sur les semaines, unilatéral (TimesFM meilleur).
**Passe** si TimesFM bat les 3 méthodes avec p ≤ 0,05 / 3 = 0,0167 chacune ET perte QLIKE moyenne de TimesFM plus basse que celle des 3 méthodes ET ≥ 100 semaines.
Aucun réglage ne sera retouché après avoir vu un résultat.

## Périodes
- CONCEPTION : lundis du 2021-10-11 (128 jours d'historique) au 2023-12-31.
- EXAMEN FINAL, une seule fois et seulement si la conception passe : 2024-01-01 → aujourd'hui.

## V-2 (conditionnelle : seulement si V-1 passe conception ET final)
Dosage du risque d'un panier acheté équipondéré des 20 cryptos, rééquilibré chaque lundi : exposition = min(1, 40 % / σ̂ annualisé), reste en espèces ; frais 6,5 pb par côté sur la rotation. Comparé au même dosage avec EWMA et au panier sans dosage. Critère : Sharpe et pire baisse de la version TimesFM meilleurs que ceux d'EWMA ET du panier brut. V-2 serait une idée distincte avec sa propre carte avant exécution ; elle ne produit pas de profit directionnel.

Ceci n'est pas un conseil financier ; simulation seulement.
