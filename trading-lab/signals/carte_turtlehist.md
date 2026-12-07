# TURTLE-01 · Test historique de la règle de la démo de tendance (long ET short)

Date : 2026-12-07 · Statut : carte gelée AVANT le passage. La règle est celle de `signals/carte_trenddemo.md` (inchangée). Une règle modifiée = nouvel identifiant.

## Question de l'utilisateur
« Une stratégie qui fait du profit que le marché monte ou descende. » Test : la règle gagne-t-elle à la fois dans les mois haussiers et baissiers, et mieux que le hasard ?

## Données
Binance (data-api.binance.vision), bougies journalières spot, 8 paires USDT : BTC, ETH, SOL, BNB, XRP, DOGE, AVAX, LINK. Un actif entre dans le test quand ses données existent (SOL fin 2020, AVAX fin 2020). Biais connu : on ne retient que des cryptos survivantes (surestime un peu). Ne contient pas : le financement réel, les écarts d'achat-vente réels.

## Règle exacte (identique à la démo)
Entrée long : clôture > plus haut des 55 jours précédents ; short : clôture < plus bas des 55. Sortie : canal 20 jours opposé, ou arrêt à 2 × ATR(20) (touché si le plus bas/haut du jour le dépasse ; prix = arrêt, ou ouverture si écart). Risque 1 % de la valeur par position ; plafond 50 % de la valeur par position ; risque total 6 % ; exposition brute 2 x ; ordre minimal 10 $. Capital de départ 200 $. Exécution à la clôture du signal.

## Coûts
4,5 pb de frais + 2 pb de glissement par ordre et par côté. Financement : les positions longues paient 8,76 %/an (taux de base d'Hyperliquid) ; les positions short ne reçoivent rien (prudent).

## Périodes
- CONCEPTION : 2019-01-01 → 2023-12-31 (période déjà vue par TREND-01, une règle voisine refusée : donc non vierge).
- EXAMEN FINAL, une seule fois, seulement si la conception passe : 2024-01-01 → aujourd'hui. Non vierge non plus : on y a observé la fin 2026 (le rejeu de ce mois).

## Hasard et critères
- Hasard : mêmes jours d'entrée, mêmes tailles, mêmes arrêts, mais le SENS (long/short) tiré au pile ou face à chaque entrée ; 200 tirages ; p = part des tirages au moins aussi bons en Sharpe.
- Passe si : rendement net > 0 ; Sharpe net ≥ 0,5 ; pire baisse ≥ −35 % ; p ≤ 0,05 ; ≥ 30 trades.
- Descriptif (hors verdict) : rendement moyen mensuel du bot dans les mois où le panier « acheter et garder » monte, contre ceux où il baisse ; rendement par année.
- Un échec clôt l'idée ; on ne répare pas la règle.
