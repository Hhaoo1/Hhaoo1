# Portage inversé (simulation) : acheter le perpétuel + vendre le comptant à découvert

29 cryptos présentes sur Hyperliquid ET empruntables sur Binance (marge) · 1079 jours (2023-12-23 → 2026-12-05) · frais 10+6 pb entrée et sortie · taux d'emprunt SUPPOSÉ 30%/an (réel inconnu)

## Verdict : ✅ a passé tous les critères (avec le taux d'emprunt SUPPOSÉ)

Seuil choisi à l'apprentissage : financement 7 j sous -50%/an · Sharpe appr. 0.66 · **Sharpe jamais vu 1.76** · rendement jamais vu +8.8% · pire baisse -0.9% · p (hasard) 0.005

| Seuil | Sharpe appr. | Sharpe jamais vu | Rendement jamais vu |
|---|---|---|---|
| -50%/an | 0.66 | 1.76 | +8.8% |
| -100%/an | 0.46 | 1.79 | +8.7% |
| -200%/an | 0.17 | 1.29 | +5.9% |

## D'où vient le gain (somme des jours, avant division par le capital engagé, toute la période)

- Financement reçu : +16.4% · Écart de prix perpétuel/comptant : +10.1% · Frais : -3.6% · Intérêt d'emprunt : -5.6%

## Sensibilité au taux d'emprunt (période jamais vue, règle choisie)

| Emprunt | Sharpe | Rendement |
|---|---|---|
| 10%/an | 2.22 | +11.3% |
| 30%/an | 1.76 | +8.8% |
| 60%/an | 1.06 | +5.1% |
| 100%/an | 0.11 | +0.4% |

## À lire avant d'y croire

- Temps en position sur la période jamais vue : 27% des jours.
- Plus forte hausse du comptant en 7 jours pendant une position : +102% (la jambe vendue à découvert perd, avec marge limitée = liquidation possible).
- Taux d'emprunt, disponibilité de la crypto à emprunter et frais réels : NON vérifiés (privés ou supposés).
- Profondeur : sur MEME et BIGTIME, le meilleur prix acheteur Binance ne portait que 28 à 86 $ lors de ma mesure. La simulation ignore la taille et l'impact.
- Deux plateformes = marge sur chacune, et risque que l'une ferme ou gèle les retraits.

## Robustesse (contrôles faits après le verdict, qui ne le changent pas)

- Trois cryptos font 92% du gain jamais vu : MEME +8.4%, APT +2.1%, COMP +1.8%.
- Sans ces trois cryptos : Sharpe jamais vu -0.55, rendement -0.4%.
- Avec un jour de retard à l'exécution : Sharpe 1.37, rendement +2.7%.
- Rendement par année (règle choisie) : 2023 +0.0%, 2024 +3.7%, 2025 +3.4%, 2026 +6.9%.
- Jours en position (période jamais vue) : APT 34, COMP 32, MEME 21, FET 21.
- Biais de sélection : l'univers est « les cryptos liquides AUJOURD'HUI et empruntables aujourd'hui » ; les cryptos disparues ne sont pas dedans.

Ceci n'est pas un conseil financier.
