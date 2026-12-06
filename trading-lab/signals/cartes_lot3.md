# Lot 3 : six cartes d'idées (écrites AVANT tout calcul, aucune donnée regardée pour ces règles)

Date : 2026-12-06 · Statut : **À TESTER, rien n'a été exécuté** · Seuil de hasard du lot : 0,05 / 6 = **0,0083** (conception) ; 0,05 à l'examen final (une fois).

## Ce que le lot 2 nous a appris, et qui oriente ce lot
- Le seul signal qui a passé deux examens est neutre en bêta (BAB-01) : l'anomalie « faible risque » semble vivre dans la coupe transversale une fois le marché neutralisé. Deux cartes (IVOL-01, RESMOM-01) exploitent cet angle, et BABWIDE-01 le vérifie sur un univers sans biais de survie.
- Les filtres de risque (volatilité, tendance, largeur) échouent tous : aucune carte de ce type dans ce lot.
- Le momentum brut s'est érodé (XMOM-01) : on ne le rejoue pas ; on teste seulement sa version « résiduelle » (RESMOM-01), qui retire le marché.
- **Corrélation entre cartes** : IVOL-01, RESMOM-01 et BABWIDE-01 sont proches de BAB-01. Si plusieurs passent, ce peut être une seule découverte vue trois fois ; on le vérifiera (corrélation des rendements) avant de parler de plusieurs signaux.

## Idées écartées AVANT d'écrire une carte
- **Effet de taille (petites cryptos)** : couvert par ILLIQ-01 (refusée seulement par le seuil de baisse maximale ; coûts réels bien plus élevés).
- **Âge de la crypto** : mêmes données que LIST-01 (déjà regardées) : pas de passé vierge.
- **Panier d'altcoins couvert par BTC** : le biais de survie le flatte massivement ; aucune conclusion fiable possible.
- **Sentiment, recherches Internet, réseaux sociaux, options (prime de variance), on-chain** : données non accessibles ici.
- **Conditionner une idée par la dispersion du marché** : ajoute des paramètres sans mécanisme vérifié.
- **Retour à la moyenne à long terme (6–12 mois)** : aucune source vérifiée pour la crypto.

---

