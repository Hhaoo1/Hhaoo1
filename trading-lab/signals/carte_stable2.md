# STABLE-02 (ETH) et STABLE-03 (SOL) · offre de stablecoins de la chaîne comme indicateur

Date : 2026-12-27 · Carte gelée AVANT tout calcul de ces deux idées. Demande de l'utilisateur : étendre l'idée des stablecoins à ETH et SOL (BTC = STABLE-01, déjà refusée en conception 2019-2023, examen final non consommé, non retesté ici).

## Déjà vu (déclaré)
Seulement les dates de début et la dernière valeur de l'offre : Ethereum 130,7 Md$ (série depuis 2017), Solana 12,7 Md$ (série depuis 2021-09-10). Aucun lien avec les prix n'a été regardé.

## Hypothèse
Quand l'offre de stablecoins SUR la chaîne d'une crypto croît, de la liquidité arrive dans son écosystème (échanges, prêts) et sa crypto monte plus souvent ; quand elle stagne ou baisse, la liquidité part. Risques d'échec : causalité inverse (l'offre suit le prix), émissions pour du levier, SOL avec peu d'historique et un seul grand cycle.

## Règle (identique à STABLE-01, une seule variante)
Pour la crypto X (ETH → chaîne Ethereum, SOL → chaîne Solana) : g = log(offre(t−1) / offre(t−29)), offre en USD de DefiLlama `stablecoincharts/<chaîne>` (champ totalCirculatingUSD.peggedUSD). Exposition = 1 si g > 0 et offre(t−29) ≥ 0,1 Md$, sinon 0. Décision tous les 7 jours, appliquée au rendement du lendemain, 10 pb par unité d'exposition changée, pas de levier. Fenêtre, seuil et retard fixés ici.

## Périodes (moteur overlay de signal_lab, mêmes critères que STABLE-01 : Sharpe ≥ acheter-garder + 0,2 ; baisse ≤ 0,8 × référence à exposition égale ; net > 0 ; p ≤ alpha ; ≥ 300 jours)
- ETH : conception 2019-01-01 → 2023-12-31 ; final 2024-01-01 → aujourd'hui (une fois, seulement si la conception passe).
- SOL : prix tronqués au 2021-11-01 (l'offre Solana n'existe pas avant), conception 2021-11-01 → 2023-12-31 ; final 2024 → aujourd'hui.
- Lot de 2 idées : alpha = 0,05 / 2 = 0,025 ; hasard : 400 décalages circulaires.
Si ça passe : suivi futur en argent fictif ≥ 120 jours. Sinon : négatif annoncé, aucun réglage.
Ceci n'est pas un conseil financier ; simulation seulement.
