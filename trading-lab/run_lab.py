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


HL_PAIRS = [("ETH", "BTC"), ("SOL", "ETH"), ("DOGE", "LTC"), ("ARB", "OP")]   # fixées avant les résultats


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("selftest")
    sub.add_parser("carry", help="portage : comptant + perpétuel vendeur (financement)")
    sub.add_parser("intraday", help="que contient l'intérieur d'une bougie ?")
    sub.add_parser("intraday-ideas", help="heures gagnantes ? ajustement du risque par la volatilité horaire")
    rr = sub.add_parser("ratio", help="chaque crypto contre le BTC, de la grande à la petite bougie")
    rr.add_argument("--null", type=int, default=100)
    rr.add_argument("--cost-bps", type=float, default=10.0)
    fl = sub.add_parser("flow", help="flux d'ordres par bougie (delta acheteurs/vendeurs), footprint allégé")
    fl.add_argument("--null", type=int, default=120)
    fl.add_argument("--cost-bps", type=float, default=10.0)
    fp = sub.add_parser("footprint", help="enregistre les transactions Binance par bougie de 5 min et par niveau de prix (vrai footprint)")
    fp.add_argument("--max-minutes", type=float, default=120.0)
    rc = sub.add_parser("reverse-carry", help="portage inversé (perpétuel acheté + comptant vendu à découvert), simulation")
    rc.add_argument("--null", type=int, default=200)
    mr = sub.add_parser("mm-record", help="enregistre en direct carnet + transactions Hyperliquid (pour mesurer le market making)")
    mr.add_argument("--minutes", type=float, default=20.0)
    sub.add_parser("mm-report", help="mesure du market making sur les enregistrements (aucun ordre)")
    sm = sub.add_parser("smc", help="test de la stratégie liquidity sweep H1/M15/M5 sur BTC, ETH, SOL (200 USDT fictifs)")
    sm.add_argument("--null", type=int, default=100)
    si = sub.add_parser("smc-improve", help="améliorer la stratégie liquidity sweep : conception sur 2022-2024, examen final unique sur 2024-2026")
    si.add_argument("--null-design", type=int, default=40)
    si.add_argument("--null-final", type=int, default=80)
    sg = sub.add_parser("signals", help="procédure de nouvelles idées de signaux : lot d'idées déclarées, conception puis examen final")
    sg.add_argument("--null", type=int, default=200)
    sg.add_argument("--events", action="store_true", help="idées « événements » (LIQCASC-01...) au lieu du lot de classements")
    sg.add_argument("--overlay", action="store_true", help="idées « taille de position » (VOLMGMT-01...)")
    sg.add_argument("--season", action="store_true", help="idées de saisonnalité (SEASON-01 : lundi)")
    sg.add_argument("--listing", action="store_true", help="LIST-01 : dérive après cotation")
    sg.add_argument("--lot2", action="store_true", help="lot 2 : XMOM-01, REV7-01")
    sg.add_argument("--trend", action="store_true", help="TREND-01 (lot 2)")
    sg.add_argument("--breadth", action="store_true", help="BREADTH-01 (lot 2)")
    sg.add_argument("--bab", action="store_true", help="BAB-01 (lot 2)")
    sg.add_argument("--domrot", action="store_true", help="DOMROT-01 (lot 2)")
    sg.add_argument("--babwide", action="store_true", help="BABWIDE-01 (lot 3)")
    sg.add_argument("--lot3a", action="store_true", help="lot 3 : HIGH90-01, VOLREV-01")
    sg.add_argument("--lot3b", action="store_true", help="lot 3 : IVOL-01, RESMOM-01")
    sg.add_argument("--babsnipe", action="store_true", help="BABSNIPE-01 (BAB-01 en tireur d'élite)")
    tt = sub.add_parser("triangle", help="arbitrage triangulaire au comptant, mesure en direct")
    tt.add_argument("--minutes", type=float, default=3.0)
    ts_ = sub.add_parser("triangle-scan", help="chasse aux triangles sur toutes les paires d'une grande plateforme (mesure)")
    ts_.add_argument("--minutes", type=float, default=3.0)
    cb_ = sub.add_parser("carrybot", help="bot de portage, MODE TEST seulement (dry = aucun ordre ; testnet = démo, exige --confirm-testnet)")
    cb_.add_argument("--mode", choices=["dry", "testnet"], default="dry")
    cb_.add_argument("--capital", type=float, default=200.0)
    cb_.add_argument("--confirm-testnet", action="store_true")
    sub.add_parser("babbot", help="bot BAB-01 en SIMULATION seulement (exécute en papier les décisions gelées du suivi BAB-01 sur les perpétuels Hyperliquid)")
    sub.add_parser("trendbot", help="bot de suivi de tendance en SIMULATION seulement (démo, règle Turtle 55/20, risque 1 % par position)")
    sub.add_parser("portefeuille", help="suivi combiné en argent fictif des 3 bots (TURTLE-02, BAB-01, portage)")
    sub.add_parser("turtle2bot", help="bot TURTLE-02 en SIMULATION seulement (tendance composée : filtre SMA 200, arrêt suivi, frein de baisse)")
    sub.add_parser("decision", help="état des suivis par rapport à la règle de décision (lecture seule)")
    sub.add_parser("forward", help="SUIVI QUOTIDIEN en argent fictif + enregistrement des bougies (à lancer chaque jour)")
    cv_ = sub.add_parser("crossvenue", help="écart de prix Hyperliquid (perpétuel) contre Binance (comptant), mesure")
    cv_.add_argument("--minutes", type=float, default=4.0)
    sub.add_parser("candles", help="les figures de chandeliers prédisent-elles le lendemain ?")
    m = sub.add_parser("multi", help="stratégies multi-actifs sur ~20 ETF")
    m.add_argument("--csv", help="prix ajustés, une colonne par actif")
    m.add_argument("--start", default="2010-01-01")
    m.add_argument("--cost-bps", type=float, default=2.0)
    m.add_argument("--null", type=int, default=40)
    m.add_argument("--selftest", action="store_true")
    m.add_argument("--hyperliquid", action="store_true", help="prix + financement publics d'Hyperliquid (contrats perpétuels)")
    m.add_argument("--wide", action="store_true", help="avec --hyperliquid : les ~30 contrats les plus échangés (depuis 2024)")
    m.add_argument("--crypto", action="store_true", help="12 cryptos : frais 10 pb, financement 10 %/an, 365 j/an")
    r = sub.add_parser("research")
    r.add_argument("--csv")
    r.add_argument("--symbol")
    r.add_argument("--start", default="2010-01-01")
    r.add_argument("--cost-bps", type=float, default=2.0, help="frais par côté, en points de base")
    r.add_argument("--null", type=int, default=40, help="nombre de tirages de hasard")
    a = ap.parse_args()

    if a.cmd == "carry":
        from tradinglab import carry
        print(carry.run_study())
        return 0

    if a.cmd == "crossvenue":
        from tradinglab import crossvenue, forward
        print(crossvenue.run(forward.frozen_universe(), a.minutes))
        return 0

    if a.cmd == "carrybot":
        from tradinglab import carry_bot
        return carry_bot.run(a.mode, a.capital, a.confirm_testnet)
    if a.cmd == "babbot":
        from tradinglab import bab_bot
        return bab_bot.run()
    if a.cmd == "trendbot":
        from tradinglab import trend_bot
        return trend_bot.run()
    if a.cmd == "turtle2bot":
        from tradinglab import turtle2_bot
        return turtle2_bot.run()
    if a.cmd == "portefeuille":
        from tradinglab import combo_forward
        print(combo_forward.report())
        return 0
    if a.cmd == "decision":
        from tradinglab import decision
        print(decision.report())
        return 0
    if a.cmd == "forward":
        from tradinglab import forward
        print(forward.run())
        return 0

    if a.cmd == "triangle-scan":
        from tradinglab import triangle_scan
        print(triangle_scan.run(a.minutes))
        return 0

    if a.cmd == "triangle":
        from tradinglab import triangle
        print(triangle.run(a.minutes))
        return 0

    if a.cmd == "flow":
        from tradinglab import flow_lab
        print(flow_lab.run(a.null, a.cost_bps))
        return 0

    if a.cmd == "footprint":
        from tradinglab import footprint_rec
        print(footprint_rec.run(max_minutes=a.max_minutes))
        return 0

    if a.cmd == "reverse-carry":
        from tradinglab import reverse_carry
        print(reverse_carry.run(a.null))
        return 0

    if a.cmd == "mm-record":
        from tradinglab import mm_rec
        print(mm_rec.run(a.minutes))
        return 0

    if a.cmd == "mm-report":
        from tradinglab import mm_rec, mm_sim
        print(mm_sim.report(mm_rec.COINS))
        return 0

    if a.cmd == "smc":
        from tradinglab import smc_lab
        print(smc_lab.run(a.null))
        return 0

    if a.cmd == "smc-improve":
        from tradinglab import smc_improve
        print(smc_improve.run(a.null_design, a.null_final))
        return 0

    if a.cmd == "signals":
        from tradinglab import signal_ideas
        print(signal_ideas.run_babsnipe(max(a.null, 1000)) if a.babsnipe else signal_ideas.run_lot3b(max(a.null, 1000)) if a.lot3b else signal_ideas.run_lot3a(max(a.null, 1000)) if a.lot3a else signal_ideas.run_babwide(max(a.null, 1000)) if a.babwide else signal_ideas.run_domrot(max(a.null, 400)) if a.domrot else signal_ideas.run_bab(max(a.null, 1000)) if a.bab else signal_ideas.run_breadth(max(a.null, 400)) if a.breadth else signal_ideas.run_trend(max(a.null, 400)) if a.trend else signal_ideas.run_lot2(max(a.null, 1000)) if a.lot2 else signal_ideas.run_listing(max(a.null, 2000)) if a.listing else signal_ideas.run_season(max(a.null, 1000)) if a.season else signal_ideas.run_overlay(a.null) if a.overlay else signal_ideas.run_events(a.null) if a.events else signal_ideas.run(a.null))
        return 0

    if a.cmd == "ratio":
        from tradinglab import ratio_lab
        print(ratio_lab.run(a.null, a.cost_bps))
        return 0

    if a.cmd == "intraday-ideas":
        from tradinglab import intraday
        print(intraday.run_ideas())
        return 0

    if a.cmd == "intraday":
        from tradinglab import intraday
        print(intraday.run())
        return 0

    if a.cmd == "candles":
        import pandas as pd, yfinance as yf
        from tradinglab import candles
        sets = {}
        for t in ("SPY", "QQQ", "BTC-USD", "ETH-USD"):
            raw = yf.download(t, start="2010-01-01", auto_adjust=False, progress=False)
            if isinstance(raw.columns, pd.MultiIndex):
                raw.columns = raw.columns.get_level_values(0)
            sets[t] = data_agent._clean(raw).iloc[:-1]       # dernière bougie incomplète
        res, n = candles.run(sets)
        print(f"{n} tests ; significatifs avant correction : {(res.p < .05).sum()} ; après correction : {(res.p_corr < .05).sum()}")
        print(res.sort_values("p").round(3).head(10).to_string(index=False))
        return 0

    if a.cmd == "multi":
        from tradinglab import multi_asset as ma
        if a.selftest:
            for label, R in (("SIMULATION BRUIT PUR (doit être REFUSÉ)", ma.synthetic_universe(2500, 5)),
                             ("SIMULATION PAIRE PLANTÉE (doit être ACCEPTÉ)", ma.synthetic_universe(2500, 5, planted=True))):
                print(ma.report(label, R, ma.evaluate(R, a.cost_bps, a.null), a.cost_bps), "\n")
            return 0
        if a.hyperliquid:
            from tradinglab import hyperliquid_data as hl
            ma.configure(HL_PAIRS, 365)
            if a.wide:
                coins = hl.liquid_universe(70, "2024-01-01")
                R, F = hl.download(coins, first_funding_before="2024-01-01", log=lambda *_: None)
                default_cost = 10.0       # actifs moins liquides : glissement plus fort (hypothèse)
            else:
                R, F = hl.download()
                default_cost = 6.0
            cost = a.cost_bps if a.cost_bps != 2.0 else default_cost      # frais « taker » + glissement (à vérifier)
            v = ma.evaluate(R, cost, a.null, borrow_bps=0.0, F=F)   # le financement remplace le coût d'emprunt
            print(ma.report("Hyperliquid (contrats perpétuels)", R, v, cost, 0.0, F))
            return 0
        if a.crypto:
            ma.configure(ma.CRYPTO_PAIRS, 365)
            R = ma.download_returns(ma.CRYPTO_UNIVERSE, "2017-01-01", drop_last=True)
            cost, borrow = (a.cost_bps if a.cost_bps != 2.0 else 10.0), 1000.0
            print(ma.report("12 cryptos", R, ma.evaluate(R, cost, a.null, borrow_bps=borrow), cost, borrow))
            return 0
        R = ma.load_returns_csv(a.csv) if a.csv else ma.download_returns(start=a.start)
        print(ma.report("ETF réels", R, ma.evaluate(R, a.cost_bps, a.null), a.cost_bps))
        return 0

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
