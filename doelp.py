"""
doelp.py - Design-of-Experiments (DOE) routes to the optimum of a linear programming model.

Problem form (all methods):
    maximize   z = c'x
    subject to G x <= h     (inequalities; nonnegativity and factor ranges are added internally)
               E x  = e     (equalities, optional)
               0 <= x <= U  (U = practical factor ranges; U_j = inf allowed for the simplex only)

Methods
-------
1. evd_solve      : Extreme-Vertices Design (McLean & Anderson, 1966). Enumerates every vertex of the
                    constrained experimental region, "runs" the response at each, selects the best.
                    Exact; reports all alternative optima; flags unboundedness by region expansion.
2. csa_solve      : Constrained Steepest Ascent (Box-Wilson RSM path of steepest ascent with an
                    active-set projection and a ratio test). A two-stage version handles regions
                    where the origin is infeasible (stage I minimizes artificial violations).
3. fit_first_order: OLS fit of a first-order response-surface model from designed runs (noisy case).
4. simplex_tableau: Textbook two-phase tableau simplex (Dantzig rule, Bland fallback) used only to count
                    pivots for comparison.
"""
from itertools import combinations
import time
import numpy as np

TOL = 1e-9


# ----------------------------------------------------------------------------------------------
# helpers
# ----------------------------------------------------------------------------------------------
def build_region(G, h, n, U=None):
    """Stack user inequalities with nonnegativity and (finite) upper bounds. Returns (A, b, tags)."""
    rows, rhs, tags = [], [], []
    if G is not None and len(G):
        for i, (g, hh) in enumerate(zip(np.atleast_2d(G), np.atleast_1d(h))):
            rows.append(np.asarray(g, float)); rhs.append(float(hh)); tags.append(("con", i))
    for j in range(n):
        r = np.zeros(n); r[j] = -1.0
        rows.append(r); rhs.append(0.0); tags.append(("lb", j))
    if U is not None:
        for j in range(n):
            if np.isfinite(U[j]):
                r = np.zeros(n); r[j] = 1.0
                rows.append(r); rhs.append(float(U[j])); tags.append(("ub", j))
    return np.array(rows), np.array(rhs), tags


def default_ranges(G, h, E, e, n, factor=10.0):
    """Practical factor ranges when none are given: 10 x the largest |rhs| (at least 10)."""
    vals = [abs(v) for v in list(np.atleast_1d(h if h is not None else [])) +
            list(np.atleast_1d(e if e is not None else []))]
    big = factor * max([1.0] + vals)
    return np.full(n, big)


# ----------------------------------------------------------------------------------------------
# 1. Extreme-vertices design
# ----------------------------------------------------------------------------------------------
def extreme_vertices(G, h, E=None, e=None, U=None, tol=1e-7, n=None):
    """All vertices of {Gx<=h, Ex=e, x>=0, x<=U} (U optional; omit for the original LP).

    Tolerances (stated in the paper): a candidate system is skipped when its matrix has
    condition number above 1e10 (rank-deficient); a solution is feasible when every row holds to
    within tol*(1+|rhs|); two solutions are the same vertex when they agree to within
    tol*(1+|x|) in every coordinate. A degenerate vertex (more than n active rows) is produced by
    several systems but counted once; n_degenerate reports how many such vertices were found.
    Returns (V, active_sets, n_systems, n_degenerate)."""
    G = None if G is None else np.atleast_2d(np.asarray(G, float))
    if n is None:
        n = (G.shape[1] if G is not None else np.atleast_2d(E).shape[1])
    A, b, tags = build_region(G, h, n, U)
    Eq = np.zeros((0, n)) if E is None else np.atleast_2d(np.asarray(E, float))
    eq = np.zeros(0) if e is None else np.atleast_1d(np.asarray(e, float))
    k = n - Eq.shape[0]
    V, act, nsys = [], [], 0
    for S in combinations(range(len(b)), k):
        M = np.vstack([Eq, A[list(S)]]); r = np.concatenate([eq, b[list(S)]])
        nsys += 1
        if np.linalg.cond(M) > 1e10:
            continue
        x = np.linalg.solve(M, r)
        if np.all(A @ x <= b + tol * (1 + np.abs(b))) and (
                Eq.shape[0] == 0 or np.all(np.abs(Eq @ x - eq) <= tol * (1 + np.abs(eq)))):
            if not any(np.all(np.abs(x - v) <= tol * (1 + np.abs(v))) for v in V):
                V.append(x); act.append([tags[s] for s in S])
    V = np.array(V).reshape(-1, n)
    ndeg = sum(int(np.sum(np.abs(A @ v - b) <= tol * (1 + np.abs(b))) + Eq.shape[0] > n) for v in V)
    return V, act, nsys, ndeg


