"""Read a Netlib LP (MPS format) and convert it to the form used by doelp:
    max c'x + const  s.t.  Gx <= h, Ex = e, x >= 0.
Lower bounds are shifted to zero, free variables are split (x = x+ - x-), variables bounded only
above are reflected, finite upper bounds become rows of G, and RANGES give two-sided rows.
The original objective (a minimization) is returned as  min f = -(c'x + const)."""
import gzip
import numpy as np


def read_mps(path):
    op = gzip.open if path.endswith(".gz") else open
    rows, rtype, obj = [], {}, None
    cols, colidx, A = [], {}, {}
    rhs, rng, lo, up = {}, {}, {}, {}
    sec = None
    def fields(line):
        """Fixed-format MPS fields (names may contain blanks): columns 2-3, 5-12, 15-22, 25-36,
        40-47, 50-61 (1-based)."""
        line = line.rstrip("\n").ljust(61)
        return (line[1:3].strip(), line[4:12].strip(), line[14:22].strip(), line[24:36].strip(),
                line[39:47].strip(), line[49:61].strip())

    with op(path, "rt") as f:
        for line in f:
            if not line.strip() or line.startswith("*"):
                continue
            if not line[0].isspace():
                sec = line.split()[0]
                continue
            typ, n1, n2, v1, n3, v2 = fields(line)
            if sec == "ROWS":
                name = n1
                if typ == "N":
                    if obj is None:
                        obj = name
                    continue
                rtype[name] = typ; rows.append(name)
            elif sec == "COLUMNS":
                if "MARKER" in line:
                    continue
                if n1 not in colidx:
                    colidx[n1] = len(cols); cols.append(n1)
                for r_, v_ in ((n2, v1), (n3, v2)):
                    if r_:
                        A[(r_, n1)] = float(v_)
            elif sec in ("RHS", "RANGES"):
                for r_, v_ in ((n2, v1), (n3, v2)):
                    if r_:
                        (rhs if sec == "RHS" else rng)[r_] = float(v_)
            elif sec == "BOUNDS":
                bt, cname = typ, n2
                v = float(v1) if v1 else 0.0
                if bt == "UP":
                    up[cname] = v
                    if v < 0 and cname not in lo:
                        lo[cname] = -np.inf
                elif bt == "LO":
                    lo[cname] = v
                elif bt == "FX":
                    lo[cname] = v; up[cname] = v
                elif bt == "FR":
                    lo[cname] = -np.inf; up[cname] = np.inf
                elif bt == "MI":
                    lo[cname] = -np.inf
                elif bt == "PL":
                    up[cname] = np.inf
    n0 = len(cols)
    ridx = {r: i for i, r in enumerate(rows)}
    M = np.zeros((len(rows), n0)); c0 = np.zeros(n0)
    for (r, cn), v in A.items():
        if r == obj:
            c0[colidx[cn]] = v
        elif r in ridx:
            M[ridx[r], colidx[cn]] = v
    L = np.array([lo.get(cn, 0.0) for cn in cols]); U = np.array([up.get(cn, np.inf) for cn in cols])
    const_min = -rhs.get(obj, 0.0)
    # variable transformation x = T y + s, y >= 0
    Tcols, shift, ub_rows = [], np.zeros(n0), []
    for j in range(n0):
        if np.isfinite(L[j]):
            shift[j] = L[j]; e = np.zeros(n0); e[j] = 1; Tcols.append(e)
            if np.isfinite(U[j]):
                ub_rows.append((len(Tcols) - 1, U[j] - L[j]))
        elif np.isfinite(U[j]):
            shift[j] = U[j]; e = np.zeros(n0); e[j] = -1; Tcols.append(e)
        else:
            e = np.zeros(n0); e[j] = 1; Tcols.append(e); Tcols.append(-e)
    T = np.array(Tcols).T
    ny = T.shape[1]
    Gr, hr, Er, er = [], [], [], []
    for r in rows:
        a = M[ridx[r]]; b = rhs.get(r, 0.0) - a @ shift; ay = a @ T; typ = rtype[r]
        if r in rng:
            R = rng[r]
            if typ == "L":
                lo_, hi_ = b - abs(R), b
            elif typ == "G":
                lo_, hi_ = b, b + abs(R)
            else:
                lo_, hi_ = (b, b + R) if R > 0 else (b + R, b)
            Gr.append(ay); hr.append(hi_); Gr.append(-ay); hr.append(-lo_)
        elif typ == "L":
            Gr.append(ay); hr.append(b)
        elif typ == "G":
            Gr.append(-ay); hr.append(-b)
        else:
            Er.append(ay); er.append(b)
    for k, u in ub_rows:
        e = np.zeros(ny); e[k] = 1; Gr.append(e); hr.append(u)
    cmin = c0 @ T; const = c0 @ shift + const_min
    G = np.array(Gr).reshape(-1, ny); h = np.array(hr)
    E = np.array(Er).reshape(-1, ny) if Er else None; e = np.array(er) if er else None
    # max form: maximize -cmin'y - const  <=>  min f = cmin'y + const
    return dict(c=-cmin, G=G, h=h, E=E, e=e, const_min=const, n=ny, rows=len(rows), cols=n0)
