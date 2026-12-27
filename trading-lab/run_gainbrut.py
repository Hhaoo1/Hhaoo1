"""python3 run_gainbrut.py conception|final [LEAD-01|DBETA-01] : lot GAINBRUT (cartes gelées signals/carte_gainbrut.md)."""
import sys
from tradinglab import gross_lab as g, signal_lab as sl
stage = sys.argv[1]; which = sys.argv[2:] or ["DBETA-01", "LEAD-01"]
if "DBETA-01" in which:
    print(g.show("DBETA-01", *g.run_dbeta(sl.load_panel(), stage)))
if "LEAD-01" in which:
    print(g.show("LEAD-01", *g.run_lead(stage)))
