"""E3: unknown objective coefficients learned from noisy runs (constraints known).

Part A  well-specified first-order response, homoscedastic normal noise: P1, P7, P8;
        sigma = 1, 5, 10, 20, 40 % of the true response range over the vertices; r = 1, 2, 4.
Part B  misspecified responses at r = 2: concave curvature (gamma = 5, 15, 30 % of the range,
        sigma = 5 %) and heteroscedastic noise (sd from 0.25 to 1.75 times sigma, sigma = 5, 10, 20 %).
Part C  P9 (n = 12) without full vertex enumeration: 2(n+1) sampled vertices; sigma = 5, 10 %;
        budgets 4(n+1), 8(n+1), 16(n+1).
Strategies (same total number of runs B):
  S1  pick-the-winner, equal allocation over the vertices and centroid
  OC  OCBA sequential allocation over the vertices (Chen et al., 2000)
  S2  vertices + centroid, first-order OLS fit, LP optimum of the fit
  S2+ as S2, but a pure-quadratic model when the lack-of-fit test rejects (Part B)
  S3  D-optimal subset of n+2 points, OLS fit, LP optimum of the fit
  S4  proposed: D-optimal first stage (half the runs), then pairs of runs at the current plan and
      the adjacent vertex along the least-certain edge; statistical KKT certificate
  S4h S4 with HC3 (heteroscedasticity-consistent) covariance in the certificate (Part B)
Output: results/e3.json (means with 95% Monte Carlo half-widths).
"""
import json, sys
import numpy as np
from multiprocessing import Pool
from scipy.optimize import linprog
import problems as pr, noisy as nz

SEED = 7
NAMES = ["P1 Reddy Mikks (Ex. 2.1-1)", "P7 Bank loan (Ex. 2.4-1)", "P8 Production (Ex. 2.4-2)"]
P9 = "P9 Production, 12 products (synthetic)"


def setup(name):
    p = pr.get(name); n = len(p["c"])
    if name == P9:
        reg = nz.Region(p["G"], p["h"], n, enumerate_vertices=False, n_sample=2 * (n + 1),
                        rng=np.random.default_rng(99))
        zmax = -linprog(-p["c"], A_ub=p["G"], b_ub=p["h"], method="highs").fun
        zmin = 0.0
    else:
        reg = nz.Region(p["G"], p["h"], n)
        zv = reg.V @ p["c"]; zmax, zmin = zv.max(), zv.min()
    idx = nz.dopt_subset(reg.cand, n + 2)
    return p, n, reg, zmax, zmin, idx


def decision_gap(reg, c):
    """Delta = z* minus the best adjacent vertex (decision-relevant scale of the noise)."""
    x = reg.lp_argmax(c)
    S, Ninv = reg.bases(x)[0]
    gaps = [c @ x - c @ v for u, t, v in reg.edges(x, S, Ninv) if v is not None and t > 1e-9]
    return float(min(gaps))


