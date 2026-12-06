# RÈGLE DE DÉCISION : quand (et seulement quand) passer de l'argent fictif à autre chose

Version 1 · écrite et gelée le **2026-12-06**, avant le moindre jour de rendement réel observé sur les suivis · empreinte de ce fichier : `signals/REGLE_DECISION.sha256` (vérifiée par un test et par `python run_lab.py decision`).

**Principe : cette règle protège de nous-mêmes.** Après 27 essais historiques et aucune stratégie validée, le danger n'est pas de manquer une bonne idée, c'est de croire à une mauvaise parce qu'on a envie qu'elle marche.

## 0. Aujourd'hui
- **Aucun argent réel.** Aucune démo sur échangeur. Cinq suivis en argent fictif tournent ; aucun n'a encore un seul jour de rendement.

## 1. Les cinq suivis et leur date de verdict possible
| Suivi | Départ | Verdict possible à partir de | Règle propre (déjà gelée dans son rapport) |
|---|---|---|---|
| funding_xs | 2026-12-05 | 2027-04-04 | 120 jours ; net > 0, Sharpe > 0,5, pire baisse > −25 %, t > 1,65 |
| Portage inversé | 2026-12-05 | 2027-04-04 | 120 jours ET ≥ 20 jours en position ; mêmes seuils à 30 %/an d'emprunt ; net > 0 à 60 %/an ; net > 0 sans la meilleure crypto |
| Liquidity sweep | 2026-12-06 | 2027-04-05 | 120 jours ET ≥ 50 trades ; règle de son rapport |
| BAB-01 (30 cryptos) | 2026-12-05 | 2027-04-04 | 120 jours ; net > 0, Sharpe ≥ 0,5, pire baisse ≥ −35 %, t > 1,65 (sans emprunt) ET net > 0 à 30 %/an d'emprunt |
| BAB-01 univers large | 2026-12-05 | 2027-04-04 | mêmes seuils, à 10 pb ; sert de contrôle de survie pour BAB-01 |

**Aucun verdict avant ces dates**, même si le rendement semble excellent ou catastrophique. Un point d'étape par mois est permis (lecture seule).

## 2. Étape DÉMO (testnet, zéro argent réel)
Autorisée **seulement si** :
1. au moins **un** suivi passe sa règle propre à la date de verdict, ET
2. pour BAB-01 (30 cryptos) : le suivi « univers large » ne doit pas être perdant (rendement net > 0 à 10 pb), sinon BAB-01 est classé « survie » et n'ouvre pas la démo, ET
3. vous avez créé vous-même des clés de DÉMO (testnet) : jamais de clés de compte réel, jamais de retrait ni de transfert.
Durée de la démo : au moins **30 jours**, pour vérifier que les ordres réels ressemblent au papier : frais payés ≤ 2 × frais supposés ; glissement ≤ 2 × celui supposé ; aucune position impossible (emprunt introuvable, liquidité absente).

## 3. Étape TRÈS PETIT RÉEL
Autorisée **seulement si** :
1. au moins **DEUX** suivis (sur les cinq) passent leur règle propre, et la corrélation de leurs rendements quotidiens est < 0,5 (sinon ils comptent pour un seul) : avec cinq suivis, deux succès par hasard pur arrivent environ 2 % du temps (au lieu de 5 % pour un suivi isolé) ; ET
2. la démo (étape 2) a duré ≥ 30 jours sans écart de coût supérieur aux limites ci-dessus ; ET
3. **vous avez lu vous-même** sur votre compte d'échangeur les vrais frais, les vrais taux d'emprunt et la disponibilité de l'emprunt pour les cryptos de la jambe courte, et le rendement papier reste > 0 avec ces vrais chiffres ; ET
4. le montant est **un montant que vous acceptez de perdre en totalité**, fixé par vous AVANT, jamais emprunté, jamais pris sur de l'argent dont vous avez besoin.
Arrêt automatique du réel : perte de 25 % du montant alloué, ou Sharpe réel < 0 après 90 jours, ou un seul jour sans données/ordre cohérent non expliqué sous 7 jours. L'arrêt n'est pas négociable à chaud.

## 4. Interdits (ils invalident toute décision)
- Modifier la règle d'un suivi en cours (même « un peu »). Une règle modifiée = nouveau suivi, qui repart à 0 jour.
- Ajouter un 6e suivi puis le compter dans les « deux suivis » avant ses propres 120 jours.
- Retirer un suivi parce qu'il est mauvais. Tous les suivis comptent dans le dénominateur.
- Lancer une démo ou du réel parce qu'« un mois a été très bon ». Un seul mois ne prouve rien.
- Toute décision prise avant la date de verdict.
- Un suivi dont les données ont des trous (fichier `erreur.txt` non résolu) : les jours manquants ne sont pas comptés.

## 5. Changer cette règle
Possible seulement par une **nouvelle version** datée (Version 2…), avec la raison écrite, et elle ne s'applique qu'aux suivis démarrés après sa date. La version 1 reste dans l'historique et ne peut pas être « mise à jour en douce » : l'empreinte est vérifiée.

Ceci n'est pas un conseil financier.
