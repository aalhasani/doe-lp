"""E5: the twelve smallest Netlib LP instances (by rows x columns), read from the MPS files of
https://github.com/coin-or-tools/Data-Netlib (path given by the NETLIB environment variable).
For each: HiGHS (reference), the dense two-phase tableau simplex of doelp, and two-stage CSA started
at the origin, with a limit of 900 s per instance.  Output: results/e5.json."""
import json, os, time
import numpy as np
from scipy.optimize import linprog
import doelp, netlib

D = os.environ.get("NETLIB", "../coin-or-tools/data-netlib/")
NAMES = ["afiro", "kb2", "sc50a", "sc50b", "adlittle", "blend", "share2b", "sc105", "stocfor1",
         "forplan", "recipe", "scagr7"]
out = []
for nm in NAMES:
    p = netlib.read_mps(os.path.join(D, nm + ".mps.gz"))
    hi = linprog(-p["c"], A_ub=p["G"], b_ub=p["h"], A_eq=p["E"], b_eq=p["e"], method="highs")
    f = hi.fun + p["const_min"] if hi.status == 0 else None
    rel = lambda z: abs(z - f) / max(1.0, abs(f))
    t = time.perf_counter(); sx = doelp.simplex_tableau(p["c"], p["G"], p["h"], p["E"], p["e"]); ts = time.perf_counter() - t
    t = time.perf_counter(); cs = doelp.csa_solve(p["c"], p["G"], p["h"], p["E"], p["e"], max_stages=50000, max_seconds=900); tc = time.perf_counter() - t
    fs = -sx["z"] + p["const_min"] if "z" in sx else None
    fc = -cs["z"] + p["const_min"] if "z" in cs else None
    r = dict(name=nm, rows=p["rows"], cols=p["cols"], n=p["n"], m_ineq=len(p["h"]),
             m_eq=0 if p["E"] is None else len(p["e"]), highs=f,
             sx_status=sx["status"], sx_f=fs, sx_rel=None if fs is None else rel(fs), sx_p1=sx["pivots1"], sx_p2=sx["pivots2"], sx_t=ts,
             csa_status=cs["status"], csa_f=fc, csa_rel=None if fc is None else rel(fc), csa_s1=cs.get("stages1"), csa_s2=cs.get("stages2"), csa_t=tc)
    out.append(r)
    print({k: (round(v, 8) if isinstance(v, float) else v) for k, v in r.items()}, flush=True)
json.dump(out, open("results/e5.json", "w"), indent=1)
