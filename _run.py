"""Helper for the one-script-per-table/figure wrappers: rerun an experiment unless its results
exist (pass --rerun to force)."""
import os, runpy, sys


def ensure(script, out):
    if "--rerun" in sys.argv or not os.path.exists(out):
        runpy.run_path(script, run_name="__main__")
