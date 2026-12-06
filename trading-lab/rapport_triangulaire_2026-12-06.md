# Arbitrage triangulaire, Hyperliquid comptant : mesure en direct (3 min)

3 triangles avec volume suffisant · 7 carnets lus toutes les 3 s.

Tours de mesure : 60.

| Triangle | Boucle | Mesures | Écart brut médian (pb) | Meilleur écart brut (pb) | Fois où brut > 0 | Montant dispo. à ce moment ($) | Frais/jambe pour ne rien perdre (pb) |
|---|---|---|---|---|---|---|---|
| HYPE : USDC/USDT0 | boucle 2 | 60 | -5.0 | -3.3 | 0 | 10 | -1.09 |
| HYPE : USDC/USDT0 | boucle 1 | 60 | -9.9 | -4.1 | 0 | 767 | -1.36 |
| HYPE : USDC/USDE | boucle 1 | 60 | -14.1 | -6.4 | 0 | 766 | -2.12 |
| HYPE : USDC/USDE | boucle 2 | 60 | -15.2 | -7.8 | 0 | 768 | -2.59 |
| LINK0 : USDC/USDT0 | boucle 1 | 60 | -3129.3 | -3129.2 | 0 | 10 | -1043.07 |
| LINK0 : USDC/USDT0 | boucle 2 | 60 | -6310.2 | -6279.4 | 0 | 24 | -2093.14 |

Meilleur écart brut observé, toutes boucles confondues : **-3.3 pb**. Avec 3.5 pb de frais par jambe (hypothèse, à vérifier), il faut un écart brut > 10.5 pb pour ne pas perdre.
Aucun ordre n'a été passé : c'est une mesure sur le meilleur prix du carnet, sans tenir compte du glissement.

Ceci n'est pas un conseil financier.
