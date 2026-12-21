"""Noisy-objective tools: LP with known constraints, unknown objective learned from designed runs.

Main pieces
-----------
Region            constraint set {Ax <= b} (nonnegativity included), candidate design points, the
                  LP optimiser for a fitted objective, bases and edges at a vertex.
ols               least-squares fit with classical or HC3 covariance, pure-error lack-of-fit test.
certificate       statistical optimality certificate: one-sided simultaneous lower confidence bounds
                  on the KKT multipliers of the chosen vertex (all > 0  =>  certified optimal).
strategies        S1 pick-the-winner, S1-OCBA, S2 EVD + OLS, S2+ (second-order if lack of fit),
                  S3 D-optimal subset + OLS, S4 certified sequential edge design (proposed).
"""
from itertools import combinations
import numpy as np
from scipy import stats
from scipy.optimize import linprog, minimize
import doelp


# ------------------------------------------------------------------------------------------------
class Region:
    def __init__(self, G, h, n, enumerate_vertices=True, n_sample=None, rng=None):
        self.n = n
        self.A, self.b, _ = doelp.build_region(np.asarray(G, float), np.asarray(h, float), n)
        self.G, self.h = np.asarray(G, float), np.asarray(h, float)
        self.enumerated = enumerate_vertices
        if enumerate_vertices:
            V, _, _, _ = doelp.extreme_vertices(self.G, self.h, n=n)
        else:                                  # design without full enumeration (Section III-E)
            V = self.sample_vertices(n_sample, rng)
        self.V = V
        self.centroid = V.mean(0)              # average of the extreme vertices (mixture usage)
        self.cand = np.vstack([V, self.centroid])
        self._basis_cache = {}

    def sample_vertices(self, k, rng, max_tries=5000):
        """Distinct vertices found by maximising random objectives w ~ N(0, I) with an LP solver."""
        out = []
        for _ in range(max_tries):
            w = rng.normal(size=self.n)
            r = linprog(-w, A_ub=self.G, b_ub=self.h, method="highs")
            x = r.x
            if not any(np.allclose(x, v, atol=1e-7, rtol=1e-7) for v in out):
                out.append(x)
            if len(out) >= k:
                break
        return np.array(out)

    def lp_argmax(self, c):
        if self.enumerated:
            return self.V[int(np.argmax(self.V @ c))]
        r = linprog(-c, A_ub=self.G, b_ub=self.h, method="highs")
        return r.x

    def active(self, x, tol=1e-7):
        return np.where(np.abs(self.A @ x - self.b) <= tol * (1 + np.abs(self.b)))[0]

    def bases(self, x):
        """All sets of n linearly independent active rows at vertex x (one set if nondegenerate)."""
        key = tuple(np.round(x, 9))
        if key not in self._basis_cache:
            act = self.active(x)
            out = []
            for S in combinations(act, self.n):
                N = self.A[list(S)]
                if np.linalg.cond(N) < 1e10:
                    out.append((list(S), np.linalg.inv(N)))
                if len(out) >= 50:
                    break
            self._basis_cache[key] = out
        return self._basis_cache[key]

    def edges(self, x, S, Ninv):
        """Edge directions u_k (row k of S released) and the adjacent vertex x + t_k u_k."""
        U = -Ninv                                   # column k: a_j'u = 0 (j != k), a_k'u = -1
        res = []
        for k in range(self.n):
            u = U[:, k]
            Au = self.A @ u
            sl = self.b - self.A @ x
            m = Au > 1e-12 * (1 + np.abs(Au).max())
            t = np.min(np.maximum(sl[m], 0) / Au[m]) if m.any() else np.inf
            res.append((u, t, x + t * u if np.isfinite(t) else None))
        return res


# ------------------------------------------------------------------------------------------------
def ols(X, y, cov="classic", quad=False):
    X = np.asarray(X, float)
    D = np.column_stack([np.ones(len(X)), X] + ([X ** 2] if quad else []))
    XtXi = np.linalg.pinv(D.T @ D)
    beta = XtXi @ D.T @ y
    e = y - D @ beta
    N, p = D.shape
    df = N - p
    s2 = e @ e / max(df, 1)
    if cov == "hc3":
        h = np.einsum("ij,jk,ik->i", D, XtXi, D)
        w = e ** 2 / np.maximum(1 - h, 1e-8) ** 2
        C = XtXi @ (D.T * w) @ D @ XtXi
    else:
        C = s2 * XtXi
    return beta, C, df, e, D


def lack_of_fit(X, y, p):
    """Pure-error lack-of-fit F test; returns p-value or None if it cannot be computed."""
    _, inv, cnt = np.unique(np.round(X, 9), axis=0, return_inverse=True, return_counts=True)
    inv = inv.ravel()
    g = len(cnt); N = len(y)
    dfpe, dflof = N - g, g - p
    if dfpe <= 0 or dflof <= 0:
        return None
    means = np.bincount(inv, y) / cnt
    sspe = ((y - means[inv]) ** 2).sum()
    D = np.column_stack([np.ones(N), X])
    beta, *_ = np.linalg.lstsq(D, y, rcond=None)
    sse = ((y - D @ beta) ** 2).sum()
    F = ((sse - sspe) / dflof) / (sspe / dfpe)
    return float(1 - stats.f.cdf(F, dflof, dfpe))


