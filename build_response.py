"""Build the response-to-reviewers document from the IEEE Access template (.docx)."""
import copy, json, sys
import docx
from docx.shared import Pt

TEMPLATE, OUT = sys.argv[1], sys.argv[2]
V = json.load(open("results/paper_numbers.json"))
import re
_new = set(re.findall(r"\\bibitem\{(\w+)\}", open(sys.argv[3]).read()))
_old = set(re.findall(r"\\bibitem\{(\w+)\}", open(sys.argv[4]).read()))
NREF, NADD = len(_new), len(_new - _old)
e3 = json.load(open("results/e3.json")); e4 = json.load(open("results/e4.json")); e5 = json.load(open("results/e5.json"))
e2 = json.load(open("results/e2.json"))

d = docx.Document(TEMPLATE)
P = d.paragraphs
sep = copy.deepcopy(P[33]._p)          # separator paragraph of the template (keeps its line art)


def set_text(p, parts):
    """parts: list of (text, bold)."""
    for r in p.runs[1:]:
        r._r.getparent().remove(r._r)
    r0 = p.runs[0] if p.runs else p.add_run()
    r0.text, r0.bold = parts[0]
    for t, b in parts[1:]:
        r = p.add_run(t); r.bold = b


set_text(P[0], [("Original Manuscript ID: ", True), ("Access-2026-58727", False)])
set_text(P[1], [("Original Article Title: ", True), ("“Solving Linear Programs With Design of Experiments: Extreme-Vertices Designs, Constrained Steepest Ascent, and Noisy Objectives”", False)])
set_text(P[10], [("Thank you for allowing a resubmission of our manuscript, with an opportunity to address the reviewers’ comments. "
                  "We are grateful to both reviewers for their careful reading. Their comments led to a substantial revision, summarized below, followed by a point-by-point response.", False)])
set_text(P[11], [("We are uploading (a) our point-by-point response to the comments (below) (response to reviewers, under “Author’s Response Files”), "
                  "(b) an updated manuscript with yellow highlighting indicating changes (as “Highlighted PDF”), and (c) a clean updated manuscript without highlights (“Main Manuscript”). "
                  "The revised title is “Design of Experiments as a Lens on Linear Programming: Vertex Designs, Steepest Ascent, and Certified Decisions Under Noisy Objectives”. "
                  "The author list is unchanged.", False)])
set_text(P[15], [("Ahmed Salem Alhasani", False)])

body = P[16]._p.getparent()
# remove the template's example blocks (paragraphs 16..59)
for p in P[16:60]:
    body.remove(p._p)
anchor = P[15]._p


def add_par(parts, size=None, space_after=None):
    global anchor
    np_ = copy.deepcopy(P[15]._p)
    anchor.addnext(np_); anchor = np_
    p = docx.text.paragraph.Paragraph(np_, P[15]._parent)
    for r in list(p.runs):
        r._r.getparent().remove(r._r)
    for t, b in parts:
        r = p.add_run(t); r.bold = b
        if size:
            r.font.size = Pt(size)
    return p


def add_sep():
    global anchor
    s = copy.deepcopy(sep); anchor.addnext(s); anchor = s


