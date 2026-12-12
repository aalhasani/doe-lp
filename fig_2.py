"""Fig. 2: random LPs (needs results/e2.json; runs e2.py if missing)."""
from _run import ensure
ensure("e2.py", "results/e2.json")
import figs
figs.fig2()
