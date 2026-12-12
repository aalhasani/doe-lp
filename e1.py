"""E1: the nine test instances (Table II): EVD (with exact ray test), two-stage CSA, two-phase tableau
simplex and HiGHS. Output: results/e1.json."""
import json
import numpy as np
from scipy.optimize import linprog
import doelp, problems as pr

rows = []
for name in pr.P:
    p = pr.get(name)
    if name.startswith("P9"):
        ev = None                                   # 12 variables: enumeration not attempted
    else:
        ev = doelp.evd_solve(p["c"], p["G"], p["h"], p["E"], p["e"])
    pa = []
    cs = doelp.csa_solve(p["c"], p["G"], p["h"], p["E"], p["e"], path=pa)
    sx = doelp.simplex_tableau(p["c"], p["G"], p["h"], p["E"], p["e"])
    hi = linprog(-p["c"], A_ub=p["G"], b_ub=p["h"], A_eq=p["E"], b_eq=p["e"], method="highs")
    rep = lambda z: None if z is None else pr.report(p, z)
    r = dict(name=name, kind=p["kind"], n=len(p["c"]),
             highs=("unbounded" if hi.status == 3 else rep(-hi.fun)),
             csa_status=cs["status"], csa_z=rep(cs.get("z")), csa_x=np.round(cs["x"], 4).tolist(),
             csa_st1=cs["stages1"], csa_st2=cs["stages2"], csa_alt=cs["alt_optima"],
             sx_status=sx["status"], sx_z=rep(sx.get("z")), sx_p1=sx["pivots1"], sx_p2=sx["pivots2"],
             same_path=bool(len(pa) == len(sx["path"]) and all(np.allclose(a, b) for a, b in zip(pa, sx["path"]))))
    if ev is not None:
        r.update(evd_status=ev["status"], evd_z=rep(ev.get("z")), evd_x=np.round(ev["x"], 4).tolist(),
                 evd_runs=ev["runs"], evd_sys=ev["systems"], evd_raysys=ev["ray_systems"], evd_rays=len(ev["rays"]),
                 evd_alt=np.round(ev["alt"], 4).tolist(), evd_ndeg=ev["n_degenerate"],
                 evd_ray=(np.round(ev["ray"], 4).tolist() if "ray" in ev else None))
    rows.append(r); print(r, flush=True)
json.dump(rows, open("results/e1.json", "w"), indent=1)
