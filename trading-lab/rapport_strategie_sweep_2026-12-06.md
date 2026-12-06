# Test de la stratégie « liquidity sweep » (H1 -> M15 -> M5), BTC / ETH / SOL, 200 USDT fictifs

Bougies M5 Binance (comptant) du 2024-12-01 au 2026-12-06 · coupure apprentissage / jamais vu : 2026-02-15 · 355 setups complets détectés avant limites de risque · frais supposés : limite 2 pb, stop 5 pb + 3 pb de glissement

## Verdict : ❌ rendement net jamais vu -21.1% <= 0 ; Sharpe jamais vu -3.35 < 0,5 ; indiscernable du hasard (p = 0.723)

- Période d'apprentissage (non utilisée pour choisir quoi que ce soit) : 217 trades · rendement -29.3% · Sharpe -3.00 · pire baisse -35.2% · gagnants 47% · R moyen net -0.32
- **Période jamais vue** : 122 trades · rendement -21.1% · Sharpe -3.35 · pire baisse -21.3% · gagnants 43% · R moyen net -0.38
- Hasard (bougies mélangées, 100 tirages) : Sharpe moyen -2.72 ; p = 0.723

## Comment se terminent les trades jamais vus

stop : 66, tp1+BE : 41, tp1+temps : 8, tp2 : 7

Par crypto (jamais vu) : BTC 33 trades, R moyen -0.36, ETH 34 trades, R moyen -0.16, SOL 55 trades, R moyen -0.54

## Frais ou stratégie ? (tous les setups, avant limites de risque)

- 355 setups · gain moyen par trade AVANT frais : **-0.062 R** · frais et glissement : **-0.289 R** · APRÈS frais : -0.351 R (1 R = le risque pris ; stop moyen 0.41% du prix, donc les frais pèsent lourd contre un stop si serré)
- Achats : 180 setups, -0.179 R brut · ventes : 175 setups, +0.059 R brut (l'écart est dans le bruit : l'erreur type est d'environ 0,1 R)

## Exemples de la période jamais vue (format du rapport demandé)

| Instrument | Direction | Entrée | Stop | TP1 | TP2 | R/R net | Risque USDT | Taille | Frais ≈ USDT | Résultat |
|---|---|---|---|---|---|---|---|---|---|---|
| BTCUSDT | ACHAT | 62227.80 | 62064.52 | 62391.08 | 64080.80 | 8.1 | 0.81 | 0.0049 | 0.31 | stop (-1.11 USDT) |
| SOLUSDT | VENTE | 72.38 | 72.79 | 71.97 | 69.89 | 5.1 | 0.80 | 1.9612 | 0.14 | stop (-0.94 USDT) |
| SOLUSDT | ACHAT | 70.76 | 70.57 | 70.95 | 71.86 | 4.1 | 0.80 | 4.1812 | 0.30 | tp1+BE (+0.19 USDT) |
| BTCUSDT | VENTE | 59512.01 | 59549.82 | 59474.20 | 59126.73 | 3.7 | 0.80 | 0.0211 | 1.25 | stop (-2.05 USDT) |
| BTCUSDT | VENTE | 61294.57 | 61516.58 | 61072.56 | 59266.66 | 7.1 | 0.79 | 0.0035 | 0.22 | tp1+BE (+0.24 USDT) |
| ETHUSDT | ACHAT | 1543.87 | 1532.66 | 1555.08 | 1665.00 | 9.4 | 0.79 | 0.0702 | 0.11 | tp1+BE (+0.32 USDT) |

## Limites

- Prix de comptant utilisés comme proxy du perpétuel ; financement ignoré ; frais et glissement supposés, non vérifiés.
- Exécution DEMO/testnet non réalisée : elle demande des clés d'API de démonstration et un processus continu, absents ici. Ce test est une simulation sur historique.
- Les règles du texte d'origine ont été traduites en règles exactes (voir l'en-tête du fichier smc_lab.py) ; une autre traduction pourrait donner un autre résultat.

Ceci n'est pas un conseil financier.
