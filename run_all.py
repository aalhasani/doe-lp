"""Rerun every experiment and redraw every figure (about 1.5 hours on two cores), then verify."""
import runpy
for s in ("e1.py", "e2.py", "e3.py", "e4.py", "e5.py", "fig_1.py", "fig_2.py", "fig_3.py", "verify.py"):
    print("=" * 20, s, flush=True)
    runpy.run_path(s, run_name="__main__")
