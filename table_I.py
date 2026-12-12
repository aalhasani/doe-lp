"""Table I: the test instances P1-P9 in the form max c'x, Gx <= h, Ex = e, x >= 0."""
import numpy as np
import problems as pr
for name in pr.P:
    p = pr.get(name)
    print(name, "| n =", len(p["c"]), "| c =", np.round(p["c"], 4).tolist())
    print("  G =", np.round(p["G"], 4).tolist()); print("  h =", np.round(p["h"], 4).tolist())
    if p["E"] is not None:
        print("  E =", p["E"].tolist(), " e =", p["e"].tolist())
