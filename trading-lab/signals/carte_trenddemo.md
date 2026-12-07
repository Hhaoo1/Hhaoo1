# TREND-DEMO · Suivi de tendance en démo (règle « Turtle » classique), 200 $ fictifs

Date : 2026-12-07 · Statut : règle gelée AVANT le premier passage. SIMULATION seulement (aucun ordre, aucune clé, aucun compte). Hors règle de décision v1 : c'est une démo d'observation, pas une validation.

## Pourquoi cette règle
Le suivi de tendance (acheter les cassures de plus haut, vendre les cassures de plus bas, couper vite les pertes, laisser courir les gains) est la méthode utilisée par les fonds « CTA ». Le schéma 55 jours / 20 jours vient du système « Turtle » de Richard Dennis (années 1980, de mémoire, non revérifié ici). Les paramètres sont ceux de la littérature, PAS réglés sur nos données.

## Attention, à lire
- Une idée voisine (TREND-01, crypto 2019-2023) a été REFUSÉE à l'examen de conception dans ce dépôt. Attente prudente : ce bot peut perdre.
- Un gain en démo, surtout sur un mois, ne prouve rien : un marché qui monte fait gagner presque toute règle d'achat. On compare donc toujours à un panier « acheter et garder » des mêmes cryptos.

## Règle exacte
- Actifs : BTC, ETH, SOL, BNB, XRP, DOGE, AVAX, LINK (perpétuels Hyperliquid), liste figée.
- Décision une fois par jour, sur la dernière bougie JOURNALIÈRE terminée (UTC). Exécution au meilleur prix du carnet au moment du passage (achat à l'offre, vente à la demande).
- Entrée long : clôture > plus haut des 55 bougies précédentes. Entrée short : clôture < plus bas des 55 précédentes.
- Sortie : long fermé si clôture < plus bas des 20 bougies précédentes ; short fermé si clôture > plus haut des 20 précédentes.
- Arrêt de perte : 2 × ATR(20) depuis le prix d'entrée (ATR = moyenne des vraies amplitudes sur 20 jours). Contrôlé avec le plus bas/haut des bougies terminées depuis le dernier passage.
- Taille : on risque 1 % de la valeur du compte par position (taille = 1 % × valeur / (2 × ATR)). Plafond par position : 50 % de la valeur. Risque total ouvert plafonné à 6 %. Exposition brute plafonnée à 2 × la valeur.
- Frais : 4,5 pb preneur par ordre ; financement réel des perpétuels (payé par les acheteurs quand le taux est positif). Ordre minimal 10 $.
- Arrêt général : perte de 25 % du capital (200 $) → tout fermer + fichier STOP.

## Sorties
`forward/trend_bot/journal.csv` : valeur, financement, frais, positions, brut, net, panier « acheter et garder » (base 1,00 au départ), actions du jour. Rapport mensuel : valeur du bot contre panier.

## Lecture du résultat (fixée avant)
- Après 90 jours : le bot « bat » le panier seulement s'il fait mieux sur le rendement ET que sa pire baisse est plus faible. Un gain isolé avec un panier qui fait pareil = pas de preuve.
- Le bot ne remplace aucune condition de REGLE_DECISION.md.