anchor = P[11]._p
add_par([("", False)])
add_par([("Summary of the main changes", True)])
summary = [
    "1. Repositioning (Reviewer 2, Major 1; Reviewer 1, Title and Abstract). The deterministic part is now presented explicitly as known results restated for DOE users (the extreme-vertices design is the enumeration of basic feasible solutions; constrained steepest ascent is Rosen’s gradient projection, i.e., the active-set view of the simplex method). The noisy-objective part is now the core of the paper. The title and abstract state the distinction between the deterministic LP and the case of an objective estimated from noisy runs.",
    "2. New contribution: a statistical Karush–Kuhn–Tucker certificate (Section III-G, Proposition 2) — simultaneous one-sided confidence bounds on the multipliers of the chosen vertex — and a sequential design (S4) that spends runs along the least-certain edge. This formalizes the reduced-cost check suggested by Reviewer 2 (Major 6).",
    "3. The artificial factor ranges have been removed. Unboundedness is now decided exactly: by a ray test for the extreme-vertices design and by the ratio test for constrained steepest ascent (Reviewer 2, Major 3; Minor 6).",
    "4. Proposition 1 now has a full proof with explicit assumptions and a lemma, and a discussion of scaling, stage I and degeneracy (Reviewer 2, Major 2).",
    f"5. New experiments: the {V['n_netlib']} smallest Netlib instances (Reviewer 1); two new random families with equalities, mixed-sign right-hand sides and degeneracy ({V['n_rand']} random LPs in total; Reviewer 2, Major 7); an OCBA baseline, curved and heteroscedastic responses with the power of the lack-of-fit test, a 12-variable problem solved without full vertex enumeration, Monte Carlo intervals and a decision-relevant noise scale (Reviewer 2, Majors 4–5).",
    f"6. Literature: {NADD} references added, about half of them published since 2006, including interior-point methods, active-set analysis, feasibility, OCBA, the knowledge gradient, optimal design algorithms, generalized RSM and prescriptive analytics (Reviewer 1; Reviewer 2, Minors 13–14).",
    "7. Code: release v2.0.0 with one script per table and figure (Reviewer 2, Minor 16). Two defects of the original code were also corrected and are reported here for transparency: the tableau simplex could leave an artificial variable in the basis after phase I (this did not affect any result of the first version, where phase I was used only for P2 and P3, which were correct), and constrained steepest ascent now switches to Bland’s rule as soon as a working set repeats.",
]
for s in summary:
    add_par([(s, False)])
add_par([("", False)])
add_par([("Section, table and figure numbers below refer to the revised manuscript.", False)])
anchor = P[15]._p
add_par([("", False)])
add_sep()


def concern(rev, k, text, response, action):
    add_par([(f"Reviewer#{rev}, Concern # {k}: ", True), (text, False)])
    add_par([("Author response: ", True), (response, False)])
    add_par([("Author action: ", True), (action, False)])
    add_sep()


