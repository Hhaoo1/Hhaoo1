# Procédure pour tester une nouvelle idée de signal

Objectif : savoir vite si une idée vaut quelque chose, **sans** se tromper soi-même. Chaque règle ci-dessous existe parce qu'une erreur nous a coûté du temps.
Le code (`tradinglab/signal_lab.py`) fait respecter les points marqués 🔒.

## 0. Principes
1. Une idée n'est pas un résultat. Beaucoup d'idées plausibles échouent ; c'est normal.
2. Une idée sans **mécanisme** (qui nous paie, et pourquoi ça durerait) n'est pas testée. « Ça a marché sur le graphique » n'est pas un mécanisme.
3. On teste d'abord sur un passé jamais regardé, puis **une seule fois** sur un examen final, puis sur le futur en argent fictif. Jamais d'argent réel avant la 3e étape.
4. Chaque essai est compté. Plus on essaie d'idées, plus le seuil de hasard devient strict.

## 1. Carte d'idée (à remplir AVANT de toucher aux données)
- **Identifiant** (ex. `MAXLOT-01`). Une règle modifiée = nouvel identifiant 🔒.
- **Hypothèse** en une phrase, avec le **signe attendu** (acheter quoi, vendre quoi).
- **Mécanisme** : qui nous paie ? pourquoi cet acteur continue-t-il à le faire ? qu'est-ce qui pourrait le faire disparaître ?
- **Données** exactes, et ce qu'elles ne contiennent pas (survie, frais, délais).
- **Règle exacte** : formules, durées, quantiles, fréquence. **Aucun paramètre à choisir ensuite.** Si on veut comparer des variantes, on les déclare toutes ici (liste finie) et on corrige pour leur nombre.
- **Frais et glissement** réalistes (sinon la conclusion est optimiste).
- **Critère d'arrêt** : ce qui prouve que l'idée est fausse.

## 2. Filtre de plausibilité (5 minutes, avant tout calcul)
- Capacité : combien d'argent peut-on y mettre sans bouger le prix ? (si c'est quelques dizaines de dollars, c'est de la curiosité, pas une stratégie)
- Concurrence : un acteur rapide ou bien financé fait-il déjà ça ? (si oui, l'avantage est probablement pris)
- Données : les a-t-on sur une période ancienne ET récente ? (sinon pas d'examen final possible)
- Frais : le gain attendu par opération dépasse-t-il largement les frais ? (le liquidity sweep est mort ici : 0 R avant frais, -0,29 R de frais)

## 3. Étape CONCEPTION 🔒
- Période **ancienne**, jamais regardée pour cette idée (par défaut 2020-10 → 2023-12).
- Une seule exécution de la règle déclarée. Frais inclus. Comparaison au **hasard** (classements mélangés).
- Passage si : Sharpe net ≥ 0,5, rendement net > 0, perte maximale ≤ 35 %, p ≤ **0,05 / (nombre d'idées du lot)**, ≥ 300 jours d'observations.
- Chaque exécution s'inscrit dans `signals/ledger.csv` (ajout seulement).

## 4. Étape EXAMEN FINAL 🔒
- Réservé aux idées qui ont passé la conception. **Une seule fois.** Période récente (par défaut 2024-01 → aujourd'hui).
- Mêmes critères, p ≤ 0,05. Un échec ici clôt l'idée : on ne « répare » pas la règle sur ces données (elles sont consommées).

## 5. Étape SUIVI FUTUR (argent fictif)
- Journal en ajout seulement, règles gelées, 120 jours au moins, mêmes critères + t > 1,65 (voir `forward*.py`).
- On y regarde aussi : dépend-elle d'une seule crypto ? survit-elle à un coût multiplié par 2 ? à 1 jour de retard ?

## 6. Étape TEST RÉEL MINUSCULE (seulement si 3, 4 et 5 sont passées)
- Montant dont la perte totale est sans conséquence ; frais réels mesurés ; on compare le résultat réel au résultat fictif.

## 7. Interdits (la liste de nos erreurs)
- Changer la règle après avoir vu un résultat (nouvel identifiant à la place).
- Réutiliser une période déjà consommée par l'examen final d'une idée proche.
- Présenter un résultat sans dire les frais supposés, le biais de survie et ce qui n'est pas vérifié.
- Conclure « validée » sur un seul régime de marché ou grâce à une seule crypto.

## 8. Ce qu'on regarde ensuite, pour chaque idée refusée
Une idée refusée est un résultat, pas un échec : elle est archivée dans le registre. On ne la rouvre que si une donnée nouvelle change le mécanisme (pas pour retoucher des paramètres).