def extreme_rays(G, E=None, n=None, tol=1e-7):
    """Extreme rays of the recession cone K = {d : Gd<=0, Ed=0, d>=0}, normalised so that
    sum(d) = 1. Because d>=0, K is pointed and its extreme rays are the vertices of K with the
    normalising row added; the same enumeration as extreme_vertices() is used."""
    G = None if G is None else np.atleast_2d(np.asarray(G, float))
    if n is None:
        n = (G.shape[1] if G is not None else np.atleast_2d(E).shape[1])
    Eq = np.ones((1, n)) if E is None else np.vstack([np.atleast_2d(np.asarray(E, float)), np.ones(n)])
    eq = np.zeros(Eq.shape[0]); eq[-1] = 1.0
    h0 = None if G is None else np.zeros(G.shape[0])
    D, _, nsys, _ = extreme_vertices(G, h0, Eq, eq, None, tol, n)
    return D, nsys


def evd_solve(c, G, h, E=None, e=None, U=None, response=None, rays=True):
    """Extreme-vertices design route to the LP optimum (maximization), in three steps:
    (1) feasibility: the region {Gx<=h, Ex=e, x>=0} is pointed because x>=0, so it is empty if and
        only if it has no vertex [Bertsimas & Tsitsiklis, Thm 2.6];
    (2) optimum: run the response at every vertex and every extreme ray of the recession cone; the
        LP is unbounded if and only if some ray has c'd > 0 (exact test, no artificial ranges);
        otherwise the best vertex is optimal;
    (3) alternative optima: the optimal face is conv(tied vertices) + cone(rays with c'd = 0).
    response(x) -> observed z; default = exact c'x.  U = optional practical factor ranges."""
    c = np.asarray(c, float); n = len(c)
    resp = response if response is not None else (lambda x: float(c @ x))
    V, act, nsys, ndeg = extreme_vertices(G, h, E, e, U, n=n)
    if len(V) == 0:
        return dict(status="infeasible", runs=0, systems=nsys)
    z = np.array([resp(v) for v in V])
    best = z.max()
    ties = np.where(z >= best - 1e-7 * max(1, abs(best)))[0]
    out = dict(status="optimal", x=V[ties[0]], z=best, n_alt=len(ties), alt=V[ties], runs=len(V),
               systems=nsys, vertices=V, zv=z, n_degenerate=ndeg, rays=np.zeros((0, n)), ray_systems=0)
    if rays and U is None:
        D, nsr = extreme_rays(G, E, n)
        out["rays"] = D; out["ray_systems"] = nsr
        if len(D):
            cd = D @ c
            if cd.max() > 1e-9 * (1 + np.abs(c).sum()):
                out["status"] = "unbounded"; out["ray"] = D[int(np.argmax(cd))]
            out["flat_rays"] = D[np.abs(cd) <= 1e-9 * (1 + np.abs(c).sum())]
    return out


# ----------------------------------------------------------------------------------------------
# 2. Constrained steepest ascent (RSM path with active set)
# ----------------------------------------------------------------------------------------------
def _independent(rows, new, tol=1e-8):
    """True if the row `new` is not in the span of `rows` (rows scaled to unit length; the
    relative residual of the least-squares projection must exceed tol)."""
    nn = np.linalg.norm(new)
    if nn <= TOL:
        return False
    if len(rows) == 0:
        return True
    M = np.array(rows, float)
    M = M / np.linalg.norm(M, axis=1, keepdims=True)
    u = new / nn
    coef, *_ = np.linalg.lstsq(M.T, u, rcond=None)
    return np.linalg.norm(u - M.T @ coef) > tol


