# VOLSHOCK-03 · VOLSHOCK-02 avec un portefeuille moins concentré (6 + 6 cryptos au lieu de 3 + 3)

Date : 2026-12-27 · Statut : carte gelée AVANT tout calcul de cette idée. Demande de l'utilisateur : « une nouvelle fiche avec plus de cryptos ».

## Ce qui a déjà été vu (à lire avant de juger)
- VOLSHOCK-01 (20 % / 20 %, sans bande) : Sharpe net 0,04 (conception), refusée.
- VOLSHOCK-02 (3 + 3 cryptos, bande de maintien à 30 %) : Sharpe net 0,54, net +70,8 %, mais pire baisse −67,9 % et p 0,112 : refusée (registre, essai 43).
- Le choix de la présente fiche (6 + 6, bande à 40 %) est donc fait APRÈS avoir vu que la concentration du portefeuille 02 produisait une pire baisse de −68 % ; il est motivé par ce défaut, pas par un résultat de cette configuration (aucune configuration 20 %/40 % n'a été calculée). La période de conception 2020-10→2023-12 est maintenant utilisée pour ce signal trois fois : non vierge, deux tentatives antérieures sur la même période ; seuil de hasard durci en conséquence.
- Pour le signal de volume, l'examen final 2024-01→aujourd'hui n'a jamais été lancé : il reste vierge pour ce signal (mais pas pour les idées voisines TAKER-01 et ILLIQ-01).

## Hypothèse et mécanisme
Identiques à VOLSHOCK-02. Hypothèse spécifique : le défaut de 02 vient de la concentration (3 cryptos par côté) ; avec 6 par côté, la baisse maximale baisse, et la bande de maintien (40 %) continue de réduire la rotation. Le gain brut de 02 pourrait en partie provenir de la chance d'un portefeuille concentré (11 % des classements aléatoires faisaient aussi bien) : ce test vérifie s'il survit à la dilution.

## Données
Identiques à VOLSHOCK-01 et 02 : volume en dollars quotidien Binance (spot), 30 cryptos (signal_lab.COINS) ; au moins 10 cryptos pour être investi. Limites : biais de survie ; spot ; vente à découvert supposée possible ; frais 10 pb par unité de variation de poids ; financement ignoré.

## Règle exacte (une seule variante, aucun paramètre ensuite)
Score = − log(volume en dollars moyen 7 j / volume moyen 90 j) ; plus haut = acheter. À chaque date de rééquilibrage (tous les 7 jours), avec n cryptos disponibles (n ≥ 10, sinon à plat) :
- k_entrée = max(3, arrondi(0,20 × n)) ; k_maintien = max(6, arrondi(0,40 × n)).
- Côté achat : on garde les cryptos déjà achetées si elles sont encore parmi les k_maintien mieux classées ; puis on complète jusqu'à k_entrée avec les mieux classées non déjà détenues. Côté vente : symétrique. Une crypto ne peut pas être des deux côtés.
- Poids : 0,5 du capital en parts égales sur les achats, 0,5 sur les ventes (neutre en dollars). Décidé à la clôture t, gagné à partir de t+1. Frais : 10 pb par unité de variation de poids.
Valeurs 0,20 / 0,40 / 3 / 6 fixées ici une fois pour toutes.

## Hasard
Mêmes dates, même règle de sélection avec bande, classement aléatoire des cryptos disponibles à chaque date (500 tirages) ; p = (1 + nombre de tirages au moins aussi bons en Sharpe) / 501.

## Périodes et critères
- CONCEPTION : 2020-10-01 → 2023-12-31. Passe si : rendement net > 0 ; Sharpe net ≥ 0,5 ; pire baisse ≥ −35 % ; p ≤ 0,0167 (= 0,05 / 3 : troisième essai du même signal) ; ≥ 300 jours.
- EXAMEN FINAL, une seule fois, seulement si la conception passe : 2024-01-01 → aujourd'hui, mêmes critères avec p ≤ 0,05.
- Information (sans critère) : rotation, gain brut par unité échangée, Sharpe brut, Sharpe net avec frais ×2, comparaison avec VOLSHOCK-01 et 02.

## Si ça passe
Suivi futur en argent fictif ≥ 120 jours avant toute autre étape. Si ça ne passe pas : résultat négatif annoncé tel quel, aucun réglage a posteriori ; la famille VOLSHOCK est alors close.
Ceci n'est pas un conseil financier ; simulation seulement.