# ------------------------------------------------------------------ Reviewer 1
R1 = [
("Title and Abstract. The title follows a generic formulaic structure and does not clearly reflect the mathematical scope. The Abstract claims to solve LPs, yet it introduces unknown objective coefficients measured with noise and a lack-of-fit test. Once noise, uncertainty or curvature are present, the problem is no longer a deterministic LP; it enters stochastic, robust or non-convex optimization, where optimal solutions need not lie at vertices. Please clarify this distinction in the Title and Abstract.",
 "We agree that the original title and abstract blurred two different settings, and we thank the reviewer for pointing this out. The revised paper keeps them apart. (i) When all coefficients are known, the problem is a deterministic LP. (ii) When the objective coefficients are estimated from noisy runs but the mean response is linear and the constraints are known, the noise enters the estimation of the coefficients, not the decision problem: maximizing the mean response over the known polytope is still a deterministic LP with an optimum at a vertex; the question is only how well it can be solved from data. (iii) When the mean response is curved, the decision problem is a nonlinear program whose optimum may leave the vertices; the lack-of-fit test is the DOE check for this case. The reviewer’s point (iii) is now tested directly: in Part B of E3, curvature moves the true optimum into the interior, and we report how often the lack-of-fit test detects it and how much the vertex-based strategies lose.",
 "We changed the title to “Design of Experiments as a Lens on Linear Programming: Vertex Designs, Steepest Ascent, and Certified Decisions Under Noisy Objectives” and rewrote the abstract to state the three cases. Section I (paragraphs “Deterministic LP” and “Noisy objective”) and Section III-F (the paragraph after Eq. (5)) explain the distinction; Section IV-D and Table VI add the curved-response experiments, including interior optima."),
("Section II.A: the discussion of interior-point methods is too brief. Please explain how primal–dual IPMs work in LP (barrier methods and KKT systems) and how the framework extends to nonlinear programming.",
 "We agree and have expanded this discussion.",
 "Section II-A now describes the logarithmic barrier, the perturbed KKT system (Ax = b, Aᵀy + s = c, x_j s_j = μ), the central path and its convergence as μ → 0, the damped Newton step, the iteration complexity, and the extension to nonlinear programming (Hessian of the Lagrangian in the Newton system, globalization for nonconvex problems, and IPOPT’s filter line search), with new references to Wright (1997), Gondzio (2012), Wächter and Biegler (2006), Nocedal and Wright (2006) and PDLP (Applegate et al., 2021). Fig. 1 now also draws the interior-point central path of P1 next to the constrained steepest-ascent paths, and the new Section III-E compares the two."),
("Please discuss how trajectories remain strictly feasible when IPMs are used in recurrent neural networks (Refs. 3, 4), how they converge to the exact solutions of a general nonlinear program, the chattering phenomenon and the Maratos effect in non-convex programming (Refs. 1, 2); IPOPT uses a filter method to avoid the Maratos effect.",
 "We thank the reviewer for these suggestions. After careful consideration, we believe they lie outside the scope of this paper, for three reasons. First, the paper studies linear programs, which are convex, have linear constraints, and are solved here without SQP steps or merit functions; the Maratos effect is a phenomenon of SQP-type methods for nonlinear constraints with nonsmooth merit functions and does not arise in this setting. Second, recurrent neural-network dynamics and chattering in continuous-time systems are not used or studied anywhere in the paper. Third, the paper’s noisy-objective contribution concerns statistical design and inference, which these topics do not address. Following the editor’s guidance that suggested references should be added only when relevant and when they strengthen the article, we did not add Refs. 1–4. We did, however, add the primary reference for IPOPT’s filter line search (Wächter and Biegler, 2006), which the reviewer mentions, and the interior-point discussion described in Concern 2.",
 "Section II-A cites Wächter and Biegler (2006) for the filter line search in nonlinear interior-point methods. Section III-E contrasts the boundary-following CSA path with the strictly feasible central path (shown in Fig. 1)."),
("Section III.B, feasibility and algorithmic order: checking infeasibility by enumerating all C(p, n−q) systems is wrong in principle; one must first search for a feasible solution, then the optimum, then alternative optima (Chinneck, 2008; Bertsekas, 1999; Polak, 1997).",
 "We thank the reviewer and have reorganized Section III-B in exactly this order: feasibility, then optimality and unboundedness, then alternative optima, citing Chinneck (2008) and Bertsekas (1999). We respectfully add one clarification, now stated in the paper: because the region includes x ≥ 0, it contains no line, so it is empty if and only if it has no vertex (Bertsimas and Tsitsiklis, Th. 2.6). Exhaustive enumeration is therefore an exact feasibility test, though an expensive one. We agree that in practice a feasible point should be found first by a phase-I method, and the paper now says so; this is what constrained steepest ascent does with its stage I.",
 "Section III-B is restructured into three numbered steps (feasibility; optimality and unboundedness with an exact ray test; alternative optima), citing Chinneck (2008) and Bertsekas (1999); Polak (1997) is cited for optimality conditions in Section III-C. We did not add the third reference listed under this comment (Theodorakatos and Babu, J. Phys. Conf. Ser., 2025), because it concerns global optimality in non-convex PMU placement, which is outside the scope of this paper (see Concerns 3 and 8)."),
("Alternative optima: reporting the tied vertices does not give the whole optimal face, which is the convex hull of those vertices; alternative optima are weak global or non-isolated optima.",
 "We agree. The optimal set is a face of the polyhedron. When the region is unbounded, it may also contain rays along which the objective is constant, so in general it is the convex hull of the tied vertices plus the cone of such rays.",
 "Section III-B, step 3, now defines the optimal face F = conv(V*) + cone(D⁰), states that every point of F is a global optimum and that the optima are not isolated when F has more than one point, and explains that the EVD reports V* and D⁰, which describe the whole face. Table II states for P5 that the optimal face is the segment between the two listed vertices."),
("Section III.C, Step 3: what kind of optimality is meant — local, global, or a KKT stationary point? Global optimality holds only because the problem is convex; please state this explicitly.",
 "We agree that the wording was too loose.",
 "Section III-C, Step 3, now states that in general KKT conditions identify only stationary points, that an LP is convex, that for a convex problem with linear constraints the KKT conditions are necessary and sufficient for global optimality (Bertsekas, 1999; Polak, 1997; Boyd and Vandenberghe, 2004), and hence that the point is a global optimum. The same convexity argument underlies the certificate in Section III-G."),
("Section IV.A: “Textbook Problems” is not standard terminology; they should be called benchmark problems, test instances or counterexamples. Small exercises are not enough to validate an algorithm; why were standard benchmarks such as Netlib not used?",
 f"We agree with both points. The eight Taha problems are now called test instances; their role is to exercise every branch of the two routes, not to benchmark them. We added the {V['n_netlib']} smallest Netlib instances, solved by constrained steepest ascent, by our tableau simplex and by HiGHS, with relative errors and step counts reported. We also added two new random families with equalities, mixed-sign data and degeneracy, for {V['n_rand']} random LPs in total.",
 f"Section IV-A uses the term “test instances”; Section IV-B, Table III and Section V-B add the Netlib results (CSA reached the HiGHS optimum on {V['netlib_ok']} of {V['n_netlib']} instances; the limits of our dense reference implementation are reported openly in Sections V-B and VI); Section IV-C and Table IV add the random families."),
("Fig. 1: the CSA paths change direction abruptly at the boundary. Please explain how the trajectory and the objective value behave in terms of piecewise convexity (or linearity) as the active set changes, and compare with strictly interior-point trajectories.",
 "We thank the reviewer for this helpful suggestion.",
 "The new Section III-E explains that the CSA path is piecewise linear, that the objective along it is a continuous, nondecreasing, piecewise linear function of arc length whose slope ||d|| can only decrease at a bend (a row is added) and increase only after a release, and contrasts this with the smooth, strictly feasible central path of an interior-point method, which converges to the analytic center of the optimal face as μ → 0. Fig. 1 now draws the central path of P1 together with the two CSA paths."),
("Conclusion: please explain how the Optimal PMU Placement problem in NLP exhibits the same behavior, with optimal solutions at vertices or edges of the polytope, in light of recent studies in Algorithms and Mathematics (MDPI); discuss piecewise convexity, QP and exact linearization, and how solutions on local convex manifolds preserve global behavior.",
 "We appreciate the suggestion, but PMU placement is a power-system problem with a different structure (it is usually formulated as a binary or integer program), and it is not related to the design-of-experiments question addressed here. Discussing it would take the paper away from its scope. We have instead removed the vague sentence in the original conclusion about extending the approach “to nonlinear models”, which seems to have prompted this comment, and replaced it with specific, scoped future work.",
 "Section VII now lists specific future work: a certificate valid after the data-dependent choice of the vertex, uncertain constraint coefficients, and second-order models when lack of fit is detected. We did not add the PMU references, for the reasons given above."),
("Second-order models for curved responses recall the search-arc method; please consider the Maratos–Mayne–Polak algorithm (Polak, 1997, Sec. 2.3).",
 "We thank the reviewer. In response surface methodology, a “second-order model” means a quadratic regression model fitted to designed runs; it is not a search-arc method. We have made this meaning explicit and now test it: strategy S2+ switches to a model with quadratic terms when the lack-of-fit test rejects. Because the paper does not use SQP or search arcs, we did not add a discussion of the Maratos–Mayne–Polak algorithm. Polak (1997) is cited for optimality conditions.",
 "Section III-F defines S2+, and Section V-D and Table VI report its results. Section VI explains when second-order RSM is needed."),
("Most references date back to the 20th century, with virtually no recent literature (and a formatting merge between references [18] and [19]). [Additional question 5a: remove all references older than 10–15 years.]",
 f"We agree that recent literature was missing, and we have added {NADD} references, about half of them published since 2006, on interior-point and first-order LP methods, OCBA and the knowledge gradient, optimal design algorithms, generalized RSM, prescriptive analytics, simulation experiments and heteroscedasticity-consistent inference. We respectfully kept the foundational references (for example Dantzig, Box and Wilson, Rosen, McLean and Anderson, Kiefer and Wolfowitz, Bland), because they are the original sources of the methods the paper uses, and IEEE citation practice is to credit original sources. We also checked the bibliography item by item; every entry is a separate item in the revised list.",
 f"The reference list has been updated ({NREF} entries, {NADD} of them new). Each entry was checked against the publisher’s record."),
("Summary: the manuscript confuses deterministic LP with stochastic and nonconvex optimization; the statements on KKT conditions, feasibility, alternative optima and IPMs are incomplete or inaccurate; validation relies only on elementary exercises.",
 "Each of these points is addressed above: the deterministic and noisy settings are separated (Concern 1); the KKT, feasibility, alternative-optima and IPM statements have been corrected and expanded (Concerns 2, 4, 5, 6); and the validation now includes Netlib instances and three random families (Concern 7).",
 "See the actions listed under Concerns 1–7."),
]
for k, (t, r, a) in enumerate(R1, 1):
    concern(1, k, t, r, a)

