# XCTRY-01 · Momentum entre pays (ETF iShares) : acheter les 4 meilleurs pays, vendre les 4 pires

Date : 2026-12-07 · Statut : carte gelée AVANT le test. Une règle modifiée = nouvel identifiant.

## Hypothèse
Les pays dont la bourse a le mieux monté sur les 12 derniers mois (hors le dernier mois) continuent de mieux faire le mois suivant que les pays les plus faibles. Signe attendu : long meilleurs 4 / short pires 4 > 0, et meilleur Sharpe qu'un tirage au hasard des mêmes 4+4 pays.

## Mécanisme (cité de mémoire, non revérifié ici)
Réaction lente des investisseurs aux nouvelles macro d'un pays et flux qui suivent la performance (Asness, Moskowitz, Pedersen, « Value and Momentum Everywhere », 2013 ; Rouwenhorst 1998 sur les marchés internationaux). Ce qui pourrait le détruire : l'effet est publié depuis plus de 25 ans ; les ETF pays sont très arbitrés.

## Données (jamais utilisées dans le registre : aucune idée précédente n'a touché ces actifs)
Yahoo Finance, cours ajustés, 17 ETF pays iShares existant depuis mars 1996 : EWA EWC EWD EWG EWH EWI EWJ EWK EWL EWM EWN EWO EWP EWQ EWS EWU EWW. Liste figée ici, aucun ajout ni retrait.
Biais connu : on ne retient que des fonds encore cotés aujourd'hui (peu de risque ici : ce sont des fonds pays, pas des sociétés).

## Règle exacte (aucun paramètre à choisir)
- Chaque fin de mois t : signal = rendement de la clôture de fin t-12 mois à la clôture de fin t-1 mois (12-1).
- Long égal-pondéré (25 % chacun) des 4 plus forts, short égal-pondéré (25 % chacun) des 4 plus faibles, pendant le mois suivant. Neutre en dollars, exposition brute 2 x.
- Coûts : 10 pb par côté sur le montant échangé ; emprunt des ventes à découvert 1 % par an sur le côté short (1 x), prélevé chaque mois.
- Les fonds sans 12 mois d'historique ne sont pas classés.

## Périodes
- CONCEPTION : 1997-04-01 → 2009-12-31.
- EXAMEN FINAL, une seule fois, seulement si la conception passe : 2010-01-01 → aujourd'hui (jamais regardé pour ces fonds).

## Comparaison et critères (fixés avant)
- Hasard (placebo) : chaque mois, 4 pays longs et 4 courts tirés au hasard parmi les classables, mêmes coûts ; 1 000 tirages ; p = part des tirages au moins aussi bons en Sharpe.
- **Passe** si : rendement net > 0 ; Sharpe net ≥ 0,5 ; pire baisse ≥ −35 % ; p ≤ 0,05 ; ≥ 100 mois.
- Descriptif seulement : jambe longue seule contre moyenne des 17.
- Un échec clôt l'idée ; on ne répare pas la règle.

## Critère d'arrêt
Si le rendement moyen mensuel du long−short est ≤ 0 sur la conception, l'idée est fausse.
