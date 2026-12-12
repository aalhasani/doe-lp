"""Figures of the paper (PNG + PDF in results/). Each figure has its own script fig1.py ... fig3.py
that calls the matching function here; the experiments must have been run first (results/*.json)."""
import json
from math import comb
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from scipy.optimize import minimize
import doelp, problems as pr

B, O, A, P_, INK, INK2 = "#2a78d6", "#eb6834", "#1baf7a", "#8a5cc7", "#0b0b0b", "#52514e"
GR = "#9a9993"
plt.rcParams.update({"font.family": "serif", "font.size": 8, "axes.edgecolor": INK2, "axes.labelcolor": INK,
                     "xtick.color": INK2, "ytick.color": INK2, "axes.spines.top": False,
                     "axes.spines.right": False, "axes.grid": True, "grid.color": "#e4e3df",
                     "grid.linewidth": 0.6, "lines.linewidth": 1.4, "legend.frameon": False, "savefig.dpi": 600})


def save(fig, name):
    fig.savefig(f"results/{name}.png", bbox_inches="tight")
    fig.savefig(f"results/{name}.pdf", bbox_inches="tight")


def central_path(c, A_, b_, x0, mus):
    """Primal log-barrier central path: argmax c'x + mu * sum log(b - Ax), by damped Newton steps
    warm-started from the previous point (mu decreasing)."""
    pts, x = [], np.array(x0, float)
    for mu in mus:
        for _ in range(100):
            s = b_ - A_ @ x
            g = c - mu * A_.T @ (1 / s)
            H = mu * A_.T @ np.diag(1 / s ** 2) @ A_
            dx = np.linalg.solve(H, g)
            t = 1.0
            while np.any(b_ - A_ @ (x + t * dx) <= 0):
                t *= 0.5
            x = x + 0.9 * t * dx if t < 1 else x + dx
            if np.linalg.norm(dx) < 1e-12:
                break
        pts.append(x.copy())
    return np.array(pts)


def fig1():
    p = pr.get("P1 Reddy Mikks (Ex. 2.1-1)"); c = p["c"]
    ev = doelp.evd_solve(c, p["G"], p["h"]); V = ev["vertices"]
    ang = np.arctan2(V[:, 1] - V[:, 1].mean(), V[:, 0] - V[:, 0].mean()); P = V[np.argsort(ang)]
    A_, b_, _ = doelp.build_region(p["G"], p["h"], 2)
    fig, ax = plt.subplots(figsize=(3.5, 3.5))
    xx, yy = np.meshgrid(np.linspace(0, 4.5, 200), np.linspace(0, 3, 200))
    cs = ax.contour(xx, yy, 5 * xx + 4 * yy, levels=[5, 10, 15, 21], colors="#b9b8b2", linewidths=0.6, linestyles="--")
    ax.clabel(cs, fmt="z=%g", fontsize=6)
    ax.fill(P[:, 0], P[:, 1], color="#cde2fb", zorder=0)
    pv = []; doelp.csa_solve(c, p["G"], p["h"], path=pv); pv = np.array(pv)
    pc = []; doelp.csa_solve(c, p["G"], p["h"], x0=np.array([.5, .5]), path=pc); pc = np.array(pc)
    cp = central_path(c, A_, b_, [1.0, 0.5], np.logspace(2, -4, 80))
    ax.plot(cp[:, 0], cp[:, 1], ":", color=P_, lw=1.6, label="Interior-point central path ($\\mu\\to 0$)")
    ax.plot(pv[:, 0], pv[:, 1], "-o", color=B, ms=4, label="CSA from a vertex (= tableau simplex path)")
    ax.plot(pc[:, 0], pc[:, 1], "-s", color=O, ms=4, label="CSA from an interior point")
    ax.scatter(V[:, 0], V[:, 1], marker="D", s=22, facecolor="white", edgecolor=INK, zorder=5, label="Extreme-vertices design points")
    ax.scatter(*V.mean(0), marker="*", s=60, color=INK, zorder=5, label="Centroid (average of the vertices)")
    ax.annotate("Optimum (3, 1.5)\nz = 21", xy=(3, 1.5), xytext=(3.2, 2.25), fontsize=7, color=INK,
                arrowprops=dict(arrowstyle="-", color=INK2, lw=.6))
    ax.set_xlabel("$x_1$ (tons of exterior paint)"); ax.set_ylabel("$x_2$ (tons of interior paint)")
    ax.set_xlim(-0.12, 4.5); ax.set_ylim(-0.08, 3)
    ax.legend(fontsize=6, loc="upper center", bbox_to_anchor=(0.5, -0.17), ncol=1)
    save(fig, "fig1_reddy")
    return pv, pc, cp


