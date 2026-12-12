# DOE as a lens on linear programming: reproducible code (v2.0.0)

Code for the article *Design of Experiments as a Lens on Linear Programming: Vertex Designs,
Steepest Ascent, and Certified Decisions Under Noisy Objectives* (A. S. Alhasani).

Requires Python 3.10+. Install: `pip install -r requirements.txt`

| Paper item | Script | Experiment (results file) | Time on 2 cores |
|---|---|---|---|
| Table I | `table_I.py` | problem data (`problems.py`) | seconds |
| Table II | `table_II.py` | `e1.py` (results/e1.json) | seconds |
| Table III | `table_III.py` | `e5.py` (results/e5.json), needs the Netlib MPS files* | ~30 min |
| Table IV, Fig. 2 | `table_IV.py`, `fig_2.py` | `e2.py` (results/e2.json) | ~15 min |
| Tables V, VI, Fig. 3 | `table_V.py`, `table_VI.py`, `fig_3.py` | `e3.py` (results/e3.json) | ~40 min |
| Tables VII, VIII | `table_VII_VIII.py` | `e4.py` (results/e4.json) | seconds |
| Fig. 1 | `fig_1.py` | — | seconds |

Each table/figure script reruns its experiment only if the results file is missing
(`--rerun` forces a rerun). `run_all.py` reruns everything. `verify.py` is a quick check
(a few minutes) that reruns the deterministic parts and one noisy setting and compares them with
the numbers in the paper. `build_paper.py` fills every number of the manuscript from results/*.json.

\* Netlib: `git clone https://github.com/coin-or-tools/Data-Netlib` next to this folder, or set
the environment variable `NETLIB` to the folder with the `.mps.gz` files.

Modules: `doelp.py` (extreme-vertices design with exact ray test, constrained steepest ascent,
tableau simplex), `noisy.py` (strategies S1, OCBA, S2, S2+, S3, S4 and the statistical KKT
certificate), `netlib.py` (MPS reader), `problems.py` (P1–P8 from Taha, 10th ed.; P9 synthetic).

Changes from v1.0.0: artificial factor ranges removed (exact unboundedness tests); Bland's rule as
soon as a working set repeats; artificial variables driven out of the basis after phase I; new
experiments (Netlib, random families B and C, OCBA, misspecified responses, n = 12, certificate).

Funded by Umm Al-Qura University, Saudi Arabia, grant number 26UQU4400075GSSR05. License: MIT.
