# ETFTREND-01 : tendance mensuelle sur 5 ETF diversifiés

Règle gelée : clôture > moyenne 200 séances, contrôle fin de mois, poids 1/5 par actif investi, reste en espèces à 0 ; frais 5 pb ; actifs SPY, EFA, IEF, VNQ, GLD. Carte : signals/carte_etftrend.md.

| Étape | Période | Sharpe | Rendement | Pire baisse | B&H : Sharpe / rend. / baisse | Exposition moy. | Hasard (méd.) | p | Verdict |
|---|---|---|---|---|---|---|---|---|---|
| conception | 2005-10-03 → 2009-12-31 | 1.20 | +48% | -17% | 0.58 / +38% / -37% | 73% | 0.59 | 0.004 | **PASSE** |
| final | 2010-01-04 → 2026-12-04 | 0.87 | +143% | -12% | 0.95 / +299% / -23% | 71% | 0.85 | 0.404 | **REFUSÉE** |

## Par année (descriptif, ne sert pas à juger)

| Année | Règle | B&H |
|---|---|---|
| 2005 | +3.2% | +3.7% |
| 2006 | +20.7% | +20.7% |
| 2007 | +9.5% | +7.8% |
| 2008 | -8.3% | -17.2% |
| 2009 | +18.2% | +23.7% |
| 2010 | +13.6% | +18.9% |
| 2011 | +1.5% | +5.9% |
| 2012 | +5.7% | +12.9% |
| 2013 | +8.2% | +2.7% |
| 2014 | +5.4% | +8.7% |
| 2015 | -3.2% | -0.8% |
| 2016 | +1.8% | +6.9% |
| 2017 | +9.5% | +13.3% |
| 2018 | -2.8% | -4.7% |
| 2019 | +11.3% | +21.8% |
| 2020 | +9.3% | +13.2% |
| 2021 | +10.6% | +13.8% |
| 2022 | -10.1% | -14.6% |
| 2023 | +4.4% | +14.9% |
| 2024 | +11.0% | +11.7% |
| 2025 | +19.3% | +24.0% |
| 2026 | -0.5% | +3.0% |

## Limites

- Conception courte (4 ans) : peu de puissance. Examen final non vierge (chasse ETF 2010-2026 déjà faite, p = 0,46).
- Référence B&H à poids constants sans frais (léger avantage à la référence). Espèces à rendement 0 (prudent) ; fiscalité, écarts d'achat-vente réels et risque de remplacement non inclus.
- Ceci n'est pas un conseil financier.