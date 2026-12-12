"""Fig. 3: noisy-objective study (needs results/e3.json; runs e3.py if missing)."""
from _run import ensure
ensure("e3.py", "results/e3.json")
import figs
figs.fig3()
