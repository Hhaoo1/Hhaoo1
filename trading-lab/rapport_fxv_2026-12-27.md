# FXV-01 : écart de financement Hyperliquid contre OKX (étude de faisabilité, 96 jours)

Carte gelée avant calcul : `signals/carte_fxv.md`. Données : 2026-09-22 → 2026-12-26, 28 cryptos sur les 30 prévues (TAO et BNB : réponses des plateformes inutilisables après 4 essais ; exclues). Seulement 96 jours (≪ 300) : AUCUN verdict de validation ; ce n'est pas un examen. Entrées possibles dès 2026-09-29 (7 jours d'historique requis).

| | Résultat |
|---|---|
| Rendement net sur capital (96 jours) | **+1,54 %** (≈ +6,0 % par an) |
| Sharpe quotidien annualisé | 0,87 |
| Pire baisse | −3,3 % |
| Financement reçu | +2,63 % |
| Écart de prix entre plateformes | +0,07 % |
| Frais (26 pb par position aller-retour) | −1,12 % |
| Part du temps investi / positions moyennes | 92 % / 1,6 |
| Frais ×2 | +0,41 % (Sharpe 0,26) |
| Entrée retardée d'un jour | **−0,81 %** (Sharpe −0,48) |

Persistance de l'écart (le mécanisme de base) : corrélation entre l'écart des 7 jours précédents et celui des 7 jours suivants = **0,47** (336 observations coin-semaine) ; pour les 13 observations où l'écart annualisé dépassait 20 %, le signe est conservé 92 % du temps et l'écart suivant vaut en moyenne +51 % par an.

Lecture honnête :
- Le mécanisme est réel dans ces données : les écarts de financement sont persistants. C'est ce qu'il fallait vérifier avant de dépenser des frais.
- Le gain est positif mais petit (≈ 6 % par an, sur 1,6 position en moyenne) : les frais en consomment près de la moitié (1,12 % sur 2,63 % de financement), il ne reste presque rien avec des frais doublés, et un retard d'entrée d'un jour le rend négatif. Il est donc fragile au coût et au timing.
- Seulement 13 occasions de grand écart en 96 jours : l'échantillon est trop petit pour conclure.
- Risques non mesurés ici : marge et liquidation sur une jambe, défaillance d'une plateforme, plafond de retrait / transfert, écart de prix extrême un jour de crise. Le suivi futur (forward/fxv, depuis 2026-12-28) mesure l'écart de prix réel.
- Les frais utilisés (6,5 pb par jambe) ne sont pas vérifiés sur le barème des plateformes.
Ceci n'est pas un conseil financier.
