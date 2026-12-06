# Ce qu'il y a à l'intérieur d'une bougie (bougies d'1 heure, ~2 ans)

## A. Le début de journée prédit-il la fin de journée ?

| Actif | Jours | Début = | Corrélation | t | p | p corrigé | Même signe dans les 2 moitiés |
|---|---|---|---|---|---|---|---|
| BTC-USD | 724 | 6 h/24 | +0.027 | +0.72 | 0.472 | 1.000 | non |
| ETH-USD | 723 | 6 h/24 | -0.030 | -0.81 | 0.420 | 1.000 | non |
| SPY | 721 | 1 h/7 | +0.088 | +2.38 | 0.018 | 0.071 | oui |
| QQQ | 721 | 1 h/7 | +0.071 | +1.90 | 0.058 | 0.232 | oui |

## B. L'agitation d'hier prédit-elle celle de demain ? (part de variance expliquée, R²)

| Actif | Jours | Avec la bougie journalière | Avec les 24 (ou 7) bougies horaires | Gain |
|---|---|---|---|---|
| BTC-USD | 722 | 5.2% | 7.7% | 1.5x |
| ETH-USD | 721 | 1.9% | 4.1% | 2.1x |
| SPY | 719 | 3.8% | 14.7% | 3.9x |
| QQQ | 719 | 2.4% | 10.9% | 4.6x |
