# Idée « événement » testée avec la procédure

## LIQCASC-01 · Rebond après chute brutale à volume anormal

- Hypothèse : Après une bougie horaire extrême (|mouvement| >= 3 écarts-types) avec un volume >= 3 fois sa médiane, le prix revient en partie sur les 6 heures suivantes (chute -> hausse, hausse -> baisse).
- Mécanisme : Les liquidations forcées et les paniques vendent sans regarder le prix : leur impact est temporaire. Celui qui fournit de la liquidité à ce moment est payé par ceux qui sont forcés de vendre. Risque : une vraie mauvaise nouvelle fait continuer la chute (momentum) ; l'effet peut avoir disparu avec la concurrence des teneurs de marché rapides.
- Règle (gelée avant le test) : Déclencheur à la clôture de t : |rendement ouverture->clôture| >= 3 écarts-types (168 h précédentes) ET volume >= 3 x médiane (168 h précédentes). Entrée au marché à l'ouverture de t+1, sortie à la clôture de t+6 h, une position par crypto, 20 % du capital par trade, frais 8 pb par côté (5 pb + 3 pb de glissement).

| Étape | Période | Trades | Sharpe | Rendement | Pire baisse | t | Hasard (Sharpe moyen) | p | Verdict |
|---|---|---|---|---|---|---|---|---|---|
| Conception | 2022-01 → 2024-11 | 952 | -1.05 | -33.7% | -35.1% | -1.79 | -1.50 | 0.224 | **REFUSÉE** |
| Examen final | — | — | — | — | — | — | — | — | non lancé (réservé aux idées qui passent la conception) |

Détail des trades de la conception : 952 trades · rendement moyen net par trade -0.20% · gagnants 47% · après chute (achat) 490 trades, après hausse (vente) 462 trades · par crypto : ETH 336, BTC 319, SOL 297

Limites : Comptant au lieu de perpétuel ; frais supposés ; événements rares (peu de trades) ; plusieurs cryptos très corrélées sont déclenchées en même temps.

Registre : 7 essais dans `signals/ledger.csv`.

Ceci n'est pas un conseil financier.
