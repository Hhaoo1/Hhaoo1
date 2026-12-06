# Trading Lab : un laboratoire d'agents qui teste avant de risquer

Idée : un **chef** coordonne des **agents spécialisés**. Leur travail le plus important est de
**refuser** les stratégies qui n'ont rien prouvé.

| Agent | Fichier | Rôle |
|---|---|---|
| Chef | `tradinglab/master.py` | Orchestre tout et décide |
| Données | `tradinglab/data_agent.py` | CSV, Yahoo Finance, données simulées |
| Stratégie | `tradinglab/strategy_agent.py` | 52 stratégies (dont 6 d'apprentissage) « mêmes règles chaque jour » (entrée ouverture, sortie clôture) |
| Apprentissage | `tradinglab/ml_agent.py` | Régression ridge « walk-forward » (ré-entraînée toutes les 21 séances sur le passé seulement) : 6 variantes, jugées par le même Test |
| Multi-actifs | `tradinglab/multi_asset.py` | 20 ETF : classement momentum/retour, tendance, arbitrage par paires (24 stratégies), frais + coût d'emprunt, même juge |
| Test | `tradinglab/test_agent.py` | Apprentissage 60 % / jamais vu 40 %, comparaison au hasard pur |
| Risque | `tradinglab/risk_agent.py` | Pas de levier, coupe-circuit à -15 %, veto sur les ordres |
| Exécution | `tradinglab/execution_agent.py` | Argent fictif seulement (simulateur local ou compte démo Alpaca) |
| Rapport | `tradinglab/report_agent.py` | Résumé honnête en français |

## Utiliser (sur votre PC)

```sh
pip install -r requirements.txt
python run_lab.py selftest                      # le labo doit refuser le bruit et accepter l'avantage planté
pip install yfinance
python run_lab.py research --symbol SPY         # prix réels, téléchargés sans clé
python run_lab.py research --csv mes_prix.csv   # colonnes : date, open, high, low, close
python run_lab.py multi --selftest              # multi-actifs : simulation (bruit refusé, paires plantées acceptées)
python run_lab.py multi                         # 20 ETF réels via yfinance
python run_lab.py multi --crypto                # 12 cryptos (frais 10 pb, financement 10 %/an)
python run_lab.py multi --hyperliquid          # prix + taux de financement publics d'Hyperliquid (lecture seule)
python run_lab.py carry                        # portage : comptant + perpétuel vendeur (financement)
python run_lab.py candles                       # les figures de chandeliers prédisent-elles le lendemain ?
python run_lab.py intraday                      # que contient l'intérieur d'une bougie ? (bougies d'1 heure)
python run_lab.py intraday-ideas                # heures gagnantes ? ajuster la taille selon la volatilité horaire ?
python run_lab.py ratio                         # chaque crypto contre le BTC, de la grande à la petite bougie
python run_lab.py triangle --minutes 3        # arbitrage triangulaire au comptant, mesure en direct (aucun ordre)
python run_lab.py triangle-scan --minutes 4    # chasse aux triangles sur toute une plateforme (3 350 triangles, mesure, aucun ordre)
python run_lab.py crossvenue --minutes 4        # écart de prix Hyperliquid (perpétuel) contre Binance (comptant), mesure
python run_lab.py flow                          # flux d'ordres par bougie (delta acheteurs/vendeurs), 20 cryptos, 4 échelles
python run_lab.py smc                           # test de la stratégie « liquidity sweep » H1/M15/M5 sur BTC, ETH, SOL (200 USDT fictifs)
python run_lab.py smc-improve                   # amélioration du liquidity sweep : conception 2022-2024, examen final unique 2024-2026
python run_lab.py decision                                # état des suivis par rapport à signals/REGLE_DECISION.md (lecture seule)
python run_lab.py signals [--events|--overlay|--season|--listing|--lot2|--trend|--breadth|--bab|--domrot|--babwide|--lot3a|--lot3b|--babsnipe]             # PROCÉDURE de nouveaux signaux : lot d'idées déclarées, conception puis examen final (registre signals/ledger.csv)
python run_lab.py mm-record --minutes 25        # enregistre carnet (meilleur prix) + transactions Hyperliquid en direct
python run_lab.py mm-report                     # MESURE du market making sur ces enregistrements (aucun ordre)
python run_lab.py reverse-carry               # portage inversé (perpétuel acheté + comptant vendu à découvert), simulation
python run_lab.py footprint --max-minutes 120   # ENREGISTRE le vrai footprint (transactions par bougie de 5 min et par niveau de prix), BTC ETH SOL
python run_lab.py forward                       # SUIVI QUOTIDIEN fictif (funding_xs + portage inversé + liquidity sweep) + enregistrement des bougies (1 fois par jour)
python -m pytest -q                             # 73 tests, dont « aucune stratégie ne regarde l'avenir »
```

## Comment il évite de se mentir
1. **Une seule** stratégie est choisie, sur les 60 % premiers jours.
2. Elle est jugée sur les 40 % **jamais vus**, **après frais** (2 points de base par côté par défaut).
3. La même chasse est refaite sur 40 jeux de données **mélangés** (le hasard pur). Il faut battre 95 % d'entre eux.
4. Tests automatiques : une stratégie ne peut pas utiliser la clôture du jour qu'elle trade.

## Limites (à lire)
- Les stratégies sont **simples**. Beaucoup de bonnes équipes les ont déjà essayées : un refus est le résultat le plus probable.
- Vérifié ici uniquement sur des **données simulées** (le réseau de mon environnement bloquait Yahoo et Alpaca). Le téléchargement Yahoo et l'envoi d'ordres Alpaca n'ont pas été testés sur le réseau réel (l'envoi est testé avec un faux serveur).
- Données journalières : on ne modélise pas le glissement réel à l'ouverture, ni les jours fériés, ni les dividendes.
- **Argent fictif pendant 3 à 6 mois avant toute somme réelle.** Pas de levier. Ceci n'est pas un conseil financier.
- Hyperliquid : pas intégré. L'interface d'exécution est séparée pour pouvoir l'ajouter plus tard, après validation en démonstration.
