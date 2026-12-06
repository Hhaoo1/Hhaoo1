# Nouveau lot d'idées de signaux : procédure appliquée

6 idées déclarées avant le test · classement de ~30 cryptos Binance (comptant), 20 % achetés / 20 % vendus, 7 jours, frais 10 pb · CONCEPTION 2020-10 → 2023-12 · EXAMEN FINAL 2024-01 → aujourd'hui (une fois, seulement si la conception est passée) · seuil de hasard conception : 0,05 / 6 = 0.008

| Idée | Conception : Sharpe | Rendement | Pire baisse | p | Verdict | Examen final |
|---|---|---|---|---|---|---|
| XMOM-01 · Momentum transversal à 28 jours | 1.50 | +312% | -19% | 0.001 | PASSE | Sharpe -0.19 · -19% · p = 0.293 → **REFUSÉE** |
| REV7-01 · Retour à la moyenne à 7 jours | -0.60 | -61% | -77% | 0.676 | REFUSÉE | — |

## Cartes des idées

### XMOM-01 · Momentum transversal à 28 jours
- Hypothèse : Les cryptos qui ont le plus monté sur 28 jours continuent à surperformer la semaine suivante.
- Mécanisme : Sous-réaction à l'information et attention qui s'étale (Liu, Tsyvinski & Wu 2022, de mémoire).
- Règle : Score = rendement 28 j ; long 20 % les plus hauts, short 20 % les plus bas ; 7 jours ; frais 10 pb ; une seule variante.
- Hasard moyen (Sharpe, conception) : -0.32 · limites : Biais de survie : flatte le momentum (seules les gagnantes durables sont dans le panier). Neutre en dollars, pas en bêta.

### REV7-01 · Retour à la moyenne à 7 jours
- Hypothèse : Les cryptos qui ont le plus monté sur 7 jours sous-performent la semaine suivante.
- Mécanisme : Pression temporaire de liquidité, les teneurs de marché sont payés pour absorber (Jegadeesh 1990, Lehmann 1990 sur actions, de mémoire).
- Règle : Score = - rendement 7 j ; long 20 % les plus bas, short 20 % les plus hauts ; 7 jours ; frais 10 pb ; une seule variante.
- Hasard moyen (Sharpe, conception) : -0.32 · limites : Rotation hebdomadaire : les frais pèsent. Biais de survie : flatte l'achat des perdantes qui se sont redressées.

## Registre des essais (ajout seulement)

13 essais enregistrés dans `signals/ledger.csv`.

## À tester ensuite (cartes à remplir avant de coder)

- **BASIS-01** : Prime du perpétuel (premium) comme prédicteur du lendemain — NON TESTÉE : trop proche de funding_xs et mêmes données Hyperliquid (depuis 2023) déjà consommées : pas de passé vierge. Seulement via le suivi futur.
- **LIQCASC-01** : Rebond après une chute brutale avec volume anormal (proxy de liquidations en cascade) — TESTÉE (voir rapport_liqcasc_2026-12-06.md)
- **VOLMGMT-01** : Exposition à BTC/ETH réduite quand la volatilité prévue monte (gestion par la volatilité) — TESTÉE (voir rapport_volmgmt_2026-12-06.md)
- **OI-01** : Variation de l'intérêt ouvert avec le prix — NON TESTABLE maintenant : historique d'intérêt ouvert indisponible (Binance futures bloqué, Hyperliquid = valeur du moment seulement) ; un instantané quotidien est enregistré depuis le suivi (forward/oi) pour tester dans quelques mois
- **SEASON-01** : Une seule hypothèse de saisonnalité déclarée (ex. week-end), pas un balayage des 168 heures — TESTÉE : effet lundi sur BTC (voir rapport_season_2026-12-06.md)
- **LIST-01** : Annonces de cotation / retrait de cryptos — TESTÉE sous forme réduite : dérive après la cotation elle-même (annonces indisponibles) (voir rapport_listing_2026-12-06.md)
- **XMOM-01** : Momentum transversal à 28 jours (long 20 % forts, short 20 % faibles) — CARTE ÉCRITE (signals/cartes_lot2.md) : moteur prêt
- **REV7-01** : Retour à la moyenne à 7 jours — CARTE ÉCRITE (signals/cartes_lot2.md) : moteur prêt
- **TREND-01** : BTC+ETH détenus seulement au-dessus de la moyenne 100 jours (taille de position) — CARTE ÉCRITE : moteur overlay prêt
- **BREADTH-01** : Largeur de marché (part des cryptos au-dessus de leur moyenne 50 j) comme interrupteur sur BTC — CARTE ÉCRITE : petite extension du moteur à faire avant
- **BAB-01** : Parier contre le bêta, neutre en bêta — CARTE ÉCRITE : pondération neutre en bêta à coder + tester avant
- **DOMROT-01** : Rotation BTC ↔ altcoins selon la force relative à 30 jours — CARTE ÉCRITE : moteur de commutation à coder avant

## Limites

- Biais de survie : seulement des cryptos qui existent encore ; il flatte surtout les idées qui achètent ce qui a bien tenu.
- Ventes à découvert via perpétuels : financement ignoré. Cryptos peu liquides : frais réels supérieurs à 10 pb.
- Prix de comptant Binance ; aucune exécution réelle.

Ceci n'est pas un conseil financier.
