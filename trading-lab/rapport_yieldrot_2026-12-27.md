# YIELDROT-01 : rotation entre protocoles de prêt de stablecoins

Carte gelée avant calcul : `signals/carte_yieldrot.md`. Registre : essais 50 et 51 (les colonnes du registre sont réutilisées : « net_return » = rendement annualisé en fraction ; pas de Sharpe, le rendement d'un prêt a trop peu de variation).
Univers : 11 pools stablecoin (TVL ≥ 200 M$ aujourd'hui, ≥ 400 jours d'historique), rendement de base DefiLlama. Frais de changement supposés : 0,10 %.

| | Rotation | Moyenne égale des pools | Bon du Trésor | Changements/an | p |
|---|---|---|---|---|---|
| Conception 2024-01 → 2025-06 (547 j) | **12,45 %** | 6,92 % | 4,71 % | 6,0 | 0,002 |
| Examen final 2025-07 → 2026-12 (545 j) | **4,97 %** | 3,14 % | 3,82 % | 5,4 | 0,002 |

Verdict : PASSE les deux étapes selon les critères gelés (+0,5 point sur la moyenne égale ET > bon du Trésor, ≤ 12 changements/an, p ≤ 0,05). Le gain de l'examen final est de +1,8 point sur la moyenne égale et +1,15 point sur le bon du Trésor, soit un petit gain en valeur absolue.

Limites à lire avant d'y croire :
- Univers choisi sur la TVL d'AUJOURD'HUI (survivants) : pools disparus ou dégradés absents, donc test optimiste.
- Le rendement « de base » est le taux instantané affiché ; il n'inclut aucune perte de capital (perte d'ancrage, faille de contrat, défaut d'emprunteur). Les meilleurs taux (jusqu'à 12–56 % annualisé sur un jour) viennent de périodes de forte demande d'emprunt et de pools à risque plus élevé (USDe, sUSDe) : le gain compense peut-être justement ce risque.
- Frais, glissement, plafonds de dépôt et délais de retrait de 0,10 % : hypothèse non vérifiée ; pour un gros dépôt le coût réel peut être plus élevé.
- Moins de 2 ans d'historique, un seul régime de marché ; résultats de la conception (12,5 %) bien supérieurs à ceux du final (5,0 %) : l'avantage diminue.
- Note : la ligne du registre STABLE-03 affiche par erreur la période 2019-2023 ; sa conception porte sur 2021-11→2023-12 (voir le rapport STABLE-02/03).
Suivi futur en argent fictif ≥ 120 jours avant toute autre étape. Ceci n'est pas un conseil financier.
