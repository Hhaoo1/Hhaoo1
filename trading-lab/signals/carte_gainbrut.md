# Lot GAINBRUT (2 idées) · chercher un gain AVANT frais, puis seulement ensuite le battre aux frais

Date : 2026-12-27 · Statut : cartes gelées AVANT tout calcul de ces idées. Demande de l'utilisateur : « cherche un gain avant frais sur une autre idée ». Leçon du tableau des frais (rapport_frais_2026-12-27.md) : battre les frais n'a de sens que s'il existe d'abord un gain avant frais ; la famille VOLSHOCK n'en avait pas.
Lot de 2 idées (donc seuil de hasard en conception : 0,05 / 2 = 0,025). Aucune n'a été testée avant. Les périodes de conception partagent des données avec d'autres idées (M15-A à M15-D pour LEAD-01 ; tout le lot journalier pour DBETA-01), mais pas ce signal.

## Critère commun de conception (identique pour les deux)
Passe si : rendement net > 0 ; Sharpe net ≥ 0,5 ; pire baisse ≥ −35 % ; p ≤ 0,025 ; ≥ 300 jours ; ET « marge » ≥ 2 : le gain brut par unité échangée doit valoir au moins deux fois le coût par unité (la stratégie survit à des frais doublés). Le gain brut, le Sharpe brut et la marge sont rapportés dans tous les cas.
EXAMEN FINAL, une seule fois par idée, seulement si sa conception passe : 2024-01-01 → aujourd'hui, mêmes critères avec p ≤ 0,05.

---
## LEAD-01 · Un choc sur BTC se diffuse en retard aux autres cryptos

**Hypothèse** : après une forte variation horaire de BTC, les autres cryptos (plus petites, moins liquides) rattrapent le mouvement dans les heures suivantes : le panier d'altcoins surperforme BTC si BTC vient de monter fort, et sous-performe s'il vient de chuter fort.
**Mécanisme** : l'information et les flux arrivent d'abord sur la plus liquide ; les arbitragistes et les investisseurs qui regardent BTC propagent ensuite aux autres (Lo et MacKinlay sur les actions, effet de « retard » entre grandes et petites valeurs ; en crypto, étude à vérifier). Ce qui peut le faire disparaître : des algorithmes rapides qui propagent en quelques secondes.
**Données** : bougies 15 minutes Binance spot, 20 cryptos (m15_data.COINS), agrégées en bougies d'1 heure (ouverture de la première, clôture de la dernière ; heure ignorée si moins de 4 bougies de 15 minutes). 2021-06 → aujourd'hui. Limites : survivants ; spot ; vente à découvert de BTC supposée possible ; financement ignoré.
**Règle exacte** : à la clôture de chaque heure t, b = rendement de BTC sur l'heure (clôture / ouverture − 1) ; σ = écart-type des rendements horaires de BTC sur les 168 heures précédant l'heure t (heure t exclue) ; z = b / σ. Si |z| ≥ 1,5 : signal s = signe de b. Position : s = +1 → long du panier équipondéré des 19 autres cryptos (poids 0,5) et short de BTC (poids 0,5) ; s = −1 → l'inverse. Entrée à l'ouverture de l'heure t+1, sortie à la clôture de l'heure t+4 (détention 4 heures) ; une position à la fois (un signal pendant une détention est ignoré). Frais : 6,5 pb par unité de capital échangée (4,5 pb taker + 2 pb glissement ; 2 unités par aller-retour, soit 13 pb du capital par transaction).
**Hasard** : la suite des signaux (valeurs −1, 0, +1) décalée circulairement d'au moins 168 heures, tirée au hasard (500 tirages) ; mêmes règles d'exécution ; p = (1 + nb de tirages au moins aussi bons en Sharpe) / 501.
**Périodes** : CONCEPTION 2021-06-01 → 2023-12-31 ; FINAL 2024-01-01 → aujourd'hui. ≥ 100 transactions en plus du critère commun.
**Critère d'arrêt** : critère commun non satisfait.

---
## DBETA-01 · Prime des cryptos qui chutent plus qu'elles ne montent avec le marché

**Hypothèse** : les cryptos dont le bêta à la baisse de BTC dépasse leur bêta à la hausse rapportent plus la semaine suivante (prime pour porter le risque de chute) ; on achète les plus asymétriques, on vend les moins asymétriques.
**Mécanisme** : les investisseurs détestent les pertes concentrées dans les mauvais marchés (aversion aux pertes, Ang, Chen et Xing 2006 sur actions, de mémoire) et exigent une compensation. Direction déclarée d'avance : long l'écart (bêta baissier − bêta haussier) élevé ; si le résultat est l'inverse, l'idée est refusée, on n'inverse pas. Ce qui peut le faire disparaître : la prime n'existe pas en crypto, où les petites cryptos sont surtout des paris de loterie.
**Données** : clôtures quotidiennes Binance (spot), 30 cryptos (signal_lab.COINS), comme BAB-01. Limites : survivants ; spot ; vente à découvert supposée possible.
**Règle exacte** : pour chaque crypto autre que BTC, sur les 180 derniers jours (jour t inclus) : bêta baissier = pente de la régression du rendement de la crypto sur le rendement de BTC, calculée seulement sur les jours où BTC a baissé (≥ 40 jours requis) ; bêta haussier = idem sur les jours où BTC a monté (≥ 40 jours). Score = bêta baissier − bêta haussier. Long les 20 % les mieux classés, short les 20 % les moins bien classés (0,5 de chaque côté, neutre en dollars), 7 jours, frais 10 pb par unité (moteur signal_lab.run_stage, classement).
**Hasard** : classements aléatoires à chaque date (moteur signal_lab, 200 tirages) ; seuil p ≤ 0,025.
**Périodes** : CONCEPTION 2020-10-01 → 2023-12-31 ; FINAL 2024-01-01 → aujourd'hui.
**Critère d'arrêt** : critère commun non satisfait.

---
Si une idée passe la conception : suivi futur en argent fictif ≥ 120 jours avant toute autre étape. Sinon : résultat négatif annoncé tel quel, aucun réglage a posteriori.
Ceci n'est pas un conseil financier ; simulation seulement.
