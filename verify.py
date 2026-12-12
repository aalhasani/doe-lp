"""Quick reproducibility check (a few minutes): reruns the deterministic parts (E1, E4 and three
Netlib instances) and one short noisy-objective setting, and compares them with the values reported
in the manuscript. Prints PASS/FAIL per check."""
import json, os, sys
import numpy as np
from scipy.optimize import linprog
import doelp, problems as pr, netlib

ok = True


def check(name, got, want, tol=1e-6):
    global ok
    good = abs(float(got) - float(want)) <= tol * max(1.0, abs(float(want)))
    ok &= good
    print(f"{'PASS' if good else 'FAIL'}  {name}: got {float(got):.6g}, paper {float(want):.6g}")


def flag(name, cond):
    global ok
    ok &= bool(cond)
    print(f"{'PASS' if cond else 'FAIL'}  {name}")


# E1: optima, exact unboundedness, Proposition 1 on the test instances
for name, z in {"P1": 21, "P2": -437.6470588, "P3": -3.4, "P4": 18, "P5": 10, "P7": 0.99648, "P8": 101625}.items():
    p = pr.get([k for k in pr.P if k.startswith(name)][0])
    ev = doelp.evd_solve(p["c"], p["G"], p["h"], p["E"], p["e"])
    pa = []; cs = doelp.csa_solve(p["c"], p["G"], p["h"], p["E"], p["e"], path=pa)
    sx = doelp.simplex_tableau(p["c"], p["G"], p["h"], p["E"], p["e"])
    check(f"E1 {name} EVD optimum", ev["z"], z); check(f"E1 {name} CSA optimum", cs["z"], z)
    flag(f"E1 {name} CSA phase-II vertices = simplex vertices",
         len(pa) == len(sx["path"]) and all(np.allclose(a, b) for a, b in zip(pa, sx["path"])))
p = pr.get("P6 Unbounded (Ex. 3.5-3)")
flag("E1 P6 unbounded: EVD ray test, CSA ratio test, simplex",
     doelp.evd_solve(p["c"], p["G"], p["h"])["status"] == doelp.csa_solve(p["c"], p["G"], p["h"])["status"]
     == doelp.simplex_tableau(p["c"], p["G"], p["h"])["status"] == "unbounded")

# E4: worked example (first stage reproduces the original submission)
import runpy
runpy.run_path("e4.py", run_name="__main__")
e4 = json.load(open("results/e4.json"))
check("E4 R^2", round(e4["stage1"]["R2"], 3), 0.938, 0)
check("E4 lack-of-fit p", round(e4["anova"]["plof"], 2), 0.82, 0)
check("E4 true profit of fitted plan", round(e4["stage1"]["true_profit"]), 64045, 0)
check("E4 loss by Eq. (8), %", round(e4["stage1"]["loss_eq5"], 2), 0.57, 0)
flag("E4 plan not certified", not e4["stage1"]["certified"])
check("E4 smallest t-ratio", round(min(e4["stage1"]["lam_t"]), 2), 0.63, 0)

# Netlib: three instances against their published optima
D = os.environ.get("NETLIB", "../coin-or-tools/data-netlib/")
if os.path.isdir(D):
    for nm, f in {"afiro": -464.7531428571, "sc50b": -70.0, "blend": -30.812149846}.items():
        q = netlib.read_mps(os.path.join(D, nm + ".mps.gz"))
        cs = doelp.csa_solve(q["c"], q["G"], q["h"], q["E"], q["e"])
        check(f"Netlib {nm} CSA optimum", -cs["z"] + q["const_min"], f, 1e-6)
else:
    print("SKIP  Netlib (set NETLIB to the folder of the Data-Netlib MPS files)")

# E3: one short setting against the stored full run (same seed => identical numbers)
import e3
saved = {(r["problem"], r["kind"], r["sigma"], r["gamma"], r["B"]): r for r in json.load(open("results/e3.json"))}
args = [a for a in e3.settings() if a[0].startswith("P1") and a[1] == "linear" and a[2] == 0.10 and a[4] == 14][0]
r = e3.run_setting(args)
s = saved[(args[0], "linear", 0.10, 0.0, 14)]
for k in ("S1", "OC", "S2", "S3", "S4"):
    check(f"E3 P1 sigma=10% B=14 loss {k}", round(r["loss"][k], 6), round(s["loss"][k], 6), 1e-9)
print("\nALL CHECKS PASSED" if ok else "\nSOME CHECKS FAILED - send me the output")
sys.exit(0 if ok else 1)
