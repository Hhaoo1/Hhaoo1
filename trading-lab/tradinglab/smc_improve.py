"""AMÉLIORER la stratégie « liquidity sweep » SANS tricher : concevoir sur des données ANTÉRIEURES, examen final unique sur les données déjà vues.

POURQUOI CE PROTOCOLE : les deux ans 2024-12 -> 2026-12 ont déjà été regardés avec la version d'origine (résultat : refusée, -21 %). Ajuster la stratégie en les regardant
rendrait un test sur ces mêmes données sans valeur. Donc :
  1. CONCEPTION   : janvier 2022 -> novembre 2024 (jamais regardé). 60 % pour choisir une variante, 40 % pour la vérifier (comme le juge habituel).
  2. EXAMEN FINAL : décembre 2024 -> aujourd'hui, UNE seule fois, avec la variante choisie à l'étape 1. Aucun retour en arrière ensuite.
  3. FUTUR        : seule une variante qui passe 1 ET 2 entre dans le suivi quotidien en argent fictif.

CE QUI EST MODIFIÉ (déclaré ici, avant tout résultat) : 12 variantes = 3 x 2 x 2, toutes motivées par le diagnostic de la version d'origine
(avant frais : -0,06 R par trade ; frais et glissement : -0,29 R par trade parce que le stop moyen ne fait que 0,41 % du prix) :
  - distance minimale du stop : 0,05 % (origine), 0,4 %, 0,7 %   -> les frais pèsent moins quand le stop est plus loin ;
  - ratio minimal risque/rendement : 2 (origine) ou 3            -> on ne garde que les setups à gros potentiel ;
  - fenêtre de la zone de liquidité : 48 (origine) ou 96 bougies M15 (12 h ou 24 h) -> des zones plus importantes.
Tout le reste est identique à smc_lab.py (frais, gestion du risque, limites, règles d'entrée et de sortie).
CHOIX : la variante au meilleur Sharpe sur les 60 % de conception parmi celles qui ont au moins 40 trades. Le hasard (bougies M5 mélangées) est refait en
RÉPÉTANT tout le choix, donc la correction du nombre de variantes est incluse dans la p-valeur.
CRITÈRES (conception-vérification PUIS examen final, chacun) : >= 50 trades, rendement net > 0, Sharpe >= 0,5, perte maximale <= 25 %, p <= 0,05.
"""
from __future__ import annotations

import itertools
from dataclasses import dataclass

import numpy as np
import pandas as pd

from . import smc_lab as sm

MIN_STOPS = (sm.MIN_STOP, 0.004, 0.007)
MIN_RRS = (2.0, 3.0)
ZONES = (48, 96)
VARIANTS = [dict(min_stop=a, min_rr=b, zone_bars=c) for a, b, c in itertools.product(MIN_STOPS, MIN_RRS, ZONES)]
MIN_TRADES_TRAIN = 40


def name(v: dict) -> str:
    return f"stop>={v['min_stop']:.2%} · R/R>={v['min_rr']:.0f} · zone {v['zone_bars']}"


def prepare_all(d: dict[str, pd.DataFrame]) -> dict:
    zb = tuple(sorted(set(ZONES)))
    return {c: (sm.prepare(m, zb), sm.prepare(sm.mirror(m), zb)) for c, m in d.items()}


def variant_stats(d, preps, v, start, cut, end):
    tr = sm.run_all(d, v, preps)
    a_tr, c_tr = sm.account(tr, start, cut)
    a_te, c_te = sm.account(tr, cut, end)
    s_tr = sm.stats(c_tr, a_tr) if len(a_tr) else dict(trades=0, rendement=0.0, sharpe=-9.0, pire_baisse=0.0, gagnants=0.0, r_moyen=0.0)
    s_te = sm.stats(c_te, a_te) if len(a_te) else dict(trades=0, rendement=0.0, sharpe=0.0, pire_baisse=0.0, gagnants=0.0, r_moyen=0.0)
    return s_tr, s_te, tr, a_te


