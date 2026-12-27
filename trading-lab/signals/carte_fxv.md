# FXV-01 · Écart de financement entre plateformes (Hyperliquid contre OKX), position neutre

Date : 2026-12-27 · Statut : carte gelée AVANT tout calcul d'écart de financement. Seules les profondeurs de données (nombre de lignes, dates de début) ont été regardées. Demande de l'utilisateur : « lance la piste 1 » (être payé sans prédire, avec peu de rotation).

## Ce qui a déjà été vu
Rien de cette idée. Nos idées précédentes étaient des signaux de prix ; celle-ci n'en utilise aucun. Le portage « comptant contre perpétuel » (carry_bot, funding_xs) utilise le financement d'UNE plateforme ; ici on compare DEUX plateformes pour la même crypto.

## Hypothèse et mécanisme
Le taux de financement d'un même contrat perpétuel diffère d'une plateforme à l'autre (clientèles, effet de levier et mécanismes différents). Acheter le perpétuel là où le financement est bas (ou négatif) et vendre le perpétuel là où il est élevé donne une position sans exposition au prix de la crypto (neutre en delta) qui touche l'écart de financement. Qui nous paie : les traders à effet de levier d'une des deux plateformes qui paient un financement supérieur à celui de l'autre pour tenir leur direction. Ce qui peut le faire disparaître : l'arbitrage (l'écart se referme), les frais, le risque de liquidation sur une jambe, une divergence des prix entre les deux plateformes, des limites de retrait / transfert, la défaillance d'une plateforme.

## Données
- Financement Hyperliquid : historique horaire (API publique `fundingHistory`), taux PAR HEURE. Financement OKX : historique par événement (toutes les 8 h pour BTC ; 4 h ou 8 h selon les contrats), taux PAR PÉRIODE ; l'historique OKX ne remonte qu'à environ 3 mois (2026-09-22 → 2026-12-27).
- Prix d'ouverture quotidiens (UTC 00:00) des deux perpétuels, pour mesurer l'écart de prix entre plateformes (« base ») entre l'entrée et la sortie.
- Univers : parmi les 140 cryptos présentes sur les deux plateformes au 2026-12-27, les 30 qui ont le plus gros volume quotidien en dollars sur Hyperliquid à cette date (choix connu au 2026-12-27 : biais de survie / de liquidité déclaré).
Limites : 96 jours seulement (≪ 300) : AUCUN verdict de validation n'est possible sur ces données ; c'est une étude de FAISABILITÉ ; la preuve doit venir du suivi futur.

## Règle exacte (une seule variante, aucun paramètre ensuite)
Chaque jour à 00:00 UTC (décision avec les données strictement antérieures) :
1. Pour chaque crypto de l'univers : écart moyen sur les 7 jours précédents e = (somme des financements Hyperliquid reçus par un vendeur) − (somme des financements OKX payés par un acheteur) / 7 jours, annualisé (×365). Signe + : vendre Hyperliquid, acheter OKX. Signe − : l'inverse.
2. Entrée si |e| ≥ 20 % par an et si la crypto n'est pas déjà détenue ; sortie si |e| < 7 % par an, si le signe de e change, ou après 30 jours de détention. Au plus 5 positions ; si plus de 5 entrées sont possibles, on prend les 5 plus grands |e| (priorité aux positions déjà ouvertes).
3. Taille : chaque position a la même valeur sur chaque plateforme (0,2 du capital par jambe et par position, soit au plus 1,0 de valeur par plateforme) ; capital = 1 ; levier maximum 3 par plateforme ; rendement exprimé sur le capital.
4. Gains : financement reçu moins financement payé aux heures / événements réels, plus l'écart de prix (rendement de la jambe achetée − rendement de la jambe vendue, entre l'ouverture du jour d'entrée et l'ouverture du jour de sortie). Frais : 6,5 pb par jambe à l'entrée et à la sortie (4 jambes = 26 pb de la valeur d'une position).
Seuils (20 % / 7 % / 30 jours / 5 / 0,2 / 6,5 pb) fixés ici une fois pour toutes. Le seuil de 20 % est choisi pour que le gain de financement attendu sur 14 jours (≈ 78 pb) vaille environ 3 fois les frais aller-retour (26 pb).

## Étude de faisabilité (aucun verdict de validation)
Rapporter : rendement net sur capital et annualisé, Sharpe quotidien, pire baisse, nombre de positions, durée moyenne, part du temps investi, décomposition (financement / écart de prix / frais), même résultat avec frais ×2 et avec un retard d'entrée d'un jour, et la PERSISTANCE de l'écart (corrélation entre l'écart des 7 jours précédents et l'écart des 7 jours suivants, par crypto). Mettre en regard de la durée trop courte.

## Suivi futur (la vraie épreuve)
Règles gelées ci-dessus ; suivi quotidien en argent fictif ; ≥ 120 jours ; critères : rendement net > 0, Sharpe > 0,5, pire baisse ≥ −10 %, t > 1,65 sur la moyenne quotidienne ; rapporter l'écart de prix et le coût réel de chaque position. Pas de modification de signals/REGLE_DECISION.md (ce suivi est un NOUVEAU suivi, hors règle v1).

## Si ça ne passe pas
Résultat négatif annoncé tel quel ; aucun réglage a posteriori.
Ceci n'est pas un conseil financier ; simulation seulement.
