# VOLSHOCK-02 · VOLSHOCK-01 avec le levier « ne trader que les signaux les plus forts, sans payer pour de petits changements »

Date : 2026-12-27 · Statut : carte gelée AVANT tout calcul de cette idée. Demande de l'utilisateur : tester le levier « ne trader que si le gain attendu dépasse nettement les frais » sur VOLSHOCK-01.

## Ce qui a déjà été vu (à lire avant de juger)
- VOLSHOCK-01 (même signal, 20 %/20 %, 7 jours, 10 pb) : conception 2020-10→2023-12, Sharpe brut 0,16, net 0,04, net −18 %, p 0,279 : REFUSÉE (registre, essai 3). Le tableau des frais (rapport_frais_2026-12-27.md) donne : gain brut +1,7 pb/jour, rotation 0,13/jour, coût maximal 13,5 pb par unité, marge 1,4.
- La période de conception N'EST PAS vierge pour ce signal. L'examen final 2024-01→aujourd'hui N'A JAMAIS été lancé pour VOLSHOCK (l'idée est refusée dès la conception) : il est vierge pour ce signal, mais pas pour les idées voisines de volume (TAKER-01, ILLIQ-01).
- Théorie : l'attention et le volume prédisent le rendement ; certaines études crypto trouvent le sens inverse (déjà noté sur la carte VOLSHOCK-01).

## Hypothèse et mécanisme du levier
Le signal brut est faible (Sharpe brut 0,16) : la grande majorité des positions à 20 %/20 % portent un gain attendu proche de zéro mais paient des frais pleins. Le gain attendu est plausiblement le plus fort aux extrêmes du classement, et les frais se paient surtout sur les petits changements de classement. Remplacer « 20 % / 20 % » par « entrées sur les extrêmes seulement + bande de maintien » devrait donc relever le gain par unité échangée et réduire la rotation. Ce n'est PAS une estimation de gain attendu en points de base (je n'estime pas de coefficient, faute de données propres) : c'est un substitut déclaré, fondé sur l'extrémité du classement. Le test vérifie si ce substitut suffit à passer la barre.

## Données
Identiques à VOLSHOCK-01 : volume en dollars quotidien Binance (spot), 30 cryptos (signal_lab.COINS), chacune à partir de sa cotation ; au moins 10 cryptos pour être investi. Limites : biais de survie ; spot ; vente à découvert supposée possible ; frais 10 pb par unité de variation de poids ; financement ignoré.

## Règle exacte (une seule variante, aucun paramètre ensuite)
Score = celui de VOLSHOCK-01 : − log(volume en dollars moyen 7 j / volume moyen 90 j) ; plus haut = acheter. À chaque date de rééquilibrage (tous les 7 jours, comme VOLSHOCK-01), avec n cryptos disponibles (n ≥ 10, sinon à plat) :
- k_entrée = max(3, arrondi(0,10 × n)) ; k_maintien = max(6, arrondi(0,30 × n)).
- Côté achat : on garde les cryptos déjà achetées si elles sont encore parmi les k_maintien mieux classées ; puis on complète jusqu'à k_entrée avec les mieux classées non déjà détenues. Côté vente : symétrique avec les k_maintien moins bien classées et les k_entrée moins bien classées. Une crypto ne peut pas être des deux côtés.
- Poids : 0,5 du capital réparti en parts égales sur les achats, 0,5 sur les ventes (neutre en dollars). Décidé à la clôture t, gagné à partir de t+1.
- Frais : 10 pb par unité de variation de poids en valeur absolue (comme le moteur).
Les valeurs 0,10 / 0,30 / 3 / 6 sont fixées ici une fois pour toutes.

## Hasard
Mêmes dates, même règle de sélection avec bande, mais le classement est remplacé à chaque date par un classement ALÉATOIRE des cryptos disponibles (500 tirages) ; p = (1 + nombre de tirages au moins aussi bons en Sharpe) / 501.

## Périodes et critères
- CONCEPTION : 2020-10-01 → 2023-12-31 (non vierge). Passe si : rendement net > 0 ; Sharpe net ≥ 0,5 ; pire baisse ≥ −35 % ; p ≤ 0,025 (durci : nouvelle tentative du même signal) ; ≥ 300 jours.
- EXAMEN FINAL, une seule fois, seulement si la conception passe : 2024-01-01 → aujourd'hui, mêmes critères avec p ≤ 0,05.
- Information (sans critère) : rotation par jour et gain brut par unité échangée comparés à VOLSHOCK-01 (marge) ; Sharpe brut ; Sharpe net avec frais ×2 ; Sharpe net de VOLSHOCK-01 sur la même période.

## Si ça passe
Suivi futur en argent fictif ≥ 120 jours avant toute autre étape. Si ça ne passe pas : résultat négatif annoncé tel quel, aucun réglage a posteriori.
Ceci n'est pas un conseil financier ; simulation seulement.
