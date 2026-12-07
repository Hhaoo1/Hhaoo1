# TOM-01 · Effet « tournant du mois » sur SPY

Date : 2026-12-07 · Statut : carte gelée AVANT le test. Une règle modifiée = nouvel identifiant.

## Hypothèse
Les actions américaines rapportent plus pendant la dernière séance du mois et les trois premières du mois suivant que pendant les autres jours. Signe attendu : acheter SPY pendant ces 4 jours seulement et rester en espèces le reste du temps donne un meilleur rendement par jour investi, et un meilleur Sharpe que 4 jours quelconques par mois.

## Mécanisme (cité de mémoire, non revérifié ici)
Les flux réguliers (salaires versés dans des plans d'épargne retraite, achats programmés, rééquilibrages de fin de mois) arrivent à date fixe et poussent les cours à ces dates. Ce qui pourrait le détruire : l'effet est connu depuis les années 1980 (travaux d'Ariel, 1987, de mémoire) ; les arbitragistes l'ont peut-être déjà épuisé.

## Données
Yahoo Finance, SPY, cours ajustés, depuis 1993-01-29. Ne contient pas : écarts d'achat-vente réels, fiscalité.

## Règle exacte (aucun paramètre à choisir)
- Jours de rendement investis : la **dernière séance de chaque mois** et les **3 premières séances** du mois suivant (4 jours de rendement).
- Entrée à la clôture de l'avant-dernière séance du mois, sortie à la clôture de la 3e séance du mois suivant. Le calendrier est connu à l'avance : aucun regard sur l'avenir.
- Hors de ces jours : espèces à rendement 0 (prudent).
- Frais : 2 pb par côté (entrée et sortie à chaque mois).

## Périodes
- CONCEPTION : 1993-02-01 → 2009-12-31.
- EXAMEN FINAL, une seule fois, seulement si la conception passe : 2010-01-04 → aujourd'hui. ⚠ Non vierge : les données SPY ont déjà servi à une chasse à 52 stratégies (rapport_SPY, refusée) ; cette règle n'en faisait pas partie mais le marché 2010-2026 est connu.

## Comparaison et critères (fixés avant)
- Hasard (placebo) : chaque mois, un bloc de 4 séances consécutives tiré au hasard (même exposition, même nombre d'opérations) ; 1 000 tirages ; p = part des tirages au moins aussi bons en Sharpe.
- **Passe** si : rendement net > 0 ; Sharpe net ≥ 0,5 ; pire baisse ≥ −35 % ; p ≤ 0,05 ; ≥ 300 jours de rendement investis.
- Descriptif seulement : rendement moyen par jour dans la fenêtre contre hors fenêtre.
- Un échec clôt l'idée ; on ne répare pas la règle.

## Critère d'arrêt
Si le rendement moyen par jour dans la fenêtre n'est pas supérieur à celui des autres jours, l'idée est fausse.
