# Tableau des frais : où peut-on battre les frais ?

Descriptif, non un test : période de conception 2020-10-01 → 2023-12-31 (déjà consommée), 1 187 jours, gain avant frais (frais = 0) divisé par la rotation du capital (somme des variations de poids en valeur absolue). « Coût maximal » = gain par unité échangée : au-dessus de ce coût, la stratégie perd en moyenne. « Marge » = coût maximal / coût supposé (10 pb par unité) ; au-dessus de 1, elle survit aux frais en moyenne.

## Idées « classement » (jambes longue et courte, rééquilibrage hebdomadaire)
| Idée | Gain brut (pb/jour) | Rotation / jour | Coût maximal (pb/unité) | Marge | Sharpe brut | Sharpe net | Verdict d'origine |
|---|---|---|---|---|---|---|---|
| MAXLOT-01 | −4,0 | 0,08 | négatif | — | −0,39 | −0,47 | refusée |
| LOWVOL-01 | −2,3 | 0,04 | négatif | — | −0,21 | −0,25 | refusée |
| VOLSHOCK-01 | +1,7 | 0,13 | 13,5 | 1,4 | 0,16 | 0,04 | refusée |
| ILLIQ-01 | +16,3 | 0,02 | 910 | 91 | 1,91 | 1,89 | refusée |
| TAKER-01 | +10,4 | 0,16 | 66 | 6,6 | 1,18 | 1,00 | refusée au final |
| XMOM-01 | +14,5 | 0,11 | 130 | 13 | 1,62 | 1,50 | refusée au final |
| REV7-01 | −3,9 | 0,22 | négatif | — | −0,38 | −0,60 | refusée |
| HIGH90-01 | +15,4 | 0,08 | 185 | 18,5 | 1,83 | 1,73 | refusée au final |
| VOLREV-01 | −2,3 | 0,23 | négatif | — | −0,26 | −0,52 | refusée |
| IVOL-01 | −1,5 | 0,04 | négatif | — | −0,14 | −0,17 | refusée |
| RESMOM-01 | +17,9 | 0,12 | 153 | 15,3 | 1,81 | 1,69 | refusée au final |
| BAB-01 | +22,1 | 0,04 | 492 | 49 | 2,10 | 2,06 | PASSÉE |

## Autres familles (chiffres des rapports existants)
| Idée | Gain brut | Coût supposé | Lecture |
|---|---|---|---|
| M15-B (retour à la moyenne 1 h) | +31 pb/jour pour ~36× le capital/jour = 0,9 pb par unité | 6,5 pb | marge 0,13 : il faudrait des frais ~7 fois plus faibles |
| M15-A, M15-C, M15-D | Sharpe brut −0,13, −0,84, −1,37 | 6,5 pb | aucun gain avant frais |
| LIQCASC-01 (événements 6 h) | environ −0,04 % par trade (net −0,20 % + 0,16 % de frais) | 16 pb aller-retour | aucun gain avant frais |
| CANDLE-01 (événements 7 j) | environ +0,32 % par trade (net +0,12 % + 0,20 % de frais) | 20 pb aller-retour | marge 1,6 mais non significatif (p 0,30) |

## Lecture
1. Sur les idées lentes, les frais ne sont pas le problème : la marge va de 1,4 à 91. Leur échec à l'examen final vient de la disparition du gain avant frais (XMOM-01 : Sharpe brut +1,62 en conception, net −0,19 au final), pas du coût.
2. Sur les idées rapides, il n'y a presque aucun gain avant frais à protéger : seul M15-B en a un, et il est sept fois trop faible.
3. Battre les frais est donc utile seulement si un gain avant frais existe ET se trouve juste au-dessus du coût. Dans nos 35 idées, ce cas est rare : VOLSHOCK-01 (marge 1,4, Sharpe net 0,04) et CANDLE-01 (marge 1,6, non significatif).
Limites : un gain brut calculé sur la période de conception est biaisé vers le haut pour les idées retenues ; frais 10 pb supposés (non vérifiés sur le barème de la plateforme).
Ceci n'est pas un conseil financier.
