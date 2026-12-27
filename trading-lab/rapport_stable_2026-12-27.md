# STABLE-01 : offre de stablecoins comme indicateur de liquidité pour BTC (conception 2019-01-01 → 2023-12-31)

Carte gelée avant calcul : `signals/carte_stable.md`. Registre : essai 47. Examen final NON lancé (conception refusée).

| | STABLE-01 | Acheter-garder BTC |
|---|---|---|
| Sharpe | 1,25 | 1,06 |
| Rendement net | +1 488 % | +1 014 % |
| Pire baisse | −53,1 % | −76,6 % |
| Exposition moyenne | 69 % | 100 % |
| Référence à exposition égale (69 % constant) | Sharpe 1,06, pire baisse −61,6 % | |

- Critères : Sharpe ≥ acheter-garder + 0,2 → +0,19 (raté de 0,01) ; pire baisse ≤ 0,8 × référence à exposition égale → 0,86 (raté) ; p contre le hasard 0,132 (seuil 0,05, raté) ; Sharpe moyen d'une exposition de même distribution décalée dans le temps : 0,87.
- Verdict : REFUSÉE. L'avantage sur l'acheter-garder (+0,19 de Sharpe, baisse moindre) existe mais n'est pas distinguable de la chance (p 0,13) : un décalage dans le temps du même signal fait en moyenne presque aussi bien (0,87).
Aucun réglage a posteriori (autre fenêtre, autre seuil = nouvelle carte). L'examen final 2024→ reste disponible pour cette idée ; il n'est pas consommé.
Ceci n'est pas un conseil financier.