def choose(d, preps, start, cut, end):
    """Renvoie (index de la variante choisie, tableau de toutes les variantes)."""
    rows = []
    for i, v in enumerate(VARIANTS):
        s_tr, s_te, tr, _ = variant_stats(d, preps, v, start, cut, end)
        gross = float(np.mean([x["r"] + sm.trade_cost_r(x) for x in tr])) if tr else 0.0
        rows.append(dict(i=i, variante=name(v), n_setups=len(tr), trades_appr=s_tr["trades"], sharpe_appr=s_tr["sharpe"], rend_appr=s_tr["rendement"],
                         trades_verif=s_te["trades"], sharpe_verif=s_te["sharpe"], rend_verif=s_te["rendement"], r_brut=gross))
    t = pd.DataFrame(rows)
    ok = t[t.trades_appr >= MIN_TRADES_TRAIN]
    best = int((ok if len(ok) else t).sort_values("sharpe_appr", ascending=False).iloc[0].i)
    return best, t


def verdict(s: dict, p: float) -> tuple[bool, list]:
    why, ok = [], True
    if s["trades"] < 50:
        ok = False; why.append(f"seulement {s['trades']} trades (< 50)")
    if s["rendement"] <= 0:
        ok = False; why.append(f"rendement net {s['rendement']:+.1%} <= 0")
    if s["sharpe"] < 0.5:
        ok = False; why.append(f"Sharpe {s['sharpe']:.2f} < 0,5")
    if s["pire_baisse"] < -0.25:
        ok = False; why.append(f"perte maximale {s['pire_baisse']:.0%} trop forte")
    if p > 0.05:
        ok = False; why.append(f"indiscernable du hasard (p = {p:.3f})")
    return ok, why or ["a passé tous les critères"]


@dataclass
class Result:
    table: pd.DataFrame
    chosen: dict
    design_stats: tuple
    design_p: float
    design_ok: bool
    design_why: list
    design_null_mean: float
    final_stats: dict
    final_p: float
    final_ok: bool
    final_why: list
    final_null_mean: float
    spans: tuple
    original_final: dict


def evaluate(design: dict, final: dict, n_null_design: int = 40, n_null_final: int = 80, seed: int = 29) -> Result:
    idx = next(iter(design.values())).index
    start, end = idx[0].normalize(), idx[-1].normalize()
    cut = idx[int(len(idx) * 0.6)].normalize()
    preps = prepare_all(design)
    best, table = choose(design, preps, start, cut, end)
    v = VARIANTS[best]
    _, s_te, _, _ = variant_stats(design, preps, v, start, cut, end)
    s_tr = (table.loc[best, "trades_appr"], table.loc[best, "sharpe_appr"], table.loc[best, "rend_appr"])
    null = []
    for b in range(n_null_design):                                        # on REFAIT le choix sur des bougies mélangées
        ds = sm.shuffle_bars(design, seed + b)
        pr = prepare_all(ds)
        bb, _ = choose(ds, pr, start, cut, end)
        null.append(variant_stats(ds, pr, VARIANTS[bb], start, cut, end)[1]["sharpe"])
    p_d = (1 + sum(x >= s_te["sharpe"] for x in null)) / (n_null_design + 1)
    ok_d, why_d = verdict(s_te, p_d)
    # --- examen final : une seule fois, variante figée
    fi = next(iter(final.values())).index
    f_start, f_end = fi[0].normalize(), fi[-1].normalize()
    fp = prepare_all(final)
    _, s_f, _, _ = variant_stats(final, fp, v, f_start, f_start, f_end)       # tout l'intervalle (cut = début : l'apprentissage est vide)
    # variant_stats renvoie (appr, verif) : on veut la période entière, donc la partie « verif »
    null_f = []
    for b in range(n_null_final):
        ds = sm.shuffle_bars(final, seed + 1000 + b)
        pr = prepare_all(ds)
        null_f.append(variant_stats(ds, pr, v, f_start, f_start, f_end)[1]["sharpe"])
    p_f = (1 + sum(x >= s_f["sharpe"] for x in null_f)) / (n_null_final + 1)
    ok_f, why_f = verdict(s_f, p_f)
    orig = variant_stats(final, fp, sm.DEFAULT_CFG, f_start, f_start, f_end)[1]
    return Result(table, v, (s_tr, s_te), p_d, ok_d, why_d, float(np.mean(null)), s_f, p_f, ok_f, why_f, float(np.mean(null_f)),
                  ((start, cut, end), (f_start, f_end)), orig)


