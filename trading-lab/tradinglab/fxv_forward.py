"""Suivi futur FXV-01 en argent fictif (règles gelées : signals/carte_fxv.md). Ajout seulement : forward/fxv/daily.csv ; l'univers est figé dans forward/fxv/universe.json."""
from __future__ import annotations
import json, time
from pathlib import Path
import pandas as pd
from . import fxv

BASE = Path("forward/fxv"); START = pd.Timestamp("2026-12-28")        # première décision : ouverture du 2026-12-28

def update() -> str:
    BASE.mkdir(parents=True, exist_ok=True)
    uf = BASE / "universe.json"
    if not uf.exists():
        uf.write_text(json.dumps({"fige_le": "2026-12-27", "coins": fxv.load()["coins"]}))
    coins = json.loads(uf.read_text())["coins"]
    s_ms = int((START - pd.Timedelta(days=9)).timestamp() * 1000)
    H, O, PH, PO = {}, {}, {}, {}
    for c in coins:
        for essai in range(4):
            try:
                H[c], O[c], PH[c], PO[c] = fxv.hl_funding(c, s_ms), fxv.okx_funding(c, s_ms), fxv.hl_open(c, s_ms), fxv.okx_open(c, s_ms); break
            except Exception:
                time.sleep(3 * (essai + 1))
    d = dict(coins=list(H), H=pd.DataFrame(H), O=pd.DataFrame(O), PH=pd.DataFrame(PH), PO=pd.DataFrame(PO))
    df, e, pos = fxv.simulate(d, start_day=START)
    f = BASE / "daily.csv"
    old = pd.read_csv(f, index_col=0, parse_dates=True) if f.exists() else pd.DataFrame(columns=df.columns)
    new = df[~df.index.isin(old.index)]
    if len(new):
        pd.concat([old, new]).to_csv(f) if not f.exists() else new.to_csv(f, mode="a", header=False)
    allr = pd.read_csv(f, index_col=0, parse_dates=True) if f.exists() else df
    L = ["# Suivi futur FXV-01 (argent fictif) : écart de financement Hyperliquid contre OKX", ""]
    if allr.empty:
        L.append(f"Début du suivi : {START.date()} · aucun jour complet enregistré pour l'instant.")
    else:
        s = fxv.stats(allr)
        L += [f"Début : {START.date()} · jours : {s['jours']}/120 · rendement net sur capital {s['net']:+.2%} · Sharpe {s['sharpe']:.2f} · pire baisse {s['dd']:.2%}",
              f"Financement {s['fund']:+.2%} · écart de prix {s['px']:+.2%} · frais {-s['cost']:.2%} · positions moyennes {s['n_moy']:.1f}", ""]
    L += ["Positions ouvertes à la dernière décision : " + (", ".join(f"{c} ({'vendre HL / acheter OKX' if dr > 0 else 'acheter HL / vendre OKX'})" for c, (dr, _) in pos.items()) or "aucune"), "",
          "Règle de jugement (gelée) : après 120 jours, rendement net > 0, Sharpe > 0,5, pire baisse ≥ -10 %, t > 1,65. Aucun verdict avant. Ceci n'est pas un conseil financier."]
    (BASE / "rapport.md").write_text("\n".join(L))
    return "\n".join(L)
