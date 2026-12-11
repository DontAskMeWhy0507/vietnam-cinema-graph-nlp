"""
generate_arxiv_report.py
Sinh bao cao chuan arXiv Preprint (BAO_CAO_CUOI_KY_ARXIV.tex & .pdf)
va dong goi arxiv_submission.zip san sang nop len arXiv.org truoc han 20/12/2026.
"""

from __future__ import annotations

import os
import re
import sys
import zipfile

if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass

SRC_DIR = os.path.dirname(os.path.abspath(__file__))
if SRC_DIR not in sys.path:
    sys.path.insert(0, SRC_DIR)

from generate_final_latex_report import generate_final_report

ROOT_DIR = os.path.dirname(SRC_DIR)
REPORTS_DIR = os.path.join(ROOT_DIR, "reports")
FIG_DIR = os.path.join(REPORTS_DIR, "figures")
ARXIV_TEX = os.path.join(REPORTS_DIR, "BAO_CAO_CUOI_KY_ARXIV.tex")
ARXIV_ZIP = os.path.join(REPORTS_DIR, "arxiv_submission.zip")


ARXIV_PREAMBLE = r"""\documentclass[11pt,a4paper]{article}
\usepackage{fontspec}
\setmainfont{cmunrm.otf}[
  BoldFont=cmunbx.otf,
  ItalicFont=cmunti.otf,
  BoldItalicFont=cmunbi.otf
]
\setmonofont{cmuntt.otf}[
  Scale=0.90,
  BoldFont=cmuntb.otf
]
\usepackage[vietnamese]{babel}
\usepackage{amsmath,amssymb}
\usepackage{booktabs}
\usepackage{geometry}
\usepackage{graphicx}
\usepackage{float}
\usepackage{fancyhdr}
\usepackage{titlesec}
\usepackage[hidelinks]{hyperref}
\usepackage{xurl}
\usepackage{array}
\usepackage{tabularx}
\usepackage{listings}

\geometry{top=0.9in, bottom=0.9in, left=0.88in, right=0.88in}
\setlength{\emergencystretch}{2.5em}
\setlength{\headheight}{14pt}
\sloppy

% arXiv Preprint Running Header
\pagestyle{fancy}
\fancyhf{}
\fancyhead[L]{\small\textit{CinemaPulse VN: Social Listening GraphRAG \& SNA}}
\fancyhead[R]{\small\textsc{A Preprint}}
\fancyfoot[C]{\thepage}
\renewcommand{\headrulewidth}{0.4pt}

\titleformat{\section}{\large\bfseries}{\thesection}{0.7em}{}
\titleformat{\subsection}{\normalsize\bfseries}{\thesubsection}{0.6em}{}

\newcolumntype{L}{>{\raggedright\arraybackslash}X}
\newcolumntype{P}[1]{>{\raggedright\arraybackslash}p{#1}}
\let\oldunderscore\_
\renewcommand{\_}{\oldunderscore\hspace{0pt}}

\graphicspath{{figures/}{./}}

\begin{document}

% ==================== arXiv PREPRINT TITLE BLOCK ====================
\thispagestyle{plain}
\begin{center}
  \rule{\textwidth}{2pt}\\[0.35cm]
  {\LARGE\bfseries CinemaPulse VN: Enriching Vietnamese Cinema Knowledge Graphs for Social Listening via Multi-Hop GraphRAG and Small Language Models}\\[0.22cm]
  {\large\textit{Hệ thống Lắng nghe Mạng xã hội Điện ảnh -- Sân khấu Việt Nam trên Đồ thị Tri thức, GraphRAG Multi-hop và SLM Spark-X2.6-4B}}\\[0.25cm]
  \rule{\textwidth}{0.8pt}\\[0.35cm]
  {\scshape A Preprint — Final Project Report (Group 10, INT3228E)}\\[0.35cm]
  \begin{tabular}{c@{\hspace{1.8cm}}c}
    \textbf{Vũ Tiến Tuấn Trung} & \textbf{Đặng Anh Quế} \\
    Student ID: 23020576 (50\% Contribution) & Student ID: 23020565 (50\% Contribution) \\
    \multicolumn{2}{c}{\small Faculty of Information Technology, VNU University of Engineering and Technology (UET)} \\
    \multicolumn{2}{c}{\small GitHub: \url{https://github.com/DontAskMeWhy0507/vietnam-cinema-graph-nlp}}
  \end{tabular}\\[0.25cm]
  {\small Hà Nội, \today}
\end{center}
\vspace{0.2cm}

\begin{abstract}
We present \textit{CinemaPulse VN}, an end-to-end Social Listening and Multi-hop Knowledge Graph Reasoning system for Vietnamese Cinema and Theatre. Starting from a baseline Vietnamese Wikipedia network (2,928 nodes, 21,383 edges), we enrich the Knowledge Graph with 180 full-text articles crawled from 10 official Vietnamese RSS news feeds and 666 additional Wikipedia \texttt{AWARDED\_AT} relations. Our \texttt{CanonicalEntityLinker} resolves 55 duplicate artist variants and filters structural anchors, while a 3-tier Hybrid NER model (\texttt{GroupShuffleSplit} 80/20) achieves \textbf{97.48\% accuracy} (\textbf{97.03\% Macro F1}) and a masked-entity Supervised Relation Extractor with a directional grammar guard achieves \textbf{96.05\% accuracy} (\textbf{93.29\% Macro F1}). The unified Knowledge Graph spans \textbf{3,091 nodes} (6 labels) and \textbf{24,193 directed edges} (14 relation types) with zero schema errors, \textbf{100.0\%} stratified evidence precision ($N=420$), \textbf{PABAK = 1.0}, and \textbf{Balanced Cohen's $\kappa = 1.0$}. On the enriched entity network, we empirically prove the \textit{Small-World} property against 10 Erdős--Rényi baselines ($L=3.4135$, $C=0.4516$, $\sigma = 69.88 \gg 1$, with \textbf{99.44\%} of pairs connected within $\le 6$ hops), validate PageRank stability ($\rho > 0.999$), detect Louvain communities ($Q = 0.5144$), and extract the maximal core ($k_{\max}=18$, 54 core entities). Finally, we deploy the $\le 9$B Small Language Model \texttt{XHToken/Spark-X2.6-4B} (4.1B parameters) on Google Colab via \texttt{google-colab-cli} coupled with a 1--3 hop GraphRAG engine and an interactive 5-tab web platform.
\end{abstract}

\noindent\textbf{Keywords:} Knowledge Graph Enrichment, Social Network Analysis, Small-World Network, Social Listening, Multi-Hop GraphRAG, Small Language Model, Vietnamese NLP.

\vspace{0.3cm}
"""

