# MM-01 : market making en simulation sur Hyperliquid (2026-12-07)

Règle gelée avant la collecte (commits carte 5d0f… puis simulateur 43f0a99). Collecte : 60 min, BTC/ETH/SOL, 118 799 transactions, 876 mises à jour du carnet. Aucun ordre réel.

| Étape | Durée | Gain net | Exécutions | Net/exécution | Capture | Mouvement à 10 s | p | Verdict |
|---|---|---|---|---|---|---|---|---|
| conception | 30 min | −23,78 $ | 2 114 | −0,011 $ | +0,28 pb | **−3,34 pb** | 1,000 | **REFUSÉE** |

Par pièce : BTC −10,47 $, ETH −6,87 $, SOL −6,44 $. Examen final non lancé (règle). Essai n°34.

## Lecture
- La sélection adverse (le prix part contre nous : −3,3 pb en 10 s) dépasse largement l'écart capturé (+0,3 pb) et, avec 1,5 pb de frais, chaque exécution perd environ 4,6 pb. Critère d'arrêt de la carte atteint.
- Limite importante du test : le flux de carnet n'a donné que ~5 mises à jour par minute et par pièce. Nos cotations virtuelles étaient donc souvent PÉRIMÉES et exécutées surtout quand le prix passait au travers (être « cueilli »). Le chiffre de sélection adverse est probablement SURÉVALUÉ par ce défaut de mesure. Cela n'invalide pas le verdict de la règle gelée, mais un test correct demande un flux continu du meilleur prix (abonnement `bbo` d'Hyperliquid) : ce serait une nouvelle idée (MM-02), pas une réparation de MM-01.
- Rappel : un particulier n'a ni la vitesse ni la position dans la file des professionnels.
