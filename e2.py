"""E2: random LPs in three families (Section IV-B of the paper).

A  packing LPs  max c'x, Ax<=b, x>=0 with A>=0 (entries U(-0.2,1) set to 0 below 0.05, so all
   negative draws become 0), b>0, c>0: the origin is a nondegenerate vertex (Proposition 1 case).
B  general LPs: mixed-sign sparse A, mixed-sign b, max(1, n//5) equality rows, built around a random
   feasible point; the origin is usually infeasible, so stage I / phase I is needed.
C  degenerate packing LPs: family A plus n//2 + 1 rows that are averages of two existing rows, so
   every vertex where both parent rows are active is degenerate.
For each LP: CSA (two-stage, from the origin), Dantzig-rule tableau simplex, HiGHS as reference; the
vertex sequence of CSA stage II is compared with that of simplex phase II; EVD where
C(m+n, n-q) <= 30,000; for family A also CSA from the interior point s*1.  Output: results/e2.json.
"""
import json, time
from math import comb
import numpy as np
from scipy.optimize import linprog
import doelp

SEED = 20261110
SIZES = [2, 3, 4, 5, 6, 8, 10, 15, 20, 30, 40, 50]
R = 20
EVD_LIMIT = 30000


def gen_A(rng, n, m):
    A = rng.uniform(-0.2, 1.0, (m, n)); A[A < 0.05] = 0.0
    A[rng.integers(0, m, n), np.arange(n)] = rng.uniform(.2, 1, n)
    return A, rng.uniform(1, 10, m), rng.uniform(1, 10, n), None, None


def gen_B(rng, n, m):
    q = max(1, n // 5)
    A = rng.normal(0, 1, (m, n)) * (rng.random((m, n)) < 0.5)
    E = rng.normal(0, 1, (q, n)) * (rng.random((q, n)) < 0.6)
    for M in (A, E):                                   # no empty rows
        for i in np.where(~M.any(1))[0]:
            M[i, rng.integers(n)] = rng.normal()
    xf = rng.uniform(0, 5, n) * (rng.random(n) < 0.7)
    s = rng.uniform(0, 3, m) * (rng.random(m) < 0.8)
    b = A @ xf + s; e = E @ xf
    c = rng.normal(0, 1, n)
    return A, b, c, E, e


def gen_C(rng, n, m):
    A, b, c, _, _ = gen_A(rng, n, m)
    k = n // 2 + 1
    P = rng.choice(m, (k, 2))
    P = P[P[:, 0] != P[:, 1]]
    A2 = 0.5 * (A[P[:, 0]] + A[P[:, 1]]); b2 = 0.5 * (b[P[:, 0]] + b[P[:, 1]])
    return np.vstack([A, A2]), np.concatenate([b, b2]), c, None, None


def same_path(p, q, tol=1e-6):
    def dedup(s):
        out = []
        for x in s:
            if not out or np.max(np.abs(x - out[-1])) > tol * (1 + np.max(np.abs(x))):
                out.append(x)
        return out
    p, q = dedup(p), dedup(q)
    return len(p) == len(q) and all(np.allclose(a, b, atol=tol, rtol=tol) for a, b in zip(p, q))


def run_family(name, gen, rng):
    out = []
    for n in SIZES:
        for mfac in (1, 2):
            m = mfac * n
            rec = dict(family=name, n=n, m=m, ok_cen=0, stc=[], ok_csa=0, ok_sx=0, same=0, evd_done=0, ok_evd=0,
                       st1=[], st2=[], pv1=[], pv2=[], runs=[], sys=[], ndeg=[], stage_I=0,
                       t_csa=[], t_sx=[])
            k = 0
            while k < R:
                A, b, c, E, e = gen(rng, n, m)
                hi = linprog(-c, A_ub=A, b_ub=b, A_eq=E, b_eq=e, method="highs")
                if hi.status != 0:
                    continue
                zref = -hi.fun
                ok = lambda z: abs(z - zref) <= 1e-6 * max(1, abs(zref))
                pa = []
                t = time.perf_counter(); cs = doelp.csa_solve(c, A, b, E, e, path=pa); t1 = time.perf_counter() - t
                t = time.perf_counter(); sx = doelp.simplex_tableau(c, A, b, E, e); t2 = time.perf_counter() - t
                rec["ok_csa"] += int(cs["status"] == "optimal" and ok(cs["z"]))
                rec["ok_sx"] += int(sx["status"] == "optimal" and ok(sx["z"]))
                rec["stage_I"] += int(cs["stages1"] > 0 or sx["pivots1"] > 0)
                rec["st1"].append(cs["stages1"]); rec["st2"].append(cs["stages2"])
                rec["pv1"].append(sx["pivots1"]); rec["pv2"].append(sx["pivots2"])
                rec["same"] += int(same_path(pa, sx["path"]))
                rec["t_csa"].append(t1); rec["t_sx"].append(t2)
                if name == "A":                       # interior start x = s*1 (strictly feasible)
                    s0 = 0.5 * b.min() / np.maximum(A, 0).sum(1).max()
                    ci = doelp.csa_solve(c, A, b, x0=np.full(n, s0))
                    rec["stc"].append(ci["stages2"]); rec["ok_cen"] += int(ok(ci["z"]))
                q = 0 if E is None else len(E)
                nsys = comb(m + n, n - q)
                if nsys <= EVD_LIMIT:
                    ev = doelp.evd_solve(c, A, b, E, e)
                    rec["evd_done"] += 1
                    rec["ok_evd"] += int(ev["status"] == "optimal" and ok(ev["z"]))
                    rec["runs"].append(ev["runs"]); rec["sys"].append(ev["systems"] + ev["ray_systems"])
                    rec["ndeg"].append(ev["n_degenerate"])
                k += 1
            s = {}
            for kk, v in rec.items():
                if isinstance(v, list):
                    s[kk] = float(np.mean(v)) if v else None
                    if kk in ("st1", "st2", "pv1", "pv2") and v:
                        s[kk + "_max"] = int(max(v))
                else:
                    s[kk] = v
            s["st_eq_pv"] = int(sum((a + b2) == (c2 + d) for a, b2, c2, d in
                                    zip(rec["st1"], rec["st2"], rec["pv1"], rec["pv2"])))
            s["st2_eq_pv2"] = int(sum(a == b2 for a, b2 in zip(rec["st2"], rec["pv2"])))
            out.append(s)
            print({kk: (round(v, 3) if isinstance(v, float) else v) for kk, v in s.items()
                   if kk not in ("t_csa", "t_sx")}, flush=True)
    return out


if __name__ == "__main__":
    rng = np.random.default_rng(SEED)
    res = []
    for name, gen in (("A", gen_A), ("B", gen_B), ("C", gen_C)):
        res += run_family(name, gen, rng)
    json.dump(res, open("results/e2.json", "w"), indent=1)