ARXIV_BIBLIOGRAPHY = r"""
\begin{thebibliography}{9}
\bibitem{watts1998}
D.~J. Watts and S.~H. Strogatz, ``Collective dynamics of `small-world' networks,'' \textit{Nature}, vol.~393, no.~6684, pp.~440--442, 1998.

\bibitem{humphries2008}
M.~D. Humphries and K.~Gurney, ``Network `small-world-ness': A quantitative method for determining canonical network equivalence,'' \textit{PLoS ONE}, vol.~3, no.~4, p.~e0002051, 2008.

\bibitem{blondel2008}
V.~D. Blondel, J.-L. Guillaume, R.~Lambiotte, and E.~Lefebvre, ``Fast unfolding of communities in large networks,'' \textit{Journal of Statistical Mechanics: Theory and Experiment}, no.~10, p.~P10008, 2008.

\bibitem{newman2006}
M.~E.~J. Newman, ``Modularity and community structure in networks,'' \textit{Proceedings of the National Academy of Sciences}, vol.~103, no.~23, pp.~8577--8582, 2006.

\bibitem{lewis2020}
P.~Lewis et~al., ``Retrieval-augmented generation for knowledge-intensive NLP tasks,'' in \textit{Advances in Neural Information Processing Systems (NeurIPS)}, vol.~33, pp.~9459--9474, 2020.

\bibitem{edge2024}
D.~Edge et~al., ``From local to global: A Graph RAG approach to query-focused summarization,'' \textit{arXiv preprint arXiv:2404.16130}, 2024.

\bibitem{sparkx26}
XHToken Team, ``Spark-X2.6-4B: Compact Reasoning Language Model (4.1B Parameters, Apache-2.0),'' Hugging Face Model Hub, 2026. \url{https://huggingface.co/XHToken/Spark-X2.6-4B}
\end{thebibliography}

\end{document}
"""


def build_arxiv_report() -> str:
    main_tex_path = generate_final_report()
    with open(main_tex_path, mode="r", encoding="utf-8") as f:
        full_tex = f.read()

    m_start = re.search(r"\\section\{Tổng quan Bài toán Cuối kỳ và Phân công Nhóm\}", full_tex)
    m_end = re.search(r"\\end\{document\}", full_tex)
    if not m_start or not m_end:
        raise RuntimeError("Could not locate body section boundaries in BAO_CAO_CUOI_KY_SNA.tex")

    body = full_tex[m_start.start() : m_end.start()].strip()
    arxiv_src = ARXIV_PREAMBLE + "\n" + body + "\n" + ARXIV_BIBLIOGRAPHY

    with open(ARXIV_TEX, mode="w", encoding="utf-8") as f:
        f.write(arxiv_src)
    print(f"[arXivLaTeX] Generated {ARXIV_TEX} ({len(arxiv_src):,} chars)")

    # Package clean arXiv submission archive (tex + figures/)
    with zipfile.ZipFile(ARXIV_ZIP, mode="w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.write(ARXIV_TEX, arcname="BAO_CAO_CUOI_KY_ARXIV.tex")
        for fn in sorted(os.listdir(FIG_DIR)):
            if fn.startswith(("final_", "webapp_tab")) and fn.endswith((".pdf", ".png")):
                zf.write(os.path.join(FIG_DIR, fn), arcname=f"figures/{fn}")
    print(f"[arXivPackage] Created {ARXIV_ZIP} ({os.path.getsize(ARXIV_ZIP)/1024:.1f} KB)")
    return ARXIV_TEX


if __name__ == "__main__":
    build_arxiv_report()
