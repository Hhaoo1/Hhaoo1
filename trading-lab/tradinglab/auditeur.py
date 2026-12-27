"""Auditeur : compare ce que le BACKTEST laissait attendre à ce que la SIMULATION en direct a donné.
LECTURE SEULE. Référence figée sur des données antérieures au début du suivi (aucune fuite).
Descriptif : sur peu de jours, un écart ne prouve rien ; l'auditeur ne change aucune règle."""
from __future__ import annotations
import json, math, time
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
REF = ROOT / "controleur" / "backtest_ref.json"
LIVE_START = "2026-12-05"                 # début du suivi en direct : la référence s'arrête la veille
BOTS = {"TURTLE-02": "turtle2_bot", "BAB-01": "bab_bot", "PORTAGE": "carry_bot"}
START_CAPITAL = 200.0

def build_reference() -> dict:
    """À lancer UNE fois (réseau, plusieurs minutes). Écrit controleur/backtest_ref.json, ne l'écrase pas."""
    if REF.exists():
        raise SystemExit("référence déjà figée : ne pas la refaire")
    from . import combo
    D = pd.DataFrame(combo.streams()).dropna()
    D = D.loc[D.index < pd.Timestamp(LIVE_START)]
    ref = {"periode": [str(D.index[0].date()), str(D.index[-1].date())], "jours": int(len(D)),
           "construit": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "briques": {}}
    for k in D.columns:
        r = D[k]
        ref["briques"][k] = dict(moy=float(r.mean()), ecart=float(r.std()),
                                 annuel=float(r.mean() * 365), sharpe=float(r.mean() / r.std() * math.sqrt(365)),
                                 moy_365=float(r.tail(365).mean()), ecart_365=float(r.tail(365).std()))
    REF.write_text(json.dumps(ref, indent=1))
    return ref

def live_return(bot: str) -> tuple[float, float] | None:
    f = ROOT / "forward" / bot / "journal.csv"
    if not f.exists():
        return None
    df = pd.read_csv(f, usecols=["ts_ms", "valeur"])
    if len(df) < 2:
        return None
    days = (df["ts_ms"].iloc[-1] - df["ts_ms"].iloc[0]) / 8.64e7
    return float(df["valeur"].iloc[-1] / START_CAPITAL - 1), float(days)

def audit() -> list[tuple[str, str]]:
    if not REF.exists():
        return [("ATTENTION", "référence de backtest absente (python3 -c 'from tradinglab import auditeur; auditeur.build_reference()')")]
    ref = json.loads(REF.read_text())
    out = [("INFO", f"référence figée : {ref['periode'][0]} → {ref['periode'][1]} ({ref['jours']} j), antérieure au suivi")]
    for brique, bot in BOTS.items():
        b, lr = ref["briques"].get(brique), live_return(bot)
        if b is None or lr is None:
            out.append(("ATTENTION", f"{brique} : données insuffisantes")); continue
        ret, d = lr
        att = b["moy"] * d                              # rendement attendu sur d jours
        sd = b["ecart"] * math.sqrt(d)                  # incertitude de l'attendu (jours indépendants)
        z = (ret - att) / sd if sd > 0 else float("nan")
        minimal = 2 * sd                                # écart minimal détectable (~95 %)
        verdict = ("écart notable" if abs(z) > 2 else "compatible avec le backtest")
        lvl = "ATTENTION" if abs(z) > 2 else "OK"
        out.append((lvl, f"{brique} ({bot}, {d:.0f} j) : simulation {ret:+.2%} · attendu {att:+.2%} ± {sd:.2%} (1σ) · écart {z:+.1f}σ → {verdict}. "
                         f"Backtest : {b['annuel']:+.1%}/an, Sharpe {b['sharpe']:.2f}. Écart détectable au mieux ≈ {minimal:.2%} : peu de jours, aucune preuve."))
    out.append(("INFO", "limite : le capital engagé du bot peut différer de l'unité du backtest (marge, espèces non exécutées) ; un écart de taille n'est pas un défaut de stratégie. Pas de lecture avant 120 jours."))
    return out
