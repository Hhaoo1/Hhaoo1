# ETFTREND-01 · Tendance mensuelle sur 5 ETF diversifiés (type « Faber »)

Date : 2026-12-07 · Statut : carte gelée AVANT le test. Une règle modifiée = nouvel identifiant.

## Pourquoi cette idée (et pas une énième idée crypto)
Les 26 essais crypto n'ont donné qu'un résultat fragile. Ici on cherche quelque chose de plus solide dans son mécanisme : réduire les grosses baisses d'un portefeuille diversifié (actions, obligations, immobilier, or) en sortant d'un actif quand il passe sous sa moyenne de 10 mois environ. Mécanisme : les grosses baisses d'actifs s'étalent sur des mois (ventes forcées, réallocations lentes), donc être sorti après un premier recul évite une partie de la suite. Ce n'est PAS une promesse de rendement plus élevé : l'objectif honnête est un meilleur rapport rendement/baisse maximale. Référence de littérature : idée popularisée par Mebane Faber (2007), citée de mémoire, non revérifiée ici.

## Hypothèse et signe attendu
Détenir chaque actif seulement quand son cours est au-dessus de sa moyenne simple à 200 séances, contrôlé à chaque fin de mois, réduit la pire baisse par rapport à garder les 5 actifs en permanence, sans réduire le Sharpe.

## Données
Yahoo Finance, cours ajustés des dividendes : SPY (actions US), EFA (actions hors US), IEF (obligations d'État 7-10 ans), VNQ (immobilier coté), GLD (or). Choisis avant tout calcul pour couvrir quatre grandes familles ; DBC (matières premières) écarté car il démarre en 2006. Non contenu : frais de gestion déjà dans les cours ajustés, fiscalité, écart d'achat-vente réel, risque de remplacement d'un fonds.

## Règle exacte
- Dernier jour de bourse de chaque mois, à la clôture : pour chaque actif, signal = 1 si clôture > moyenne simple des 200 dernières clôtures, sinon 0.
- Poids de chaque actif pendant le mois suivant (à partir du lendemain) : signal x 1/5. Ce qui n'est pas investi reste en espèces à rendement 0 (hypothèse prudente).
- Frais : 5 pb par unité de rotation, à chaque changement de poids.
- Un seul paramètre déclaré (200 séances, fin de mois) : aucune variante.

## Périodes
- CONCEPTION : 2005-10-03 → 2009-12-31 (démarrage après que la moyenne de GLD, le plus récent, soit calculable ; inclut la crise de 2008). Période courte : peu de puissance statistique, dit ici.
- EXAMEN FINAL, une seule fois et seulement si la conception passe : 2010-01-04 → aujourd'hui. ⚠ Non vierge : une chasse à 24 stratégies de tendance sur 20 ETF (2010-2026) a déjà eu lieu (rapport_multi_ETF, refusée, p = 0,46). Ce résultat ne comptera donc pas comme validation indépendante.

## Comparaison et critères (fixés avant)
- Référence B&H : les mêmes 5 actifs, poids 1/5 permanents, rééquilibrés chaque mois, mêmes frais.
- Hasard (placebo de timing) : pour chaque actif, des suites mensuelles aléatoires de « investi / pas investi » avec la même probabilité moyenne d'être investi (1 000 tirages). p = part des tirages au moins aussi bons en Sharpe.
- **Passe** si : rendement net > 0 ; Sharpe net ≥ 0,5 ; pire baisse ≥ −35 % ; pire baisse meilleure que celle de B&H d'au moins 10 points de pourcentage ; Sharpe ≥ Sharpe de B&H − 0,1 ; p ≤ 0,05 ; ≥ 300 jours.
- Un échec clôt l'idée ; on ne répare pas la règle.

## Critère d'arrêt
Si la pire baisse de la règle n'est pas meilleure que celle de B&H, l'idée est fausse (c'est son seul objectif).
