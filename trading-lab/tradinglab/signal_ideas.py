"""Premier lot d'idées de signaux (cartes déclarées AVANT tout résultat). Chaque idée a un mécanisme, une direction fixée d'avance et AUCUN paramètre à choisir.

Toutes : classement quotidien de ~30 cryptos (comptant Binance), on achète les 20 % les mieux classés, on vend à découvert les 20 % les moins bien classés,
rééquilibrage tous les 7 jours, frais 10 pb par montant échangé. Les ventes à découvert se feraient via des perpétuels : leur financement est ignoré ici.
BIAIS COMMUN : seulement des cryptos qui existent encore aujourd'hui (survie), ce qui flatte surtout les idées « acheter ce qui a bien tenu ».
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from .signal_lab import Idea


def _ret(p):
    return p["c"].pct_change()


def build_maxlot(p):
    """Score = - (plus forte hausse quotidienne des 30 derniers jours). Peu de « loterie » = acheter."""
    return -_ret(p).rolling(30).max()


def build_lowvol(p):
    """Score = - (écart-type des rendements quotidiens sur 60 jours). Faible volatilité = acheter."""
    return -_ret(p).rolling(60).std()


def build_volshock(p):
    """Score = - log(volume en dollars moyen 7 j / volume moyen 90 j). Volume anormalement HAUT = vendre (attention excessive)."""
    return -np.log(p["qv"].rolling(7).mean() / p["qv"].rolling(90).mean())


def build_illiq(p):
    """Score = illiquidité d'Amihud sur 30 j : moyenne de |rendement| / volume en dollars. Plus illiquide = acheter (prime d'illiquidité)."""
    return (_ret(p).abs() / p["qv"]).rolling(30).mean()


def build_taker(p):
    """Score = pression acheteuse agressive moyenne sur 7 j : 2 x (volume acheté au marché / volume total) - 1. Plus de pression acheteuse = acheter."""
    return (2 * p["tb"] / p["v"] - 1).rolling(7).mean()


IDEAS = [
    Idea("MAXLOT-01", "Effet loterie (MAX)", "Les cryptos qui ont eu une très forte hausse sur un jour récent sont surévaluées par des acheteurs qui cherchent le gros coup ; les moins « loterie » rapportent plus.",
         "Des particuliers surpaient des actifs à rendement extrême possible (préférence pour la loterie). On est payés pour prendre l'autre côté. Documenté sur actions (Bali, Cakici, Whitelaw 2011) et crypto (étude à vérifier).",
         "Clôtures quotidiennes Binance", "Score = - max des rendements quotidiens sur 30 jours ; long les 20 % les plus hauts, short les 20 % les plus bas ; 7 jours.", build_maxlot),
    Idea("LOWVOL-01", "Faible volatilité", "Les cryptos peu volatiles ont un meilleur rendement ajusté du risque que les très volatiles.",
         "Les investisseurs sans levier surpaient les actifs très volatils pour monter en risque : le très volatil est surévalué.",
         "Clôtures quotidiennes Binance", "Score = - écart-type des rendements sur 60 jours ; mêmes paniers ; 7 jours.", build_lowvol,
         caveats="Neutre en dollars mais pas en bêta : la jambe courte (très volatile) a un bêta plus fort."),
    Idea("VOLSHOCK-01", "Choc de volume", "Un volume brusquement très supérieur à sa normale signale une attention excessive ; ces cryptos sous-performent ensuite.",
         "L'attention de détail pousse le prix au-dessus de sa valeur ; la correction suit. Effet d'attention documenté (Barber-Odean, Gervais-Kaniel-Mingelgrin).",
         "Volume en dollars quotidien Binance", "Score = - log(volume moyen 7 j / volume moyen 90 j) ; mêmes paniers ; 7 jours.", build_volshock,
         caveats="Direction déclarée d'avance (volume haut = vendre) ; certaines études crypto trouvent l'inverse : l'idée peut échouer dans ce sens."),
    Idea("ILLIQ-01", "Prime d'illiquidité", "Les cryptos les moins liquides rapportent plus en compensation de la difficulté à les échanger.",
         "Le marché paie ceux qui acceptent de détenir ce qui se vend mal (Amihud 2002).",
         "Rendements et volume en dollars quotidiens Binance", "Score = moyenne sur 30 j de |rendement| / volume en dollars ; long les plus illiquides, short les plus liquides ; 7 jours.", build_illiq,
         caveats="Les cryptos illiquides ont des coûts réels bien plus élevés que 10 pb : le résultat sera optimiste. Capacité minuscule."),
    Idea("TAKER-01", "Pression acheteuse agressive", "Les cryptos où les acheteurs frappent plus souvent au marché que les vendeurs continuent à monter sur la semaine suivante.",
         "Le flux informé s'étale dans le temps ; on le suit. (Le test précédent sur le delta par bougie était négatif aux heures et aux minutes : ici l'échelle et la forme sont différentes.)",
         "Volume acheté au marché et volume total, quotidien, Binance", "Score = moyenne sur 7 j de 2 x (volume acheteur agressif / volume) - 1 ; mêmes paniers ; 7 jours.", build_taker,
         caveats="Partiellement contaminée : j'avais regardé le delta par bougie (conclusion : sans signal fiable)."),
]


# Idées à tester ensuite (pas encore implémentées ; carte à remplir avant de coder). « Données » = ce qu'il manque.
BACKLOG = [
    ("BASIS-01", "Prime du perpétuel (premium) comme prédicteur du lendemain", "premium horaire déjà enregistré (forward/funding_hourly) : attendre quelques mois"),
    ("LIQCASC-01", "Rebond après une chute brutale avec volume anormal (proxy de liquidations en cascade)", "bougies M5 déjà téléchargées 2022-2026 ; règle à déclarer"),
    ("VOLMGMT-01", "Exposition à BTC/ETH réduite quand la volatilité prévue monte (gestion par la volatilité)", "prix seulement ; c'est de la taille de position, pas un avantage de direction"),
    ("OI-01", "Variation de l'intérêt ouvert avec le prix", "historique d'intérêt ouvert indisponible ici : commencer à l'enregistrer"),
    ("SEASON-01", "Une seule hypothèse de saisonnalité déclarée (ex. week-end), pas un balayage des 168 heures", "prix seulement ; fort risque de hasard si on balaie"),
    ("LIST-01", "Annonces de cotation / retrait de cryptos", "calendrier d'annonces indisponible via les sources publiques utilisées"),
]


def report(rows: list[dict], batch: int, ledger: pd.DataFrame) -> str:
    L = ["# Nouveau lot d'idées de signaux : procédure appliquée", "",
         f"{batch} idées déclarées avant le test · classement de ~30 cryptos Binance (comptant), 20 % achetés / 20 % vendus, 7 jours, frais 10 pb · "
         f"CONCEPTION 2020-10 → 2023-12 · EXAMEN FINAL 2024-01 → aujourd'hui (une fois, seulement si la conception est passée) · "
         f"seuil de hasard conception : 0,05 / {batch} = {0.05 / batch:.3f}", "",
         "| Idée | Conception : Sharpe | Rendement | Pire baisse | p | Verdict | Examen final |", "|---|---|---|---|---|---|---|"]
    for r in rows:
        c = r["conception"]
        f = r.get("final")
        fin = "—" if f is None else f"Sharpe {f['sharpe']:.2f} · {f['net_return']:+.0%} · p = {f['p_value']:.3f} → **{f['verdict']}**"
        L.append(f"| {r['idea'].id} · {r['idea'].title} | {c['sharpe']:.2f} | {c['net_return']:+.0%} | {c['max_dd']:.0%} | {c['p_value']:.3f} | {c['verdict']} | {fin} |")
    L += ["", "## Cartes des idées", ""]
    for r in rows:
        i = r["idea"]
        L += [f"### {i.id} · {i.title}", f"- Hypothèse : {i.hypothesis}", f"- Mécanisme : {i.mechanism}", f"- Règle : {i.rule}",
              f"- Hasard moyen (Sharpe, conception) : {r['conception']['null_mean']:.2f}" + (f" · limites : {i.caveats}" if i.caveats else ""), ""]
    L += ["## Registre des essais (ajout seulement)", "", f"{len(ledger)} essais enregistrés dans `signals/ledger.csv`.", "",
          "## À tester ensuite (cartes à remplir avant de coder)", ""]
    L += [f"- **{a}** : {b} — {c}" for a, b, c in BACKLOG]
    L += ["", "## Limites", "",
          "- Biais de survie : seulement des cryptos qui existent encore ; il flatte surtout les idées qui achètent ce qui a bien tenu.",
          "- Ventes à découvert via perpétuels : financement ignoré. Cryptos peu liquides : frais réels supérieurs à 10 pb.",
          "- Prix de comptant Binance ; aucune exécution réelle.", "", "Ceci n'est pas un conseil financier."]
    return "\n".join(L)


def run(n_null: int = 200) -> str:
    from . import signal_lab as sl
    panel = sl.load_panel()
    rows = []
    for idea in IDEAS:
        rows.append(dict(idea=idea, conception=sl.run_stage(idea, panel, "conception", batch_size=len(IDEAS), n_null=n_null)))
    for r in rows:                                                         # examen final : seulement pour celles qui ont passé la conception
        if r["conception"]["verdict"] == "PASSE":
            r["final"] = sl.run_stage(r["idea"], panel, "final", n_null=n_null)
    return report(rows, len(IDEAS), sl.read_ledger())
