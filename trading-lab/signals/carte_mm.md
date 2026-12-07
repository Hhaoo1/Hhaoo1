# MM-01 · Market making en simulation sur Hyperliquid (BTC, ETH, SOL)

Date : 2026-12-07 · Statut : carte gelée AVANT toute donnée collectée. Aucun ordre réel, aucune clé, aucun compte : simulation sur flux publics.

## Hypothèse
En plaçant un achat au meilleur prix d'achat et une vente au meilleur prix de vente, on gagne l'écart (capture) plus que ce que coûtent les frais de 1,5 pb par exécution et la « sélection adverse » (le prix qui part contre nous juste après l'exécution).

## Mécanisme (cité de mémoire, non revérifié ici)
Les teneurs de marché gagnent l'écart ; le risque est d'être exécuté surtout quand l'information est contre eux (Glosten-Milgrom 1985 ; Avellaneda-Stoikov 2008 pour la gestion du stock). Ce qui pourrait le détruire : les professionnels sont plus rapides et passent en tête de file ; un particulier est servi en dernier dans la file.

## Données
Flux WebSocket public d'Hyperliquid (transactions + carnet L2 de 5 niveaux), collecté en direct par `tradinglab/mm_collect.py`. Jamais utilisé auparavant. Ne contient pas : notre position réelle dans la file, la latence réelle.

## Règle exacte (aucun paramètre à choisir)
- Par pièce (BTC, ETH, SOL) : un achat virtuel au meilleur prix d'achat et une vente virtuelle au meilleur prix de vente, 20 $ chacun.
- Position dans la file : on rejoint EN DERNIER (file devant nous = quantité affichée à ce niveau au moment où on rejoint). Les transactions de sens opposé à ce prix consomment la file ; une transaction qui passe STRICTEMENT au-delà de notre prix nous exécute en entier.
- Si le meilleur niveau change : on annule et on rejoint le nouveau niveau, de nouveau en dernier.
- Limite de stock : ±60 $ par pièce ; au-delà, on cesse de coter le côté qui l'augmente.
- Frais : 1,5 pb par exécution (palier de base, aucune remise supposée). Délai simulé avant que notre ordre existe : 200 ms.
- Fin de période : le stock restant est liquidé au prix du carnet (à l'écart de l'autre côté) avec 4,5 pb de frais preneur.
- Mesure d'information : pour chaque exécution, écart entre le prix et le milieu 10 s plus tard (sélection adverse), descriptif.

## Périodes
- CONCEPTION : première moitié de la collecte (par le temps). EXAMEN FINAL : seconde moitié, une seule fois, seulement si la conception passe. Collecte d'environ 60 minutes : puissance faible, à dire dans le verdict.

## Critères (fixés avant)
- Passe une étape si : gain net total > 0 ; gain net par exécution > 0 ; ≥ 100 exécutions sur l'étape ; au moins 2 pièces sur 3 positives ; p ≤ 0,05 par rééchantillonnage par blocs de 5 minutes (2 000 tirages, gain net moyen par bloc > 0).
- Moins de 100 exécutions : verdict « non concluant », pas « passe ».
- Un échec clôt l'idée ; on ne répare pas la règle (une nouvelle règle = MM-02).

## Critère d'arrêt
Si la sélection adverse moyenne à 10 s dépasse la demi-écart capturé, l'idée est fausse.
