# CANDLE-01 · Bougies de retournement (doji, marteau / étoile filante, avalement) avec confirmation, 30 cryptos, bougies journalières

Date : 2026-12-27 · Statut : carte gelée AVANT tout calcul de cette idée. Demande de l'utilisateur : tester « le régime avec les bougies doji, les bougies de retournement avec confirmation ». Lecture retenue : les bougies servent à repérer un CHANGEMENT de régime (retournement) ; on parie sur ce retournement après confirmation.

## Ce qui a déjà été vu
- REGIME-01 (bascule momentum / retour à la moyenne selon un régime mesuré par le rapport d'efficacité de BTC) : refusée, Sharpe 0,04 (registre, essai 41).
- Aucune idée de bougies japonaises n'a été testée avant celle-ci. Les données journalières des 30 cryptos ont servi à d'autres idées (momentum, bêta, etc.) mais pas à ce signal.
- Théorie : les figures de chandeliers n'ont, de mémoire (non vérifiée ici), pas de soutien solide après frais dans la littérature sur actions et devises ; en crypto, preuve mince. Mécanisme faible : ce test sert à le vérifier, pas à le supposer.

## Hypothèse et mécanisme
Après une baisse, une bougie d'indécision ou de rejet (doji, marteau, avalement haussier) suivie d'une clôture qui dépasse son plus haut signale que les vendeurs sont épuisés : la hausse suivante dépasserait le hasard. Symétrique à la hausse (vente). Qui nous paie : les vendeurs forcés ou pressés. Pourquoi cela pourrait durer : peu probable ; la figure est publique depuis des siècles et facile à arbitrer. Ce qui peut le faire disparaître : la concurrence et la tendance (une baisse continue après un doji est fréquente).

## Données
Les mêmes 30 cryptos que XMOM-01 : bougies journalières Binance (comptant) ouverture, plus haut, plus bas, clôture (signal_lab.COINS) ; chacune à partir de sa cotation. Limites : biais de survie ; spot (la vente à découvert est supposée possible, financement et emprunt ignorés) ; frais 10 pb par côté.

## Règle exacte (une seule variante, aucun paramètre ensuite)
Pour chaque crypto, soit P la bougie de la veille du jour t et conf = la bougie t (jour de la confirmation). Corps = |clôture − ouverture| ; amplitude = plus haut − plus bas > 0 ; mèche haute = plus haut − max(ouverture, clôture) ; mèche basse = min(ouverture, clôture) − plus bas.
- Contexte haussier-potentiel : clôture(P) < clôture(P − 5 jours). Contexte baissier-potentiel : clôture(P) > clôture(P − 5 jours).
- Figures de retournement HAUSSIER sur P (au moins une) :
  1. doji : corps ≤ 10 % de l'amplitude ;
  2. marteau : corps > 0, mèche basse ≥ 2 × corps, mèche haute ≤ corps ;
  3. avalement haussier : P est haussière (clôture > ouverture), la bougie avant P est baissière, ouverture(P) ≤ clôture(avant P) et clôture(P) ≥ ouverture(avant P).
- Figures de retournement BAISSIER sur P (au moins une, dans le contexte baissier-potentiel) : doji (même définition) ; étoile filante : corps > 0, mèche haute ≥ 2 × corps, mèche basse ≤ corps ; avalement baissier (symétrique de 3).
- CONFIRMATION (haussier) : clôture(t) > plus haut(P). CONFIRMATION (baissier) : clôture(t) < plus bas(P). Sans confirmation, aucun signal.
- Signal lu à la clôture de t ; ACHAT (haussier) ou VENTE (baissier) ; entrée à l'ouverture de t+1 ; sortie à la clôture de t+7 ; une seule position à la fois par crypto ; 20 % du capital par trade ; frais 10 pb par côté (20 pb aller-retour).
(Moteur : signal_lab.run_event_stage, déclencheurs +1 / −1, mêmes règles que LIQCASC-01.)

## Hasard
Mêmes déclencheurs décalés circulairement dans le temps, indépendamment pour chaque crypto (200 tirages) ; p = (1 + nombre de tirages au moins aussi bons en Sharpe) / 201.

## Périodes et critères
- CONCEPTION : 2022-01-01 → 2024-11-30 (période « événements » du moteur). Passe si : rendement net > 0 ; Sharpe net ≥ 0,5 ; pire baisse ≥ −35 % ; p ≤ 0,025 (durci : deuxième idée de la même séance sur le thème « régime / retournement ») ; ≥ 300 jours ; ≥ 50 trades.
- EXAMEN FINAL, une seule fois, seulement si la conception passe : 2024-12-01 → aujourd'hui, mêmes critères avec p ≤ 0,05.
- Information (sans critère) : nombre de trades, rendement moyen par trade net, part de gagnants, achats contre ventes, répartition par crypto, Sharpe des achats seuls et des ventes seules.

## Si ça passe
Suivi futur en argent fictif ≥ 120 jours avant toute autre étape. Si ça ne passe pas : résultat négatif annoncé tel quel, aucun réglage (une autre figure ou une autre durée de détention serait une nouvelle carte).
Ceci n'est pas un conseil financier ; simulation seulement.
