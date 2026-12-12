"""E4: worked example. P8 production planning with unknown unit margins; 40-run study (19 extreme
vertices + centroid, r = 2, sigma = 10 % of the response range, seed 2026), analysed as a
practitioner would: OLS, ANOVA, lack of fit, LP optimum of the fit, then the statistical KKT
certificate and a short follow-up along the least-certain edge (8 runs, seed 2027).
The vertex order of version 1.0.0 is kept (factor ranges of 10,000 only fix the enumeration order;
no vertex lies on them), so the first-stage numbers are those of the original submission."""
import json
import numpy as np
from scipy import stats
import doelp, problems as pr, noisy as nz

p = pr.get("P8 Production (Ex. 2.4-2)"); c = p["c"]; n = 4
U = doelp.default_ranges(p["G"], p["h"], None, None, n)
V, _, _, _ = doelp.extreme_vertices(p["G"], p["h"], U=U, n=n)
zv = V @ c; R = zv.max() - zv.min(); sd = 0.10 * R
reg = nz.Region(p["G"], p["h"], n)
rng = np.random.default_rng(2026)
C = np.vstack([V, V.mean(0)]); r = 2; X = np.repeat(C, r, axis=0)
beta0 = -37000.0
y = beta0 + X @ c + rng.normal(0, sd, len(X))


def analyse(X, y):
    beta, Cv, df, e, D = nz.ols(X, y)
    N, pp = D.shape
    se = np.sqrt(np.diag(Cv)); tcrit = stats.t.ppf(.975, df)
    sse = e @ e; sst = ((y - y.mean()) ** 2).sum(); ssr = sst - sse
    Freg = (ssr / (pp - 1)) / (sse / df)
    xh = reg.lp_argmax(beta[1:])
    cert, ts, S, Ninv = nz.certificate(reg, xh, beta[1:], Cv[1:, 1:], df)
    lam = Ninv.T @ beta[1:]; lam_se = lam / ts
    A = reg.A
    rows = [("con", i) if i < len(p["h"]) else ("lb", i - len(p["h"])) for i in S]
    ed = reg.edges(xh, S, Ninv)
    gains = [float(beta[1:] @ (v - xh)) if v is not None else None for u, t, v in ed]
    gain_se = [float(np.sqrt((v - xh) @ Cv[1:, 1:] @ (v - xh))) if v is not None else None for u, t, v in ed]
    true_gain = [float(c @ (v - xh)) if v is not None else None for u, t, v in ed]
    return dict(N=N, coef=beta.tolist(), se=se.tolist(), ci_lo=(beta - tcrit * se).tolist(),
                ci_hi=(beta + tcrit * se).tolist(), R2=ssr / sst, R2adj=1 - (sse / df) / (sst / (N - 1)),
                F=Freg, F_p=float(1 - stats.f.cdf(Freg, pp - 1, df)), dfe=df, lof_p=nz.lack_of_fit(X, y, pp),
                x=xh.tolist(), true_profit=float(c @ xh + beta0),
                loss_eq5=float(100 * (zv.max() - c @ xh) / R), pct_of_opt=float(100 * (c @ xh + beta0) / (zv.max() + beta0)),
                certified=bool(cert), tq=float(stats.t.ppf(1 - 0.05 / n, df)), basis_rows=[str(t) for t in rows],
                lam=lam.tolist(), lam_t=ts.tolist(),
                neighbours=[(v.tolist() if v is not None else None) for u, t, v in ed],
                gain=gains, gain_se=gain_se, true_gain=true_gain, ed=ed, S=S, Ninv=Ninv, beta=beta)


a1 = analyse(X, y)
# ANOVA with lack of fit for the first stage
D = np.column_stack([np.ones(len(X)), X]); N, pp = D.shape
yhat = D @ np.array(a1["coef"]); sse = ((y - yhat) ** 2).sum(); sst = ((y - y.mean()) ** 2).sum()
groups = y.reshape(len(C), r); sspe = ((groups - groups.mean(1, keepdims=True)) ** 2).sum(); dfpe = len(C) * (r - 1)
sslof = sse - sspe; dflof = (N - pp) - dfpe; Flof = (sslof / dflof) / (sspe / dfpe)
anova = dict(ssr=sst - sse, dfr=pp - 1, sse=sse, dfe=N - pp, sslof=sslof, dflof=dflof, sspe=sspe, dfpe=dfpe,
             Flof=Flof, plof=float(1 - stats.f.cdf(Flof, dflof, dfpe)))

# follow-up: 4 pairs along the least-certain edge, refitting after each pair (S4 rule)
rng2 = np.random.default_rng(2027)
X2, y2 = X.copy(), y.copy()
trace = []
for k in range(4):
    a = analyse(X2, y2)
    j = int(np.argmin(a["lam_t"]))
    u, t, v = a["ed"][j]
    xh = np.array(a["x"])
    newX = np.vstack([xh, v])
    X2 = np.vstack([X2, newX]); y2 = np.concatenate([y2, beta0 + newX @ c + rng2.normal(0, sd, 2)])
    trace.append(dict(pair=k + 1, plan=a["x"], edge=a["basis_rows"][j], neighbour=v.tolist(), min_t=float(min(a["lam_t"]))))
a2 = analyse(X2, y2)

strip = lambda a: {k: v for k, v in a.items() if k not in ("ed", "S", "Ninv", "beta")}
out = dict(sd=sd, R=R, true_opt=float(zv.max() + beta0), true=[beta0] + c.tolist(), vertices=len(V),
           stage1=strip(a1), anova=anova, followup=trace, stage2=strip(a2))
json.dump(out, open("results/e4.json", "w"), indent=1)
for k in ("x", "true_profit", "loss_eq5", "pct_of_opt", "R2", "lof_p", "certified", "lam_t", "basis_rows", "gain", "gain_se", "true_gain", "neighbours"):
    print("stage1", k, a1[k])
print("anova", anova)
print("trace", trace)
for k in ("x", "true_profit", "loss_eq5", "certified", "lam_t", "basis_rows", "coef", "se"):
    print("stage2", k, a2[k])