## IVOL-01 · Faible volatilité idiosyncratique, neutre en bêta
- **Hypothèse** : les cryptos dont le risque PROPRE (hors marché BTC) est faible rapportent plus que celles dont le risque propre est fort.
- **Mécanisme** : préférence pour la loterie et contraintes de levier : les investisseurs paient trop cher les actifs à risque propre élevé (Ang, Hodrick, Xing, Zhang 2006, « puzzle de la volatilité idiosyncratique » sur actions, de mémoire). Distinct de LOWVOL-01 (refusée) : on retire le risque de marché et on neutralise le bêta, ce que LOWVOL-01 ne faisait pas.
- **Règle** : variance idiosyncratique sur 90 jours = variance du rendement − bêta² × variance de BTC (bêta 90 j contre BTC, plancher 0), écart-type = racine ; score = − écart-type idiosyncratique ; 20 % les plus faibles en long, 20 % les plus forts en short ; **pondération neutre en bêta** (même schéma que BAB-01) ; 7 jours ; frais 10 pb ; une seule fenêtre.
- **Moteur** : classement + pondération neutre en bêta. **À coder** : le score (−risque propre) et le bêta doivent être fournis séparément (aujourd'hui le bêta est lu comme −score).
- **Plausibilité** : très corrélée à BAB-01 (les bêtas forts ont souvent un risque propre fort) : à mesurer. A priori moyenne.

## RESMOM-01 · Momentum résiduel (retiré du marché)
- **Hypothèse** : les cryptos dont le rendement PROPRE des 28 derniers jours (retiré du bêta × rendement de BTC) est le plus fort continuent à surperformer la semaine suivante.
- **Mécanisme** : le momentum « brut » contient surtout le pari sur le marché (qui s'inverse en krachs) ; le momentum résiduel isole la sous-réaction à l'information spécifique à la crypto (Blitz, Huij, Martens 2011 sur actions, de mémoire : plus stable que le momentum brut).
- **Règle** : rendement résiduel 28 j = somme des (rendement − bêta × rendement de BTC) sur 28 jours, bêta 90 j ; score = ce rendement résiduel ; 20 % les plus forts en long, 20 % les plus faibles en short ; pondération neutre en bêta ; 7 jours ; frais 10 pb ; une seule fenêtre (28, même durée que XMOM-01 pour ne pas chercher une meilleure durée).
- **Moteur** : même extension que IVOL-01.
- **Plausibilité** : XMOM-01 s'est érodé ; le signal résiduel est moins exposé au marché mais subit la même concurrence : a priori faible à moyenne.

## HIGH90-01 · Proximité du plus haut sur 90 jours
- **Hypothèse** : les cryptos proches de leur plus haut des 90 derniers jours continuent à surperformer ; celles loin de leur plus haut sous-performent.
- **Mécanisme** : ancrage sur le plus haut récent (George & Hwang 2004, plus haut sur 52 semaines, actions, de mémoire) : les investisseurs sous-réagissent aux bonnes nouvelles quand le prix s'approche d'un repère.
- **Règle** : score = clôture t / plus haut des clôtures sur les 90 derniers jours (≤ 1) ; 20 % les plus hauts en long, 20 % les plus bas en short ; neutre en dollars ; 7 jours ; frais 10 pb ; une seule fenêtre.
- **Moteur** : « classement » prêt.
- **Plausibilité** : fortement corrélé à XMOM-01 (refusée à l'examen final) ; si les deux échouent pour la même raison, ce n'est pas un nouvel échec indépendant. A priori faible.

## VOLREV-01 · Inversion conditionnée au volume
- **Hypothèse** : les mouvements de 7 jours accompagnés d'un volume inhabituellement élevé s'inversent ; ceux accompagnés d'un volume faible se prolongent.
- **Mécanisme** : un mouvement à fort volume vient de demande de liquidité (vendeurs ou acheteurs pressés) que les teneurs de marché absorbent puis revendent ; à faible volume, c'est de l'information qui se diffuse (Llorente, Michaely, Saar, Wang 2002, actions, de mémoire).
- **Règle** : volume en dollars moyen 7 j / moyen 90 j ; choc = log de ce rapport ; score = −(rendement 7 j) si choc > 0, sinon +(rendement 7 j) ; 20 %/20 % ; neutre en dollars ; 7 jours ; frais 10 pb ; une seule paire de fenêtres (7 / 90).
- **Moteur** : « classement » prêt. Les données de volume en dollars sont dans le panier.
- **Plausibilité** : REV7-01 (refusée) est la version non conditionnée ; VOLSHOCK-01 (refusée) utilisait le volume seul. A priori faible.

## BABWIDE-01 · Réplication de BAB-01 sur un univers large, sans biais de survie
- **Hypothèse** : l'effet BAB-01 (bêta faible long / bêta fort court, neutre en bêta) tient aussi sur l'ensemble des cryptos liquides de Binance, y compris celles qui ont disparu ou été suspendues.
- **Mécanisme** : identique à BAB-01 ; l'objet du test est de retirer le biais de survie et d'augmenter le nombre de cryptos (30 → jusqu'à 60 par date).
- **Données** : bougies journalières des 725 paires USDT (listing_lab), suspendues comprises. Univers à chaque date : les **60** cryptos de plus fort volume en dollars moyen sur les 30 jours précédents (filtrage connu à t, sans regarder le futur), BTC exclu du classement ; au moins 90 jours d'historique pour le bêta ; stablecoins et jetons à effet de levier exclus.
- **Règle** : exactement celle de BAB-01 (bêta 90 j, 20 %/20 %, neutre en bêta, 7 jours, 10 pb, plancher 0,05), appliquée à cet univers.
- **Honnêteté sur l'indépendance** : les 30 cryptos de BAB-01 sont comprises dans cet univers ; les périodes sont les mêmes ; ce n'est donc **pas** un test indépendant. Mais le biais de survie est retiré et la majorité des cryptos du panier sont nouvelles. Un échec ici serait une très mauvaise nouvelle pour BAB-01 ; un succès le renforce sans le prouver. À traiter comme une vérification, comptée dans le registre.
- **Frais** : 10 pb ne conviennent pas à des cryptos peu liquides ; la carte exige donc le filtre « 60 plus gros volumes » ET une sensibilité à 30 pb déclarée dans le rapport (sans changer le verdict).
- **Moteur** : chargeur d'univers large + filtre de volume (à coder) ; reste identique au moteur BAB-01.
- **Plausibilité** : l'univers sans survivants est moins flatteur pour la jambe longue ; a priori moyenne ; c'est la carte la plus informative du lot.

## HOUR-01 · Achat de BTC entre 21 h et 23 h UTC
- **Hypothèse** : le rendement de BTC est positif entre 21:00 et 23:00 UTC (clôture de la bourse de New York, 21:00 GMT en hiver).
- **Source** : [Quantpedia](https://quantpedia.com/the-seasonality-of-bitcoin/) (analyse praticienne, Gemini horaire, **non revue par des pairs**, mine de données possible) ; les articles revus par des pairs ([Baur et al. 2019](https://econpapers.repec.org/RePEc:eee:finlet:v:31:y:2019:i:c:p:78-92)) trouvent des anomalies horaires **non persistantes**. L'heure 21–23 UTC est la seule fenêtre retenue (celle de la source), fixée avant de voir nos données.
- **Mécanisme** : fin de séance américaine, rééquilibrages de fin de journée ; aucun mécanisme prouvé.
- **Règle** : acheter BTC/USDT à l'ouverture de la bougie 21:00 UTC, vendre à l'ouverture de 23:00 UTC, tous les jours ; frais 10 pb à l'achat et 10 pb à la vente (soit 20 pb par jour) ; une seule fenêtre.
- **Moteur** : à coder (bougies horaires BTC depuis 2019, rendement journalier de la fenêtre, hasard = fenêtre de 2 h tirée au hasard dans la journée). Conception 2019-2023, examen final 2024 →.
- **Plausibilité** : **très faible** : 20 pb de frais par jour exigent un rendement moyen brut de plus de 0,2 % sur 2 heures, ce qui est énorme pour BTC. La carte est écrite pour fermer proprement la question, pas parce qu'on y croit.

---

## Ordre proposé de test
1. HIGH90-01, VOLREV-01 (moteur prêt) · 2. IVOL-01, RESMOM-01 (extension du moteur bêta + tests plantés) · 3. BABWIDE-01 (chargeur d'univers large) · 4. HOUR-01 (moteur horaire).
Avant le lancement : le seuil du lot (0,0083) est déjà appliqué à tous les moteurs actuels (classement, overlay, commutation) ; il faut le vérifier pour la saisonnalité/horaire.
