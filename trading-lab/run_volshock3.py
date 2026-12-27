"""python3 run_volshock3.py conception|final : VOLSHOCK-03 (carte gelée signals/carte_volshock3.md)."""
import sys
from tradinglab import signal_lab as sl, volshock3
print(volshock3.show(volshock3.record(sys.argv[1], sl.load_panel())))