def run_setting(args):
    name, kind, sigma, gamma, B, sims, strategies, seed = args
    p, n, reg, zmax, zmin, idx = setup(name)
    R = zmax - zmin
    scale = np.maximum(reg.V.max(0), 1e-9)
    Qmax = ((reg.V / scale) ** 2).sum(1).max()
    tr = nz.Truth(p["c"], sigma * R, kind=kind, kappa=gamma * R / Qmax, scale=scale,
                  fmin=zmin, frange=R)
    xs, fs = nz.true_optimum(reg, tr)
    fv = tr.f(reg.V)
    Rf = fs - min(fv.min(), zmin)
    floor = 0.0 if kind != "curved" else float(100 * (fs - fv.max()) / Rf)   # best achievable at a vertex
    best_v = reg.V[int(np.argmax(fv))]
    rng = np.random.default_rng(seed)
    fns = dict(
        S1=lambda: nz.s1_pick(reg, tr, B, rng),
        OC=lambda: nz.s1_ocba(reg, tr, B, rng),
        S2=lambda: nz.s2_model(reg, tr, B, rng),
        **{"S2+": lambda: nz.s2_model(reg, tr, B, rng, second_order=True)},
        S3=lambda: nz.s3_dopt(reg, tr, B, rng, idx),
        S4=lambda: nz.s4_certified(reg, tr, B, rng, idx),
        S4h=lambda: nz.s4_certified(reg, tr, B, rng, idx, cov="hc3"))
    loss = {k: [] for k in strategies}
    keys = ("S2", "S4", "S4h")
    lof, cert_at = [], []
    cert, cert_ok, false_c = ({k: [] for k in keys} for _ in range(3))
    for _ in range(sims):
        for k in strategies:
            x, info = fns[k]()
            l = 100 * (fs - tr.f(x)[0]) / Rf
            loss[k].append(l)
            if k == "S2":
                lof.append(info["lof_p"] is not None and info["lof_p"] < 0.05)
            if k in cert:
                c_ = bool(info["cert"]); cert[k].append(c_)
                right = bool(np.allclose(x, best_v, atol=1e-6 * (1 + np.abs(best_v).max())))
                false_c[k].append(c_ and not right)
                if c_:
                    cert_ok[k].append(right)
                if k == "S4" and info.get("cert_at") is not None:
                    cert_at.append(info["cert_at"])
    mean = lambda v: float(np.mean(v)); hw = lambda v: float(1.96 * np.std(v, ddof=1) / np.sqrt(len(v)))
    out = dict(problem=name, kind=kind, sigma=sigma, gamma=gamma, B=B, sims=sims, n=n,
               vertices=len(reg.V), R=float(R), delta=decision_gap(reg, p["c"]),
               interior_opt=bool(not np.allclose(xs, best_v, atol=1e-4 * (1 + np.abs(xs).max()))),
               vertex_floor=floor,
               loss={k: mean(v) for k, v in loss.items()}, loss_hw={k: hw(v) for k, v in loss.items()},
               loss_p95={k: float(np.percentile(v, 95)) for k, v in loss.items()},
               hit={k: mean(np.array(v) < 1e-6 + floor) for k, v in loss.items()},
               lof_power=mean(lof) if lof else None,
               cert_rate={k: (mean(v) if v else None) for k, v in cert.items()},
               cert_precision={k: (mean(v) if v else None) for k, v in cert_ok.items()},
               cert_n={k: len(v) for k, v in cert_ok.items()},
               false_cert={k: (mean(v) if v else None) for k, v in false_c.items()},
               cert_runs=mean(cert_at) if cert_at else None)
    print(name[:3], kind, sigma, gamma, B, {k: round(v, 3) for k, v in out["loss"].items()},
          "cert", {k: (round(v, 3) if v is not None else None) for k, v in out["cert_rate"].items()},
          "prec", {k: (round(v, 3) if v is not None else None) for k, v in out["cert_precision"].items()},
          "lof", out["lof_power"], flush=True)
    return out


def settings(sims_a=2000, sims_b=2000, sims_c=500):
    S = []
    base = ["S1", "OC", "S2", "S3", "S4"]
    k = 0
    for name in NAMES:
        _, n, reg, *_ = setup(name)
        N0 = len(reg.cand)
        for r in (1, 2, 4):
            for s in (0.01, 0.05, 0.10, 0.20, 0.40):
                k += 1; S.append((name, "linear", s, 0.0, r * N0, sims_a, base, SEED * 1000 + k))
        for g in (0.05, 0.15, 0.30):
            k += 1; S.append((name, "curved", 0.05, g, 2 * N0, sims_b, base + ["S2+"], SEED * 1000 + k))
        for s in (0.05, 0.10, 0.20):
            k += 1; S.append((name, "hetero", s, 0.0, 2 * N0, sims_b, base + ["S4h"], SEED * 1000 + k))
    for s in (0.05, 0.10):
        for B in (52, 104, 208):
            k += 1; S.append((P9, "linear", s, 0.0, B, sims_c, base, SEED * 1000 + k))
    return S


if __name__ == "__main__":
    quick = "--quick" in sys.argv
    S = settings(200, 200, 50) if quick else settings()
    only = [a.split("=")[1] for a in sys.argv if a.startswith("--only=")]
    if only:                      # rerun a subset and merge it into the existing results
        S = [a for a in S if a[0].startswith(only[0])]
    S = sorted(S, key=lambda a: -a[4] * a[5] * (5 if a[0] == P9 else 1))  # longest first
    with Pool(2) as pool:
        res = pool.map(run_setting, S, chunksize=1)
    if only:
        old = [r for r in json.load(open("results/e3.json")) if not r["problem"].startswith(only[0])]
        res = old + res
    json.dump(res, open("results/e3.json", "w"), indent=1)
