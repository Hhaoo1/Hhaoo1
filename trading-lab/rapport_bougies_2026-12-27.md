# CANDLE-01 : bougies de retournement avec confirmation (conception 2022-01-01 → 2024-11-30)

Carte gelée avant calcul : `signals/carte_bougies.md`. Registre : essai 42. Examen final NON lancé (conception refusée).

| Mesure | Résultat |
|---|---|
| Sharpe net | 0,04 (seuil 0,5) |
| Rendement net | −75,4 % |
| Pire baisse | −93,9 % |
| p contre le hasard | 0,299 (seuil durci 0,025) ; Sharpe moyen du hasard −0,27 |
| Trades | 1 479 sur 1 065 jours |
| Net moyen par trade | +0,12 % (gagnants 49 %) |
| Achats | 844 trades, −0,03 % par trade, 45 % gagnants |
| Ventes | 635 trades, +0,33 % par trade, 54 % gagnants |

Lecture : refusée. Le net moyen par trade est faible (+0,12 %) et vient des seules ventes ; les achats (le « retournement haussier ») ne rapportent rien. Le Sharpe de 0,04 n'est pas distinguable du hasard (p 0,30).

Limite de la règle, déclarée après coup mais NON corrigée (une correction serait une nouvelle carte) : le moteur engage 20 % du capital par trade sans plafond global. Sur la période, 9,7 trades étaient ouverts en moyenne (jusqu'à 27), soit une exposition brute moyenne d'environ 1,9 fois le capital et jusqu'à 5,4 fois. Cela explique que −75 % de rendement net et −94 % de baisse accompagnent un net moyen positif par trade : la volatilité d'une exposition aussi grande ronge le capital composé. Même avec un plafond, l'avantage par trade (+0,12 %) reste faible et non significatif ; un plafond ne le fabriquerait pas.
Ceci n'est pas un conseil financier.
