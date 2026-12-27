# STABLE-01 · L'offre de stablecoins comme indicateur de liquidité : détenir BTC seulement quand elle croît

Date : 2026-12-27 · Statut : carte gelée AVANT tout calcul de cette idée. Demande de l'utilisateur : trouver quelque chose de solide à partir de ce qu'on sait des stablecoins (capital en attente, liquidité du marché).

## Ce qui a déjà été vu
- Aucune idée sur les stablecoins n'a été testée. Idées voisines (exposition BTC gérée) : VOLMGMT-01, TREND-01 et BREADTH-01, toutes refusées à la conception (registre).
- Coup d'œil déjà fait, déclaré : sur les 12 derniers mois, l'offre d'USDT est passée d'environ 187 à 170 Md$ et celle d'USDC de 76 à 69 Md$ (CoinGecko). Je n'ai pas regardé le prix de BTC en regard, ni l'historique plus ancien.

## Hypothèse et mécanisme
Quand l'offre totale de stablecoins croît, de nouveaux dollars entrent dans l'écosystème crypto (émission contre dollars) et une partie finit par acheter des actifs risqués : BTC monte plus souvent. Quand elle stagne ou se contracte, la liquidité sort. Ce n'est PAS un pari qu'on est payé par quelqu'un : c'est un indicateur de conditions de marché. Ce qui peut le faire échouer : l'offre suit le prix (causalité inverse : les gens créent des stablecoins APRÈS une hausse), les émissions servent surtout aux échanges internes et au levier, et BTC réagit plus vite que l'offre.

## Données
- Offre : DefiLlama (stablecoins.llama.fi, `stablecoincharts/all`), champ `totalCirculatingUSD.peggedUSD` : offre quotidienne de tous les stablecoins, du 2017-11-29 à aujourd'hui.
- Prix : clôtures quotidiennes Binance BTC (signal_lab.load_panel, depuis 2019-01-01).
Limites : l'historique de DefiLlama peut être corrigé après coup (donnée non figée au moment) : on retarde l'offre d'un jour pour limiter le biais, sans l'éliminer ; l'offre totale inclut des stablecoins récents (USDe, etc.) dont la nature diffère de l'USDT ; une seule crypto (BTC) ; peu de cycles.

## Règle exacte (une seule variante, aucun paramètre ensuite)
À la clôture du jour t (décision toutes les 7 jours, comme les idées « taille de position » du moteur) : g = log(offre totale au jour t−1 / offre totale au jour t−29), c'est-à-dire la croissance sur 28 jours, offre retardée d'un jour. Exposition à BTC = 1 si g > 0, sinon 0 (liquidités). Appliquée au rendement du lendemain ; frais 10 pb par unité d'exposition changée ; pas de levier ; pas de vente à découvert.
Le seuil 0, la fenêtre 28 jours et le retard d'un jour sont fixés ici une fois pour toutes.

## Hasard
Même exposition décalée circulairement dans le temps (de 5 % à 95 % de la série), 400 tirages ; p = (1 + nombre de tirages au moins aussi bons en Sharpe) / 401.

## Périodes et critères (moteur « overlay » de signal_lab)
- CONCEPTION : 2019-01-01 → 2023-12-31. Passe si : Sharpe géré ≥ Sharpe acheter-garder + 0,2 ; pire baisse ≤ 0,8 × celle de la référence à exposition moyenne égale ; rendement net > 0 ; p ≤ 0,05 ; ≥ 300 jours. (Une seule idée dans ce lot.)
- EXAMEN FINAL, une seule fois, seulement si la conception passe : 2024-01-01 → aujourd'hui, mêmes critères. Période vierge pour cette idée.
- Information (sans critère) : exposition moyenne, rendement et Sharpe de l'acheter-garder, du « moitié du temps investi » constant.

## Si ça passe
Suivi futur en argent fictif ≥ 120 jours avant toute autre étape. Si ça ne passe pas : résultat négatif annoncé tel quel, aucun réglage a posteriori.
Ceci n'est pas un conseil financier ; simulation seulement.
