# YIELDROT-01 · Rotation entre protocoles de prêt de stablecoins (écart de rendement)

Date : 2026-12-27 · Carte gelée AVANT tout calcul. Étude déjà vue (déclaré) : moyennes sur 12 mois de 7 pools (3 à 5 %/an) et le bon du Trésor à 3,77 % ; aucune rotation testée.

## Hypothèse
Le pool qui a le meilleur rendement de base sur les 7 derniers jours continue d'en avoir un meilleur que la moyenne des pools les jours suivants (les écarts de taux persistent : liquidité lente à s'équilibrer). Gain visé : quelques dixièmes de point par an au-dessus de la moyenne, après frais de changement. Ce qui peut l'empêcher : les taux se rééquilibrent vite, les frais de changement mangent l'écart, le rendement affiché ne dit rien des risques (contrat, perte d'ancrage, émetteur).

## Données
DefiLlama yields (`yields.llama.fi/pools` puis `/chart/<id>`), champ apyBase (hors jetons de récompense). Univers : pools « stablecoin » avec TVL actuelle ≥ 200 M$ ET au moins 400 jours d'historique à la date du test. Biais déclaré : univers choisi sur la TVL d'AUJOURD'HUI (survivants), donc les pools morts ou dégradés sont absents : le test est optimiste. Bon du Trésor 13 sem. (Yahoo ^IRX) comme référence sans risque.

## Règle (une seule variante)
Chaque jour t : classer les pools par moyenne de leur apyBase sur t−7..t−1 ; on garde le pool détenu, sauf si un autre dépasse le pool détenu de plus de 1,0 point (annualisé) ; alors on change. Chaque changement coûte 0,10 % du capital (frais de réseau et glissement : hypothèse, non vérifiée). Rendement du jour = apyBase(t)/365 du pool détenu. Pas de levier.

## Références et hasard
(a) moyenne égale de tous les pools (même jours) ; (b) bon du Trésor ; (c) hasard : mêmes dates de changement, pool d'arrivée tiré au hasard (500 tirages).

## Périodes et critères
Conception 2024-01-01 → 2025-06-30 ; final 2025-07-01 → aujourd'hui, une seule fois, seulement si la conception passe. Passe si : rendement annualisé net ≥ moyenne égale + 0,5 point ET > bon du Trésor ; changements ≤ 12 par an ; p (contre le hasard, rendement annualisé) ≤ 0,05 ; ≥ 300 jours.
Résultat négatif annoncé tel quel, aucun réglage a posteriori. Simulation seulement. Ceci n'est pas un conseil financier.
