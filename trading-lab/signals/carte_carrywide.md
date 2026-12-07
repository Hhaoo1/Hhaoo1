# CARRYWIDE-01 · Portage élargi (plus de cryptos que BTC+ETH)

Date : 2026-12-07 · Statut : **carte écrite, NON TESTÉE** · Écrite avant tout calcul ; aucun résultat n'est regardé pour choisir les règles ci-dessous.

## Hypothèse
Étendre le portage (comptant acheté + perpétuel vendu, financement encaissé) de BTC+ETH aux cryptos les plus liquides augmente le financement perçu sans augmenter le risque de façon disproportionnée. Signe attendu : rendement net > celui de BTC+ETH seuls, avec une baisse maximale ≤ celle de BTC+ETH × 2.

## Mécanisme
- Qui nous paie : les acheteurs à effet de levier du perpétuel (financement positif). Sur les cryptos secondaires la demande de levier est souvent plus forte, donc le financement est plus élevé.
- Pourquoi ça durerait : tant que le marché est haussier et que le levier est demandé. Ça disparaît (et devient négatif) dans un marché baissier.
- Ce qui pourrait le détruire : liquidation de la jambe vendeuse lors d'une hausse brutale (+442 % en 30 jours pour XRP sur nos données), écarts d'achat-vente élevés, comptant illiquide, retrait d'une cotation.

## ⚠ Filtre de plausibilité : deux constats AVANT de tester (2026-12-07)
1. **Comptant Hyperliquid quasi sans volume.** Mesure du 2026-12-07 (API publique, volume 24 h du comptant) : UBTC 97 $, UETH 0 $, USOL 888 $, UAVAX 0 $. Seuls 21 actifs ont un comptant USDC ET un perpétuel, avec un volume souvent nul. Un portage sur UNE seule plateforme (Hyperliquid) n'est donc pas élargissable aujourd'hui, et même BTC/ETH y reposent sur des cotes affichées par des teneurs de marché (profondeur mesurée jusqu'à 1 000 $, mais presque personne n'échange).
2. **Idée proche déjà consommée.** « 10 actifs toujours en position » (10 cryptos dont BTC, ETH, SOL, BNB, LTC, DOGE, AVAX, ATOM, XRP, LINK) a déjà été mesuré (rapport_portage) : apprentissage +10,9 %/an, jamais vu +2,9 %/an, contre BTC+ETH +13,9 % et +5,0 %. L'élargissement a donc déjà été moins bon sur cette période. Les données 2023-06 → 2026-12 sont consommées pour cette famille : un test historique ne serait PAS vierge.

## Conséquence de ces constats (décision écrite maintenant)
- Aucun test historique de CARRYWIDE-01 ne compte comme une validation.
- La seule voie propre est un **suivi futur en argent fictif** (120 jours, règles gelées), à deux plateformes (comptant Binance, perpétuel Hyperliquid) comme le suivi « portage simple », jamais avec des fonds réels avant la règle de décision.

## Règle exacte (gelée si on la suit)
- Univers à chaque date de réévaluation : les **6 cryptos de plus fort volume en dollars moyen sur 30 jours** sur Binance comptant (paires USDT), à condition d'avoir un perpétuel actif sur Hyperliquid ; hors stablecoins, actifs enveloppés, actions tokenisées et métaux (liste d'exclusion de listing_lab). BTC et ETH sont inclus s'ils sont dans les 6.
- Poids égaux (1/6), toujours en position, réévaluation **mensuelle** (1er du mois, clôture UTC) ; entrée/sortie d'un actif seulement à ces dates.
- Marge du perpétuel : affichée à 25 % et à 100 % (comme le suivi portage simple).
- Frais : 7 pb comptant + 4,5 pb perpétuel (barème de base officiel, API userFees du 2026-12-06) à chaque entrée/sortie ; usure de rééquilibrage 1 %/an ; frais d'achat-vente non ajoutés (mesurés à 0,1 à 0,35 pb pour BTC/ETH ; non mesurés pour les autres : à mesurer avant d'y croire).
- Aucun filtre sur le niveau de financement (pas de paramètre à choisir).
- Variante déclarée (une seule, pour comparaison) : BTC+ETH seulement = le suivi « portage simple » déjà en cours.

## Critères d'arrêt / de jugement (fixés avant)
- Jugement après 120 jours : rendement net > celui du portage simple BTC+ETH sur les mêmes jours ET > 0 aux deux marges ; pire baisse > −5 % (marge 25 %) ; t > 1,65.
- Arrêt avant : une seule journée à −3 % ou plus sur le capital engagé, ou une jambe impossible à ouvrir ou fermer (comptant sans profondeur).

## Ce qu'on ne sait pas encore
- L'écart d'achat-vente du comptant Binance et du perpétuel Hyperliquid pour les cryptos 3 à 6 (non mesuré).
- Le financement réel moyen de ces cryptos sur Hyperliquid les 12 derniers mois (non regardé pour ne pas influencer le choix).
- Les risques de plateforme, de liquidation et de fiscalité : hors de nos chiffres.

## Prochaine étape proposée (aucune n'est lancée)
1. Mesurer les écarts d'achat-vente des cryptos retenues (information, ne change pas la règle).
2. Ajouter un suivi futur « CARRYWIDE-01 » (7e suivi), règles gelées ci-dessus, hors règle de décision v1 comme le portage simple.
