"""Suivi combiné PORTEFEUILLE-01 en argent fictif : somme des journaux des 3 bots (TURTLE-02, BAB-01, portage), 200 $ chacun = un tiers chacun.
Aucun ordre, aucun nouveau code de trading : lecture seule des journaux existants."""
from __future__ import annotations
import pandas as pd

BOTS = {"TURTLE-02": "turtle2_bot", "BAB-01": "bab_bot", "Portage BTC+ETH": "carry_bot"}


def report(base: str = "forward") -> str:
    rows, last = {}, {}
    for name, d in BOTS.items():
        j = pd.read_csv(f"{base}/{d}/journal.csv")
        j["jour"] = pd.to_datetime(j["ts_ms"], unit="ms").dt.date
        rows[name] = j.groupby("jour")["valeur"].last()
        last[name] = j.iloc[-1]
    V = pd.DataFrame(rows).ffill()
    tot = V.sum(axis=1)
    start = 200.0 * len(BOTS)
    L = ["# PORTEFEUILLE-01 en argent fictif (1/3 TURTLE-02, 1/3 BAB-01, 1/3 portage BTC+ETH)", "",
         f"Départ 2026-12-05/07 · 600 $ fictifs · dernière valeur : {tot.iloc[-1]:.2f} $ ({(tot.iloc[-1]/start-1)*100:+.2f} %) · jours : {len(tot)}", "",
         "| Brique | Valeur | Variation vs 200 $ |", "|---|---|---|"]
    for n in BOTS:
        L.append(f"| {n} | {V[n].iloc[-1]:.2f} $ | {(V[n].iloc[-1]/200-1)*100:+.2f} % |")
    L += ["", "Un petit nombre de jours ne prouve rien (premier verdict possible : 2027-04-04). Aucune décision de capital réel avant signals/REGLE_DECISION.md. Ceci n'est pas un conseil financier."]
    return "\n".join(L)


if __name__ == "__main__":
    print(report())