def report(r: Result) -> str:
    f = lambda s: f"{s['trades']} trades · rendement {s['rendement']:+.1%} · Sharpe {s['sharpe']:.2f} · pire baisse {s['pire_baisse']:.1%} · gagnants {s['gagnants']:.0%} · R net moyen {s['r_moyen']:+.2f}"
    (a, c, e), (fa, fe) = r.spans
    keep = r.design_ok and r.final_ok
    L = ["# Améliorer la stratégie « liquidity sweep » : conception sur le passé, examen final unique", "",
         f"Conception : {a.date()} → {e.date()} (choix sur {a.date()} → {c.date()}, vérification sur {c.date()} → {e.date()}) · "
         f"Examen final (déjà regardé avec la version d'origine) : {fa.date()} → {fe.date()}, utilisé UNE fois.", "",
         f"## Verdict : {'✅ variante retenue pour le suivi futur' if keep else '❌ aucune amélioration retenue'}", "",
         f"- Variante choisie à l'apprentissage : **{name(r.chosen)}**",
         f"- Conception, période de vérification : {'✅' if r.design_ok else '❌'} {f(r.design_stats[1])} · hasard {r.design_null_mean:.2f} · p = {r.design_p:.3f} — " + " ; ".join(r.design_why),
         f"- **Examen final** : {'✅' if r.final_ok else '❌'} {f(r.final_stats)} · hasard {r.final_null_mean:.2f} · p = {r.final_p:.3f} — " + " ; ".join(r.final_why),
         f"- Pour comparaison, la version d'origine sur l'examen final : {f(r.original_final)}", "",
         "## Les 12 variantes (conception)", "",
         "| Variante | Setups | Trades appr. | Sharpe appr. | Rend. appr. | Trades vérif. | Sharpe vérif. | Rend. vérif. | R brut moyen |", "|---|---|---|---|---|---|---|---|---|"]
    for x in r.table.itertuples():
        mark = " ◀ choisie" if x.i == VARIANTS.index(r.chosen) else ""
        L.append(f"| {x.variante}{mark} | {x.n_setups} | {x.trades_appr} | {x.sharpe_appr:.2f} | {x.rend_appr:+.1%} | {x.trades_verif} | {x.sharpe_verif:.2f} | {x.rend_verif:+.1%} | {x.r_brut:+.3f} |")
    L += ["", "## Limites", "",
          "- Choisir parmi 12 variantes avec peu de trades est fragile : la p-valeur du hasard refait tout le choix pour en tenir compte.",
          "- L'examen final n'est pas parfaitement vierge : je savais que la version d'origine y perdait, et pourquoi (frais contre stop serré).",
          "- Les frais restent supposés, le prix est celui du comptant, le financement est ignoré. Aucune exécution démo/testnet.", "",
          "Ceci n'est pas un conseil financier."]
    return "\n".join(L)


def run(n_null_design: int = 40, n_null_final: int = 80) -> str:
    design = sm.download(start="2022-01-01", end_date="2024-12-01", tag="_design")
    final = sm.download()                                                 # 2024-12-01 -> (fichier en cache)
    assert next(iter(design.values())).index[-1] < next(iter(final.values())).index[0], "conception et examen final doivent être disjoints"
    return report(evaluate(design, final, n_null_design, n_null_final))