def certificate(reg, x, chat, Cc, df, alpha=0.05, bonferroni=False):
    """Statistical KKT certificate at vertex x for the fitted objective chat with covariance Cc.
    Multipliers lambda = N^{-T} chat (lambda_k > 0 means releasing row k lowers the response).
    Certified when every one-sided lower bound lambda_k - t * se_k is positive. Certification
    rejects H0: "some lambda_k <= 0" (a union of nulls) only if every component test rejects, so it
    is an intersection-union test of size alpha with t = t_{1-alpha} (Berger 1982); bonferroni=True
    uses the conservative t_{1-alpha/n} of the earlier version.
    Returns (certified, tstats, basis, Ninv); for a degenerate vertex the basis with the largest
    smallest t-statistic is used."""
    best = None
    tq = stats.t.ppf(1 - (alpha / reg.n if bonferroni else alpha), max(df, 1))
    for S, Ninv in reg.bases(x):
        lam = Ninv.T @ chat
        V = Ninv.T @ Cc @ Ninv
        se = np.sqrt(np.maximum(np.diag(V), 1e-300))
        ts = lam / se
        if best is None or ts.min() > best[1].min():
            best = (bool(ts.min() > tq), ts, S, Ninv)
    return best


# ------------------------------------------------------------------------------------------------
def dopt_subset(C, size):
    """Greedy D-optimal exchange (Fedorov-type) for a first-order model over candidate points C."""
    D = np.column_stack([np.ones(len(C)), C]); N = len(C)
    rng = np.random.default_rng(0)
    idx = list(rng.choice(N, min(size, N), replace=False))
    det = lambda I: np.linalg.det(D[I].T @ D[I])
    best = det(idx)
    improved = True
    while improved:
        improved = False
        for a in range(len(idx)):
            for j in range(N):
                if j in idx:
                    continue
                t = idx.copy(); t[a] = j
                d = det(t)
                if d > best * (1 + 1e-9):
                    best, idx, improved = d, t, True
    return idx