def _csa_core(c, A, b, Eq, eq, x, max_stages=10000, tol=1e-9, path=None, deadline=None):
    """Steepest ascent of c'x from feasible x over {Ax<=b, Eq x = eq}.
    Returns x, status, stages (moves along the path), drops (constraint releases), W, lam."""
    n = len(c)
    W = []  # indices of inequality rows in working set
    eq_rows = [r for r in Eq]
    base = list(eq_rows)
    for i in np.where(np.abs(A @ x - b) <= 1e-9 * (1 + np.abs(b)))[0]:
        if _independent(base + [A[j] for j in W], A[i]):
            W.append(int(i))
    stages = drops = 0
    bland = False            # switch to Bland's rule as soon as a working set repeats
    seen = set()
    stalls = 0
    for it in range(max_stages):
        if deadline is not None and time.perf_counter() > deadline:
            return x, "time_limit", stages, drops, W, np.zeros(0)
        key = (tuple(sorted(W)), tuple(np.round(x, 9)))
        if key in seen:
            bland = True
        seen.add(key)
        N = np.array(base + [A[j] for j in W]) if (len(base) + len(W)) else np.zeros((0, n))
        if N.shape[0] >= n:                       # at a vertex: n independent active rows
            lam = (np.linalg.solve(N.T, c) if N.shape[0] == n
                   else np.linalg.lstsq(N.T, c, rcond=None)[0])
            d = np.zeros(n)
        elif N.shape[0]:
            lam, *_ = np.linalg.lstsq(N.T, c, rcond=None)
            d = c - N.T @ lam
        else:
            lam = np.zeros(0); d = c.copy()
        if np.linalg.norm(d) > 1e-9 * (1 + np.linalg.norm(c)):
            # ratio test along the steepest-ascent direction projected on the current face
            Ad = A @ d
            slack = b - A @ x
            thr = 1e-9 * np.linalg.norm(A, axis=1) * np.linalg.norm(d)
            cand = [(max(slack[i], 0.0) / Ad[i], i) for i in range(len(b))
                    if i not in W and Ad[i] > thr[i]]
            if not cand:
                return x, "unbounded", stages, drops, W, lam
            t = min(v for v, _ in cand)
            x = x + t * d
            stages += 1
            if path is not None:
                path.append(x.copy())
            # add a blocking row: smallest ratio; among ties the lowest row index
            ties = sorted(i for v, i in cand if v <= t + 1e-12 * (1 + t))
            added = False
            for i in ties:
                if _independent(base + [A[j] for j in W], A[i]):
                    W.append(i); added = True; break
            if not added:
                stalls += 1
            continue
        lam_in = lam[len(base):]
        if len(lam_in) == 0 or lam_in.min() >= -1e-9:
            return x, "optimal", stages, drops, W, lam_in
        # release the row with the most negative multiplier (Dantzig); Bland: lowest row index
        neg = [k for k in range(len(lam_in)) if lam_in[k] < -1e-9]
        k = min(neg, key=lambda k: W[k]) if bland else int(np.argmin(lam_in))
        W.pop(k); drops += 1
    return x, "stage_limit", stages, drops, W, lam


