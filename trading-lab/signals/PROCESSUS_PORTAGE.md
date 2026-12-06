# PROCESSUS : portage simple (« cash-and-carry ») BTC + ETH

Ceci est un mode d'emploi, pas un feu vert. **Rien de réel n'est autorisé avant les conditions de `signals/REGLE_DECISION.md`** (date de verdict la plus proche : 2027-04-04). Le suivi en argent fictif tourne déjà (`forward/carry/rapport.md`).

## 1. Ce que c'est, en une phrase
On possède du BTC (ou de l'ETH) et, en même temps, on vend le même montant en contrat perpétuel. Le prix de l'actif s'annule (si le prix monte, on gagne d'un côté et on perd de l'autre), et on encaisse le **financement** : un loyer que paient les acheteurs à effet de levier aux vendeurs, quand le marché est haussier.

## 2. D'où vient le gain, et ce qui peut le faire disparaître
- Gain = financement reçu − frais − petites pertes de base (écart entre prix comptant et prix du perpétuel).
- Historique (nos mesures, 2023-2026, BTC+ETH) : financement moyen 14 %/an, **5,9 %/an sur les 12 derniers mois**, rendement +5 %/an sur la partie jamais vue. Sur les 90 derniers jours : environ +4,7 %/an (marge 25 %) ou +2,9 %/an (marge 100 %) sur le capital engagé.
- Il disparaît quand le financement devient nul ou négatif (marché baissier prolongé) : alors on paie au lieu de recevoir.

## 3. Les risques (dans l'ordre où ils font mal)
1. **Risque de la plateforme** (faillite, gel des retraits, piratage). Il n'est dans aucun de nos chiffres et c'est le plus grave. Ne jamais mettre plus que ce qu'on accepte de perdre en totalité.
2. **Liquidation de la jambe vendeuse** : si le prix monte fort, la marge du perpétuel fond. BTC a déjà fait +61 % en 30 jours. Une marge de 100 % (levier 1×) supprime le risque pour une hausse de +100 % ; 25 % (levier 4×) l'expose à une liquidation autour de +25 %.
3. **Deux plateformes** (comptant Binance / perpétuel Hyperliquid dans notre mesure) : il faut déplacer des fonds entre elles, ce qui coûte du temps et des frais, et ajoute une deuxième contrepartie. Préférer UNE plateforme qui offre comptant et perpétuel.
4. **Financement négatif durable** : le rendement devient négatif.
5. **Frais réels et fiscalité** : non mesurés ici ; la fiscalité dépend de votre pays (voir un professionnel).

## 4. Étapes (quand la règle de décision l'autorise)
1. **Vérifier** sur votre compte, par vous-même : frais du comptant et du perpétuel (niveau de frais), taux de financement actuel et son historique, intervalle de paiement (souvent 1 h ou 8 h), marge minimale, formule de liquidation. Si le financement moyen des 30 derniers jours est inférieur aux frais amortis sur 1 an, ne pas commencer.
2. **Choisir le montant** : une somme que vous acceptez de perdre en totalité, jamais empruntée. Écrire ce montant avant d'ouvrir une position.
3. **Choisir la marge** : au moins 100 % du notionnel du perpétuel (levier 1×). C'est moins rentable mais sans risque de liquidation en cas de hausse brutale.
4. **Ouvrir les deux jambes ensemble**, même montant en dollars : acheter le comptant, vendre le perpétuel, 50 % BTC / 50 % ETH. Passer d'abord un très petit montant pour vérifier les frais réels.
5. **Contrôler chaque jour** (c'est ce que fait notre suivi en papier) : financement du jour, écart comptant-perpétuel, marge restante.
6. **Rééquilibrer** si les deux jambes se sont écartées de plus de 5 % en valeur (rare, environ une fois par an).
7. **Sortir** (fermer les deux jambes ensemble) si : la moyenne du financement sur 7 jours devient négative et le reste 14 jours ; ou la marge restante tombe sous 50 % ; ou le moindre doute sur la plateforme (retrait lent, communication floue, régulateur).
8. **Tenir un journal** : date, montants, frais payés, financement reçu, prix des deux jambes.

## 5. Ce que notre suivi mesure et ne mesure pas
- Mesure : financement reçu, base comptant/perpétuel, frais d'entrée, usure de rééquilibrage, sur capital engagé (marge 25 % et 100 %).
- Ne mesure pas : risque de la plateforme, liquidation, frais réels, coût de déplacement des fonds, impôts.
- Jugement après 120 jours (règle dans `forward_carry.py`, gelée) : rendement net > 0 aux deux marges, pire baisse > −5 %, t > 1,65.

## 6. Ce qu'on ne fait pas
- Pas de levier pour augmenter le rendement.
- Pas de portage sur des cryptos peu liquides (financement parfois énorme mais écart et liquidations imprévisibles ; c'est le piège du portage inversé et de LIST-01).
- Pas de décision avant la date de la règle, quel que soit le rendement affiché.

Ceci n'est pas un conseil financier ni fiscal.
