# Idée « taille de position » testée avec la procédure

## VOLMGMT-01 · Exposition gérée par la volatilité (BTC + ETH)

- Hypothèse : En réduisant l'exposition quand la volatilité récente est haute, on obtient un meilleur rapport rendement/risque que d'acheter-garder, parce que la volatilité est persistante (prévisible) alors que le rendement espéré ne monte pas avec elle.
- Mécanisme : Le prix du risque ne suit pas le risque : quand la volatilité double, le rendement attendu ne double pas (Moreira et Muir 2017, Harvey et al. 2018). On n'est pas payé par quelqu'un : on évite de porter du risque mal rémunéré. C'est de la TAILLE de position, pas un signal de direction : on reste exposé au sens du marché crypto (si BTC et ETH baissent durablement, on perd quand même).
- Règle (gelée avant le test) : Exposition = min(1, 0,5 / (écart-type des rendements quotidiens du portefeuille sur 30 jours x racine de 365)) ; décidée à la clôture, mise à jour tous les 7 jours, appliquée au rendement du lendemain ; frais 10 pb par unité d'exposition changée ; pas de levier. Référence : acheter-garder, et acheter-garder à EXPOSITION MOYENNE ÉGALE (constante). Critères : Sharpe géré >= Sharpe acheter-garder + 0,2 ; baisse maximale <= 0,8 x celle de la référence à exposition égale ; rendement net > 0 ; p <= 0,05 ; >= 300 jours.

| Étape | Période | Géré : Sharpe | rendement | pire baisse | Acheter-garder : Sharpe | rendement | pire baisse | Exposition moyenne | Réf. à exposition égale : pire baisse | rendement | Hasard (Sharpe) | p | Verdict |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Conception | 2019-01 → 2023-12 | 1.21 | +1089% | -68% | 1.13 | +1469% | -76% | 75% | -64% | +924% | 1.09 | 0.124 | **REFUSÉE** |
| Examen final | — | — | — | — | — | — | — | — | — | — | — | — | non lancé |

Limites : Ne crée pas de rendement par elle-même : améliore le rapport rendement/risque d'une position longue. Période 2019-2023 de conception : contient le krach de mars 2020 et le marché baissier de 2022.

Registre : 8 essais dans `signals/ledger.csv`.

Ceci n'est pas un conseil financier.
