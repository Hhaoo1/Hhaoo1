# PORTEFEUILLE-01 · consignes écrites (simulation seulement)

Date : 2026-12-10. Ce n'est pas un conseil financier. Aucun argent réel : tout ce qui suit est de l'argent fictif (démo / simulation). Aucun virement, aucun retrait, jamais de compte réel avant la règle de décision (`signals/REGLE_DECISION.md`, premiers verdicts possibles les 4 et 5 avril 2027).

## 1. L'idée en une phrase
Au lieu de chercher UNE stratégie magique, on combine **trois briques qui ont déjà passé les examens du laboratoire et qui ne bougent presque pas ensemble** (corrélations quotidiennes : TURTLE-02/BAB-01 0,12 ; TURTLE-02/portage −0,01 ; BAB-01/portage 0,04). Si l'une perd, les autres compensent en partie. C'est la seule façon honnête d'« utiliser tout ce qu'on a » : on ne crée pas une 7e règle à tester au hasard.

## 2. Répartition du capital (fictif : 600 $)
| Brique | Part | Capital | Rôle |
|---|---|---|---|
| TURTLE-02 | 1/3 | 200 $ | gagne quand le marché fait une vraie tendance (hausse OU baisse) |
| BAB-01 | 1/3 | 200 $ | neutre en bêta : acheter les cryptos qui bougent peu, vendre celles qui bougent beaucoup |
| Portage BTC+ETH | 1/3 | 200 $ | perçoit le « loyer » (financement) du contrat perpétuel ; neutre en prix |
Aucun rééquilibrage entre briques en dehors d'un contrôle mensuel (voir 5).

## 3. Règles de chaque brique (détaillées dans les cartes et le code ; ne rien changer)
**TURTLE-02** (`signals/carte_turtle2.md`, `tradinglab/turtle2_bot.py`, `TURTLE2_REGLES_ET_CODE.md`, `TURTLE2_Document_Word.docx`)
- Univers : BTC, ETH, SOL, BNB, XRP, DOGE, AVAX, LINK (bougies journalières). Décision une fois par jour à la clôture UTC.
- Entrée : cassure du plus haut/plus bas des 55 derniers jours ; long seulement si clôture > moyenne 200 jours, short seulement si clôture < moyenne 200 jours.
- Sortie : canal opposé de 20 jours, ou arrêt à 3 × ATR(20) suivi depuis le meilleur cours de clôture (jamais reculé).
- Taille : risque 1 % du compte par position (0,5 % si baisse depuis le plus haut ≥ 15 %, 0,25 % si ≥ 30 %) ; valeur d'une position ≤ 50 % du compte ; risque ouvert total ≤ 6 % ; exposition brute ≤ 2× ; au plus 3 positions par côté ; ordre minimal 10 $.
- Arrêt général : −25 % depuis le départ (fichier STOP, tout est fermé).
**BAB-01** (`signals/cartes_lot2.md`, `tradinglab/bab_bot.py`)
- Univers : 30 cryptos liquides. Chaque semaine : bêta sur 90 jours contre BTC ; acheter les ~20 % de bêtas les plus faibles, vendre les ~20 % les plus forts ; poids tels que (part achetée × bêta moyen acheté) = (part vendue × bêta moyen vendu) ; exposition brute 1 ; frais 10 pb.
**Portage BTC+ETH** (`tradinglab/carry.py`, `tradinglab/carry_bot.py`)
- Toujours en position : 50 % BTC, 50 % ETH ; acheter le comptant (Binance) et vendre le contrat perpétuel (Hyperliquid) de même taille ; marge 25 % bloquée ; frais 10 pb comptant + 6 pb perpétuel à l'entrée et à la sortie.

## 4. Ce qui a été mesuré (descriptif ; ce n'est PAS un examen de passage)
Période commune 2023-05-14 → 2026-12-05 (1 302 jours), frais inclus, règles gelées, mêmes données que les examens finals de TURTLE-02 et BAB-01 (donc déjà consommées) :
| | Rend. annuel | Sharpe | Pire baisse |
|---|---|---|---|
| TURTLE-02 | +9,6 % | 0,92 | −13,0 % |
| BAB-01 | +19,5 % | 0,85 | −33,5 % |
| Portage BTC+ETH | +10,2 % | 6,96 (trompeur) | −0,7 % |
| 1/3 chacun | +13,1 % | 1,49 | −6,4 % |
Par année (1/3 chacun non détaillé) : BAB-01 +16,5 % (2023), +68,2 % (2024), +31,8 % (2025), **−29,2 % (2026)** ; TURTLE-02 +4,7 / +5,3 / +6,5 / +17,9 % ; portage +8,3 / +19,4 / +7,1 / +3,6 %.
Une règle « 1/volatilité » que j'avais écrite donnait 82 % au portage : abandonnée, elle ne diversifie pas. Le 1/3 chacun a été retenu APRÈS avoir vu ces chiffres : il n'est donc pas validé, seulement raisonnable et simple (c'est aussi ce que font déjà les trois bots à 200 $ chacun).

## 5. Contrôles et arrêts
- Chaque brique garde son arrêt général −25 % (fichier STOP). Si une brique s'arrête, elle reste arrêtée ; on n'en rouvre pas une autre à sa place.
- Arrêt du portefeuille : si la valeur totale passe sous 510 $ (−15 %), on arrête tout le suivi et on écrit pourquoi dans NOTES.md avant de repartir.
- Contrôle mensuel : valeur de chaque brique, frais payés, financement perçu, dérive des poids (si une brique dépasse 45 % du total, on l'écrit, on ne rééquilibre pas à la main sans carte).
- Suivi quotidien : `python3 run_lab.py portefeuille` (lecture des journaux, rien n'est exécuté).

## 6. Ce qui peut mal tourner (à lire avant d'y croire)
1. **BAB-01 est la brique la plus fragile** : le biais de survie explique probablement une grande partie de son résultat (sur 60 cryptos sans survivants, Sharpe 0,57 au lieu de 2,06, essai BABWIDE-01 refusé) ; l'année 2026 est à −29 %.
2. **Le portage** a un Sharpe élevé parce qu'il ne contient pas les risques rares : liquidation de la jambe vendeuse lors d'une forte hausse, faillite ou panne de la plateforme, financement durablement négatif. Le financement actuel (6,4 %/an sur 30 jours) est inférieur à la moyenne passée (~10 %).
3. **TURTLE-02** gagne peu (≈ 9 %/an) et a été construit après l'échec de TURTLE-01 (risque de sur-ajustement), même si sa conception sur 2015-2018 était vierge.
4. Les frais réels peuvent être plus élevés que ceux supposés ; l'emprunt de la jambe courte de BAB-01 n'est pas compté ; les périodes testées sont courtes.
5. Cinq jours de suivi ne prouvent rien. À ce stade, la valeur du portefeuille fictif est 594,52 $ (−0,91 %), dont BAB-01 −2,7 %.

## 7. Étape suivante
Laisser tourner 120 jours au minimum (jusqu'au 4 avril 2027), sans changer aucune règle. Évaluer alors, sur le suivi futur seulement : rendement net > 0, Sharpe > 0,5, pire baisse > −25 %, et chaque brique séparément. Si BAB-01 échoue seule, la retirer ne se décide que sur une nouvelle carte. Le passage à de l'argent réel n'est discuté qu'après `signals/REGLE_DECISION.md`, avec un montant dont la perte totale est sans conséquence.
