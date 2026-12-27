"""python3 run_regime.py conception|final : REGIME-01 (carte gelée signals/carte_regime.md)."""
import sys
from tradinglab import signal_lab as sl, regime_lab
stage = sys.argv[1]
res = regime_lab.record(stage, sl.load_panel())
print(regime_lab.show(res))
