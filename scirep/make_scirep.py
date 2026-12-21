"""Build the Scientific Reports manuscript (main.tex) and Supplementary Information (supplementary.tex)
from results/*.json. Run from anywhere: python scirep/make_scirep.py, then pdflatex supplementary.tex and
main.tex twice each inside scirep/ (figures are taken from ../results/)."""
import re, json, subprocess, sys, os
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
def wrap(x):
    x = re.sub(r'(\\begin\{tabular\})', r'\\begin{adjustbox}{max width=\\textwidth}\1', x)
    return x.replace(r'\end{tabular}', r'\end{tabular}\end{adjustbox}')

subprocess.run([sys.executable, 'build_paper.py', os.path.join(HERE, 'template.tex'), os.path.join(HERE, '_filled.tex')], cwd=ROOT, check=True, capture_output=True)
t = open(os.path.join(HERE, '_filled.tex')).read()
# pull SI tables out of the generator's values (re-run generator on a tiny template)
open(os.path.join(HERE, '_si_tpl.tex'), 'w').write('«TAB_PROBLEMS»\n@@SPLIT@@\n«TAB_E1»\n@@SPLIT@@\n«TAB_NETLIB»\n@@SPLIT@@\n«TAB_ANOVA»')
subprocess.run([sys.executable, 'build_paper.py', os.path.join(HERE, '_si_tpl.tex'), os.path.join(HERE, '_si_filled.tex')], cwd=ROOT, check=True, capture_output=True)
si_tabs = open(os.path.join(HERE, '_si_filled.tex')).read().split('@@SPLIT@@')
SI = ['problems', 'e1', 'netlib', 'anova']
for k in SI:
    t = t.replace(r'Table~\ref{tab:%s}' % k, r'Supplementary Table~\ref{SI-tab:%s}' % k)
assert not re.search(r'tab:(problems|e1|netlib|anova)\}', t.replace('SI-tab', 'XX')), 'SI table ref left'
t = t.replace(r'\begin{table*}', r'\begin{table}').replace(r'\end{table*}', r'\end{table}')
t = t.replace(r'\begin{table}[!t]', r'\begin{table}[!htb]')
# references in order of first citation
refs = json.load(open(os.path.join(HERE, 'refs_nature.json')))
body = t.split('@@BIB@@')[0]
order = []
for grp in re.findall(r'\\cite(?:\[[^\]]*\])?\{([^}]*)\}', body):
    for k in grp.split(','):
        k = k.strip()
        if k not in order: order.append(k)
missing = [k for k in order if k not in refs]; unused = [k for k in refs if k not in order]
print('cited', len(order), 'missing', missing, 'uncited', unused)
bib = '\\begin{thebibliography}{99}\n' + '\n'.join('\\bibitem{%s} %s' % (k, refs[k]) for k in order) + '\n\\end{thebibliography}'
t = t.replace('\\bibliographystyle{unsrt}\n', '').replace('@@BIB@@', '\\section*{References}\\vspace{-2.5em}\n\\renewcommand{\\refname}{}\n' + bib if False else bib)
t = wrap(t)
t = t.replace(r'p{2.3cm}p{2.1cm}p{3.6cm}', r'>{\raggedright\arraybackslash}p{4.2cm}>{\raggedright\arraybackslash}p{4.2cm}>{\raggedright\arraybackslash}p{6.8cm}')
t = t.replace('{fig1_reddy.pdf}', '{../results/fig1_reddy.pdf}').replace('{fig2_scaling.pdf}', '{../results/fig2_scaling.pdf}').replace('{fig3_noise.pdf}', '{../results/fig3_noise.pdf}')
open(os.path.join(HERE, 'main.tex'), 'w').write(t)
# Supplementary
siref = {}
si_body = '\n\n'.join(si_tabs)
si_body = wrap(si_body).replace(r'\ref{eq:', r'\ref{M-eq:').replace(r'\begin{table*}', r'\begin{table}').replace(r'\end{table*}', r'\end{table}').replace('[!t]', '[!htb]')
for k in SI:
    si_body = si_body.replace(r'\label{tab:%s}' % k, r'\label{tab:%s}' % k)
cites = []
for grp in re.findall(r'\\cite\{([^}]*)\}', si_body):
    for k in grp.split(','):
        if k.strip() not in cites: cites.append(k.strip())
sbib = '\\begin{thebibliography}{9}\n' + '\n'.join('\\bibitem{%s} %s' % (k, refs[k]) for k in cites) + '\n\\end{thebibliography}'
si = r'''\documentclass[11pt]{article}
\usepackage[a4paper,margin=2.2cm]{geometry}
\usepackage[T1]{fontenc}
\usepackage{mathptmx}
\usepackage{amsmath,amssymb}
\usepackage[labelfont=bf,labelsep=period,font=small]{caption}
\usepackage{xr}\n\usepackage{adjustbox}
\externaldocument[M-]{main}
\renewcommand{\thetable}{S\arabic{table}}
\makeatletter\renewcommand\@biblabel[1]{#1.}\makeatother
\begin{document}
\begin{center}
{\large\bfseries Supplementary Information\par}\vspace{6pt}
{\bfseries Design of experiments as a lens on linear programming: vertex designs, steepest ascent and certified decisions under noisy objectives\par}\vspace{6pt}
Ahmed Salem Alhasani\\ {\small Department of Mechanical and Industrial Engineering, College of Engineering and Computing at Al-Qunfudhah, Umm Al-Qura University, Makkah, Saudi Arabia. Email: ashasani@uqu.edu.sa}
\end{center}
\noindent This file contains Supplementary Tables S1--S4, referred to in the main text: the test instances (S1), the results on the deterministic test instances (S2), the Netlib results (S3) and the analysis of variance of the worked example (S4). Equation numbers refer to the main text. References are numbered separately for this file.
''' + si_body + '\n\n\\renewcommand{\\refname}{Supplementary references}\n' + sbib + '\n\\end{document}\n'
open(os.path.join(HERE, 'supplementary.tex'), 'w').write(si)
