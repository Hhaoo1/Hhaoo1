#!/usr/bin/env python3
"""Lancer le laboratoire.

  python run_lab.py selftest                    # vérifie que le labo refuse le bruit et trouve un vrai avantage
  python run_lab.py research --csv prix.csv     # teste vos données
  python run_lab.py research --symbol SPY       # télécharge via yfinance (sur votre PC)
"""
import argparse
import sys

from tradinglab import data_agent
from tradinglab.master import Master


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("selftest")
    r = sub.add_parser("research")
    r.add_argument("--csv")
    r.add_argument("--symbol")
    r.add_argument("--start", default="2010-01-01")
    r.add_argument("--cost-bps", type=float, default=2.0, help="frais par côté, en points de base")
    r.add_argument("--null", type=int, default=40, help="nombre de tirages de hasard")
    a = ap.parse_args()

    if a.cmd == "selftest":
        for label, df in (("BRUIT PUR (doit être REFUSÉ)", data_agent.synthetic(2500, seed=7, edge=0.0)),
                          ("AVANTAGE PLANTÉ (doit être ACCEPTÉ)", data_agent.synthetic(2500, seed=7, edge=0.3))):
            v, rep = Master().research("SIMULATION", df)
            print(f"\n=== {label} ===\n{rep}\n")
        return 0

    if a.csv:
        df, sym = data_agent.load_csv(a.csv), a.csv
    elif a.symbol:
        df, sym = data_agent.download_yahoo(a.symbol, a.start), a.symbol
    else:
        ap.error("Donnez --csv ou --symbol")
    _, rep = Master(a.cost_bps, a.null).research(sym, df)
    print(rep)
    return 0


if __name__ == "__main__":
    sys.exit(main())
