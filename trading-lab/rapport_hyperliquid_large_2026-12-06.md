# Rapport multi-actifs : Hyperliquid (contrats perpétuels)

**Verdict : ❌ REFUSÉE**

32 actifs · 1079 jours (2023-12-23 → 2026-12-05) · 32 stratégies · frais 10.0 pb par achat/vente + 0.00 %/an d'emprunt sur les ventes à découvert

Une seule retenue (choisie sur les 60 % premiers jours) : `funding_xs(fenêtre=3,rebal=7)`

## Résultats

- Apprentissage : Sharpe 0.93 · rendement +33.7% · pire baisse -29%
- **Jamais vu (40 %)** : Sharpe 0.95 · rendement +37.4% · pire baisse -23%

## Le hasard seul

Sur 40 jeux aux jours mélangés, la même chasse a donné un Sharpe médian de -0.18 et un maximum de 1.83. Probabilité que ce soit du hasard : **0.07**.

## Pourquoi ce verdict

- indiscernable du hasard (p = 0.07 > 0.05)

## D'où vient le gain (période jamais vue)

- Prix et frais seuls : +25.1% (somme des rendements quotidiens)
- Financement touché ou payé : +14.1%

## Pour information (ne sert PAS à choisir)

18 stratégies sur 32 ont un Sharpe positif sur la période jamais vue. Les 6 meilleures à l'apprentissage :

| Stratégie | Sharpe apprentissage | Sharpe jamais vu |
|---|---|---|
| `funding_xs(fenêtre=3,rebal=7)` | 0.93 | 0.95 |
| `funding_xs(fenêtre=7,rebal=7)` | 0.73 | 0.35 |
| `ts_trend(L=50,long)` | 0.62 | -0.08 |
| `funding_xs(fenêtre=7,rebal=1)` | 0.61 | 1.36 |
| `xs_reversal(L=1,rebal=5)` | 0.58 | 0.49 |
| `xs_momentum(L=252,skip=21,rebal=21)` | 0.42 | 0.61 |

Même acceptée, une stratégie doit tourner 3 à 6 mois en argent fictif avant toute somme réelle. Ceci n'est pas un conseil financier.


## Précision avec 200 tirages de hasard (même règle, même seuil)

Probabilité que ce soit du hasard : **0,09** (0,07 avec 40 tirages). Verdict inchangé : **refusée**.

## Contrôles de solidité (stratégie `funding_xs(fenêtre=3, rebal=7)` fixée à l'avance, non re-choisie)

| Contrôle | Apprentissage (Sharpe) | Jamais vu (Sharpe) |
|---|---|---|
| Frais 10 pb par côté (base) | 0,93 | 0,95 (+37 %) |
| Frais 20 pb | 0,73 | 0,76 (+27 %) |
| Frais 40 pb | 0,33 | 0,37 (+8 %) |
| Sans BTC, ETH, SOL (29 actifs) | 0,94 | 0,92 |
| Sans les 5 actifs les plus volatils (27) | 1,71 | 1,26 |
| 40 demi-univers de 16 cryptos tirés au hasard | — | médiane 0,44 ; 33 positifs sur 40 |

**Résultat par année (32 actifs, frais 10 pb) : c'est le point faible.**

| Année | Sharpe | Rendement |
|---|---|---|
| 2024 | -0,34 | -27 % |
| 2025 | -0,38 | -13 % |
| 2026 | +1,40 | +51 % |

Le gain est entièrement concentré sur 2026. Les 260 premiers jours (exclus de l'apprentissage pour laisser les indicateurs se calculer) étaient perdants.

## Biais connus
- L'univers est choisi d'après le volume d'AUJOURD'HUI : les cryptos qui ont prospéré sont sur-représentées (biais du survivant).
- Les petits contrats sont plus chers à échanger que 10 pb en réalité ; la vente des contrats à financement élevé (souvent des cryptos très spéculatives) est la jambe la plus risquée.
