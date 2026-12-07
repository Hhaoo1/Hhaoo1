# BAB-02 · Rendre BAB-01 praticable : deux variantes déclarées, suivies sur le FUTUR

Date : 2026-12-07 · Statut : carte gelée AVANT tout suivi. BAB-01 reste intact (règle, suivis, bot).

## Ce qui a été mesuré avant d'écrire cette carte (descriptif, règle BAB-01 inchangée)
Financement réel d'Hyperliquid appliqué aux positions de BAB-01 (juillet 2023 → décembre 2026, 16 des 30 cryptos ont un financement en cache, soit 68 % du poids ; les autres comptées à 0, donc mesure incomplète) :
- Financement net annualisé : **−1,3 %** (jambe longue −3,7 %, jambe courte +2,4 %). Mon hypothèse « vendre les bêtas forts rapporte du financement » est **vraie mais insuffisante** : la jambe longue, plus lourde (environ 70 % du poids), paie plus que la jambe courte ne reçoit.
- Même période, mêmes poids : Sharpe 0,71 sans financement, **0,66 avec** ; rendement +61 % contre +54 % ; pire baisse −34 % contre −33 %.
- Conclusion : le financement n'est ni le sauveur ni le tueur de BAB-01. Les vrais freins restent le biais de survie, les frais de rotation, l'univers non négociable et la mauvaise année 2026.

## Pourquoi ces variantes et pas d'autres (mécanisme, pas résultats)
Elles ne changent PAS le signal (bêta 90 jours, 20 % / 20 %, neutre en bêta). Elles ne touchent que ce qui rend BAB-01 coûteux ou impraticable :
- **BAB2-A « lent »** : rééquilibrage tous les **14 jours** au lieu de 7. Mécanisme : le bêta sur 90 jours bouge lentement ; faire tourner deux fois moins réduit les frais sans perdre l'information. Risque : réagir plus tard.
- **BAB2-C « négociable »** : le classement et les poids ne portent que sur les cryptos **qui ont un perpétuel actif sur Hyperliquid à la date de départ** (liste figée dans `forward/bab2/hl_universe.json`), 7 jours. Mécanisme : c'est la version qu'on peut vraiment exécuter ; elle supprime les poids non exécutables (6 des 30 cryptos de BAB-01 n'ont pas de perpétuel).
Variantes écartées volontairement : rétrécir les bêtas (ne change pas le classement, presque identique), changer la fenêtre 90 jours ou les quantiles (réglage = risque de s'adapter au passé).

## ⚠ Honnêteté sur les données
Les données 2020-2026 de BAB-01 sont consommées (conception, examen final, analyse par année). **Aucun test historique de BAB2-A ou C ne compterait.** La seule validation possible est le suivi futur en argent fictif ci-dessous.

## Règles (gelées)
- Suivi de chaque variante : journal `forward/bab2/<A|C>/decisions.csv` en AJOUT SEULEMENT, décisions à la clôture avec les seuls prix connus, prix tirés de `forward/bab/prices.csv.gz` (mêmes 30 cryptos Binance), frais 10 pb par unité de rotation, sensibilité à l'emprunt 0 / 30 / 60 %/an sur la jambe courte (comme BAB-01).
- Départ : première exécution ; dates de rééquilibrage de A : départ + 14 k jours ; de C : départ + 7 k jours.
- Univers de C : cryptos de la liste BAB-01 ayant un perpétuel actif (non retiré de la cote) sur Hyperliquid au départ, BTC compris comme référence (jamais investi, comme BAB-01) ; au moins 12 cryptos classables, sinon à plat.

## Critères de jugement (fixés avant)
Après **120 jours** pour chaque variante, comparée à BAB-01 sur les MÊMES jours :
- rendement net > 0 (emprunt 0 %), Sharpe ≥ 0,5, pire baisse ≥ −35 %, **t > 1,96** (deux variantes → seuil corrigé) ;
- ET Sharpe ≥ Sharpe de BAB-01 + 0,2 sur les mêmes jours (sinon BAB-01 reste la référence, la variante n'apporte rien) ;
- rendement net > 0 aussi à 30 % d'emprunt.
Un échec clôt la variante. Aucune règle n'est retouchée en cours de route. Ces suivis ne comptent PAS pour `signals/REGLE_DECISION.md` (v1 gelée) ; ils éclairent seulement quelle version de BAB-01 est la plus praticable.

## Ce qu'on ne promet pas
BAB-01 peut très bien ne jamais être rentable. Ces deux suivis servent à savoir si l'on peut l'exécuter à moindre coût ; ils ne créent pas d'avantage.