def csa_solve(c, G, h, E=None, e=None, U=None, x0=None, path=None, max_stages=100000, max_seconds=None):
    """Two-stage constrained steepest ascent. Stage I (if needed) reaches the feasible region by
    steepest ascent on minus the sum of artificial deviations; stage II climbs c'x.
    No artificial factor ranges are added (U=None): the LP is declared unbounded exactly when the
    ratio test finds no blocking row along an improving direction. U may still be given as
    genuine practical factor ranges."""
    c = np.asarray(c, float); n = len(c)
    deadline = None if max_seconds is None else time.perf_counter() + max_seconds
    G2 = None if G is None else np.atleast_2d(np.asarray(G, float))
    A, b, tags = build_region(G2, h, n, U)
    Eq = np.zeros((0, n)) if E is None else np.atleast_2d(np.asarray(E, float))
    eq = np.zeros(0) if e is None else np.atleast_1d(np.asarray(e, float))
    st1 = 0
    if x0 is None:
        x0 = np.zeros(n)
    feasible = np.all(A @ x0 <= b + 1e-9) and (len(eq) == 0 or np.allclose(Eq @ x0, eq))
    if not feasible:
        # stage I: variables (x, a_in, a_eq); constraints Ax - a_in <= b ; Eq x + s*a_eq = eq
        viol = np.maximum(A @ x0 - b, 0)
        need = np.where(viol > 1e-12)[0]
        sgn = np.sign(eq - Eq @ x0); sgn[sgn == 0] = 1
        p, q = len(need), len(eq)
        N1 = n + p + q
        A1 = np.zeros((len(b) + p + q, N1)); b1 = np.zeros(len(b) + p + q)
        A1[:len(b), :n] = A; b1[:len(b)] = b
        for k, i in enumerate(need):
            A1[i, n + k] = -1.0
        for k in range(p + q):                       # artificials >= 0
            A1[len(b) + k, n + k] = -1.0
        E1 = np.zeros((q, N1)); E1[:, :n] = Eq
        for k in range(q):
            E1[k, n + p + k] = sgn[k]
        c1 = np.zeros(N1); c1[n:] = -1.0
        y0 = np.concatenate([x0, viol[need], np.abs(eq - Eq @ x0)])
        y, s1, st1, d1, _, _ = _csa_core(c1, A1, b1, E1, eq, y0, max_stages=max_stages, deadline=deadline)
        if s1 == "time_limit":
            return dict(status="time_limit", stages1=st1)
        if c1 @ y < -1e-7:
            return dict(status="infeasible", stages1=st1)
        x0 = y[:n]
    if path is not None:
        path.append(np.array(x0, float).copy())
    x, status, st2, drops, W, lam = _csa_core(c, A, b, Eq, eq, x0, path=path, max_stages=max_stages, deadline=deadline)
    out = dict(status=status, x=x, z=float(c @ x), stages1=st1, stages2=st2, drops=drops)
    # alternative optima: an active inequality with zero multiplier at a nondegenerate optimum
    out["alt_optima"] = bool(status == "optimal" and len(lam) and np.any(np.abs(lam) < 1e-9))
    out["W"] = W; out["lam"] = lam; out["A"] = A; out["b"] = b
    return out


# ----------------------------------------------------------------------------------------------
# 3. First-order model fit (noisy / unknown coefficients)
# ----------------------------------------------------------------------------------------------
def fit_first_order(X, y):
    """OLS fit y = b0 + b'x. Returns (b0, b, residual_sd, design_matrix)."""
    X = np.asarray(X, float)
    D = np.column_stack([np.ones(len(X)), X])
    beta, *_ = np.linalg.lstsq(D, y, rcond=None)
    res = y - D @ beta
    dof = max(len(y) - D.shape[1], 1)
    return beta[0], beta[1:], float(np.sqrt(res @ res / dof)), D


def d_efficiency(D):
    """D-efficiency (%) of a model matrix D (N x p)."""
    N, p = D.shape
    det = np.linalg.det(D.T @ D)
    return 100.0 * max(det, 0) ** (1.0 / p) / N


