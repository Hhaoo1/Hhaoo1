# REGIME-01 · Bot par régime : momentum quand le marché tend, retour à la moyenne quand il oscille, espèces quand il est en crise

Date : 2026-12-27 · Statut : carte gelée AVANT tout calcul de cette idée. Demande de l'utilisateur : « un bot qui choisit sa technique selon la lecture du marché ».

## Ce qui a déjà été vu (à lire avant de juger les résultats)
Les deux techniques en jeu ont DÉJÀ été testées seules sur les mêmes données :
- XMOM-01 (momentum 28 j) : conception 2020-10→2023-12 Sharpe +1,50 (passe) ; EXAMEN FINAL 2024→ Sharpe −0,19 (refusée).
- REV7-01 (retour à la moyenne 7 j) : conception Sharpe −0,60 (refusée) ; pas d'examen final.
Conséquences, déclarées d'avance :
1. La période de conception n'est PAS vierge (elle a servi aux deux techniques) ; la période finale n'est pas vierge pour le momentum. Aucune période crypto n'est vierge pour cette idée : le seul test propre est le suivi futur en argent fictif.
2. Un résultat favorable ici ne vaudra donc que « mérite un suivi futur », jamais « validée ».
3. Le test se juge surtout sur ce que la BASCULE apporte en plus des deux techniques simples (voir critères).

## Hypothèse et mécanisme
Quand le marché a une direction soutenue, les cryptos qui ont monté continuent (sous-réaction, attention qui s'étale) ; quand il oscille sans direction, les excès se corrigent (liquidité temporaire). Un classement de régime décidé à l'avance, sans réglage, devrait donc choisir la bonne technique plus souvent que le hasard. Mécanisme plausible mais NON démontré en crypto ; le risque principal est que la bascule ne fasse que du bruit et des frais.

## Données
Le même panier que XMOM-01 et REV7-01 : clôtures quotidiennes Binance (comptant), 30 cryptos (signal_lab.COINS), chacune à partir de sa cotation ; au moins 10 cryptos disponibles pour être investi. Limites : biais de survie ; spot ; financement et emprunt ignorés (jambes courtes) ; frais 10 pb par unité de rotation.

## Règle exacte (aucun paramètre à choisir ensuite ; une seule variante)
À chaque date de rééquilibrage (tous les 7 jours à partir du premier jour du panier, comme XMOM-01), à la clôture t :
1. Régime, calculé sur BTC uniquement, avec des données ≤ t :
   - ER(t) = |C(t) − C(t−60)| / somme sur 60 jours de |C(j) − C(j−1)| (rapport d'efficacité de Kaufman de BTC).
   - TENDANCE si ER(t) > médiane des ER(j) sur les 365 jours précédant t (j ≤ t) ; sinon OSCILLATION.
   - CRISE (prioritaire) si la volatilité de BTC sur 20 jours (écart-type des rendements journaliers) dépasse le 90e centile de cette volatilité sur les 365 jours précédant t ; alors tout en espèces.
2. Positions : TENDANCE → portefeuille XMOM-01 (score = rendement 28 j, long 20 % les plus hauts, short 20 % les plus bas, 0,5 de chaque côté, neutre en dollars). OSCILLATION → portefeuille REV7-01 (score = − rendement 7 j, mêmes 20 %). CRISE → aucune position.
3. Détention 7 jours : décidé à la clôture t, gagné à partir de t+1. Frais 10 pb par unité de variation de poids (la bascule de technique paie donc ses frais réels).
Seuils (médiane 365 j, centile 90, fenêtre 60 j, 20 j) fixés ici une fois pour toutes, sans regarder aucun résultat de cette idée.

## Références de comparaison (calculées avec les mêmes frais, même période)
(a) toujours XMOM-01 ; (b) toujours REV7-01 ; (c) moitié-moitié permanente ; (d) régime ignoré mais mêmes jours de crise (espèces) ; (e) HASARD : les étiquettes de régime (tendance / oscillation / crise) décalées circulairement d'au moins 8 semaines (1000 tirages) ; p = (1 + nombre de tirages au moins aussi bons en Sharpe) / 1001.

## Périodes et critères
- CONCEPTION : 2020-10-01 → 2023-12-31. Passe si : rendement net > 0 ; Sharpe net ≥ 0,5 ; pire baisse ≥ −35 % ; p ≤ 0,05 ; ≥ 300 jours ; ET Sharpe ≥ (meilleur des Sharpe de (a), (b), (c)) + 0,2 (la bascule doit apporter quelque chose que les techniques simples n'ont pas).
- EXAMEN FINAL, une seule fois, seulement si la conception passe : 2024-01-01 → aujourd'hui, mêmes critères. Non vierge (voir plus haut).
- Robustesse exigée pour recommander : rendement net > 0 avec frais doublés ; avec exécution retardée d'un jour ; en retirant la crypto la plus contributrice. Information sans critère : part de semaines passées en TENDANCE / OSCILLATION / CRISE, Sharpe de chaque technique selon le régime qui lui a été attribué.

## Si ça passe
Suivi futur en argent fictif ≥ 120 jours (règles gelées) avant toute autre étape ; consignes complètes à ce moment-là. Si ça ne passe pas : résultat négatif annoncé tel quel, aucun réglage a posteriori (un autre régime = une nouvelle carte).
Ceci n'est pas un conseil financier ; simulation seulement.
