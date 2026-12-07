# TURTLE-02 · Règle de tendance composée (filtre de direction, arrêt suivi, frein de baisse, plafond par côté)

Date : 2026-12-07 · Statut : carte gelée AVANT le passage. Nouvelle idée (TURTLE-01 a été refusée : pire baisse −57 %, direction non distinguable du hasard). Chaque ajout répond à un défaut constaté, avec une valeur « de manuel », NON réglée sur les données.

## Les 4 ajouts (et le défaut visé)
1. **Filtre de direction (SMA 200 jours)** : long seulement si clôture > moyenne 200 j ; short seulement si clôture < moyenne 200 j. Défaut visé : les shorts pris contre une tendance haussière et inversement (la direction n'était pas meilleure que le hasard).
2. **Arrêt suivi 3 × ATR(20)** depuis le meilleur cours de clôture depuis l'entrée (« chandelier »), en plus de la sortie par canal 20 jours. L'arrêt initial est à 3 × ATR du prix d'entrée. Défaut visé : gains rendus.
3. **Frein de baisse** : risque par position 1 % de la valeur si la baisse depuis le plus haut < 15 % ; 0,5 % entre 15 % et 30 % ; 0,25 % au-delà. Défaut visé : pire baisse de −57 %.
4. **Plafond de corrélation** : au plus 3 positions ouvertes du même côté (les cryptos bougent ensemble). Défaut visé : tout perdre en même temps.
Tout le reste est identique à `carte_turtlehist.md` (entrée par cassure de 55 jours, sortie canal 20 jours, plafond 50 % par position, risque total 6 %, brute 2 x, ordre minimal 10 $, 200 $ de départ, frais 4,5 pb + glissement 2 pb, longs paient 8,76 %/an, shorts ne reçoivent rien). Aucune recherche de valeur : aucun paramètre n'a été essayé avant.

## Données
Yahoo Finance, bougies journalières (ouverture, plus haut, plus bas, clôture), cryptos : BTC et LTC (depuis septembre 2014), puis ETH, XRP, BNB, ADA, XLM, DOGE, DASH, XMR, ETC, BCH (depuis novembre 2017). Un actif entre quand il a 200 jours d'historique. Biais connu : cryptos survivantes ; peu d'actifs avant 2018 (2 à 3), donc peu de diversification.

## Périodes
- CONCEPTION (VIERGE, aucune idée précédente n'a utilisé ces années) : 2015-06-01 → 2018-12-31. Elle contient un marché haussier puis un krach.
- EXAMEN FINAL, une seule fois, seulement si la conception passe : 2024-01-01 → aujourd'hui (non vierge : les 30 derniers jours ont été rejoués, et la période 2024+ a servi à d'autres idées).
- 2019-2023 est laissée de côté : TURTLE-01 y a été vue ; y retester ce modèle serait régler sur l'existant.

## Hasard et critères
- Hasard : mêmes jours d'entrée (après filtre), mêmes tailles, arrêts identiques, SENS tiré au pile ou face ; 200 tirages ; p = part des tirages au moins aussi bons en Sharpe.
- **Passe** si : rendement net > 0 ; Sharpe net ≥ 0,5 ; pire baisse ≥ −35 % ; p ≤ 0,05 ; ≥ 30 trades ; ET, selon la demande « profit que le marché monte ou descende » : rendement mensuel moyen du bot > 0 dans les mois où le panier monte ET dans les mois où le panier baisse ou stagne (≥ 12 mois de chaque sorte).
- Un échec clôt l'idée ; on ne répare pas la règle.