# ------------------------------------------------------------------ Reviewer 2
s1 = e4["stage1"]
R2 = [
("Major 1, novelty and positioning: Proposition 1 restates the classical active-set view of simplex (Rosen; Best and Ritter, 1985; Nocedal and Wright, 2006); EVD on a general LP is the enumeration of basic solutions. Present both as known results restated for DOE users, and make the noisy-objective study the core.",
 "We fully agree and thank the reviewer for this clear guidance, which shaped the revision.",
 "Title, abstract, Section I (contributions) and Section II-D now present the EVD and Proposition 1 as known results restated for DOE users, citing Rosen (1960), Best and Ritter (1985) and Nocedal and Wright (2006). The noisy-objective study is now the core: it has a new method (the statistical KKT certificate and the sequential design S4, Sections III-F to III-H) and new experiments (Section V-D, Tables V–VI, Fig. 3)."),
("Major 2, statement and proof of Proposition 1: only a sketch is given; the induction needs nondegenerate visited vertices, identical tie-breaking in the release step and the ratio test, and a stated scaling, since Dantzig’s rule depends on units and RSM codes factors to [−1, 1]. Give a full proof and state that stage I and the degenerate case are not covered.",
 "We agree on every point.",
 "Section III-D now states Proposition 1 with assumptions (A1) vertex start, (A2) nondegenerate visited vertices, (A3) a unique most-negative multiplier, and the row scaling of the tableau; adds Lemma 1 (multiplier = minus reduced cost) with proof; gives a full induction proof; and explains after the proof why scaling matters (coding factors to [−1, 1] would change the path), and that stage I and degenerate vertices (Bland’s rule) are not covered. Section V-C reports how often the paths still coincide in those cases (family C: all 480; family B: " + f"{sum(x['same'] for x in e2 if x['family']=='B')}" + " of 480)."),
("Major 3, artificial ranges: U_j = 10 max(|h|, |e|, 1) is not a valid bound (counterexamples given). Use a valid bound or an exact ray test. Section III-C should match Table 2, where CSA flags P6 by range expansion and takes 3 stages against 2 pivots.",
 "We thank the reviewer for the counterexamples, which are correct. We have removed the artificial ranges entirely, so both routes now solve the original LP.",
 "Section III-A states that no artificial ranges are added. Section III-B adds an exact ray test: the extreme rays of the recession cone are enumerated, and the LP is unbounded if and only if some ray improves the objective. Section III-C states that CSA declares unboundedness exactly when the ratio test finds no blocking row along an improving direction. In Table II, CSA now flags P6 in 2 stages, the same as the 2 simplex pivots, and the text matches the table."),
("Major 4, design of E3: responses were generated exactly from the fitted first-order model, so pooling must beat per-vertex means. Add misspecified responses (curvature, heteroscedasticity) with the power of the lack-of-fit test, a stronger baseline (e.g., OCBA or the knowledge gradient), Monte Carlo intervals and a decision-relevant noise measure.",
 "We agree that the original study could only confirm what its design implied, and we have added all four elements. The results are reported in full, including where the model-based strategies lose.",
 f"Section IV-D and Table VI add curved responses (γ = 5, 15, 30% of the range, with interior optima at the larger values) and heteroscedastic responses (standard deviation from 0.25σ to 1.75σ), with the power of the lack-of-fit test and an HC3 version of the certificate. OCBA (Chen et al., 2000) is added as a baseline throughout; the knowledge gradient is discussed as a limitation in Section VI. All means carry 95% Monte Carlo half-widths (Fig. 3, Table V caption). The decision-relevant noise scale is Δ, the gap between the optimum and its best adjacent vertex; Table V reports σ/Δ. The main new findings are that OCBA does not close the gap to the model-based strategies, that under strong curvature pick-the-winner can win (P1), and that the lack-of-fit test detected strong curvature in only {V['lof_lo']}–{V['lof_hi']}% of studies (Section V-D and Section VI)."),
("Major 5, scalability and details of S2 and S3: both need the full vertex list and inherit the combinatorial cost beyond about six variables. Show how designs can be built without full enumeration and test at least one problem with n ≥ 10. Specify the greedy exchange and the budget split, and discuss that S3 leaves a single degree of freedom for lack of fit.",
 "We agree.",
 "Section III-H describes designs without full enumeration (vertices sampled by solving the LP with random objectives; S4 needs only the current vertex, its edges and adjacent vertices from the ratio test). P9, a 12-variable production problem, is added (Table I, Section V-D, right panel of Fig. 3); S4 had the lowest loss there. Section III-F specifies the Fedorov-type exchange maximizing |XᵀX| (citing Fedorov, 1972; Cook and Nachtsheim, 1980), the even budget split, OCBA’s batches, S4’s split (half the budget on the first stage), and states that S3’s n+2 points leave one degree of freedom for lack of fit."),
("Major 6, worked example: the model passes every check (R² = 0.938, lack-of-fit p = 0.82) yet selects a non-optimal vertex; the diagnostics assess the model, not the decision. An interval for the reduced cost of x3 against x4 includes zero and would have flagged it; please formalize such a check. Report the loss consistently (0.57% by Eq. (5), not 0.9%).",
 "We thank the reviewer for this insight, which became the main new contribution of the revision. The statistical KKT certificate (Section III-G) formalizes exactly this check for every edge of the chosen vertex simultaneously, and Proposition 2 states its guarantee for a fixed vertex. The data of the worked example are unchanged (the first-stage numbers reproduce the original submission).",
 f"Section V-E and the new Table VIII apply the certificate to the worked example: all four t-ratios are below the Bonferroni critical value {s1['tq']:.2f}, and the smallest ({min(s1['lam_t']):.2f}) belongs to the pants–gloves edge on which the plan is wrong (estimated gain {s1['gain'][3]:,.0f} ± {s1['gain_se'][3]:,.0f}, true gain +{s1['true_gain'][3]:,.0f}). Four follow-up pairs of runs along that edge are also reported. The loss is now reported as {s1['loss_eq5']:.2f}% by Eq. (8) (the loss equation of the revised paper) and, separately and clearly labeled, as {100 - s1['pct_of_opt']:.1f}% of the optimal profit."),
("Major 7, random test set (E2): clarify whether all entries of A below 0.05 are zeroed or only |a_ij| < 0.05; the former leaves A ≥ 0. With b > 0 the instances are nondegenerate packing LPs that satisfy Proposition 1 by construction. Small instances with equalities, mixed-sign b and degeneracy would test stage I and the interior start.",
 "The reviewer is right: all entries below 0.05, including every negative draw, were set to zero, so A ≥ 0. We now state this explicitly and describe this family as the setting of Proposition 1. We added two families that test what the reviewer describes.",
 f"Section IV-C now defines family A (packing, A ≥ 0, as before), family B (general: mixed-sign sparse A, mixed-sign right-hand sides, equality rows; stage I needed in {sum(x['stage_I'] for x in e2 if x['family']=='B')} of 480 LPs) and family C (degenerate). Table IV and Fig. 2 report the results; all {V['n_rand']} LPs were solved correctly by all three methods."),
("Minor 1: the abstract runs to about 295 words; IEEE Access asks for 150–250 words.",
 "Thank you.", "The abstract has been rewritten as a single paragraph of fewer than 250 words."),
("Minor 2: “2 to 7 times” — state the range per strategy and noise level in the abstract, Table 5 and the conclusion.",
 "We agree that a single range hid the differences between strategies.",
 f"Table V now gives the loss of every strategy at every noise level and replication level; the text of Section V-D states the ranges per comparison (relative to pick-the-winner: {V['ratio_lo']}–{V['ratio_hi']} times; relative to OCBA: {V['ratio_oc_lo']}–{V['ratio_oc_hi']} times, over σ = 5–20%). The abstract and conclusion state the range with its scope."),
("Minor 3: RSM terminology. With known coefficients CSA needs no runs, so “each move is one confirmation run” is misleading; in S2 and S3 any LP solver gives the same plan. Clarify which runs each scenario requires.",
 "We agree.", "Section III-C now states that with known coefficients CSA is an algorithm and needs no runs, and that in the noisy setting CSA only optimizes the fitted model, where any LP solver gives the same plan. Section III-F lists the runs of each strategy."),
("Minor 4: define “overall centroid”.", "Thank you.", "Section III-F defines the centroid as the average of the extreme vertices, as in the mixture literature (Snee and Marquardt, 1974), and notes that it lies in the region by convexity."),
("Minor 5: state the numerical tolerances for rank, feasibility and duplicate detection, and how degenerate vertices are counted.",
 "Thank you.", "Section III-B states the tolerances (condition number above 10¹⁰; feasibility within 10⁻⁷(1+|b_i|); duplicates within 10⁻⁷(1+|x_j|)) and that a degenerate vertex is counted once; Table IV reports the mean number of degenerate vertices."),
("Minor 6: state that the routes solve the range-restricted LP (1), which coincides with the original LP only when no artificial bound is active.",
 "Thank you. Since the artificial bounds have been removed (Major 3), both routes now solve the original LP.", "Section III-A states this and explains the change from the first version."),
("Minor 7: EVD coverage in E2 could run up to n = 6 when m = n but only up to n = 5 when m = 2n; state this precisely.",
 "Thank you. Without the artificial range rows the candidate counts changed, and the coverage is now stated precisely.",
 "Section V-C states the largest n at which EVD ran for m = n and for m = 2n under the limit of 30,000 systems, and how many LPs it solved."),
("Minor 8: the text discusses r = 1 and r = 4 but only r = 2 is shown; add these results.",
 "Thank you.", "Table V reports r = 1, 2 and 4 for every problem and noise level from 5% to 20%; all results, including σ = 1% and 40%, are in the code repository."),
("Minor 9: in Fig. 2(a) the simplex and vertex-start CSA curves coincide exactly; say so or use offset markers.",
 "Thank you.", "Fig. 2(a) uses open circles and crosses so that both are visible, and the caption states that they coincide in every instance. Fig. 3 uses slightly offset markers."),
("Minor 10: problem order — use one order throughout.", "Thank you.", "Numerical order (P1, P7, P8, then P9) is used in every table, figure and paragraph."),
("Minor 11: Table 1, P5 — list the optimal vertices.", "Thank you.", "Tables I and II list both optimal vertices of P5, (0, 2.5) and (3, 1), and describe the optimal face."),
("Minor 12: use “tableau simplex” consistently.", "Thank you.", "The term “tableau simplex” is now used throughout for the method and our implementation; the generic “simplex method” appears only when referring to the literature."),
("Minor 13: D-optimal design references — cite e.g. Fedorov (1972), Cook and Nachtsheim (1980), or Atkinson, Donev and Tobias (2007).",
 "Thank you; all three are relevant and have been added.", "Sections II-C and III-F cite Fedorov (1972), Cook and Nachtsheim (1980) and Atkinson et al. (2007)."),
("Minor 14: related work would benefit from RSM on constrained problems (Angün et al., 2009) and the optimal-learning literature (Powell and Ryzhov, 2012).",
 "Thank you; both are relevant and have been added.", "Section II-B discusses Angün et al. (2009), whose interior-point-type search direction is the interior counterpart of our boundary-following path; Section II-E discusses Powell and Ryzhov (2012), together with OCBA and the knowledge gradient."),
("Minor 15: template placeholders — the running footer “VOLUME 11, 2023” and the DOI 10.1109/ACCESS.2024.0429000 are template leftovers.",
 "Thank you. These fields come from the official IEEE Access template and are filled in by IEEE at publication.",
 "To avoid confusion, the footer now reads “VOLUME XX, 2026” and the DOI line shows a placeholder."),
("Minor 16: reproducibility — ensure the repository contains one script per table and figure.",
 "Thank you for the kind words on the open code.",
 "Release v2.0.0 contains one script per table and figure (table_I.py … table_VII_VIII.py, fig_1.py … fig_3.py), the experiment scripts e1.py … e5.py, a quick verify.py, and build_paper.py, which fills every number in the manuscript from the result files. The release is archived on Zenodo under a new version DOI."),
]
for k, (t, r, a) in enumerate(R2, 1):
    concern(2, k, t, r, a)

d.save(OUT)
print("saved", OUT)
