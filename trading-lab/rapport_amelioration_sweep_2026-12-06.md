# Améliorer la stratégie « liquidity sweep » : conception sur le passé, examen final unique

Conception : 2022-01-01 → 2024-11-30 (choix sur 2022-01-01 → 2023-10-02, vérification sur 2023-10-02 → 2024-11-30) · Examen final (déjà regardé avec la version d'origine) : 2024-12-01 → 2026-12-06, utilisé UNE fois.

## Verdict : ❌ aucune amélioration retenue

- Variante choisie à l'apprentissage : **stop>=0.70% · R/R>=3 · zone 48**
- Conception, période de vérification : ❌ 41 trades · rendement +0.5% · Sharpe 0.15 · pire baisse -3.6% · gagnants 56% · R net moyen +0.03 · hasard -0.54 · p = 0.268 — seulement 41 trades (< 50) ; Sharpe 0.15 < 0,5 ; indiscernable du hasard (p = 0.268)
- **Examen final** : ❌ 32 trades · rendement +0.2% · Sharpe 0.06 · pire baisse -2.1% · gagnants 53% · R net moyen +0.02 · hasard -0.34 · p = 0.284 — seulement 32 trades (< 50) ; Sharpe 0.06 < 0,5 ; indiscernable du hasard (p = 0.284)
- Pour comparaison, la version d'origine sur l'examen final : 339 trades · rendement -44.3% · Sharpe -3.13 · pire baisse -46.8% · gagnants 46% · R net moyen -0.34

## Les 12 variantes (conception)

| Variante | Setups | Trades appr. | Sharpe appr. | Rend. appr. | Trades vérif. | Sharpe vérif. | Rend. vérif. | R brut moyen |
|---|---|---|---|---|---|---|---|---|
| stop>=0.05% · R/R>=2 · zone 48 | 467 | 228 | -1.77 | -23.0% | 228 | -3.90 | -35.1% | -0.052 |
| stop>=0.05% · R/R>=2 · zone 96 | 198 | 97 | -2.12 | -15.7% | 98 | -1.47 | -11.0% | -0.071 |
| stop>=0.05% · R/R>=3 · zone 48 | 396 | 202 | -1.43 | -18.0% | 187 | -3.43 | -30.0% | -0.020 |
| stop>=0.05% · R/R>=3 · zone 96 | 183 | 92 | -2.36 | -16.6% | 88 | -1.07 | -8.2% | -0.068 |
| stop>=0.40% · R/R>=2 · zone 48 | 280 | 151 | -1.04 | -10.2% | 127 | -1.67 | -12.4% | -0.029 |
| stop>=0.40% · R/R>=2 · zone 96 | 132 | 65 | -1.82 | -9.5% | 65 | -0.66 | -3.5% | -0.056 |
| stop>=0.40% · R/R>=3 · zone 48 | 226 | 126 | -0.75 | -7.0% | 99 | -1.40 | -9.3% | -0.014 |
| stop>=0.40% · R/R>=3 · zone 96 | 118 | 60 | -2.11 | -10.4% | 56 | -0.22 | -1.2% | -0.058 |
| stop>=0.70% · R/R>=2 · zone 48 | 113 | 61 | -0.63 | -4.2% | 52 | -0.51 | -2.5% | -0.024 |
| stop>=0.70% · R/R>=2 · zone 96 | 56 | 28 | -1.32 | -4.4% | 28 | 0.61 | +1.9% | +0.005 |
| stop>=0.70% · R/R>=3 · zone 48 ◀ choisie | 92 | 51 | -0.37 | -2.3% | 41 | 0.15 | +0.5% | +0.055 |
| stop>=0.70% · R/R>=3 · zone 96 | 52 | 25 | -1.31 | -4.2% | 27 | 0.36 | +1.0% | -0.029 |

## Limites

- Choisir parmi 12 variantes avec peu de trades est fragile : la p-valeur du hasard refait tout le choix pour en tenir compte.
- L'examen final n'est pas parfaitement vierge : je savais que la version d'origine y perdait, et pourquoi (frais contre stop serré).
- Les frais restent supposés, le prix est celui du comptant, le financement est ignoré. Aucune exécution démo/testnet.

Ceci n'est pas un conseil financier.
