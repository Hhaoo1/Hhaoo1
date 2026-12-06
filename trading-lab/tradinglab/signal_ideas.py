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


def build_liqcasc(p):
    """Déclencheur à la clôture de la bougie horaire t : chute (ou hausse) de plus de 3 écarts-types ET volume au moins 3 fois sa médiane des 168 h précédentes.
    Chute -> ACHAT (+1) ; hausse -> VENTE (-1) : on parie sur le retour. Les écarts-types et la médiane excluent la bougie t."""
    r = p["c"] / p["o"] - 1
    z = r / r.shift(1).rolling(168).std()
    vr = p["v"] / p["v"].shift(1).rolling(168).median()
    big = vr >= 3
    return ((z <= -3) & big).astype(float) - ((z >= 3) & big).astype(float)


LIQCASC = Idea("LIQCASC-01", "Rebond après chute brutale à volume anormal",
               "Après une bougie horaire extrême (|mouvement| >= 3 écarts-types) avec un volume >= 3 fois sa médiane, le prix revient en partie sur les 6 heures suivantes (chute -> hausse, hausse -> baisse).",
               "Les liquidations forcées et les paniques vendent sans regarder le prix : leur impact est temporaire. Celui qui fournit de la liquidité à ce moment est payé par ceux qui sont forcés de vendre. "
               "Risque : une vraie mauvaise nouvelle fait continuer la chute (momentum) ; l'effet peut avoir disparu avec la concurrence des teneurs de marché rapides.",
               "Bougies horaires Binance (comptant) BTC, ETH, SOL : ouverture, clôture, volume",
               "Déclencheur à la clôture de t : |rendement ouverture->clôture| >= 3 écarts-types (168 h précédentes) ET volume >= 3 x médiane (168 h précédentes). "
               "Entrée au marché à l'ouverture de t+1, sortie à la clôture de t+6 h, une position par crypto, 20 % du capital par trade, frais 8 pb par côté (5 pb + 3 pb de glissement).",
               build_liqcasc, rebal=6, cost_bps=8.0, kind="event",
               caveats="Comptant au lieu de perpétuel ; frais supposés ; événements rares (peu de trades) ; plusieurs cryptos très corrélées sont déclenchées en même temps.")
EVENT_IDEAS = [LIQCASC]


def build_volmgmt(p):
    """Exposition = min(1, 50 % / volatilité annualisée du portefeuille BTC+ETH sur les 30 derniers jours). Jamais de levier : au pire on est investi à 100 %, le reste en liquidités."""
    r = p["c"][["BTC", "ETH"]].pct_change().mean(axis=1)
    vol = r.rolling(30).std() * np.sqrt(365)
    return (0.5 / vol).clip(upper=1.0)


VOLMGMT = Idea("VOLMGMT-01", "Exposition gérée par la volatilité (BTC + ETH)",
               "En réduisant l'exposition quand la volatilité récente est haute, on obtient un meilleur rapport rendement/risque que d'acheter-garder, parce que la volatilité est persistante (prévisible) alors que le rendement espéré ne monte pas avec elle.",
               "Le prix du risque ne suit pas le risque : quand la volatilité double, le rendement attendu ne double pas (Moreira et Muir 2017, Harvey et al. 2018). On n'est pas payé par quelqu'un : on évite de porter du risque mal rémunéré. "
               "C'est de la TAILLE de position, pas un signal de direction : on reste exposé au sens du marché crypto (si BTC et ETH baissent durablement, on perd quand même).",
               "Clôtures quotidiennes Binance BTC et ETH (portefeuille 50 % / 50 %)",
               "Exposition = min(1, 0,5 / (écart-type des rendements quotidiens du portefeuille sur 30 jours x racine de 365)) ; décidée à la clôture, mise à jour tous les 7 jours, appliquée au rendement du lendemain ; "
               "frais 10 pb par unité d'exposition changée ; pas de levier. Référence : acheter-garder, et acheter-garder à EXPOSITION MOYENNE ÉGALE (constante). "
               "Critères : Sharpe géré >= Sharpe acheter-garder + 0,2 ; baisse maximale <= 0,8 x celle de la référence à exposition égale ; rendement net > 0 ; p <= 0,05 ; >= 300 jours.",
               build_volmgmt, rebal=7, cost_bps=10.0, kind="overlay",
               caveats="Ne crée pas de rendement par elle-même : améliore le rapport rendement/risque d'une position longue. Période 2019-2023 de conception : contient le krach de mars 2020 et le marché baissier de 2022.")
OVERLAY_IDEAS = [VOLMGMT]


def build_monday(panel):
    """Exposition 1 le dimanche (clôture UTC) : elle s'applique au rendement du lundi (clôture du dimanche -> clôture du lundi)."""
    idx = panel["c"].index
    return pd.Series((idx.dayofweek == 6).astype(float), index=idx)


MONDAY = Idea("SEASON-01", "Effet lundi sur le bitcoin",
              "Le bitcoin rapporte plus le lundi (UTC) que les autres jours.",
              "Littérature : Caporale & Plastun (2017-2019) trouvent des rendements du lundi plus élevés sur BTC seulement, effet jugé fragile (10 % de signification chez certains auteurs, contesté par d'autres ; pas d'effet sur LTC/XRP/DASH). "
              "Mécanisme proposé : afflux de capitaux frais en début de semaine après le week-end à faible volume. Aucun mécanisme prouvé.",
              "Bougies journalières BTC/USDT Binance (comptant).",
              "UN SEUL jour déclaré : lundi UTC. Long BTC de la clôture du dimanche à la clôture du lundi, sinon rien. Frais 10 pb à chaque changement d'exposition. Choix du lundi fixé AVANT le test, d'après la littérature, sans regarder les données.",
              build_monday, rebal=1, cost_bps=10.0, kind="season",
              kill="Sharpe < 0,5, rendement net <= 0, baisse maximale < -35 % ou p > 0,05 face à 1000 tirages de jours au hasard : abandon ; on n'essaie PAS un autre jour (ce serait un balayage).",
              caveats="La conception (2019-2023) recouvre une partie de l'échantillon des articles qui ont signalé l'effet : une réussite ici serait partiellement circulaire, d'où l'examen final 2024+. Tout jour unique parmi 7 a une chance sur 7 d'être le meilleur par hasard.")
SEASON_IDEAS = [MONDAY]


def build_listing(panel):
    """Règle appliquée par tradinglab/listing_lab.py (événement = première bougie d'une paire USDT ; vente à découvert J+2 -> J+31). Pas de panel commun."""
    return None