# ----------------------------------------------------------------------------------------------
# 4. Textbook two-phase tableau simplex (for pivot counts)
# ----------------------------------------------------------------------------------------------
def simplex_tableau(c, G, h, E=None, e=None, max_iter=100000):
    """max c'x, Gx<=h, Ex=e, x>=0. Two-phase method, Dantzig entering rule, Bland fallback.
    Returns dict(status, x, z, pivots1, pivots2)."""
    c = np.asarray(c, float); n = len(c)
    G = np.zeros((0, n)) if G is None else np.atleast_2d(np.asarray(G, float))
    h = np.zeros(0) if h is None else np.atleast_1d(np.asarray(h, float))
    E = np.zeros((0, n)) if E is None else np.atleast_2d(np.asarray(E, float))
    e = np.zeros(0) if e is None else np.atleast_1d(np.asarray(e, float))
    m1, m2 = len(h), len(e)
    # rows: G x + s = h (flip if h<0 -> surplus + artificial), E x + a = e
    rows, rhs, basis = [], [], []
    ncols = n + m1  # x, slack/surplus
    art_cols = []
    Arows = []
    for i in range(m1):
        r = np.zeros(ncols); r[:n] = G[i]; r[n + i] = 1.0; bb = h[i]
        if bb < 0:
            r = -r; bb = -bb
            Arows.append((r, bb, True))
        else:
            Arows.append((r, bb, False))
    for i in range(m2):
        r = np.zeros(ncols); r[:n] = E[i]; bb = e[i]
        if bb < 0:
            r = -r; bb = -bb
        Arows.append((r, bb, True))
    na = sum(1 for _, _, a in Arows if a)
    T = np.zeros((m1 + m2, ncols + na + 1))
    k = 0
    for i, (r, bb, a) in enumerate(Arows):
        T[i, :ncols] = r; T[i, -1] = bb
        if a:
            T[i, ncols + k] = 1.0; basis.append(ncols + k); art_cols.append(ncols + k); k += 1
        else:
            basis.append(n + i)
    total = ncols + na

    path = []

    def point():
        x = np.zeros(total)
        for i, bi in enumerate(basis):
            x[bi] = T[i, -1]
        return x[:n].copy()

    def run(obj, allowed, maxit, rec=False):
        piv = 0
        bland = False
        seen = set()
        while piv < maxit:
            cb = obj[basis]
            red = obj[:total] - cb @ T[:, :total]
            cand = [j for j in allowed if red[j] > 1e-10]
            if not cand:
                return "optimal", piv
            key = tuple(basis)
            if key in seen:
                bland = True
            seen.add(key)
            j = min(cand) if bland else max(cand, key=lambda j: red[j])
            col = T[:, j]
            rat = [(T[i, -1] / col[i], basis[i], i) for i in range(len(basis)) if col[i] > 1e-10]
            if not rat:
                return "unbounded", piv
            tmin = min(r[0] for r in rat)
            ties = [r for r in rat if r[0] <= tmin + 1e-12]
            i = min(ties, key=lambda r: r[1])[2]
            T[i] /= T[i, j]
            for r in range(len(basis)):
                if r != i:
                    T[r] -= T[r, j] * T[i]
            basis[i] = j
            piv += 1
            if rec:
                path.append(point())
        return "limit", piv

    p1 = 0
    if na:
        obj1 = np.zeros(total); obj1[art_cols] = -1.0
        s, p1 = run(obj1, list(range(total)), max_iter)
        if T[[i for i in range(len(basis)) if basis[i] in art_cols], -1].sum() > 1e-7:
            return dict(status="infeasible", pivots1=p1, pivots2=0)
        # drive artificials that stay basic at zero out of the basis (degenerate pivots, not
        # counted); a row with no other nonzero entry is redundant and is removed
        r = 0
        while r < len(basis):
            if basis[r] in art_cols:
                nz = [j for j in range(total) if j not in art_cols and abs(T[r, j]) > 1e-9]
                if nz:
                    j = nz[0]
                    T[r] /= T[r, j]
                    for i2 in range(len(basis)):
                        if i2 != r:
                            T[i2] -= T[i2, j] * T[r]
                    basis[r] = j
                else:
                    T = np.delete(T, r, axis=0); basis.pop(r)
                    continue
            r += 1
    obj2 = np.zeros(total); obj2[:n] = c
    allowed = [j for j in range(total) if j not in art_cols]
    path.append(point())
    s, p2 = run(obj2, allowed, max_iter, rec=True)
    x = point()
    return dict(status=s, x=x, z=float(c @ x), pivots1=p1, pivots2=p2, path=path)
