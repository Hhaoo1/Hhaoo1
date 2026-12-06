# BABSNIPE-01 · BAB-01 « tireur d'élite » : on ne tire que quand tout est aligné

Date : 2026-12-06 · Statut : carte gelée AVANT le test (aucune combinaison de conditions n'a été comparée à une autre) · Nouvelle idée : BAB-01 reste intacte.

## Hypothèse
BAB-01 (long bêtas faibles / short bêtas forts, neutre en bêta) rapporte surtout quand trois conditions sont réunies ; en les attendant on évite les semaines où le pari est dangereux ou sans substance.

## Les trois « éléments » (choisis AVANT, à partir du mécanisme, jamais depuis les résultats)
1. **Le vent (l'écart à exploiter)** : écart de bêta moyen entre la jambe courte et la jambe longue > sa médiane des 52 derniers rééquilibrages (hors le courant). Mécanisme : l'effet BAB est censé proportionnel à l'écart de bêta (Frazzini & Pedersen 2014, de mémoire).
2. **Le soleil (le temps calme)** : volatilité de BTC sur 30 jours < sa médiane des 365 derniers jours (hors le jour courant). Mécanisme : en panique, la jambe courte (bêtas forts) est exposée aux rebonds brutaux.
3. **La direction (la stratégie fonctionne)** : le rendement cumulé des 28 derniers jours de BAB-01 **sans filtre** (stratégie fantôme calculée même quand on est à plat) est > 0. Mécanisme : l'anomalie vit par vagues ; on suit la vague (tendance de la stratégie).

**Aucun nombre à choisir** : tous les seuils sont des médianes glissantes qui s'auto-calibrent ; les durées (52, 365, 30, 28) sont déclarées ici et figées. Les trois conditions doivent être vraies en même temps ; sinon on reste en liquidités toute la semaine (positions à zéro).
Au moins 26 rééquilibrages d'historique pour calculer la médiane du « vent », 180 jours pour celle du « soleil » ; sinon : pas de tir.

## Règle
Chaque semaine (mêmes dates que BAB-01), calculer les poids de BAB-01 ; les appliquer seulement si les trois conditions sont vraies, sinon poids = 0 ; frais 10 pb sur chaque variation de poids (entrer et sortir coûte).

## Comparaison honnête et critères (fixés avant)
- Conception 2020-10-01 → 2023-12-31, examen final 2024-01-01 → aujourd'hui (une seule fois, seulement si la conception passe).
- **Passe si** : Sharpe net ≥ 0,5 ET Sharpe ≥ celui de BAB-01 sans filtre sur la même période + 0,2 ; rendement net > 0 ; pire baisse ≥ −35 % ; **au moins 25 semaines de tir** ; p ≤ 0,05 contre le hasard : même nombre de semaines actives tirées au hasard parmi toutes les semaines (1000 tirages, mêmes frais).
- Un tir manqué ne change rien : pas de variante ensuite.

## ⚠ Honnêteté sur les données
Les données 2020-2026 de BAB-01 ont déjà été examinées (conception, examen final, et mon analyse par année qui montre une mauvaise année 2026). **Ce test n'est donc PAS un examen vierge** : les seuils sont sans paramètre libre et les conditions viennent du mécanisme, mais le choix même de « sniper » a été motivé après avoir vu que BAB-01 avait des périodes faibles. Un succès ici ne vaudra qu'**une autorisation de suivre l'idée en argent fictif**, pas une validation. Seul le suivi futur compte.

## Limites déjà connues
- Les trois conditions peuvent être partiellement redondantes (temps calme et stratégie qui marche vont souvent ensemble).
- Peu de semaines actives : la puissance statistique est faible, d'où le minimum de 25.
- Mêmes biais que BAB-01 (survie, emprunt de la jambe courte non inclus).

## Contrôle complémentaire (descriptif, ne décide pas)
Même règle sur l'univers large de BABWIDE-01 (sans biais de survie) : le filtre aide-t-il une stratégie qui échoue ? Si le filtre « sauve » BABWIDE sans la sauver sur 30 cryptos, ce n'est pas un signe de force.