LISTING = Idea("LIST-01", "Dérive après cotation (vente à découvert)",
               "Après leur cotation sur Binance, les cryptos sous-performent le marché sur les semaines suivantes.",
               "Pic d'attention et offre des premiers détenteurs (initiés, airdrops) à la cotation ; les nouvelles cotations reculent ensuite (documenté sur les introductions en bourse d'actions : sous-performance à long terme, Ritter 1991 ; crypto : à vérifier).",
               "Bougies journalières Binance de TOUTES les paires USDT de exchangeInfo, y compris suspendues (statut BREAK) = pas de biais de survie.",
               "Événement = première bougie J. Vente à découvert à l'ouverture de J+2, clôture à la clôture de J+31. Frais 20 pb par côté + 3 pb/jour de portage. 5 % du capital par position. "
               "Conception : cotations 2019-02..2023-12 ; examen final : cotations 2024-01+ (une fois). Critères : >= 50 événements, rendement moyen net > 0 ET > 0 sans les 3 pires événements, p <= 0,05 contre des ventes de 30 jours tirées au hasard, Sharpe >= 0,5, baisse maximale >= -35 %.",
               build_listing, rebal=30, cost_bps=20.0, kind="listing",
               kill="Un critère manqué : abandon, pas de changement de durée ni de jour d'entrée.",
               caveats="Les ANNONCES ne sont pas testées (calendrier indisponible) : seulement la cotation elle-même. Vendre à découvert une nouvelle cotation est souvent impossible ou très coûteux (emprunt rare) : le test suppose un accès à 3 pb/jour, ce qui est OPTIMISTE. Un squeeze extrême est une perte non plafonnée.")
LISTING_IDEAS = [LISTING]


