# DOE as a lens on linear programming: reproducible code (v2.1.0)

Code for the article *Design of Experiments as a Lens on Linear Programming: Vertex Designs,
Steepest Ascent, and Certified Decisions Under Noisy Objectives* (A. S. Alhasani).

Requires Python 3.10+. Install: `pip install -r requirements.txt`

| Item in the Scientific Reports manuscript | Script | Experiment (results file) | Time on 2 cores |
|---|---|---|---|
| Supplementary Table S1 | `table_I.py` | problem data (`problems.py`) | seconds |
| Supplementary Table S2 | `table_II.py` | `e1.py` (results/e1.json) | seconds |
| Supplementary Table S3 | `table_III.py` | `e5.py` (results/e5.json), needs the Netlib MPS files* | ~30 min |
| Table 1, Fig. 2 | `table_IV.py`, `fig_2.py` | `e2.py` (results/e2.json) | ~15 min |
| Tables 2, 3, Fig. 3 | `table_V.py`, `table_VI.py`, `fig_3.py` | `e3.py` (results/e3.json) | ~40 min |
| Table 4, Supplementary Table S4 | `table_VII_VIII.py` | `e4.py` (results/e4.json) | seconds |
| Fig. 1 | `fig_1.py` | — | seconds |

(The script names follow the table numbers of the earlier IEEE-style layout, kept in `main_template.tex`.)

Each table/figure script reruns its experiment only if the results file is missing
(`--rerun` forces a rerun). `run_all.py` reruns everything. `verify.py` is a quick check
(a few minutes) that reruns the deterministic parts and one noisy setting and compares them with
the numbers in the paper. `build_paper.py` fills every number of the manuscript from results/*.json, and
`scirep/make_scirep.py` builds the Scientific Reports manuscript and Supplementary Information from it.

\* Netlib: `git clone https://github.com/coin-or-tools/Data-Netlib` next to this folder, or set
the environment variable `NETLIB` to the folder with the `.mps.gz` files.

Modules: `doelp.py` (extreme-vertices design with exact ray test, constrained steepest ascent,
tableau simplex), `noisy.py` (strategies S1, OCBA, S2, S2+, S3, S4 and the statistical KKT
certificate), `netlib.py` (MPS reader), `problems.py` (P1–P8 from Taha, 10th ed.; P9 synthetic).

Changes in v2.1.0: the statistical KKT certificate is now an intersection-union test (Berger, 1982): each
multiplier is tested with a one-sided bound at t_{1-alpha,nu}, without a Bonferroni adjustment (`noisy.certificate`,
`bonferroni=False` by default); E3 and E4 were rerun; `scirep/` builds the Scientific Reports version.

Changes in v2.0.0 (from v1.0.0): artificial factor ranges removed (exact unboundedness tests); Bland's rule as
soon as a working set repeats; artificial variables driven out of the basis after phase I; new
experiments (Netlib, random families B and C, OCBA, misspecified responses, n = 12, certificate).

Author affiliation: Umm Al-Qura University, Makkah, Saudi Arabia. Archived on Zenodo: v2.1.0, doi:10.5281/zenodo.25473379. License: MIT.