def fig2():
    e2 = json.load(open("results/e2.json"))
    fig, axs = plt.subplots(1, 3, figsize=(7.16, 2.35))
    for ax, fam, title in [(axs[0], "A", "(a) Family A: packing LPs, $m=n$"),
                           (axs[1], "B", "(b) Family B: general LPs, $m=n$")]:
        d = [x for x in e2 if x["family"] == fam and x["m"] == x["n"]]
        n = np.array([x["n"] for x in d])
        if fam == "A":
            ax.plot(n, [x["pv2"] for x in d], "-o", color=B, ms=5, mfc="white", label="Tableau simplex pivots")
            ax.plot(n, [x["st2"] for x in d], "none", marker="x", color=INK, ms=5, label="CSA stages, vertex start")
            ax.plot(n, [x["stc"] for x in d], "-s", color=O, ms=3.5, label="CSA stages, interior start")
        else:
            ax.plot(n, [x["pv1"] + x["pv2"] for x in d], "-o", color=B, ms=5, mfc="white", label="Simplex pivots, phase I + II")
            ax.plot(n, [x["st1"] + x["st2"] for x in d], "none", marker="x", color=INK, ms=5, label="CSA stages, stage I + II")
            ax.plot(n, [x["pv1"] for x in d], "--", color=GR, lw=1, label="of which phase I")
        ax.set_xlabel("Decision variables $n$"); ax.set_title(title, fontsize=8, loc="left")
        ax.legend(fontsize=6)
    axs[0].set_ylabel("Mean steps to the optimum")
    ax = axs[2]
    nn = np.arange(2, 21)
    ax.semilogy(nn, [comb(2 * k, k) for k in nn], "-", color=A, label="EVD candidate systems $\\binom{2n}{n}$")
    d = [x for x in e2 if x["family"] == "A" and x["m"] == x["n"]]
    dd = [x for x in d if x["evd_done"]]
    ax.semilogy([x["n"] for x in dd], [x["runs"] for x in dd], "D", color=INK, ms=3.5, mfc="white", label="Feasible vertices run")
    d20 = [x for x in d if x["n"] <= 20]
    ax.semilogy([x["n"] for x in d20], [x["pv2"] + 1 for x in d20], "-o", color=B, ms=3.5, label="Simplex pivots + 1")
    ax.set_xlabel("Decision variables $n$ ($m=n$)"); ax.set_ylabel("Count (log scale)")
    ax.set_title("(c) Cost of the exhaustive EVD", fontsize=8, loc="left"); ax.legend(fontsize=6)
    fig.tight_layout(); save(fig, "fig2_scaling")


STRAT = [("S1", O, "s", "S1 pick-the-winner"), ("OC", GR, "v", "OCBA"),
         ("S2", B, "o", "S2 EVD + model"), ("S3", A, "^", "S3 D-optimal + model"),
         ("S4", P_, "D", "S4 certified sequential")]


def fig3():
    e3 = json.load(open("results/e3.json"))
    names = ["P1 Reddy Mikks (Ex. 2.1-1)", "P7 Bank loan (Ex. 2.4-1)", "P8 Production (Ex. 2.4-2)"]
    fig, axs = plt.subplots(1, 4, figsize=(7.16, 2.25))
    for ax, nm in zip(axs[:3], names):
        N0 = min(x["B"] for x in e3 if x["problem"] == nm and x["kind"] == "linear")
        d = sorted([x for x in e3 if x["problem"] == nm and x["kind"] == "linear" and x["B"] == 2 * N0],
                   key=lambda x: x["sigma"])
        s = np.array([x["sigma"] * 100 for x in d])
        for k, (key, col, mk, lab) in enumerate(STRAT):
            off = (k - 2) * 0.012
            ax.errorbar(s * (1 + off), [x["loss"][key] for x in d], yerr=[x["loss_hw"][key] for x in d],
                        color=col, marker=mk, ms=3, lw=1, capsize=1.5, label=lab)
        ax.set_xscale("log"); ax.set_xticks([1, 5, 10, 20, 40]); ax.set_xticklabels(["1", "5", "10", "20", "40"])
        ax.set_title(nm.split(" (")[0] + f", B = {2 * N0}", fontsize=7.5, loc="left")
        ax.set_xlabel("Noise SD (% of range)")
    ax = axs[3]
    d9 = [x for x in e3 if x["problem"].startswith("P9")]
    for s_, ls in ((0.05, "-"), (0.10, "--")):
        d = sorted([x for x in d9 if x["sigma"] == s_], key=lambda x: x["B"])
        for key, col, mk, lab in STRAT:
            ax.errorbar([x["B"] for x in d], [x["loss"][key] for x in d], yerr=[x["loss_hw"][key] for x in d],
                        color=col, marker=mk, ms=3, lw=1, ls=ls, capsize=1.5)
    ax.set_xscale("log", base=2); ax.set_xticks([52, 104, 208]); ax.set_xticklabels(["52", "104", "208"])
    ax.set_title("P9 ($n=12$), SD 5% (solid), 10% (dashed)", fontsize=7.5, loc="left")
    ax.set_xlabel("Runs $B$")
    axs[0].set_ylabel("Mean optimality loss (%)")
    h, l = axs[0].get_legend_handles_labels()
    fig.legend(h, l, loc="upper center", bbox_to_anchor=(0.5, 0.02), ncol=5, fontsize=6.5)
    fig.tight_layout(); save(fig, "fig3_noise")
