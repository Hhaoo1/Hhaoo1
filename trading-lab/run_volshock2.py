"""python3 run_volshock2.py conception|final : VOLSHOCK-02 (carte gelée signals/carte_volshock2.md)."""
import sys
from tradinglab import signal_lab as sl, volshock2
print(volshock2.show(volshock2.record(sys.argv[1], sl.load_panel())))