# Idées à tester ensuite (pas encore implémentées ; carte à remplir avant de coder). « Données » = ce qu'il manque.
BACKLOG = [
    ("BASIS-01", "Prime du perpétuel (premium) comme prédicteur du lendemain", "NON TESTÉE : trop proche de funding_xs et mêmes données Hyperliquid (depuis 2023) déjà consommées : pas de passé vierge. Seulement via le suivi futur."),
    ("LIQCASC-01", "Rebond après une chute brutale avec volume anormal (proxy de liquidations en cascade)", "TESTÉE (voir rapport_liqcasc_2026-12-06.md)"),
    ("VOLMGMT-01", "Exposition à BTC/ETH réduite quand la volatilité prévue monte (gestion par la volatilité)", "TESTÉE (voir rapport_volmgmt_2026-12-06.md)"),
    ("OI-01", "Variation de l'intérêt ouvert avec le prix", "NON TESTABLE maintenant : historique d'intérêt ouvert indisponible (Binance futures bloqué, Hyperliquid = valeur du moment seulement) ; un instantané quotidien est enregistré depuis le suivi (forward/oi) pour tester dans quelques mois"),
    ("SEASON-01", "Une seule hypothèse de saisonnalité déclarée (ex. week-end), pas un balayage des 168 heures", "TESTÉE : effet lundi sur BTC (voir rapport_season_2026-12-06.md)"),
    ("LIST-01", "Annonces de cotation / retrait de cryptos", "TESTÉE sous forme réduite : dérive après la cotation elle-même (annonces indisponibles) (voir rapport_listing_2026-12-06.md)"),
    ("XMOM-01", "Momentum transversal à 28 jours (long 20 % forts, short 20 % faibles)", "TESTÉE : passe la conception (Sharpe 1,50, p 0,001) puis REFUSÉE à l'examen final (Sharpe -0,19) (rapport_lot2_xmom_rev7_2026-12-06.md)"),
    ("REV7-01", "Retour à la moyenne à 7 jours", "TESTÉE : REFUSÉE à la conception (Sharpe -0,60)"),
    ("TREND-01", "BTC+ETH détenus seulement au-dessus de la moyenne 100 jours (taille de position)", "TESTÉE : REFUSÉE à la conception (Sharpe 1,08 < 1,13 acheter-garder ; baisse -62 % contre -52 % à exposition égale)"),
    ("BREADTH-01", "Largeur de marché (part des cryptos au-dessus de leur moyenne 50 j) comme interrupteur sur BTC", "TESTÉE : REFUSÉE à la conception (Sharpe 1,27 contre 1,06, mais baisse -55 % contre -49 % à exposition égale ; p 0,050 > 0,0083)"),
    ("BAB-01", "Parier contre le bêta, neutre en bêta", "TESTÉE : PASSE conception (Sharpe 2,06) ET examen final (Sharpe 0,79, p 0,014) ; fragile (emprunt non inclus, 2026 négative) : suivi futur à mettre en place (rapport_bab_2026-12-06.md)"),
    ("DOMROT-01", "Rotation BTC ↔ altcoins selon la force relative à 30 jours", "TESTÉE : REFUSÉE à la conception (Sharpe 1,49 contre 1,21, mais p 0,020 > 0,0083) (rapport_domrot_2026-12-06.md)"),
    ("IVOL-01", "Faible volatilité idiosyncratique (retirée de BTC), neutre en bêta", "TESTÉE : REFUSÉE à la conception (Sharpe -0,17) (rapport_lot3b_ivol_resmom_2026-12-06.md)"),
    ("RESMOM-01", "Momentum résiduel à 28 jours, neutre en bêta", "TESTÉE : passe la conception (Sharpe 1,69) puis REFUSÉE à l'examen final (Sharpe -0,11)"),
    ("HIGH90-01", "Proximité du plus haut sur 90 jours", "TESTÉE : passe la conception (Sharpe 1,73) puis REFUSÉE à l'examen final (Sharpe 0,23, p 0,098) (rapport_lot3a_high90_volrev_2026-12-06.md)"),
    ("VOLREV-01", "Inversion de 7 jours conditionnée au volume", "TESTÉE : REFUSÉE à la conception (Sharpe -0,52)"),
    ("BABWIDE-01", "Réplication de BAB-01 sur l'univers large sans biais de survie", "TESTÉE : REFUSÉE à la conception (Sharpe 0,57, pire baisse -47 %, p 0,085) ; l'univers sans survivants affaiblit fortement BAB-01 (rapport_babwide_2026-12-06.md)"),
    ("HOUR-01", "Achat de BTC de 21 h à 23 h UTC", "CARTE ÉCRITE (signals/cartes_lot3.md) : moteur horaire à coder ; plausibilité très faible (frais)"),
    ("BABSNIPE-01", "BAB-01 en tireur d'élite (vent + soleil + direction alignés)", "TESTÉE : REFUSÉE à la conception (Sharpe 0,27 contre 2,06 sans filtre ; moins bien que le hasard) (rapport_babsnipe_2026-12-06.md)"),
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


def report_events(rows: list[dict], ledger: pd.DataFrame) -> str:
    L = ["# Idée « événement » testée avec la procédure", ""]
    for r in rows:
        i, c, f = r["idea"], r["conception"], r.get("final")
        L += [f"## {i.id} · {i.title}", "", f"- Hypothèse : {i.hypothesis}", f"- Mécanisme : {i.mechanism}", f"- Règle (gelée avant le test) : {i.rule}", "",
              "| Étape | Période | Trades | Sharpe | Rendement | Pire baisse | t | Hasard (Sharpe moyen) | p | Verdict |", "|---|---|---|---|---|---|---|---|---|---|"]
        L.append(f"| Conception | 2022-01 → 2024-11 | {c['n_trades']} | {c['sharpe']:.2f} | {c['net_return']:+.1%} | {c['max_dd']:.1%} | {c['t_stat']:+.2f} | {c['null_mean']:.2f} | {c['p_value']:.3f} | **{c['verdict']}** |")
        if f:
            L.append(f"| Examen final | 2024-12 → aujourd'hui | {f['n_trades']} | {f['sharpe']:.2f} | {f['net_return']:+.1%} | {f['max_dd']:.1%} | {f['t_stat']:+.2f} | {f['null_mean']:.2f} | {f['p_value']:.3f} | **{f['verdict']}** |")
        else:
            L.append("| Examen final | — | — | — | — | — | — | — | — | non lancé (réservé aux idées qui passent la conception) |")
        L += ["", "Détail des trades de la conception : " + r.get("detail", ""), ""]
        if i.caveats:
            L += [f"Limites : {i.caveats}", ""]
    L += [f"Registre : {len(ledger)} essais dans `signals/ledger.csv`.", "", "Ceci n'est pas un conseil financier."]
    return "\n".join(L)


def run_events(n_null: int = 200) -> str:
    from . import signal_lab as sl
    panel = sl.load_hourly()
    rows = []
    for idea in EVENT_IDEAS:
        row = dict(idea=idea, conception=sl.run_stage(idea, panel, "conception", batch_size=1, n_null=n_null))
        tr = sl.event_trades(idea.build(panel).reindex(panel["c"].index), panel, idea.rebal, idea.cost_bps, *sl.EVENT_DESIGN)
        if len(tr):
            g = tr.groupby("sens").ret.agg(["size", "mean"])
            row["detail"] = (f"{len(tr)} trades · rendement moyen net par trade {tr.ret.mean():+.2%} · gagnants {(tr.ret > 0).mean():.0%} · "
                             f"après chute (achat) {int(g.loc[1, 'size']) if 1 in g.index else 0} trades, après hausse (vente) {int(g.loc[-1, 'size']) if -1 in g.index else 0} trades · "
                             f"par crypto : " + ", ".join(f"{c} {n}" for c, n in tr.coin.value_counts().items()))
        if row["conception"]["verdict"] == "PASSE":
            row["final"] = sl.run_stage(idea, panel, "final", n_null=n_null)
        rows.append(row)
    return report_events(rows, sl.read_ledger())


def report_overlay(rows: list[dict], ledger: pd.DataFrame) -> str:
    L = ["# Idée « taille de position » testée avec la procédure", ""]
    for r in rows:
        i = r["idea"]
        L += [f"## {i.id} · {i.title}", "", f"- Hypothèse : {i.hypothesis}", f"- Mécanisme : {i.mechanism}", f"- Règle (gelée avant le test) : {i.rule}", "",
              "| Étape | Période | Géré : Sharpe | rendement | pire baisse | Acheter-garder : Sharpe | rendement | pire baisse | Exposition moyenne | Réf. à exposition égale : pire baisse | rendement | Hasard (Sharpe) | p | Verdict |",
              "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
        for name, per, k in (("Conception", "2019-01 → 2023-12", "conception"), ("Examen final", "2024-01 → aujourd'hui", "final")):
            c = r.get(k)
            if c is None:
                L.append(f"| {name} | — | — | — | — | — | — | — | — | — | — | — | — | non lancé |")
                continue
            L.append(f"| {name} | {per} | {c['sharpe']:.2f} | {c['net_return']:+.0%} | {c['max_dd']:.0%} | {c['bh_sharpe']:.2f} | {c['bh_return']:+.0%} | {c['bh_dd']:.0%} | "
                     f"{c['mean_exposure']:.0%} | {c['const_dd']:.0%} | {c['const_return']:+.0%} | {c['null_mean']:.2f} | {c['p_value']:.3f} | **{c['verdict']}** |")
        if i.caveats:
            L += ["", f"Limites : {i.caveats}"]
        L.append("")
    L += [f"Registre : {len(ledger)} essais dans `signals/ledger.csv`.", "", "Ceci n'est pas un conseil financier."]
    return "\n".join(L)


def run_overlay(n_null: int = 200) -> str:
    from . import signal_lab as sl
    panel = sl.load_panel()
    rows = []
    for idea in OVERLAY_IDEAS:
        row = dict(idea=idea, conception=sl.run_stage(idea, panel, "conception", n_null=n_null))
        if row["conception"]["verdict"] == "PASSE":
            row["final"] = sl.run_stage(idea, panel, "final", n_null=n_null)
        rows.append(row)
    return report_overlay(rows, sl.read_ledger())


def report_season(rows: list[dict], ledger: pd.DataFrame) -> str:
    L = ["# Idée « saisonnalité » : un seul jour déclaré", ""]
    for r in rows:
        i = r["idea"]
        L += [f"## {i.id} · {i.title}", "", f"- Hypothèse : {i.hypothesis}", f"- Mécanisme / source : {i.mechanism}", f"- Règle (gelée avant le test) : {i.rule}", f"- Arrêt : {i.kill}", "",
              "| Étape | Période | Sharpe | rendement net | pire baisse | rendement moyen du lundi | des autres jours | Hasard (Sharpe moyen) | p | Verdict |", "|---|---|---|---|---|---|---|---|---|---|"]
        for name, per, k in (("Conception", "2019-01 → 2023-12", "conception"), ("Examen final", "2024-01 → aujourd'hui", "final")):
            c = r.get(k)
            if c is None:
                L.append(f"| {name} | — | — | — | — | — | — | — | — | non lancé |")
                continue
            L.append(f"| {name} | {per} | {c['sharpe']:.2f} | {c['net_return']:+.0%} | {c['max_dd']:.0%} | {c['day_mean']:+.3%} | {c['other_mean']:+.3%} | {c['null_mean']:.2f} | {c['p_value']:.3f} | **{c['verdict']}** |")
        L += ["", f"Limites : {i.caveats}", ""]
    L += [f"Registre : {len(ledger)} essais dans `signals/ledger.csv`.", "", "Ceci n'est pas un conseil financier."]
    return "\n".join(L)


def run_season(n_null: int = 1000) -> str:
    from . import signal_lab as sl
    panel = sl.load_panel()
    rows = []
    for idea in SEASON_IDEAS:
        row = dict(idea=idea, conception=sl.run_stage(idea, panel, "conception", n_null=n_null))
        if row["conception"]["verdict"] == "PASSE":
            row["final"] = sl.run_stage(idea, panel, "final", n_null=n_null)
        rows.append(row)
    return report_season(rows, sl.read_ledger())


def report_listing(rows: list[dict], ledger: pd.DataFrame) -> str:
    L = ["# LIST-01 : dérive après cotation sur Binance", ""]
    for r in rows:
        i = r["idea"]
        L += [f"- Hypothèse : {i.hypothesis}", f"- Mécanisme : {i.mechanism}", f"- Données : {i.data}", f"- Règle (gelée avant le test) : {i.rule}", f"- Arrêt : {i.kill}", "",
              "| Étape | Période des cotations | Événements | Rendement moyen/événement | médian | sans les 3 pires | pire | Hasard (moyenne) | p | Sharpe (5 % du capital) | pire baisse | Verdict |", "|---|---|---|---|---|---|---|---|---|---|---|---|"]
        for name, per, k in (("Conception", "2019-02 → 2023-12", "conception"), ("Examen final", "2024-01 → aujourd'hui", "final")):
            c = r.get(k)
            if c is None:
                L.append(f"| {name} | — | — | — | — | — | — | — | — | — | — | non lancé |")
                continue
            L.append(f"| {name} | {per} | {c['n_events']} | {c['mean_trade']:+.1%} | {c['median_trade']:+.1%} | {c['trimmed']:+.1%} | {c['worst']:+.0%} | {c['null_mean']:+.1%} | {c['p_value']:.3f} | {c['sharpe']:.2f} | {c['max_dd']:.0%} | **{c['verdict']}** |")
        L += ["", f"Limites : {i.caveats}", ""]
    L += [f"Registre : {len(ledger)} essais dans `signals/ledger.csv`.", "", "Ceci n'est pas un conseil financier."]
    return "\n".join(L)


def run_listing(n_null: int = 2000) -> str:
    from . import signal_lab as sl, listing_lab as ll
    data = ll.load()
    rows = []
    for idea in LISTING_IDEAS:
        row = dict(idea=idea, conception=ll.run_stage(idea, data, "conception", n_null))
        if row["conception"]["verdict"] == "PASSE":
            row["final"] = ll.run_stage(idea, data, "final", n_null)
        rows.append(row)
    return report_listing(rows, sl.read_ledger())


# --------------------------------------------------------------------------- lot 2 : cartes dans signals/cartes_lot2.md (règles gelées avant le test)
LOT2_SIZE = 6                                   # seuil du lot : 0,05 / 6 pour toutes les idées du lot 2 (déclaré dans la carte)


def build_xmom(p):
    """Score = rendement sur 28 jours (clôture t-28 -> t). Plus haut = acheter."""
    return p["c"] / p["c"].shift(28) - 1


def build_rev7(p):
    """Score = - rendement sur 7 jours (clôture t-7 -> t). Les plus faibles = acheter."""
    return -(p["c"] / p["c"].shift(7) - 1)


LOT2_IDEAS = [
    Idea("XMOM-01", "Momentum transversal à 28 jours", "Les cryptos qui ont le plus monté sur 28 jours continuent à surperformer la semaine suivante.",
         "Sous-réaction à l'information et attention qui s'étale (Liu, Tsyvinski & Wu 2022, de mémoire).", "Clôtures quotidiennes Binance (30 cryptos)",
         "Score = rendement 28 j ; long 20 % les plus hauts, short 20 % les plus bas ; 7 jours ; frais 10 pb ; une seule variante.", build_xmom,
         caveats="Biais de survie : flatte le momentum (seules les gagnantes durables sont dans le panier). Neutre en dollars, pas en bêta."),
    Idea("REV7-01", "Retour à la moyenne à 7 jours", "Les cryptos qui ont le plus monté sur 7 jours sous-performent la semaine suivante.",
         "Pression temporaire de liquidité, les teneurs de marché sont payés pour absorber (Jegadeesh 1990, Lehmann 1990 sur actions, de mémoire).", "Clôtures quotidiennes Binance (30 cryptos)",
         "Score = - rendement 7 j ; long 20 % les plus bas, short 20 % les plus hauts ; 7 jours ; frais 10 pb ; une seule variante.", build_rev7,
         caveats="Rotation hebdomadaire : les frais pèsent. Biais de survie : flatte l'achat des perdantes qui se sont redressées."),
]


def run_lot2(n_null: int = 1000) -> str:
    from . import signal_lab as sl
    panel = sl.load_panel()
    rows = []
    for idea in LOT2_IDEAS:
        row = dict(idea=idea, conception=sl.run_stage(idea, panel, "conception", batch_size=LOT2_SIZE, n_null=n_null))
        if row["conception"]["verdict"] == "PASSE":
            row["final"] = sl.run_stage(idea, panel, "final", batch_size=1, n_null=n_null)
        rows.append(row)
    return report(rows, LOT2_SIZE, sl.read_ledger())


def build_trend(p):
    """Portefeuille 50 % BTC / 50 % ETH rééquilibré chaque jour ; exposition = 1 si son indice est au-dessus de sa moyenne mobile 100 jours (clôture t), sinon 0. Avant 100 jours d'historique : 0."""
    r = p["c"][["BTC", "ETH"]].pct_change().mean(axis=1)
    idx = (1 + r.fillna(0)).cumprod()
    return (idx > idx.rolling(100).mean()).astype(float)


TREND = Idea("TREND-01", "Suivi de tendance BTC+ETH (taille de position)",
             "Détenir BTC+ETH seulement quand leur indice est au-dessus de sa moyenne 100 jours réduit la perte maximale sans détruire le rendement.",
             "Les tendances crypto durent (marchés baissiers longs, hausses auto-entretenues) : c'est de la gestion du risque, pas de la prédiction fine. VOLMGMT-01 a échoué car la volatilité réagit trop tard ; ici on teste la tendance.",
             "Clôtures quotidiennes Binance BTC et ETH (portefeuille 50 % / 50 %)",
             "Exposition 1 si l'indice du portefeuille > moyenne mobile 100 jours (clôture t), sinon 0 ; mise à jour tous les 7 jours ; appliquée au rendement du lendemain ; frais 10 pb par changement ; une seule fenêtre (100). "
             "Critères : Sharpe géré >= Sharpe acheter-garder + 0,2 ; baisse maximale <= 0,8 x celle de la référence à exposition égale ; rendement net > 0 ; p <= 0,05 / 6 (lot 2) ; >= 300 jours.",
             build_trend, rebal=7, cost_bps=10.0, kind="overlay",
             caveats="2019-2023 ne contient qu'environ 3 cycles : peu d'épisodes indépendants, donc statistiquement fragile même en cas de réussite. Un seul épisode de krach bien évité suffit à faire passer le critère de baisse.")


def run_trend(n_null: int = 400) -> str:
    from . import signal_lab as sl
    panel = sl.load_panel()
    idea = TREND
    row = dict(idea=idea, conception=sl.run_stage(idea, panel, "conception", batch_size=LOT2_SIZE, n_null=n_null))
    if row["conception"]["verdict"] == "PASSE":
        row["final"] = sl.run_stage(idea, panel, "final", n_null=n_null)
    return report_overlay([row], sl.read_ledger())


def build_breadth(p):
    """Largeur = part des cryptos (avec au moins 50 jours d'historique) dont la clôture > moyenne mobile 50 jours, à la clôture t. Exposition BTC = 1 si largeur >= 40 % ET au moins 10 cryptos mesurables, sinon 0."""
    c = p["c"]
    ma = c.rolling(50).mean()
    valid = ma.notna()
    n = valid.sum(axis=1)
    share = ((c > ma) & valid).sum(axis=1) / n.replace(0, np.nan)
    return ((share >= 0.40) & (n >= 10)).astype(float)


BREADTH = Idea("BREADTH-01", "Largeur de marché comme interrupteur sur BTC",
               "Quand moins de 40 % des cryptos sont au-dessus de leur moyenne 50 jours, BTC est plus risqué ; rester en liquidités ces semaines-là améliore le rapport rendement/risque.",
               "La participation étroite précède les retournements (idée classique sur actions) ; un marché porté par quelques actifs est fragile. TREND-01 (tendance de BTC+ETH) a échoué : on teste ici l'information de largeur, mais les deux se déclenchent dans les mêmes krachs.",
               "Clôtures quotidiennes Binance de 30 cryptos (largeur) ; actif détenu : BTC seul.",
               "Largeur = part des cryptos mesurables (>= 50 jours d'historique) avec clôture > moyenne 50 j ; exposition BTC = 1 si largeur >= 40 % ET >= 10 cryptos mesurables, sinon 0 (liquidités) ; mise à jour tous les 7 jours ; appliquée au rendement du lendemain ; frais 10 pb ; seuil 40 % fixé avant, aucune variante. "
               "Critères : Sharpe géré >= Sharpe BTC acheter-garder + 0,2 ; baisse maximale <= 0,8 x celle de la référence à exposition égale ; rendement net > 0 ; p <= 0,05 / 6 ; >= 300 jours.",
               build_breadth, rebal=7, cost_bps=10.0, kind="overlay", assets=("BTC",),
               caveats="Corrélée à TREND-01 (refusée) ; biais de survie : le panier ne contient que des cryptos encore actives, la largeur historique est donc gonflée. Peu d'épisodes indépendants (~3 cycles). Le minimum de 10 cryptos a été ajouté pour les premières années (14 mesurables mi-2019) ; décision prise avant le test.")


def run_breadth(n_null: int = 400) -> str:
    from . import signal_lab as sl
    panel = sl.load_panel()
    row = dict(idea=BREADTH, conception=sl.run_stage(BREADTH, panel, "conception", batch_size=LOT2_SIZE, n_null=n_null))
    if row["conception"]["verdict"] == "PASSE":
        row["final"] = sl.run_stage(BREADTH, panel, "final", n_null=n_null)
    return report_overlay([row], sl.read_ledger())


def build_bab(p):
    """Score = - bêta contre BTC : pente de la régression du rendement quotidien de la crypto sur celui de BTC, 90 jours (fenêtre pleine). BTC exclu du classement. Bêta faible = acheter."""
    r = p["c"].pct_change()
    m = r["BTC"]
    beta = r.rolling(90).cov(m).div(m.rolling(90).var(), axis=0)
    beta = beta.drop(columns="BTC")
    return -beta.reindex(columns=p["c"].columns)


BAB = Idea("BAB-01", "Parier contre le bêta (neutre en bêta)",
           "Les cryptos à faible bêta contre BTC ont un meilleur rendement ajusté du bêta que celles à fort bêta.",
           "Les investisseurs sans levier cherchent du rendement en achetant les actifs à fort bêta, qui deviennent trop chers (Frazzini & Pedersen 2014 sur actions, de mémoire). Distinct de LOWVOL-01 (refusée) : le bêta est neutralisé, alors que LOWVOL-01 avait une jambe courte à bêta plus fort.",
           "Clôtures quotidiennes Binance de 30 cryptos (BTC sert de référence, exclu du classement)",
           "Bêta 90 j contre BTC ; long les 20 % de bêtas les plus faibles, short les 20 % les plus forts ; part longue x bêta moyen long = part courte x bêta moyen court, longue + courte = 1 (exposition brute 1, bêta net 0) ; "
           "plancher de bêta 0,05 ; 7 jours ; frais 10 pb ; une seule fenêtre. Critères standard, p <= 0,05 / 6.",
           build_bab, rebal=7, quantile=0.2, cost_bps=10.0, scheme="beta",
           caveats="Bêta estimé (bruité) : le bêta réalisé de la période suivante peut différer. Biais de survie : les cryptos à fort bêta qui ont disparu manquent, ce qui flatte la jambe courte à bêta fort... en sens inverse de l'hypothèse (la jambe courte est trop belle, donc la règle est pénalisée) ; la jambe longue (bêta faible) survit mieux, ce qui la flatte.")


def run_bab(n_null: int = 1000) -> str:
    from . import signal_lab as sl
    panel = sl.load_panel()
    row = dict(idea=BAB, conception=sl.run_stage(BAB, panel, "conception", batch_size=LOT2_SIZE, n_null=n_null))
    if row["conception"]["verdict"] == "PASSE":
        row["final"] = sl.run_stage(BAB, panel, "final", n_null=n_null)
    return report([row], LOT2_SIZE, sl.read_ledger())


def build_domrot(p):
    """Signal = 1 (BTC) si le rendement 30 j de BTC (clôture t-30 -> t) dépasse la moyenne des rendements 30 j des AUTRES cryptos mesurables ; 0 (panier d'altcoins) sinon.
    Moins de 10 autres cryptos mesurables : 1 (BTC)."""
    c = p["c"]
    ret = c / c.shift(30) - 1
    alts = ret.drop(columns="BTC")
    n = alts.notna().sum(axis=1)
    return ((ret["BTC"] > alts.mean(axis=1)) | (n < 10)).astype(float)


DOMROT = Idea("DOMROT-01", "Rotation BTC <-> altcoins selon la force relative à 30 jours",
              "Si BTC a battu le panier équipondéré des autres cryptos sur 30 jours, détenir BTC la semaine suivante ; sinon détenir le panier d'altcoins.",
              "Cycles de « saison des altcoins » : le capital se déplace par vagues et la force relative persiste (sous-réaction de la rotation). Aucun mécanisme prouvé.",
              "Clôtures quotidiennes Binance de 30 cryptos : BTC contre la moyenne des autres.",
              "Signal à la clôture t : rendement 30 j de BTC > moyenne des rendements 30 j des autres cryptos mesurables ? alors 100 % BTC, sinon 100 % panier équipondéré des autres (rééquilibré chaque jour, sans frais) ; "
              "décidé tous les 7 jours, appliqué au rendement du lendemain ; frais 10 pb par unité achetée et par unité vendue ; une seule fenêtre (30). "
              "Référence : 50 % BTC / 50 % panier. Critères : Sharpe >= référence + 0,2 ; net > 0 ; p <= 0,05 / 6 contre le signal décalé dans le temps ; >= 300 jours.",
              build_domrot, rebal=7, cost_bps=10.0, kind="switch",
              caveats="Biais de survie : le panier d'altcoins ne contient que des cryptos encore actives et appartient à une période où elles sont apparues une à une (14 cryptos mesurables mi-2019) : il est FORTEMENT flatté, donc un résultat favorable aux altcoins serait suspect. "
                      "Le rééquilibrage quotidien du panier n'a pas de frais (comme la référence). Peu d'épisodes indépendants (~3 cycles).")


def run_domrot(n_null: int = 400) -> str:
    from . import signal_lab as sl
    panel = sl.load_panel()
    row = dict(idea=DOMROT, conception=sl.run_stage(DOMROT, panel, "conception", batch_size=LOT2_SIZE, n_null=n_null))
    if row["conception"]["verdict"] == "PASSE":
        row["final"] = sl.run_stage(DOMROT, panel, "final", n_null=n_null)
    return report_overlay([row], sl.read_ledger())


BABWIDE_N = 60


def build_babwide(p):
    """Score = - bêta 90 j contre BTC (comme BAB-01), seulement pour les 60 cryptos de plus fort volume en dollars moyen sur les 30 derniers jours (connu à la clôture t) ; BTC exclu."""
    r = p["c"].pct_change()
    m = r["BTC"]
    beta = r.rolling(90).cov(m).div(m.rolling(90).var(), axis=0).drop(columns="BTC")
    vol = p["qv"].rolling(30).mean().drop(columns="BTC")
    rank = vol.rank(axis=1, ascending=False)
    return (-beta).where(rank <= BABWIDE_N).reindex(columns=p["c"].columns)


BABWIDE = Idea("BABWIDE-01", "Réplication de BAB-01 sur l'univers large sans biais de survie",
               "L'effet BAB-01 (bêta faible long / bêta fort court, neutre en bêta) tient aussi sur les cryptos liquides de Binance, y compris celles disparues ou suspendues.",
               "Identique à BAB-01 ; on retire le biais de survie et on élargit le panier (30 -> jusqu'à 60 par date). Vérification, pas un test indépendant : mêmes périodes, les 30 cryptos de BAB-01 sont comprises.",
               "Bougies journalières de 725 paires USDT de Binance (suspendues comprises) ; univers à chaque date = les 60 de plus fort volume en dollars moyen 30 j.",
               "Règle de BAB-01 appliquée à cet univers : bêta 90 j contre BTC, long 20 % faibles / short 20 % forts, pondération neutre en bêta, 7 jours, 10 pb ; BTC exclu. Sensibilité 30 pb déclarée au rapport (sans changer le verdict). "
               "Conception 2020-10..2023-12, examen final 2024-01.. ; p <= 0,05 / 6.",
               build_babwide, rebal=7, quantile=0.2, cost_bps=10.0, scheme="beta",
               caveats="Une crypto qui cesse de coter garde un poids jusqu'au prochain rééquilibrage mais son rendement n'est plus observé (0) : la perte de la dernière cotation à la suspension n'est pas comptée (favorable à une jambe longue qui disparaît, défavorable à une jambe courte qui disparaît). "
                       "Vendre à découvert des cryptos moyennement liquides n'est souvent pas possible ou coûte un emprunt élevé : non inclus.")


def run_babwide(n_null: int = 1000) -> str:
    from . import signal_lab as sl, listing_lab as ll
    panel = ll.wide_panel()
    row = dict(idea=BABWIDE, conception=sl.run_stage(BABWIDE, panel, "conception", batch_size=LOT2_SIZE, n_null=n_null))
    if row["conception"]["verdict"] == "PASSE":
        row["final"] = sl.run_stage(BABWIDE, panel, "final", n_null=n_null)
    text = report([row], LOT2_SIZE, sl.read_ledger())
    # --- informations complémentaires (ne changent pas le verdict)
    S = BABWIDE.build(panel).reindex(panel["c"].index)
    R = panel["c"].pct_change()
    S30 = build_bab(sl.load_panel()).reindex(panel["c"].index)
    R30 = sl.load_panel()["c"].pct_change().reindex(panel["c"].index)
    L = ["", "## Informations complémentaires (après le verdict ; ne le changent pas)", "",
         f"- Taille moyenne de l'univers classé : {S.notna().sum(axis=1).loc['2020-10-01':].mean():.0f} cryptos ; cryptos distinctes ayant été classées : {int((S.notna().sum() > 0).sum())}.", "",
         "| Période | Sharpe 10 pb | Sharpe 30 pb | Rendement 10 pb | Corrélation avec BAB-01 (30 cryptos) |", "|---|---|---|---|---|"]
    for name, a, b in (("Conception", "2020-10-01", "2023-12-31"), ("Examen final", "2024-01-01", None)):
        r10 = sl.portfolio(S, R, 7, 0.2, 10.0, a, b, -S)
        r30 = sl.portfolio(S, R, 7, 0.2, 30.0, a, b, -S)
        rb = sl.portfolio(S30, R30, 7, 0.2, 10.0, a, b, -S30)
        L.append(f"| {name} | {sl.stats(r10)['sharpe']:.2f} | {sl.stats(r30)['sharpe']:.2f} | {sl.stats(r10)['net_return']:+.0%} | {r10.corr(rb):.2f} |")
    return text + "\n" + "\n".join(L)


# --------------------------------------------------------------------------- lot 3 (cartes : signals/cartes_lot3.md)
def build_high90(p):
    """Score = clôture t / plus haut des clôtures des 90 derniers jours (t inclus), <= 1. Proche du plus haut = acheter."""
    return p["c"] / p["c"].rolling(90).max()


def build_volrev(p):
    """Choc de volume = log(volume en dollars moyen 7 j / moyen 90 j). Score = -(rendement 7 j) si choc > 0 (mouvement à fort volume : il s'inverse) ; +(rendement 7 j) sinon (faible volume : il se prolonge)."""
    ret7 = p["c"] / p["c"].shift(7) - 1
    shock = np.log(p["qv"].rolling(7).mean() / p["qv"].rolling(90).mean())
    return (-ret7).where(shock > 0, ret7).where(ret7.notna() & shock.notna())


LOT3_IDEAS = [
    Idea("HIGH90-01", "Proximité du plus haut sur 90 jours", "Les cryptos proches de leur plus haut des 90 derniers jours continuent à surperformer ; celles loin de leur plus haut sous-performent.",
         "Ancrage sur le plus haut récent : les investisseurs sous-réagissent aux bonnes nouvelles quand le prix approche un repère (George & Hwang 2004, actions, de mémoire).", "Clôtures quotidiennes Binance (30 cryptos)",
         "Score = clôture / plus haut des clôtures sur 90 jours ; long 20 % les plus hauts, short 20 % les plus bas ; neutre en dollars ; 7 jours ; frais 10 pb ; une seule fenêtre.", build_high90,
         caveats="Très corrélé à XMOM-01 (refusée à l'examen final). Biais de survie qui flatte les cryptos proches de leurs plus hauts. Neutre en dollars, pas en bêta."),
    Idea("VOLREV-01", "Inversion de 7 jours conditionnée au volume", "Les mouvements de 7 jours à volume inhabituellement élevé s'inversent ; ceux à volume faible se prolongent.",
         "Un mouvement à fort volume vient de demande de liquidité que les teneurs de marché absorbent puis revendent ; à faible volume c'est de l'information qui se diffuse (Llorente, Michaely, Saar, Wang 2002, actions, de mémoire).", "Clôtures et volumes en dollars quotidiens Binance (30 cryptos)",
         "Choc = log(volume 7 j / volume 90 j) ; score = -(rendement 7 j) si choc > 0, sinon +(rendement 7 j) ; 20 %/20 % ; neutre en dollars ; 7 jours ; frais 10 pb ; une seule paire de fenêtres (7 / 90).", build_volrev,
         caveats="REV7-01 (non conditionnée) et VOLSHOCK-01 (volume seul) ont été refusées. Neutre en dollars, pas en bêta."),
]


def run_lot3a(n_null: int = 1000) -> str:
    from . import signal_lab as sl
    panel = sl.load_panel()
    rows = []
    for idea in LOT3_IDEAS:
        row = dict(idea=idea, conception=sl.run_stage(idea, panel, "conception", batch_size=LOT2_SIZE, n_null=n_null))
        if row["conception"]["verdict"] == "PASSE":
            row["final"] = sl.run_stage(idea, panel, "final", batch_size=1, n_null=n_null)
        rows.append(row)
    return report(rows, LOT2_SIZE, sl.read_ledger())


def beta90(p):
    """Bêta 90 j de chaque crypto contre BTC (pente de la régression des rendements quotidiens), fenêtre pleine ; BTC exclu."""
    r = p["c"].pct_change()
    m = r["BTC"]
    return r.rolling(90).cov(m).div(m.rolling(90).var(), axis=0).drop(columns="BTC").reindex(columns=p["c"].columns)


def build_ivol(p):
    """Score = - écart-type du rendement idiosyncratique sur 90 jours = racine(max(0, variance - bêta^2 x variance de BTC)). Faible risque propre = acheter. BTC exclu."""
    r = p["c"].pct_change()
    m = r["BTC"]
    b = beta90(p)
    var = r.rolling(90).var()
    idio = (var - b ** 2 * m.rolling(90).var().to_numpy()[:, None]).clip(lower=0) ** 0.5
    return -idio.where(b.notna())


def build_resmom(p):
    """Score = somme sur 28 jours de (rendement quotidien - bêta 90 j x rendement de BTC). Fort rendement propre = acheter. BTC exclu."""
    r = p["c"].pct_change()
    b = beta90(p)
    res = r.sub(b.mul(r["BTC"], axis=0))
    return res.rolling(28).sum().where(b.notna())


LOT3B_IDEAS = [
    Idea("IVOL-01", "Faible volatilité idiosyncratique, neutre en bêta", "Les cryptos dont le risque PROPRE (hors marché BTC) est faible rapportent plus que celles dont le risque propre est fort.",
         "Préférence pour la loterie et contraintes de levier : les actifs à risque propre élevé sont surpayés (Ang, Hodrick, Xing, Zhang 2006, actions, de mémoire). Distinct de LOWVOL-01 (refusée) : risque de marché retiré et bêta neutralisé.",
         "Clôtures quotidiennes Binance (30 cryptos), BTC en référence et exclu du classement",
         "Risque propre 90 j = racine(variance - bêta^2 x variance de BTC) ; score = -risque propre ; 20 % les plus faibles en long, 20 % les plus forts en short ; pondération neutre en bêta (bêta 90 j) comme BAB-01 ; 7 jours ; frais 10 pb ; une seule fenêtre.",
         build_ivol, rebal=7, quantile=0.2, cost_bps=10.0, scheme="beta", beta_fn=beta90,
         caveats="Proche de BAB-01 : à mesurer (corrélation). Biais de survie, comme BAB-01 : BABWIDE-01 a montré qu'il peut être fort sur ce type de panier."),
    Idea("RESMOM-01", "Momentum résiduel à 28 jours, neutre en bêta", "Les cryptos dont le rendement PROPRE des 28 derniers jours (retiré du bêta x rendement de BTC) est le plus fort continuent à surperformer la semaine suivante.",
         "Le momentum brut contient surtout un pari sur le marché ; le résiduel isole la sous-réaction à l'information propre à la crypto (Blitz, Huij, Martens 2011, actions, de mémoire).",
         "Clôtures quotidiennes Binance (30 cryptos), BTC en référence et exclu du classement",
         "Rendement résiduel 28 j = somme des (rendement - bêta 90 j x rendement de BTC) ; score = ce rendement ; 20 % les plus forts en long, 20 % les plus faibles en short ; pondération neutre en bêta ; 7 jours ; frais 10 pb ; une seule fenêtre (28).",
         build_resmom, rebal=7, quantile=0.2, cost_bps=10.0, scheme="beta", beta_fn=beta90,
         caveats="XMOM-01 et HIGH90-01 (momentum brut) ont échoué à l'examen final : la version résiduelle est moins exposée au marché mais subit la même concurrence. Biais de survie."),
]


def run_lot3b(n_null: int = 1000) -> str:
    from . import signal_lab as sl
    panel = sl.load_panel()
    rows = []
    for idea in LOT3B_IDEAS:
        row = dict(idea=idea, conception=sl.run_stage(idea, panel, "conception", batch_size=LOT2_SIZE, n_null=n_null))
        if row["conception"]["verdict"] == "PASSE":
            row["final"] = sl.run_stage(idea, panel, "final", batch_size=1, n_null=n_null)
        rows.append(row)
    text = report(rows, LOT2_SIZE, sl.read_ledger())
    R = panel["c"].pct_change()
    S0 = build_bab(panel).reindex(panel["c"].index)
    rb = sl.portfolio(S0, R, 7, 0.2, 10.0, "2020-10-01", None, -S0)
    L = ["", "## Corrélation des rendements avec BAB-01 (descriptif, après les verdicts)", "", "| Idée | Corrélation (2020-10 → aujourd'hui) |", "|---|---|"]
    for idea in LOT3B_IDEAS:
        S = idea.build(panel).reindex(panel["c"].index)
        r = sl.portfolio(S, R, 7, 0.2, 10.0, "2020-10-01", None, idea.beta_fn(panel).reindex(index=S.index, columns=S.columns))
        L.append(f"| {idea.id} | {r.corr(rb):.2f} |")
    return text + "\n" + "\n".join(L)


def gate_snipe(panel, S, W, B, r_u):
    """Trois conditions alignées, toutes lues à la clôture de la date de rééquilibrage (jamais le futur) :
    vent = écart de bêta moyen (jambe courte - jambe longue) > sa médiane des 52 rééquilibrages précédents (>= 26 requis) ;
    soleil = volatilité 30 j de BTC < sa médiane des 365 jours précédents (>= 180 requis) ;
    direction = rendement cumulé des 28 derniers jours de la stratégie fantôme sans filtre > 0."""
    dates = S.index
    bl, bs = B.where(W > 0).mean(axis=1), B.where(W < 0).mean(axis=1)
    spread = bs - bl
    wind = spread > spread.rolling(52, min_periods=26).median().shift(1)
    vol30 = panel["c"]["BTC"].pct_change().rolling(30).std()
    sun = (vol30 < vol30.rolling(365, min_periods=180).median().shift(1)).reindex(dates)
    mom = r_u.rolling(28).sum().reindex(dates) > 0
    return wind & sun & mom


BABSNIPE = Idea("BABSNIPE-01", "BAB-01 « tireur d'élite » : vent, soleil, direction alignés",
                "BAB-01 rapporte surtout quand l'écart de bêta est grand, que BTC est calme et que la stratégie fonctionne ; en attendant l'alignement on évite les semaines dangereuses ou sans substance.",
                "Effet BAB proportionnel à l'écart de bêta (Frazzini & Pedersen 2014, de mémoire) ; jambe courte exposée aux rebonds en panique ; l'anomalie vit par vagues. Aucun mécanisme prouvé pour la combinaison.",
                "Clôtures quotidiennes Binance de 30 cryptos (comme BAB-01).",
                "Voir signals/carte_babsnipe.md : poids de BAB-01 appliqués seulement si vent ET soleil ET direction sont vrais ; sinon à plat ; frais 10 pb sur chaque variation ; >= 25 semaines actives ; "
                "Sharpe >= 0,5 et >= celui de BAB-01 sans filtre + 0,2 ; p <= 0,05 contre le même nombre de semaines actives tirées au hasard.",
                build_bab, rebal=7, quantile=0.2, cost_bps=10.0, kind="gate", scheme="beta", gate_fn=gate_snipe,
                caveats="Données de BAB-01 déjà vues : ce n'est pas un examen vierge ; un succès ne vaut qu'une autorisation de suivi futur. Peu de semaines actives. Mêmes biais que BAB-01 (survie, emprunt non inclus).")


def run_babsnipe(n_null: int = 1000) -> str:
    from . import signal_lab as sl, listing_lab as ll
    panel = sl.load_panel()
    row = {"conception": sl.run_stage(BABSNIPE, panel, "conception", n_null=n_null)}
    if row["conception"]["verdict"] == "PASSE":
        row["final"] = sl.run_stage(BABSNIPE, panel, "final", n_null=n_null)
    i = BABSNIPE
    L = ["# BABSNIPE-01 : BAB-01 en « tireur d'élite »", "", f"- Hypothèse : {i.hypothesis}", f"- Règle : {i.rule}", f"- Limites : {i.caveats}", "",
         "| Étape | Semaines actives / total | Tireur : Sharpe | rendement | pire baisse | BAB-01 sans filtre : Sharpe | rendement | pire baisse | Hasard (Sharpe moyen) | p | Verdict |", "|---|---|---|---|---|---|---|---|---|---|---|"]
    for name, k in (("Conception 2020-10 → 2023-12", "conception"), ("Examen final 2024 →", "final")):
        c = row.get(k)
        if c is None:
            L.append(f"| {name} | — | — | — | — | — | — | — | — | — | non lancé |")
            continue
        L.append(f"| {name} | {c['n_trades']} / {c['n_weeks']} | {c['sharpe']:.2f} | {c['net_return']:+.0%} | {c['max_dd']:.0%} | {c['u_sharpe']:.2f} | {c['u_return']:+.0%} | {c['u_dd']:.0%} | {c['null_mean']:.2f} | {c['p_value']:.3f} | **{c['verdict']}** |")
    # contrôle complémentaire sur l'univers large (descriptif, rien n'est inscrit au registre)
    wide = ll.wide_panel()
    W_idea = Idea("BABSNIPE-WIDE", "t", "h", "m", "d", "r", build_babwide, rebal=7, quantile=0.2, cost_bps=10.0, kind="gate", scheme="beta", gate_fn=gate_snipe)
    L += ["", "## Contrôle complémentaire : même règle sur l'univers large sans biais de survie (descriptif, non inscrit au registre)", "",
          "| Période | Semaines actives / total | Tireur : Sharpe | rendement | BABWIDE sans filtre : Sharpe | rendement |", "|---|---|---|---|---|---|"]
    import copy
    for name, per in (("2020-10 → 2023-12", "conception"), ("2024 → aujourd'hui", "final")):
        c = sl.run_gate_stage(W_idea, wide, per, n_null=200, record=False)
        L.append(f"| {name} | {c['n_trades']} / {c['n_weeks']} | {c['sharpe']:.2f} | {c['net_return']:+.0%} | {c['u_sharpe']:.2f} | {c['u_return']:+.0%} |")
    L += ["", f"Registre : {len(sl.read_ledger())} lignes dans `signals/ledger.csv`.", "", "Ceci n'est pas un conseil financier."]
    return "\n".join(L)