def spread(points, B):
    k = len(points)
    alloc = np.full(k, B // k); alloc[:B % k] += 1
    return np.repeat(points, alloc, axis=0)


def ocba_alloc(means, sds, total):
    """OCBA target allocation (Chen et al., 2000) for selecting the best of k alternatives."""
    k = len(means); b = int(np.argmax(means))
    d = means[b] - means
    d[b] = np.inf
    d = np.maximum(d, 1e-12)
    ratio = (sds / d) ** 2
    ratio[b] = 0
    nb = sds[b] * np.sqrt(np.sum(ratio ** 2 / np.maximum(sds, 1e-12) ** 2))
    ratio[b] = nb
    return total * ratio / ratio.sum()


# ------------------------------------------------------------------------------------------------
class Truth:
    """True mean response f(x) and noise sd s(x)."""
    def __init__(self, c, sd, kind="linear", kappa=0.0, scale=None, fmin=0.0, frange=1.0):
        self.c, self.sd0, self.kind, self.kappa = np.asarray(c, float), sd, kind, kappa
        self.scale = scale; self.fmin, self.frange = fmin, frange

    def f(self, X):
        X = np.atleast_2d(X)
        z = X @ self.c
        if self.kind == "curved":
            z = z - self.kappa * ((X / self.scale) ** 2).sum(1)
        return z

    def sd(self, X):
        if self.kind == "hetero":
            rel = (self.f(X) - self.fmin) / self.frange
            return self.sd0 * (0.25 + 1.5 * np.clip(rel, 0, 1))
        return np.full(len(np.atleast_2d(X)), self.sd0)

    def run(self, X, rng):
        X = np.atleast_2d(X)
        return self.f(X) + rng.normal(0, 1, len(X)) * self.sd(X)


def true_optimum(reg, truth):
    """Maximise the true mean response over the polytope (LP if linear, concave QP if curved)."""
    if truth.kind != "curved":
        x = reg.lp_argmax(truth.c)
        return x, float(truth.f(x)[0])
    best = None
    cons = {"type": "ineq", "fun": lambda x: reg.b - reg.A @ x, "jac": lambda x: -reg.A}
    starts = [reg.lp_argmax(truth.c), reg.centroid] + list(reg.V[:20])
    for x0 in starts:
        r = minimize(lambda x: -truth.f(x)[0], x0, jac=lambda x: -(truth.c - 2 * truth.kappa * x / truth.scale ** 2),
                     constraints=[cons], method="SLSQP", options=dict(ftol=1e-12, maxiter=500))
        if r.success and np.all(reg.A @ r.x <= reg.b + 1e-6) and (best is None or -r.fun > best[1]):
            best = (r.x, -r.fun)
    return best


def maximise_quadratic(reg, beta, x0):
    n = reg.n
    b0, b1, b2 = beta[0], beta[1:n + 1], beta[n + 1:]
    fun = lambda x: -(b0 + b1 @ x + b2 @ x ** 2)
    jac = lambda x: -(b1 + 2 * b2 * x)
    cons = {"type": "ineq", "fun": lambda x: reg.b - reg.A @ x, "jac": lambda x: -reg.A}
    r = minimize(fun, x0, jac=jac, constraints=[cons], method="SLSQP", options=dict(maxiter=300))
    x = r.x if np.all(reg.A @ r.x <= reg.b + 1e-6) else x0
    return x if fun(x) <= fun(x0) else x0


# ------------------------------------------------------------------------------------------------
# strategies; each returns (chosen plan, info dict)
def s1_pick(reg, truth, B, rng):
    X = spread(reg.cand, B)
    y = truth.run(X, rng)
    _, inv = np.unique(np.round(X, 9), axis=0, return_inverse=True)
    inv = inv.ravel()
    means = np.bincount(inv, y) / np.bincount(inv)
    # candidate index of each unique row
    U = np.unique(np.round(X, 9), axis=0)
    isv = np.array([any(np.allclose(u, v, atol=1e-7) for v in np.round(reg.V, 9)) for u in U])
    k = np.argmax(np.where(isv, means, -np.inf))
    return U[k], dict(X=X, y=y)


def s1_ocba(reg, truth, B, rng, n0=2, steps=10):
    V = reg.V; k = len(V)
    if B < n0 * k + 2:
        return s1_pick(reg, truth, B, rng)
    obs = [list(truth.run(np.repeat(V[i:i + 1], n0, 0), rng)) for i in range(k)]
    used = n0 * k
    inc = max(1, (B - used) // steps)
    while used < B:
        m = min(inc, B - used)
        means = np.array([np.mean(o) for o in obs]); cnt = np.array([len(o) for o in obs])
        pooled = np.sqrt(np.mean([np.var(o, ddof=1) for o in obs]))
        sds = np.array([max(np.std(o, ddof=1), 0.2 * pooled) for o in obs])
        target = ocba_alloc(means, sds, used + m)
        need = np.maximum(target - cnt, 0)
        if need.sum() <= 0:
            need = np.ones(k)
        add = np.floor(need / need.sum() * m).astype(int)
        while add.sum() < m:
            add[np.argmax(need / need.sum() * m - add)] += 1
        for i in np.where(add > 0)[0]:
            obs[i] += list(truth.run(np.repeat(V[i:i + 1], add[i], 0), rng))
        used += m
    means = np.array([np.mean(o) for o in obs])
    return V[int(np.argmax(means))], {}


def s2_model(reg, truth, B, rng, second_order=False, cov="classic"):
    X = spread(reg.cand, B)
    y = truth.run(X, rng)
    beta, C, df, _, _ = ols(X, y, cov)
    x = reg.lp_argmax(beta[1:])
    info = dict(lof_p=lack_of_fit(X, y, reg.n + 1))
    if second_order and info["lof_p"] is not None and info["lof_p"] < 0.05:
        nu = len(np.unique(np.round(X, 9), axis=0))
        if nu >= 2 * reg.n + 1:
            bq, *_ = ols(X, y, quad=True)
            x = maximise_quadratic(reg, bq, x)
            info["quad"] = True
    cert, ts, _, _ = certificate(reg, reg.lp_argmax(beta[1:]), beta[1:], C[1:, 1:], df)
    info["cert"] = cert
    return x, info


def s3_dopt(reg, truth, B, rng, idx):
    X = spread(reg.cand[idx], B)
    y = truth.run(X, rng)
    beta, C, df, _, _ = ols(X, y)
    return reg.lp_argmax(beta[1:]), {}


def s4_certified(reg, truth, B, rng, idx, cov="classic", alpha=0.05, first=0.5):
    """Proposed: D-optimal first stage with about half the budget, then pairs of runs at the current
    plan and at the adjacent vertex along the least-certain edge, refitting after each pair."""
    B1 = max(len(idx), int(round(first * B)))
    X = spread(reg.cand[idx], B1)
    y = truth.run(X, rng)
    cert_at = None
    while True:
        beta, C, df, _, _ = ols(X, y, cov)
        x = reg.lp_argmax(beta[1:])
        cert, ts, S, Ninv = certificate(reg, x, beta[1:], C[1:, 1:], df, alpha)
        if cert and cert_at is None:
            cert_at = len(y)
        left = B - len(y)
        if left <= 0:
            break
        ed = reg.edges(x, S, Ninv)
        order = np.argsort(ts)
        k = next((k for k in order if np.isfinite(ed[k][1]) and ed[k][1] > 1e-9), None)
        if k is None:
            newX = np.atleast_2d(x)
        else:
            newX = np.vstack([x, ed[k][2]])[:left]
        X = np.vstack([X, newX]); y = np.concatenate([y, truth.run(newX, rng)])
    return x, dict(cert=cert, cert_at=cert_at)
