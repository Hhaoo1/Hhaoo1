# LIST-01 : dérive après cotation sur Binance

- Hypothèse : Après leur cotation sur Binance, les cryptos sous-performent le marché sur les semaines suivantes.
- Mécanisme : Pic d'attention et offre des premiers détenteurs (initiés, airdrops) à la cotation ; les nouvelles cotations reculent ensuite (documenté sur les introductions en bourse d'actions : sous-performance à long terme, Ritter 1991 ; crypto : à vérifier).
- Données : Bougies journalières Binance de TOUTES les paires USDT de exchangeInfo, y compris suspendues (statut BREAK) = pas de biais de survie.
- Règle (gelée avant le test) : Événement = première bougie J. Vente à découvert à l'ouverture de J+2, clôture à la clôture de J+31. Frais 20 pb par côté + 3 pb/jour de portage. 5 % du capital par position. Conception : cotations 2019-02..2023-12 ; examen final : cotations 2024-01+ (une fois). Critères : >= 50 événements, rendement moyen net > 0 ET > 0 sans les 3 pires événements, p <= 0,05 contre des ventes de 30 jours tirées au hasard, Sharpe >= 0,5, baisse maximale >= -35 %.
- Arrêt : Un critère manqué : abandon, pas de changement de durée ni de jour d'entrée.

| Étape | Période des cotations | Événements | Rendement moyen/événement | médian | sans les 3 pires | pire | Hasard (moyenne) | p | Sharpe (5 % du capital) | pire baisse | Verdict |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Conception | 2019-02 → 2023-12 | 390 | +0.1% | +18.0% | +7.0% | -1872% | -25.7% | 0.002 | 0.01 | -94% | **REFUSÉE** |
| Examen final | — | — | — | — | — | — | — | — | — | — | non lancé |

Limites : Les ANNONCES ne sont pas testées (calendrier indisponible) : seulement la cotation elle-même. Vendre à découvert une nouvelle cotation est souvent impossible ou très coûteux (emprunt rare) : le test suppose un accès à 3 pb/jour, ce qui est OPTIMISTE. Un squeeze extrême est une perte non plafonnée.

Registre : 10 essais dans `signals/ledger.csv`.

Ceci n'est pas un conseil financier.
