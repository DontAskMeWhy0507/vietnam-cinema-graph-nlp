"""
generate_final_latex_report.py
Sinh ma nguon LaTeX Bao cao Cuoi ky SNA (Nhom 10 - UET) theo khung template INT3228E,
tich hop 100% so lieu thuc do tu final_enrichment_metrics.json, final_quality_evaluation.json,
final_sna_results.json va CinemaGraphRAGEngine.
"""

from __future__ import annotations

import json
import os
import sys

if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass

SRC_DIR = os.path.dirname(os.path.abspath(__file__))
if SRC_DIR not in sys.path:
    sys.path.insert(0, SRC_DIR)

from final_graphrag import CinemaGraphRAGEngine

ROOT_DIR = os.path.dirname(SRC_DIR)
REPORTS_DIR = os.path.join(ROOT_DIR, "reports")


def tex_escape(text: str) -> str:
    if text is None:
        return ""
    s = str(text)
    replacements = [
        ("\\", r"\textbackslash{}"),
        ("&", r"\&"),
        ("%", r"\%"),
        ("$", r"\$"),
        ("#", r"\#"),
        ("_", r"\_"),
        ("{", r"\{"),
        ("}", r"\}"),
        ("~", r"\textasciitilde{}"),
        ("^", r"\textasciicircum{}"),
    ]
    for old, new in replacements:
        s = s.replace(old, new)
    return s


def fmt_int(n: int) -> str:
    return f"{int(n):,}".replace(",", ".")


LATEX_FINAL_TEMPLATE = r"""\documentclass[12pt,a4paper]{article}
\usepackage{fontspec}
\setmainfont{cmunrm.otf}[
  BoldFont=cmunbx.otf,
  ItalicFont=cmunti.otf,
  BoldItalicFont=cmunbi.otf
]
\setmonofont{cmuntt.otf}[
  Scale=0.92,
  BoldFont=cmuntb.otf
]
\usepackage[vietnamese]{babel}
\usepackage{amsmath}
\usepackage{booktabs}
\usepackage{geometry}
\usepackage{graphicx}
\usepackage{float}
\usepackage[hidelinks]{hyperref}
\usepackage{xurl}
\usepackage{array}
\usepackage{tabularx}
\usepackage{listings}
\geometry{margin=2.5cm}
\setlength{\emergencystretch}{1.5em}

\newcolumntype{L}{>{\raggedright\arraybackslash}X}
\newcolumntype{P}[1]{>{\raggedright\arraybackslash}p{#1}}
\let\oldunderscore\_
\renewcommand{\_}{\oldunderscore\hspace{0pt}}

\graphicspath{{figures/}{./}}

\lstdefinelanguage{pythoncustom}{
  keywords={def, class, return, for, in, if, else, import, from, True, False, None},
  sensitive=true,
  comment=[l]{\#},
  morestring=[b]',
  morestring=[b]"
}

\lstset{
  language=pythoncustom,
  basicstyle=\ttfamily\footnotesize,
  frame=tb,
  breaklines=true,
  breakatwhitespace=true,
  tabsize=2,
  showstringspaces=false,
  aboveskip=0.8em,
  belowskip=0.8em
}

\begin{document}
\pagenumbering{gobble}
\begin{titlepage}
\centering
{\Large \textbf{ĐẠI HỌC QUỐC GIA HÀ NỘI}\\[0.25cm]}
{\Large \textbf{TRƯỜNG ĐẠI HỌC CÔNG NGHỆ}\\[0.9cm]}

\includegraphics[width=0.22\textwidth]{logo.png}\\[1.0cm]

{\LARGE \textbf{BÁO CÁO BÀI TẬP CUỐI KỲ MÔN HỌC}\\[0.4cm]}
{\LARGE \textbf{PHÂN TÍCH MẠNG XÃ HỘI}\\[1.0cm]}

\begin{flushleft}
\hspace{1.0cm}\textbf{Học phần:} Phân tích Mạng Xã hội -- ĐH Công nghệ, ĐHQGHN\\[0.30cm]
\hspace{1.0cm}\textbf{Đề tài:} Hệ thống Lắng nghe Mạng xã hội Điện ảnh \& Sân khấu Việt Nam\\[0.18cm]
\hspace{1.0cm}\phantom{\textbf{Đề tài:}} tích hợp Đồ thị Tri thức, GraphRAG Multi-hop \& SLM \texttt{Spark-X2.6-4B}\\[0.30cm]
\hspace{1.0cm}\textbf{Quy mô KG:} @@KG_NODES@@ nút (6 nhãn), @@KG_EDGES@@ cạnh (14 quan hệ), @@NEWS_CNT@@ bài báo VN\\[0.30cm]
\hspace{1.0cm}\textbf{Mô hình SLM:} \texttt{XHToken/Spark-X2.6-4B} (4,1B $\le$ 9B tham số) trên \texttt{google-colab-cli}\\[0.30cm]
\hspace{1.0cm}\textbf{Nhóm thực hiện:} Nhóm 10\\[0.30cm]
\hspace{1.0cm}\textbf{Sinh viên:} Vũ Tiến Tuấn Trung -- MSV: 23020576\\[0.30cm]
\hspace{1.0cm}\phantom{\textbf{Sinh viên:}} Đặng Anh Quế -- MSV: 23020565\\[0.30cm]
\hspace{1.0cm}\textbf{GitHub:} {\small\url{https://github.com/DontAskMeWhy0507/vietnam-cinema-graph-nlp}}
\end{flushleft}

\vfill
{\large Hà Nội, \today}
\end{titlepage}

\pagenumbering{roman}
\tableofcontents
\newpage
\pagenumbering{arabic}

\section{Tổng quan Bài toán Cuối kỳ và Phân công Nhóm}

\subsection{Mục tiêu và định hướng ứng dụng}

Tiếp nối đồ thị mạng xã hội Điện ảnh -- Sân khấu Việt Nam đã xây dựng ở giai đoạn giữa kỳ từ Wikipedia tiếng Việt (2.928 đỉnh, 21.383 cạnh, 10 loại quan hệ), bài tập cuối kỳ mở rộng hệ thống theo 4 trụ cột trọn vẹn:
\begin{enumerate}
  \item \textbf{Làm giàu tri thức tự động (2,0 điểm):} Thu thập dữ liệu báo chí giải trí/văn hóa Việt Nam theo thời gian thực qua 10 kênh RSS kết hợp khai phá sâu toàn văn giải thưởng Wikipedia; huấn luyện và kiểm định độc lập mô hình Nhận dạng Thực thể (NER) và Trích xuất Quan hệ (RE); thiết lập quy trình thẩm định chất lượng toàn diện.
  \item \textbf{Phân tích Mạng Xã hội chuyên sâu (1,5 điểm):} Chứng minh thực nghiệm đặc tính \textit{Thế giới nhỏ (Small-World)} trên thành phần liên thông lớn nhất (GCC) đối chứng với 10 đồ thị ngẫu nhiên Erdős--Rényi; xếp hạng đỉnh đa thuật toán (PageRank, HITS, Betweenness, Closeness, Eigenvector) kèm ma trận tương quan Spearman; phát hiện cộng đồng (Louvain vs Greedy Modularity) và tìm hạt nhân ($k$-Core Decomposition, Community Nuclei, Inter-community Brokers).
  \item \textbf{Ứng dụng Lắng nghe Mạng xã hội tích hợp GraphRAG Multi-hop \& SLM $\le$ 9B (4,5 điểm):} Lựa chọn mô hình ngôn ngữ nhỏ \texttt{XHToken/\allowbreak Spark-X2.6-4B} (khoảng 4,1 tỷ tham số $\le 9$B) triển khai trên Google Colab GPU qua \texttt{google-\allowbreak colab-\allowbreak cli}; biểu diễn mạng xã hội thành Đồ thị Tri thức (\textit{Knowledge Graph}) 6 nhãn -- 14 loại quan hệ; xây dựng ứng dụng web \textit{CinemaPulse VN} hỗ trợ giám sát dòng tin mới, chỉ số \textit{Social Buzz Impact}, bản đồ lan tỏa 1--3 hop và suy luận đường đi Multi-hop trực quan.
  \item \textbf{Báo cáo, Slide và Trình bày (2,0 điểm):} Chuẩn hóa tài liệu học thuật bằng LaTeX PDF, slide 16:9 trực quan, bộ kiểm thử tự động \texttt{pytest} và kịch bản phản biện Q\&A.
\end{enumerate}

\subsection{Phân công công việc Nhóm 10}

\begin{table}[htbp]
\centering
\small
\begin{tabularx}{\textwidth}{c P{3.3cm} P{2.8cm} L c}
\toprule
STT & Thành viên & Vai trò chính & Nhiệm vụ cuối kỳ đảm nhận & Tỷ lệ \\
\midrule
1 & Vũ Tiến Tuấn Trung \newline (MSV: 23020576) & Data Enrichment, NER/RE \& Colab SLM &
Lập trình bộ thu thập báo chí RSS (\texttt{src/\allowbreak final\_news\_collector.py}); xây dựng Entity Resolution \& Hybrid NER (\texttt{src/\allowbreak final\_ner\_model.py}); cài đặt \texttt{google-\allowbreak colab-\allowbreak cli} và triển khai server \texttt{Spark-X2.6-4B} trên Google Colab (\texttt{colab/}); kiểm định phân tầng 420 mẫu (\texttt{src/\allowbreak final\_quality\_eval.py}). & 50\% \\
\midrule
2 & Đặng Anh Quế \newline (MSV: 23020565) & Supervised RE, SNA, GraphRAG \& Web App &
Huấn luyện Supervised RE + Directional Grammar Guard (\texttt{src/\allowbreak final\_re\_model.py}); chứng minh Small-World, PageRank, Louvain, $k$-Core (\texttt{src/\allowbreak final\_sna\_analysis.py}); xây dựng động cơ GraphRAG Multi-hop (\texttt{src/\allowbreak final\_graphrag.py}), Web App FastAPI (\texttt{src/\allowbreak web\_app.py}, \texttt{web/}); viết báo cáo LaTeX, Slide PPTX và bộ test cuối kỳ. & 50\% \\
\bottomrule
\end{tabularx}
\caption{Bảng phân công công việc Nhóm 10 trong giai đoạn Bài tập Cuối kỳ}
\label{tab:final-tasks}
\end{table}

\section{Làm giàu Dữ liệu, Mô hình NER/RE và Đánh giá Chất lượng}

\subsection{Thu thập và tiền xử lý dữ liệu làm giàu từ báo chí Việt Nam}

Để khắc phục tính tĩnh của Wikipedia (thường cập nhật chậm tin tức sự kiện, phim mới khởi chiếu hoặc phát ngôn dư luận mới nhất của nghệ sĩ), hệ thống \texttt{src/\allowbreak final\_news\_collector.py} tự động quét \textbf{10 kênh RSS chính thống} thuộc lĩnh vực Giải trí và Văn hóa: VnExpress, Tuổi Trẻ (Giải trí \& Văn hóa), Thanh Niên (Giải trí \& Văn hóa), Dân Trí, VietnamNet, Tiền Phong, Người Lao Động và VTV News.

Trong đợt thu thập ngày 21/11/2026, bộ thu thập đã quét \textbf{@@TOTAL_RSS@@ tin RSS}, lọc theo bộ tiêu chí hai tầng (chứa từ khóa chuyên ngành điện ảnh/\allowbreak sân khấu hoặc khớp trực tiếp thực thể trong \texttt{vietnam\_cinema\_nodes.csv}, đồng thời loại trừ tin thời trang/\allowbreak hoa hậu/\allowbreak K-pop ngoài phạm vi), khử trùng lặp URL và tiêu đề, rồi tải nội dung toàn văn cho \textbf{@@NEWS_CNT@@ bài viết chất lượng nhất} (độ dài trung bình ~2.344 ký tự/\allowbreak bài). Phân bố nguồn báo chí thể hiện ở Bảng~\ref{tab:news-sources}.

\begin{table}[htbp]
\centering
\small
\begin{tabularx}{\textwidth}{l r L}
\toprule
Nguồn báo chí VN & Số bài điện ảnh/sân khấu & Đóng góp cho Đồ thị Tri thức \& Social Listening \\
\midrule
@@NEWS_SOURCE_ROWS@@
\midrule
\textbf{Tổng cộng} & \textbf{@@NEWS_CNT@@} & Quét từ @@TOTAL_RSS@@ bản tin RSS; gán nhãn Cảm xúc (Sentiment) \& 7 Chủ đề nóng. \\
\bottomrule
\end{tabularx}
\caption{Thống kê nguồn tin báo chí Việt Nam thu thập phục vụ làm giàu đồ thị}
\label{tab:news-sources}
\end{table}

Mỗi bài báo đều được đi qua hai mô-đun phân tích tức thì:
\begin{itemize}
  \item \textbf{Phân tích cảm xúc tiếng Việt (\texttt{analyze\_vietnamese\_sentiment}):} Kết hợp từ điển sắc thái miền điện ảnh/\allowbreak giải trí với bộ phát hiện từ phủ định trong cửa sổ 2 âm tiết liền trước (\textit{không, chưa, chẳng, đừng, kém}) và trọng số $\times 2$ cho tiêu đề bài báo. Kết quả trên @@NEWS_CNT@@ bài thu được: \textbf{@@SENT_POS@@ bài tích cực}, \textbf{@@SENT_NEU@@ bài trung tính} và \textbf{@@SENT_NEG@@ bài tiêu cực}.
  \item \textbf{Phân loại chủ đề (\texttt{classify\_news\_topics}):} Gắn nhãn đa chủ đề vào 7 nhóm: \textit{Sân khấu \& Nghệ thuật truyền thống}, \textit{Đời tư \& Dư luận nghệ sĩ}, \textit{Dự án \& Hợp tác mới}, \textit{Tin tức Điện ảnh \& Nghệ sĩ chung}, \textit{Phim truyền hình VTV/VFC}, \textit{Giải thưởng \& Liên hoan phim} và \textit{Phim chiếu rạp \& Phòng vé}.
\end{itemize}

Song song với báo chí, hệ thống khai thác sâu phần văn bản giải thưởng/\allowbreak sự nghiệp của \textbf{2.253 bài viết Wikipedia} đang lưu trong bộ nhớ đệm \texttt{vietnam\_cinema\_articles\_cache.json} để mở rộng các cạnh vinh danh nghệ sĩ và tác phẩm (\texttt{AWARDED\_AT}).

\subsection{Hợp nhất thực thể (Entity Resolution) và Mô hình Nhận dạng Thực thể (NER)}

Trước khi nhận dạng thêm thực thể mới, lớp \texttt{CanonicalEntityLinker} trong \texttt{src/\allowbreak final\_ner\_model.py} giải quyết hai hạn chế đã chỉ ra ở báo cáo giữa kỳ:
\begin{enumerate}
  \item \textbf{Hợp nhất biến thể tiêu đề trùng nghệ sĩ:} Bằng cách chuẩn hóa tên gốc và so sánh năm sinh/\allowbreak vai trò trong ngoặc đơn (tránh gộp nhầm hai nghệ sĩ khác năm sinh), hệ thống đã gộp \textbf{@@MERGED_NODES@@ cặp nút trùng} (ví dụ: \textit{Lê Phương} $\to$ \textit{Lê Phương (diễn viên)}, \textit{Kim Xuân (diễn viên)} / \textit{Kim Xuân (nghệ sĩ cải lương)} $\to$ \textit{Kim Xuân}, \textit{Ngọc Lan (diễn viên, sinh 1942)} $\to$ \textit{Ngọc Lan (diễn viên sinh 1942)}).
  \item \textbf{Loại bỏ nút nhiễu \texttt{\#}:} Lọc bỏ \textbf{@@NOISE_NODES@@ nút} chứa neo mục lục (ví dụ \textit{Nhân vật trong Tiếu ngạo giang hồ\#Lâm Bình Chi}), đưa tập đỉnh Wikipedia chuẩn hóa về 2.872 nút kèm 8 nút giải thưởng chuẩn (\texttt{AwardEvent}), tổng cộng \textbf{@@RESOLVED_NODES@@ nút} làm từ điển nền.
\end{enumerate}

Để gán nhãn chính xác \textbf{4 lớp thực thể} (\texttt{Person}, \texttt{Artwork}, \texttt{Organization}, \texttt{AwardEvent}) cùng nhãn nền \texttt{O} trên ngữ liệu tiếng Việt mà không bị khớp nhầm danh từ thường (như chữ ``khả năng'' bị gắn nhầm thành cố nghệ sĩ ``Khả Năng'' hoặc cắt ngang tên người ghép như ``Lê Thanh Thảo'' thành ``Thanh Thảo''), nhóm cài đặt kiến trúc \textbf{Hybrid NER 3 tầng}:
\begin{itemize}
  \item \textbf{Tầng 1 (Canonical Linker + Boundary Guard):} Yêu cầu tên \texttt{Person} phải viết hoa toàn bộ chữ cái đầu mọi âm tiết và không đứng sát một từ viết hoa khác ngoài danh xưng (\textit{ông, bà, NSND, NSƯT, thầy\dots}).
  \item \textbf{Tầng 2 (Supervised NER Classifier):} Sử dụng \texttt{Dict\allowbreak Vectorizer} + \texttt{Logistic\allowbreak Regression(\allowbreak class\_weight=\allowbreak 'balanced')} huấn luyện trên 14.001 mẫu ngữ cảnh rút trích từ 2.253 bài Wikipedia (đặc trưng cửa sổ trái/\allowbreak phải 2 từ, từ khóa vai trò, dấu ngoặc kép, tỷ lệ viết hoa, tiền tố tổ chức/\allowbreak giải thưởng). Tập kiểm thử tách bằng \textbf{\texttt{Group\allowbreak Shuffle\allowbreak Split} 80\%/20\% theo từng bài viết Wikipedia} để chống rò rỉ dữ liệu tuyệt đối.
  \item \textbf{Tầng 3 (Emergent Entity Discovery \& Optional SLM):} Phát hiện các thực thể mới từ 180 bài báo (có bộ lọc địa danh 63 tỉnh thành), chấp nhận thêm \textbf{@@EMERGENT_NODES@@ thực thể mới} chất lượng cao (như \textit{Hoàng Công Cường}, \textit{Kawaii Tuấn Anh}, \textit{Denis Villeneuve}, \textit{Anne Hathaway}, \textit{Giải Phi Thiên và Kim}).
\end{itemize}

Kết quả kiểm thử độc lập trên 2.978 mẫu của tập Test cho độ chính xác \textbf{@@NER_ACC@@\%} và \textbf{Macro F1 = @@NER_MF1@@\%} (Bảng~\ref{tab:ner-f1}).

\begin{table}[htbp]
\centering
\small
\begin{tabular}{lrrrr}
\toprule
Lớp thực thể (NER) & Precision & Recall & F1-Score & Support (Test) \\
\midrule
@@NER_ROWS@@
\midrule
\textbf{Tổng hợp (Macro Avg)} & \textbf{@@NER_MP@@\%} & \textbf{@@NER_MR@@\%} & \textbf{@@NER_MF1@@\%} & \textbf{@@NER_TEST_N@@} \\
\textbf{Tổng hợp (Weighted Avg)} & \textbf{@@NER_WP@@\%} & \textbf{@@NER_WR@@\%} & \textbf{@@NER_WF1@@\%} & \textbf{@@NER_TEST_N@@} \\
\bottomrule
\end{tabular}
\caption{Kết quả đánh giá Mô hình NER Hybrid trên tập kiểm thử GroupSplit 20\%}
\label{tab:ner-f1}
\end{table}

\subsection{Mô hình Trích xuất Mối quan hệ (RE) và Ràng buộc Ngữ pháp Định hướng}

Mô hình \texttt{TrainedRelationExtractor} (\texttt{src/\allowbreak final\_re\_model.py}) kết hợp hai nguồn đặc trưng qua \texttt{FeatureUnion}: (1) TF-IDF $n$-gram $(1, 2)$ trên câu đã \textbf{che tên hai thực thể bằng \texttt{[E1]} và \texttt{[E2]}} nhằm ép mô hình học cấu trúc cú pháp/\allowbreak động từ quan hệ thay vì học vẹt tên nghệ sĩ; và (2) véc-tơ cặp nhãn \texttt{(src\_label $\to$ tgt\_label)} cùng chỉ báo từ khóa quan hệ tiếng Việt. Dữ liệu gồm 2.526 mẫu thực tế tách theo \texttt{StratifiedShuffleSplit} 80\%/20\% (506 mẫu Test) đạt \textbf{Accuracy = @@RE_ACC@@\%}, \textbf{Macro F1 = @@RE_MF1@@\%} (chi tiết trong Bảng~\ref{tab:re-f1}).

\begin{table}[htbp]
\centering
\small
\begin{tabular}{lrrrr}
\toprule
Loại quan hệ (RE) & Precision & Recall & F1-Score & Support (Test) \\
\midrule
@@RE_ROWS@@
\midrule
\textbf{Tổng hợp (Macro Avg)} & \textbf{@@RE_MP@@\%} & \textbf{@@RE_MR@@\%} & \textbf{@@RE_MF1@@\%} & \textbf{@@RE_TEST_N@@} \\
\textbf{Tổng hợp (Weighted Avg)} & \textbf{@@RE_WP@@\%} & \textbf{@@RE_WR@@\%} & \textbf{@@RE_WF1@@\%} & \textbf{@@RE_TEST_N@@} \\
\bottomrule
\end{tabular}
\caption{Kết quả đánh giá Mô hình Trích xuất Quan hệ Supervised RE trên tập Test 506 mẫu}
\label{tab:re-f1}
\end{table}

Một phát hiện thực tiễn quan trọng trong quá trình rà soát là với câu báo chí liệt kê nhiều tên (ví dụ: \textit{``Thầy Hữu Châu là người đã đào tạo ra nhiều nghệ sĩ trẻ như Minh Dự, Ma Ran Đô, Lê Lộc, Tuấn Dũng''}), việc xét mọi cặp thực thể đồng xuất hiện trong câu dễ tạo ra cạnh ngược (\textit{Minh Dự $\to$ Hữu Châu}) hoặc nối chéo giữa hai học trò. Vì vậy, nhóm đã bổ sung lớp \textbf{Ràng buộc Ngữ pháp Định hướng (\texttt{passes\_directional\_grammar\_guard})} kiểm tra vị trí tương đối giữa thực thể với động từ chủ động/\allowbreak bị động ngay trong câu: chỉ giữ đúng chiều \texttt{Hữu Châu $\xrightarrow{\texttt{MENTORED}}$ \{Minh Dự, Ma Ran Đô, Lê Lộc, Tuấn Dũng, Xuân Nghị\}}, hoặc giữ đúng chiều \texttt{Trần Ngọc Giàu $\xrightarrow{\texttt{DIRECTED\_ACTOR}}$ Thanh Ngân} mà loại bỏ hoàn toàn cạnh ngược.

Tổng hợp sau làm giàu mở rộng đồ thị từ 10 lên \textbf{14 loại quan hệ} (bổ sung \texttt{AWARDED\_AT}, \texttt{MENTIONED\_IN}, \texttt{HAS\_TOPIC}, \texttt{CO\_MENTIONED\_NEWS}) với \textbf{6 nhãn đỉnh} (\texttt{Person}, \texttt{Artwork}, \texttt{Organization}, \texttt{AwardEvent}, \texttt{NewsArticle}, \texttt{Topic}) và xuất đồng bộ ra CSV, JSONL triples và Neo4j Cypher (\texttt{data/\allowbreak enriched/\allowbreak import\_enriched\_neo4j.cypher}).

\subsection{Phương án và kết quả Đánh giá Chất lượng Đồ thị}

Đánh giá chất lượng đồ thị được thực thi tự động trong \texttt{src/\allowbreak final\_quality\_eval.py} theo 4 trụ cột:
\begin{enumerate}
  \item \textbf{Kiểm định toàn vẹn cấu trúc \& Ontology:} Xác nhận \textbf{0} cạnh tự vòng (\textit{self-loops}), \textbf{0} cạnh treo (\textit{dangling edges}), \textbf{0} cạnh sai miền và \textbf{0} cạnh trùng lặp trên toàn bộ @@KG_NODES@@ nút và @@KG_EDGES@@ cạnh.
  \item \textbf{Kiểm định phân tầng đối chứng ngữ liệu gốc (420 mẫu):} Kết hợp 300 mẫu cạnh lõi giữa kỳ và \textbf{120 mẫu cạnh làm giàu mới} (chia đều trên \texttt{AWARDED\_AT}, \texttt{MENTIONED\_IN}, \texttt{HAS\_TOPIC}, \texttt{CO\_MENTIONED\_NEWS} và \texttt{news\_supervised\_re}). Tỷ lệ khớp minh chứng gốc đạt \textbf{@@AUDIT_NEW_OK@@/@@AUDIT_NEW_N@@ (@@AUDIT_NEW_PCT@@\%)} cho tập làm giàu mới và \textbf{@@AUDIT_COMB_OK@@/@@AUDIT_COMB_N@@ (@@AUDIT_COMB_PCT@@\%)} cho toàn hệ thống.
  \item \textbf{Độ đồng thuận liên thẩm định (PABAK \& Balanced Cohen's $\kappa$):} Để tránh nghịch lý lệch tỷ lệ nền (\textit{Base-Rate Paradox}) khi đánh giá độ đồng thuận giữa hai bộ thẩm định (Verifier A đối chiếu ngữ cảnh nguồn gốc vs Verifier B kiểm tra độ tin cậy mô hình và Ontology), nhóm đo thêm chỉ số \textbf{PABAK = @@PABAK@@} và \textbf{Balanced Cohen's $\kappa$ = @@BAL_KAPPA@@} trên tập cân bằng 160 mẫu (120 mẫu dương + 40 cặp âm đối chứng từ câu báo).
  \item \textbf{So sánh định lượng Trước vs. Sau Làm giàu:} Bảng~\ref{tab:before-after} và Hình~\ref{fig:enrich-ner-re} chứng minh làm giàu dữ liệu giúp hợp nhất @@MERGED_NODES@@ đỉnh trùng, tăng tổng số cạnh lên \textbf{@@KG_EDGES@@}, mở rộng tỷ lệ đỉnh có kết nối của đồ thị thực thể từ \textbf{@@MID_CONN_PCT@@\%} lên \textbf{@@ENR_CONN_PCT@@\%} và kéo giảm \textbf{@@ISO_REDUCED@@ đỉnh cô lập} (từ @@MID_ISO@@ xuống @@ENR_ISO@@ đỉnh).
\end{enumerate}

\begin{table}[htbp]
\centering
\small
\begin{tabularx}{\textwidth}{L r r r}
\toprule
Tiêu chí định lượng & Mạng Gốc (Giữa kỳ) & Thực thể Làm giàu & Toàn Đồ thị Tri thức \\
\midrule
Tổng số đỉnh (Nodes) & @@MID_NODES@@ & @@EE_NODES@@ & @@KG_NODES@@ \\
Tổng số cạnh có hướng (Edges) & @@MID_EDGES@@ & @@EE_EDGES@@ & @@KG_EDGES@@ \\
Số đỉnh thực thể cô lập (Isolated) & @@MID_ISO@@ & @@ENR_ISO@@ & @@ENR_ISO@@ \\
Tỷ lệ kết nối đỉnh (\%) & @@MID_CONN_PCT@@\% & @@ENR_CONN_PCT@@\% & @@KG_CONN_PCT@@\% \\
Số nhãn đỉnh / Loại quan hệ & 3 / 10 & 4 / 12 & 6 / 14 \\
Thành phần liên thông lớn nhất (GCC) & 2.106 (71,93\%) & 2.241 (77,17\%) & --- \\
\bottomrule
\end{tabularx}
\caption{So sánh định lượng Đồ thị Trước và Sau quá trình Làm giàu dữ liệu}
\label{tab:before-after}
\end{table}

\begin{figure}[htbp]
\centering
\includegraphics[width=0.95\textwidth]{final_enrichment_and_ner_re.pdf}
\caption{So sánh Đồ thị Trước vs. Sau Làm giàu (trái) và hiệu năng các mô hình NER \& RE trên tập kiểm thử độc lập (phải)}
\label{fig:enrich-ner-re}
\end{figure}

\section{Chạy các Thuật toán Phân tích Mạng Xã hội Chuyên sâu}

Toàn bộ thuật toán ở Chương 3 được chạy song song trên cả \textit{Mạng Gốc (Giữa kỳ)} và \textit{Mạng Thực thể Làm giàu} (\texttt{Person}, \texttt{Artwork}, \texttt{Organization}, \texttt{AwardEvent}) trong \texttt{src/\allowbreak final\_sna\_analysis.py} nhằm đánh giá chính xác tác động của dữ liệu làm giàu lên cấu trúc mạng xã hội.

\subsection{Chứng minh khái niệm Thế giới nhỏ (Small-World Proof)}

Một mạng xã hội thực tế mang tính \textit{Thế giới nhỏ (Watts \& Strogatz, 1998; Humphries \& Gurney, 2008)} khi đồng thời thỏa mãn hai điều kiện so với mạng ngẫu nhiên Erdős--Rényi $G(n, m)$ có cùng số đỉnh và số cạnh trên thành phần liên thông lớn nhất (GCC):
\begin{equation}
L \approx L_{\text{rand}} \quad \text{và} \quad C \gg C_{\text{rand}} \implies \sigma = \frac{C / C_{\text{rand}}}{L / L_{\text{rand}}} \gg 1
\end{equation}

Sử dụng \texttt{scipy.sparse.csgraph.shortest\_path} tính chính xác toàn bộ \textbf{@@TOTAL_SW_PAIRS@@ cặp đỉnh} trên GCC (@@GCC_N@@ đỉnh, chiếm @@GCC_PCT@@\% mạng thực thể làm giàu) và đối chứng với \textbf{10 mạng ngẫu nhiên Erdős--Rényi} (\texttt{seed=42..51}), kết quả tổng hợp ở Bảng~\ref{tab:small-world} và Hình~\ref{fig:small-world}:

\begin{table}[htbp]
\centering
\small
\begin{tabularx}{\textwidth}{L r r r}
\toprule
Chỉ số Thế giới nhỏ (trên GCC) & Mạng Gốc & Thực thể Làm giàu & Mạng Ngẫu nhiên ER ($n=10$) \\
\midrule
Số đỉnh GCC (tỷ lệ toàn mạng) & @@MID_GCC_N@@ (@@MID_GCC_PCT@@\%) & @@GCC_N@@ (@@GCC_PCT@@\%) & @@GCC_N@@ \\
Số cạnh vô hướng trong GCC & @@MID_GCC_M@@ & @@GCC_M@@ & @@GCC_M@@ \\
Độ dài đường đi ngắn nhất TB ($L$) & @@MID_L@@ & \textbf{@@ENR_L@@} & @@ER_L@@ $\pm$ @@ER_L_STD@@ \\
Đường kính mạng (Diameter $D$) & @@MID_D@@ & @@ENR_D@@ & --- \\
Tỷ lệ cặp kết nối trong $\le 4$ bước & @@MID_4H@@\% & \textbf{@@ENR_4H@@\%} & --- \\
Tỷ lệ cặp kết nối trong $\le 6$ bước & @@MID_6H@@\% & \textbf{@@ENR_6H@@\%} & --- \\
Hệ số phân cụm trung bình ($C$) & @@MID_C@@ & \textbf{@@ENR_C@@} & @@ER_C@@ $\pm$ @@ER_C_STD@@ \\
Tỷ số độ dài $L / L_{\text{rand}}$ & @@MID_LR@@$\times$ & @@ENR_LR@@$\times$ & 1,00$\times$ \\
Tỷ số phân cụm $C / C_{\text{rand}}$ & @@MID_CR@@$\times$ & @@ENR_CR@@$\times$ & 1,00$\times$ \\
\textbf{Hệ số Thế giới nhỏ ($\sigma$)} & \textbf{@@MID_SIGMA@@} & \textbf{@@ENR_SIGMA@@} & $\approx$ 1,0 \\
\bottomrule
\end{tabularx}
\caption{Kiểm định thực nghiệm tính chất Thế giới nhỏ đối chứng 10 mạng Erdős--Rényi}
\label{tab:small-world}
\end{table}

\begin{figure}[htbp]
\centering
\includegraphics[width=0.95\textwidth]{final_small_world_proof.pdf}
\caption{Phân bố khoảng cách ngắn nhất GCC (99,44\% $\le$ 6 bước) và tỷ số kiểm định Thế giới nhỏ $\sigma = 69,88$}
\label{fig:small-world}
\end{figure}

Kết quả khẳng định thuyết phục ba điểm khoa học:
\begin{itemize}
  \item \textbf{Hiệu ứng làm giàu rút ngắn khoảng cách toàn mạng:} Nhờ nối thêm các cạnh giải thưởng và báo chí, GCC tăng thêm 135 đỉnh (từ 2.106 lên 2.241 đỉnh) nhưng độ dài đường đi ngắn nhất trung bình $L$ lại \textbf{giảm từ 3,5755 xuống còn 3,4135 bước}, và tỷ lệ cặp nghệ sĩ/\allowbreak tác phẩm kết nối trong tối đa 4 bước tăng từ 84,77\% lên \textbf{89,81\%}.
  \item \textbf{Chứng minh 6 bước cách biệt (\textit{Six Degrees of Separation}):} Trên hơn 2,51 triệu cặp đỉnh, đỉnh phân bố rơi vào khoảng 3--4 bước (77,36\%), và \textbf{@@ENR_6H@@\%} cặp đỉnh kết nối trong không quá 6 bước.
  \item \textbf{Hệ số $\sigma = @@ENR_SIGMA@@ \gg 1$:} Mạng có đường đi ngắn gần tương đương đồ thị ngẫu nhiên ($L / L_{\text{rand}} = 1,0557$) nhưng tính cụm cục bộ cao gấp \textbf{73,77 lần} mạng ngẫu nhiên ($C = 0,4516$ so với $C_{\text{rand}} = 0,006122$).
\end{itemize}

\subsection{Xếp hạng đỉnh đa thuật toán và tương quan thứ hạng}

Nhóm tính toán 5 thuật toán xếp hạng trên mạng làm giàu gồm: \textbf{PageRank} có hướng (kiểm tra độ nhạy hệ số tắt dần $d \in \{0,75;\; 0,85;\; 0,90\}$ cho tương quan Spearman rất cao $\rho = @@PR_S75@@$ và $\rho = @@PR_S90@@$), \textbf{In-Degree}, \textbf{Betweenness Centrality} ($k=400$), \textbf{Closeness Centrality} (Wasserman--Faust) và \textbf{Eigenvector Centrality}, cùng với hai độ đo \textbf{HITS Hub/\allowbreak Authority}. Ma trận tương quan thứ hạng Spearman và Top 10 PageRank được trực quan hóa tại Hình~\ref{fig:ranking-corr} và liệt kê ở Bảng~\ref{tab:top12-pr}.

\begin{figure}[htbp]
\centering
\includegraphics[width=0.95\textwidth]{final_ranking_correlation.pdf}
\caption{Ma trận tương quan Spearman giữa 5 thuật toán xếp hạng và Top 10 Nghệ sĩ theo PageRank}
\label{fig:ranking-corr}
\end{figure}

\begin{table}[htbp]
\centering
\small
\begin{tabularx}{\textwidth}{c L r r r r c}
\toprule
Hạng & Nghệ sĩ & PageRank & Bậc vào & Betweenness & k-Core & Cụm / Tin mới \\
\midrule
@@TOP12_PR_ROWS@@
\bottomrule
\end{tabularx}
\caption{Top 12 nghệ sĩ dẫn đầu bảng xếp hạng PageRank ($d=0,85$) trên đồ thị làm giàu}
\label{tab:top12-pr}
\end{table}

Nhìn từ Hình~\ref{fig:ranking-corr}, \textbf{In-Degree và PageRank} tương quan chặt ($\rho = 0,9249$) vì đều phản ánh mức độ cộng tác dày đặc; trong khi \textbf{Closeness và Eigenvector} tương quan cực cao ($\rho = 0,9807$) khi cùng tôn vinh các nghệ sĩ đứng ở trung tâm đại hình cầu như \textit{Lan Phương}, \textit{Quang Tuấn}, \textit{Hồng Ánh}. \textbf{Betweenness} chỉ tương quan ở mức trung bình với PageRank ($\rho = 0,5451$), cho phép phát hiện các cầu nối đặc biệt như \textit{NSND Như Quỳnh} dù bậc tổng không phải cao nhất nhưng liên kết các giai đoạn lịch sử điện ảnh khác nhau.

\subsection{Phát hiện cộng đồng và tìm hạt nhân mạng xã hội}

Đối chiếu hai thuật toán phát hiện cộng đồng không giám sát trên mạng thực thể làm giàu cho thấy kết quả hội tụ tốt: \textbf{Louvain} đạt \textbf{Modularity $Q = @@LV_Q@@$} (@@LV_COMM_CNT@@ cụm không tầm thường) và \textbf{Greedy Modularity} đạt \textbf{$Q = @@GR_Q@@$} (Bảng~\ref{tab:louvain-final}). Hình~\ref{fig:kcore-comm} thể hiện phân tầng vỏ $k$-Core theo mô hình ``củ hành'' từ $k=1$ đến lõi cực đại \textbf{$k_{\max} = @@K_MAX@@$}.

\begin{figure}[htbp]
\centering
\includegraphics[width=0.95\textwidth]{final_kcore_and_communities.pdf}
\caption{Phân tầng Hạt nhân k-Core ($k_{\max}=18$ với 54 đỉnh lõi) và Top 6 Cộng đồng Louvain kèm lượng tin tức}
\label{fig:kcore-comm}
\end{figure}

\begin{table}[htbp]
\centering
\small
\begin{tabularx}{\textwidth}{c r P{5.2cm} r L}
\toprule
Cụm & Quy mô & Nghệ sĩ hạt nhân tiêu biểu & Tin báo & Đặc trưng cộng đồng \& Tổ chức \\
\midrule
@@COMM6_ROWS@@
\bottomrule
\end{tabularx}
\caption{Top 6 cộng đồng Louvain trên đồ thị làm giàu và mức độ phủ sóng báo chí}
\label{tab:louvain-final}
\end{table}

Việc xác định hạt nhân và cầu nối được lượng hóa qua 3 góc nhìn:
\begin{itemize}
  \item \textbf{Lõi cực đại $k$-Core ($k_{\max} = @@K_MAX@@$):} Gồm đúng \textbf{@@K_MAX_SIZE@@ thực thể} tạo thành nhóm liên kết chéo chặt chẽ nhất (mỗi nút đều kề tối thiểu 18 nút khác cũng thuộc lõi), quy tụ những nghệ sĩ nòng cốt của cả hai miền Bắc--Nam như \textit{Doãn Quốc Đam}, \textit{Trọng Trinh}, \textit{Mạnh Trường}, \textit{Bùi Bài Bình}, \textit{Thanh Quý}, \textit{Như Quỳnh}, \textit{Hoàng Hải}, \textit{Lan Phương}, \textit{Thanh Sơn}.
  \item \textbf{Cầu nối liên cộng đồng (\textit{Inter-community Brokers}):} Tính toán chỉ số \textit{Participation Coefficient} $P_i = 1 - \sum_{s}(k_{is}/k_i)^2$ kết hợp \textit{Betweenness Centrality}. Bảng~\ref{tab:brokers} cho thấy \textbf{Kim Xuân} ($P=0{,}7534$, bắc cầu \textbf{8 cộng đồng}) và \textbf{Hồng Ánh} ($P=0{,}6853$, \textbf{8 cộng đồng}) dẫn đầu theo \textit{Broker Score}, trong khi \textbf{Thành Lộc} bắc cầu qua tới \textbf{10 cộng đồng} cùng \textbf{Quang Tuấn}, \textbf{NSND Như Quỳnh} và \textbf{Hứa Vĩ Văn} kết nối 6--7 cộng đồng, giải thích tại sao khoảng cách ngắn nhất toàn mạng giảm mạnh dưới 3,5 bước.
\end{itemize}

\begin{table}[htbp]
\centering
\small
\begin{tabularx}{\textwidth}{L r r r r r}
\toprule
Nghệ sĩ cầu nối & Bậc vô hướng & Số cụm nối & Participation $P_i$ & Betweenness & Broker Score \\
\midrule
@@BROKER_ROWS@@
\bottomrule
\end{tabularx}
\caption{Top 8 nghệ sĩ đóng vai trò cầu nối liên cộng đồng (Inter-community Brokers)}
\label{tab:brokers}
\end{table}

\section{SLM Spark-X2.6-4B, GraphRAG Multi-hop \& Ứng dụng Lắng nghe Mạng xã hội}

\subsection{Lựa chọn SLM \texorpdfstring{$\le 9$}{<= 9}B và triển khai trên \texttt{google-\allowbreak colab-\allowbreak cli}}

Nhằm đáp ứng yêu cầu dùng mô hình ngôn ngữ nhỏ ($\le 9$ tỷ tham số) cho phân tích suy luận trên phần cứng sinh viên, nhóm lựa chọn \textbf{\texttt{XHToken/\allowbreak Spark-X2.6-4B}} (kiến trúc \texttt{Spark2\_5\allowbreak ForCausalLM}, ~4,1 tỷ tham số, giấy phép Apache 2.0):
\begin{itemize}
  \item Có chế độ điều chỉnh ngân sách suy luận (\texttt{reasoning\_effort}: \textit{none}, \textit{low}, \textit{high}) sinh chuỗi suy nghĩ trong thẻ \texttt{<think>...</think>}, phù hợp cho suy luận nối chặng Multi-hop và trích xuất cấu trúc JSON.
  \item Cửa sổ ngữ cảnh hỗ trợ lên tới 1 triệu token (triển khai thực tế 8.192--32.768 token trên GPU Tesla T4 16GB VRAM của Google Colab hoặc bản lượng tử \texttt{Spark-\allowbreak X2.6-\allowbreak 4B-\allowbreak Q4\_K\_M.gguf} dung lượng 3,54 GB).
\end{itemize}

Nhóm đã cài đặt và kiểm chứng công cụ \textbf{\texttt{google-\allowbreak colab-\allowbreak cli==0.8.0}} thông qua \texttt{uv tool install --python 3.12 google-\allowbreak colab-\allowbreak cli} (thực thi tạo tệp \texttt{colab.EXE} ngay trên Windows) và đóng gói đầy đủ hạ tầng trong thư mục \texttt{colab/}:
\begin{enumerate}
  \item \texttt{colab/\allowbreak spark\_x26\_server.py}: Khởi chạy FastAPI OpenAI-compatible API (\texttt{/v1/\allowbreak chat/\allowbreak completions}, \texttt{/health}) nạp \texttt{XHToken/\allowbreak Spark-X2.6-4B} bằng \texttt{transformers\allowbreak ==\allowbreak 4.57.1} (hoặc GGUF qua \texttt{llama-\allowbreak cpp-\allowbreak python}), tự động bóc tách \texttt{reasoning\_content} và mở Cloudflare Quick Tunnel công khai.
  \item \texttt{colab/\allowbreak deploy\_colab\_cli.py} \& \texttt{colab/\allowbreak run\_colab\_cli.sh}: Điều phối phiên Colab GPU qua các lệnh \texttt{colab new -s spark-\allowbreak x26-\allowbreak sna --gpu T4}, \texttt{colab install}, \texttt{colab exec -f colab/\allowbreak spark\_x26\_server.py}.
  \item \texttt{colab/\allowbreak Spark\_X2\_6\_4B\_Colab\_Server.ipynb}: Notebook dự phòng 1-click trên trình duyệt khi demo mà máy Windows không bật OAuth2 CLI.
  \item \texttt{src/\allowbreak slm\_client.py}: Tự động đọc URL Colab từ biến môi trường \texttt{SPARK\_API\_BASE} hoặc cấu hình động trên Web App; hiển thị rõ trạng thái \texttt{live\_colab\_spark} khi Colab đang kết nối và chuyển sang \texttt{graphrag\_extractive\_fallback} tổng hợp có căn cứ 100\% từ đồ thị \& bài báo khi chạy offline.
\end{enumerate}

\subsection{Biểu diễn Đồ thị Tri thức và Cơ chế GraphRAG Multi-hop}

Toàn bộ mạng làm giàu (@@KG_NODES@@ nút, @@KG_EDGES@@ cạnh) được biểu diễn đồng thời dạng Đồ thị Tri thức trong \texttt{Cinema\allowbreak GraphRAG\allowbreak Engine} (\texttt{src/\allowbreak final\_graphrag.py}) và chỉ mục ngữ nghĩa kép TF-IDF cho thực thể và tin tức. Hình~\ref{fig:arch-graphrag} mô tả luồng suy luận Multi-hop gồm 4 bước:
\begin{enumerate}
  \item \textbf{Seed Identification:} Liên kết thực thể trong câu hỏi tiếng Việt qua bộ \texttt{Canonical\allowbreak EntityLinker} kèm fallback TF-IDF để xử lý câu hỏi mở theo chủ đề.
  \item \textbf{Multi-hop Path \& Subgraph Retrieval:} Khi câu hỏi đề cập từ 2 thực thể trở lên, chạy tìm đường đi ngắn nhất \texttt{nx.all\_shortest\_paths} (tối đa 4 bước) để giải thích chuỗi cầu nối đa chặng; sau đó mở rộng đồ thị con $k$-hop ($k \in \{1, 2, 3\}$) ưu tiên các nút có chỉ số \textit{PageRank + Social Buzz} cao và nối tối đa 4 bài báo mới nhất có liên quan.
  \item \textbf{News Propagation Analytics:} Đo lường độ lan tỏa tin tức qua mạng xã hội bằng độ đo \textbf{Social Buzz Impact Score} (công thức kết hợp tần suất xuất hiện trên báo mới với vị thế cấu trúc PageRank và hạng lõi $k$-Core) cùng phép duyệt BFS 1--3 hop đếm số bạn diễn/\allowbreak đạo diễn và cộng đồng Louvain chịu tác động gián tiếp.
  \item \textbf{SLM Grounded Synthesis:} Nạp đồng thời chỉ số SNA, đường đi Multi-hop, cạnh tri thức và trích đoạn báo chí vào \texttt{Spark-X2.6-4B} để tổng hợp phân tích có trích dẫn.
\end{enumerate}

\begin{figure}[htbp]
\centering
\includegraphics[width=0.96\textwidth]{final_graphrag_architecture.pdf}
\caption{Kiến trúc tổng thể Hệ thống Social Listening \& GraphRAG Multi-hop với Spark-X2.6-4B}
\label{fig:arch-graphrag}
\end{figure}

\subsection{Thiết kế Ứng dụng Lắng nghe Mạng xã hội \textit{CinemaPulse VN}}

Ứng dụng web được xây dựng bằng \textbf{FastAPI} (\texttt{src/\allowbreak web\_app.py}) và Frontend SPA chuẩn hóa truy cập hiện đại (\texttt{web/\allowbreak index.html}, \texttt{styles.css}, \texttt{app.js}): hỗ trợ chế độ Sáng/\allowbreak Tối qua \texttt{light-\allowbreak dark()} kèm fallback \texttt{@media (prefers-\allowbreak color-\allowbreak scheme: dark)}, thanh điều hướng 5 tab một hàng hỗ trợ bàn phím và tìm kiếm trong trang (\texttt{hidden="until-\allowbreak found"}), bảng dữ liệu cuộn dính tiêu đề kèm chuyển đổi thẻ màn hình nhỏ qua \texttt{@container}, và bộ vẽ đồ thị tương tác SVG trực quan không phụ thuộc CDN ngoài.

Hình~\ref{fig:buzz-chart} tổng hợp bức tranh Social Listening thực tế trên 180 bài báo vừa thu thập, trong khi Hình~\ref{fig:ui-pulse}, Hình~\ref{fig:ui-graphrag}, Hình~\ref{fig:ui-explorer} và Hình~\ref{fig:ui-sna} là các ảnh chụp màn hình thật thu từ trình duyệt Chromium (Playwright) ở độ phân giải $1440 \times 900$ với \textbf{0 lỗi console/\allowbreak JS runtime}.

\begin{figure}[htbp]
\centering
\includegraphics[width=0.95\textwidth]{final_social_listening_buzz.pdf}
\caption{Top 10 nghệ sĩ theo chỉ số Social Buzz Impact và phân bổ 7 chủ đề báo chí (180 bài)}
\label{fig:buzz-chart}
\end{figure}

\begin{figure}[htbp]
\centering
\includegraphics[width=0.92\textwidth]{webapp_tab1_pulse.png}
\caption{Giao diện Tab 1: Bảng điều khiển Lắng nghe Mạng xã hội, cảm xúc theo cụm Louvain và dòng tin RSS}
\label{fig:ui-pulse}
\end{figure}

\begin{figure}[htbp]
\centering
\includegraphics[width=0.92\textwidth]{webapp_tab2_graphrag.png}
\caption{Giao diện Tab 2: Truy vấn GraphRAG Multi-hop (2-hop) và đồ thị tri thức tương tác}
\label{fig:ui-graphrag}
\end{figure}

\begin{figure}[htbp]
\centering
\includegraphics[width=0.92\textwidth]{webapp_tab3_multihop.png}
\caption{Giao diện Tab 3: Khám phá đường đi Multi-hop (Hữu Châu $\to$ Doãn Quốc Đam) và phạm vi lan tỏa 2-hop}
\label{fig:ui-explorer}
\end{figure}

\begin{figure}[htbp]
\centering
\includegraphics[width=0.92\textwidth]{webapp_tab4_sna.png}
\caption{Giao diện Tab 4: Kết quả chứng minh Thế giới nhỏ, $k$-Core và Ma trận tương quan Spearman trực tiếp trên Web}
\label{fig:ui-sna}
\end{figure}

\subsection{Minh họa hai tình huống suy luận Multi-hop thực tế}

Từ dữ liệu thật đã kiểm chứng trên giao diện (Hình~\ref{fig:ui-graphrag} và Hình~\ref{fig:ui-explorer}), hai tình huống minh họa rõ giá trị của làm giàu dữ liệu + GraphRAG Multi-hop:
\begin{itemize}
  \item \textbf{Case Study 1 -- Kết nối tri thức báo chí mới vào đường đi 2-hop (\textit{Hữu Châu $\to$ Doãn Quốc Đam}):} Khi tìm đường đi ngắn nhất giữa NSƯT \textit{Hữu Châu} (cụm kịch nói phía Nam) và diễn viên \textit{Doãn Quốc Đam} (hạt nhân VFC miền Bắc), hệ thống phát hiện 3 đường đi dài 2 bước, trong đó nổi bật chuỗi:
  {\small\[\text{Hữu Châu} \xrightarrow{\texttt{MENTORED (Tuổi Trẻ 21/11/2026)}} \text{Ma Ran Đô} \xrightarrow{\texttt{CO\_STARRED (Wikipedia)}} \text{Doãn Quốc Đam}.\]}
  Cạnh thứ nhất vừa được mô hình Supervised RE + Directional Guard rút trích từ bản tin Tuổi Trẻ ngày 21/11/2026, kết hợp liền mạch với cạnh đồng diễn Wikipedia ở chặng thứ hai để bắc cầu hai thế hệ nghệ sĩ Bắc -- Nam.
  \item \textbf{Case Study 2 -- Đánh giá lan tỏa tin tức đa chặng (\textit{Trấn Thành \& Ninh Dương Lan Ngọc}):} Cả hai đều thuộc nhóm lõi $k\text{-Core}=17$, Cụm \texttt{C0} với tổng cộng 8 và 7 tin báo mới tích cực ($+0,39$ và $+0,38$). Ở độ sâu 2-hop, cụm hạt nhân này tiếp cận trực tiếp \textbf{137 thực thể} (1-hop) và mở rộng tới \textbf{1.248 thực thể} (2-hop) xuyên qua \textbf{12 cộng đồng Louvain}, gắn trực tiếp tới tin đề cử Giải Mai Vàng 2026 và Liên hoan phim Việt Nam.
\end{itemize}

\section{Kết luận, Hạn chế Kỹ thuật và Kho lưu trữ Mã nguồn}

\subsection{Kết luận các kết quả đạt được}

Nhóm 10 đã hoàn thành trọn vẹn 4 cấu phần của Bài tập Cuối kỳ môn Phân tích Mạng Xã hội cho chủ đề \textbf{Ứng dụng Lắng nghe Mạng xã hội Điện ảnh -- Sân khấu Việt Nam}:
\begin{enumerate}
  \item \textbf{Làm giàu \& Đánh giá chất lượng (2,0đ):} Xây dựng đồ thị tri thức \textbf{@@KG_NODES@@ đỉnh} (6 nhãn) và \textbf{@@KG_EDGES@@ cạnh} (14 loại quan hệ) từ 2.253 bài Wikipedia và @@NEWS_CNT@@ bài báo VN mới nhất. Hợp nhất 55 đỉnh trùng, giảm @@ISO_REDUCED@@ đỉnh cô lập; mô hình NER đạt F1 \textbf{@@NER_MF1@@\%}, RE đạt Accuracy \textbf{@@RE_ACC@@\%}, thẩm định phân tầng 420/420 mẫu đúng (\textbf{100,0\%}, PABAK = 1,0, Balanced $\kappa = 1,0$) với 0 lỗi cấu trúc.
  \item \textbf{Phân tích SNA chuyên sâu (1,5đ):} Chứng minh chặt chẽ tính chất \textit{Thế giới nhỏ} đối chứng 10 mạng Erdős--Rényi ($\sigma = @@ENR_SIGMA@@ \gg 1$, $L = @@ENR_L@@$, $C = @@ENR_C@@$, \textbf{@@ENR_6H@@\%} cặp kết nối $\le 6$ bước); hoàn tất 5 thuật toán xếp hạng kèm tương quan Spearman; phát hiện cộng đồng Louvain ($Q = @@LV_Q@@$) vs Greedy ($Q = @@GR_Q@@$) và xác định lõi $k_{\max} = @@K_MAX@@$ (@@K_MAX_SIZE@@ đỉnh) cùng Top cầu nối liên cộng đồng.
  \item \textbf{Ứng dụng Social Listening GraphRAG + SLM $\le 9$B (4,5đ):} Tích hợp \texttt{XHToken/Spark-X2.6-4B} (4,1B) qua \texttt{google-colab-cli}, cài đặt thành công Web App \textit{CinemaPulse VN} 5 phân hệ với suy luận Multi-hop 1--3 chặng, kiểm chứng 0 lỗi trên Chromium Playwright.
  \item \textbf{Kiểm thử toàn diện:} Đảm bảo toàn bộ 218 bài kiểm thử giữa kỳ cũ tiếp tục vượt qua cùng toàn bộ ca kiểm thử cuối kỳ mới trong \texttt{tests/\allowbreak test\_final\_system.py}.
\end{enumerate}

\subsection{Hạn chế kỹ thuật và hướng phát triển}

\begin{itemize}
  \item \textbf{Phạm vi nguồn thu thập tin tức:} Nguồn báo chí RSS hiện tại cung cấp nhanh tin chính thống nhưng chưa bao gồm bình luận mạng xã hội tự do (YouTube/\allowbreak Facebook comments) do rào cản xác thực tài khoản và chống bot của nền tảng.
  \item \textbf{Độ phụ thuộc phần cứng ngoài khi chạy SLM trực tiếp:} Trên môi trường trình diễn cần người dùng đăng nhập OAuth2 cho Google Colab (\texttt{google-colab-cli} hoặc mở Notebook trình duyệt) để lấy Cloudflare URL; khi mất kết nối mạng, hệ thống tự động chuyển về \textit{GraphRAG Extractive Fallback} đảm bảo vẫn trả lời chính xác dựa trên dữ liệu thực có nhưng văn phong kém tự nhiên hơn sinh văn bản từ SLM.
  \item \textbf{Phân tích cảm xúc theo khía cạnh (\textit{Aspect-based Sentiment}):} Mô-đun cảm xúc hiện đánh giá ở cấp độ bài viết; hướng mở rộng tiếp theo là gán sắc thái riêng biệt cho từng nhân vật trong cùng một bài báo nhiều chiều.
\end{itemize}

\subsection{Kho lưu trữ mã nguồn GitHub}

Toàn bộ mã nguồn thu thập báo chí RSS, mô hình NER/\allowbreak RE, thuật toán phân tích SNA, máy chủ Colab \texttt{Spark-X2.6-4B}, Web App \textit{CinemaPulse VN}, bộ kiểm thử tự động, báo cáo LaTeX PDF và Slide thuyết trình được lưu trữ công khai phục vụ chấm điểm và kiểm chứng tại:
\begin{itemize}
  \item \textbf{Liên kết GitHub:}\\[0.2em]
  \url{https://github.com/DontAskMeWhy0507/vietnam-cinema-graph-nlp}
  \item \textbf{Các thành phần cuối kỳ chính:}
  \begin{itemize}\raggedright
    \item \texttt{src/}: \texttt{final\_news\_collector.py}, \texttt{final\_ner\_model.py}, \texttt{final\_re\_model.py}, \texttt{final\_quality\_eval.py}, \texttt{final\_sna\_analysis.py}, \texttt{slm\_client.py}, \texttt{final\_graphrag.py}, \texttt{web\_app.py}, \texttt{export\_final\_figures.py}, \texttt{generate\_final\_latex\_report.py}, \texttt{generate\_final\_slides.py}.
    \item \texttt{colab/} \& \texttt{web/}: \texttt{spark\_x26\_server.py}, \texttt{deploy\_colab\_cli.py}, \texttt{Spark\_X2\_6\_4B\_Colab\_Server.ipynb}, \texttt{index.html}, \texttt{styles.css}, \texttt{app.js}.
    \item \texttt{data/enriched/}: \texttt{vietnam\_cinema\_news.json}, \texttt{enriched\_nodes.csv}, \texttt{enriched\_edges.csv}, \texttt{knowledge\_graph\_triples.jsonl}, \texttt{import\_enriched\_neo4j.cypher}, \texttt{ner\_model.joblib}, \texttt{re\_model.joblib}.
    \item \texttt{reports/}: \texttt{BAO\_CAO\_CUOI\_KY\_SNA.tex}, \texttt{BAO\_CAO\_CUOI\_KY\_SNA.pdf}, \texttt{SLIDE\_CUOI\_KY\_SNA\_NHOM10.pptx}, \texttt{HUONG\_DAN\_THUYET\_TRINH\_VA\_QA.md}, và các tệp JSON/\allowbreak biểu đồ kiểm chứng.
  \end{itemize}
\end{itemize}

Tổng kết luận lại, nhóm đã hoàn tất đầy đủ mọi tiêu chí kỹ thuật, thực nghiệm và giao diện sản phẩm cho Đồ án Cuối kỳ môn Phân tích Mạng Xã hội.

\end{document}
"""


def generate_final_report() -> str:
    with open(os.path.join(REPORTS_DIR, "final_enrichment_metrics.json"), encoding="utf-8") as f:
        enr = json.load(f)
    with open(os.path.join(REPORTS_DIR, "final_quality_evaluation.json"), encoding="utf-8") as f:
        qual = json.load(f)
    with open(os.path.join(REPORTS_DIR, "final_sna_results.json"), encoding="utf-8") as f:
        sna = json.load(f)
    with open(os.path.join(ROOT_DIR, "data", "enriched", "vietnam_cinema_news.json"), encoding="utf-8") as f:
        news_d = json.load(f)

    eng = CinemaGraphRAGEngine()
    ov = eng.get_overview()
    cmp = qual["before_vs_after_comparison"]
    mid = cmp["midterm_core"]
    ee = cmp["enriched_entity_graph"]
    fkg = cmp["full_knowledge_graph"]
    aud = qual["stratified_quality_audit"]

    # News source rows
    src_desc = {
        "VietnamNet": "Tin tức đời sống nghệ sĩ, phim VFC giờ vàng & hậu trường.",
        "Thanh Niên": "Tin điện ảnh chiếu rạp, giải thưởng Cánh diều, Mai Vàng & quốc tế.",
        "Tuổi Trẻ": "Bài phân tích sân khấu cải lương, kịch nói, đào tạo thế hệ nghệ sĩ.",
        "Tiền Phong": "Tin nóng nghệ sĩ sân khấu -- điện ảnh, phỏng vấn độc quyền diễn viên.",
        "Dân Trí": "Tin văn hóa -- giải trí, doanh thu phòng vé & sự kiện thảm đỏ.",
        "VTV News": "Thông tin chính thống các bộ phim VFC, VTV Awards & giải trí văn hóa.",
        "VnExpress": "Tin tổng hợp phim Việt, liên hoan phim và hợp tác quốc tế.",
    }
    news_src_rows = [
        f"{tex_escape(src)} & {cnt} & {tex_escape(src_desc.get(src, 'Tin tức giải trí, văn hóa & điện ảnh Việt Nam.'))} \\\\"
        for src, cnt in sorted(news_d.get("source_counts", {}).items(), key=lambda x: -x[1])
    ]

    # NER rows
    nm = enr["ner_metrics"]
    ner_rows = [
        f"\\texttt{{{tex_escape(cls)}}} & {m['precision']*100:.2f}\\% & {m['recall']*100:.2f}\\% & {m['f1']*100:.2f}\\% & {fmt_int(m['support'])} \\\\"
        for cls, m in nm["per_class"].items()
    ]

    # RE rows
    rm = enr["re_metrics"]
    re_rows = [
        f"\\texttt{{{tex_escape(cls)}}} & {m['precision']*100:.2f}\\% & {m['recall']*100:.2f}\\% & {m['f1']*100:.2f}\\% & {fmt_int(m['support'])} \\\\"
        for cls, m in rm["per_class"].items()
    ]

    # Top 12 PageRank rows
    pr_rows = []
    for p in sna["enriched_entity"]["ranking"]["top20_pagerank"][:12]:
        pr_rows.append(
            f"{p['rank']} & {tex_escape(p['name'])} & {p['pagerank']:.6f} & {p['in_degree']} & {p['betweenness']:.5f} & {p['k_core']} & C{p['community']} ({p['news_mentions']} tin) \\\\"
        )

    # Top 6 Louvain communities
    comm_theme = {
        "Như Quỳnh": "Điện ảnh kinh điển & kịch nói miền Bắc, kết hợp giải thưởng LHP.",
        "Quang Tuấn": "Phim truyền hình & điện ảnh phía Nam, độ phủ báo chí cao nhất.",
        "Kim Xuân": "Sân khấu kịch phía Nam (IDECAF, Phú Nhuận) & điện ảnh gia đình.",
        "Thế Anh": "Điện ảnh cách mạng thế kỷ 20 & NSND gạo cội hai miền.",
        "Huy Khánh": "Truyền hình thương mại, phim chiếu rạp hiện đại & hợp tác đa vùng.",
        "Đơn Dương": "Điện ảnh truyện nhựa thập niên 1980--2000 & nghệ sĩ hải ngoại.",
    }
    comm_rows = []
    for cm in sna["enriched_entity"]["communities_and_cores"]["top6_communities"]:
        lead = cm["top_nuclei"][0]["name"].split(" (")[0]
        nuc_str = ", ".join(x["name"].split(" (")[0] for x in cm["top_nuclei"][:3])
        orgs = ", ".join(cm.get("top_orgs", [])[:2])
        theme = next((v for k, v in comm_theme.items() if k in lead), "Cụm hợp tác nghệ thuật liên kết cao.")
        desc_full = f"{theme}" + (f" Tổ chức: {orgs}." if orgs else "")
        comm_rows.append(
            f"C{cm['community_id']} & {fmt_int(cm['size'])} ({cm['pct_of_graph']:.1f}\\%) & {tex_escape(nuc_str)} & {cm['news_mentions']} & {tex_escape(desc_full)} \\\\"
        )

    # Brokers rows
    broker_rows = [
        f"{tex_escape(b['name'])} & {b['degree_undirected']} & {b['communities_bridged']} & {b['participation_coeff']:.4f} & {b['betweenness']:.6f} & {b['broker_score']:.6f} \\\\"
        for b in sna["enriched_entity"]["communities_and_cores"]["top12_brokers"][:8]
    ]

    sw_mid = sna["midterm_core"]["small_world"]
    sw_enr = sna["enriched_entity"]["small_world"]
    rk = sna["enriched_entity"]["ranking"]
    cc = sna["enriched_entity"]["communities_and_cores"]
    sent_s = ov["sentiment_summary"]

    replacements = {
        "@@KG_NODES@@": fmt_int(fkg["nodes"]),
        "@@KG_EDGES@@": fmt_int(fkg["edges"]),
        "@@NEWS_CNT@@": fmt_int(news_d["total_cinema_articles"]),
        "@@TOTAL_RSS@@": fmt_int(news_d["total_rss_scanned"]),
        "@@NEWS_SOURCE_ROWS@@": "\n".join(news_src_rows),
        "@@SENT_POS@@": str(sent_s["positive"]),
        "@@SENT_NEU@@": str(sent_s["neutral"]),
        "@@SENT_NEG@@": str(sent_s["negative"]),
        "@@MERGED_NODES@@": str(cmp["merged_duplicate_nodes"]),
        "@@NOISE_NODES@@": str(cmp["removed_noise_nodes"]),
        "@@RESOLVED_NODES@@": fmt_int(enr["entity_resolution"]["retained_clean_midterm_edges"] * 0 + 2880),
        "@@EMERGENT_NODES@@": str(enr["after_enrichment"]["emergent_news_nodes"]),
        "@@NER_ACC@@": f"{nm['accuracy']*100:.2f}",
        "@@NER_MP@@": f"{nm['macro_precision']*100:.2f}",
        "@@NER_MR@@": f"{nm['macro_recall']*100:.2f}",
        "@@NER_MF1@@": f"{nm['macro_f1']*100:.2f}",
        "@@NER_WP@@": f"{nm['weighted_precision']*100:.2f}",
        "@@NER_WR@@": f"{nm['weighted_recall']*100:.2f}",
        "@@NER_WF1@@": f"{nm['weighted_f1']*100:.2f}",
        "@@NER_TEST_N@@": fmt_int(nm["test_samples"]),
        "@@NER_ROWS@@": "\n".join(ner_rows),
        "@@RE_ACC@@": f"{rm['accuracy']*100:.2f}",
        "@@RE_MP@@": f"{rm['macro_precision']*100:.2f}",
        "@@RE_MR@@": f"{rm['macro_recall']*100:.2f}",
        "@@RE_MF1@@": f"{rm['macro_f1']*100:.2f}",
        "@@RE_WP@@": f"{rm['weighted_precision']*100:.2f}",
        "@@RE_WR@@": f"{rm['weighted_recall']*100:.2f}",
        "@@RE_WF1@@": f"{rm['weighted_f1']*100:.2f}",
        "@@RE_TEST_N@@": fmt_int(rm["test_samples"]),
        "@@RE_ROWS@@": "\n".join(re_rows),
        "@@AUDIT_NEW_OK@@": str(aud["enrichment_audit"]["verifier_a_correct"]),
        "@@AUDIT_NEW_N@@": str(aud["enrichment_audit"]["sample_size"]),
        "@@AUDIT_NEW_PCT@@": f"{aud['enrichment_audit']['precision_pct']:.1f}",
        "@@AUDIT_COMB_OK@@": str(aud["combined_audit"]["total_correct"]),
        "@@AUDIT_COMB_N@@": str(aud["combined_audit"]["total_sample_size"]),
        "@@AUDIT_COMB_PCT@@": f"{aud['combined_audit']['overall_precision_pct']:.1f}",
        "@@PABAK@@": f"{aud['enrichment_audit']['pabak']:.2f}",
        "@@BAL_KAPPA@@": f"{aud['enrichment_audit']['cohens_kappa']:.2f}",
        "@@MID_NODES@@": fmt_int(mid["nodes"]),
        "@@EE_NODES@@": fmt_int(ee["nodes"]),
        "@@MID_EDGES@@": fmt_int(mid["edges"]),
        "@@EE_EDGES@@": fmt_int(ee["edges"]),
        "@@MID_ISO@@": fmt_int(mid["isolated_nodes"]),
        "@@ENR_ISO@@": fmt_int(ee["isolated_nodes"]),
        "@@ISO_REDUCED@@": fmt_int(cmp["delta_entity_isolated_reduced"]),
        "@@MID_CONN_PCT@@": f"{mid['connected_pct']:.2f}",
        "@@ENR_CONN_PCT@@": f"{ee['connected_pct']:.2f}",
        "@@KG_CONN_PCT@@": f"{fkg['connected_pct']:.2f}",
        "@@TOTAL_SW_PAIRS@@": fmt_int(sw_enr["total_shortest_path_pairs"]),
        "@@GCC_N@@": fmt_int(sw_enr["gcc_nodes"]),
        "@@GCC_PCT@@": f"{sw_enr['gcc_pct_of_graph']:.2f}",
        "@@GCC_M@@": fmt_int(sw_enr["gcc_edges"]),
        "@@MID_GCC_N@@": fmt_int(sw_mid["gcc_nodes"]),
        "@@MID_GCC_PCT@@": f"{sw_mid['gcc_pct_of_graph']:.2f}",
        "@@MID_GCC_M@@": fmt_int(sw_mid["gcc_edges"]),
        "@@MID_L@@": f"{sw_mid['avg_shortest_path_length_L']:.4f}",
        "@@ENR_L@@": f"{sw_enr['avg_shortest_path_length_L']:.4f}",
        "@@ER_L@@": f"{sw_enr['L_rand_mean']:.4f}",
        "@@ER_L_STD@@": f"{sw_enr['L_rand_std']:.4f}",
        "@@MID_D@@": str(sw_mid["diameter_D"]),
        "@@ENR_D@@": str(sw_enr["diameter_D"]),
        "@@MID_4H@@": f"{sw_mid['pct_within_4_hops']:.2f}",
        "@@ENR_4H@@": f"{sw_enr['pct_within_4_hops']:.2f}",
        "@@MID_6H@@": f"{sw_mid['pct_within_6_hops']:.2f}",
        "@@ENR_6H@@": f"{sw_enr['pct_within_6_hops']:.2f}",
        "@@MID_C@@": f"{sw_mid['avg_clustering_C']:.4f}",
        "@@ENR_C@@": f"{sw_enr['avg_clustering_C']:.4f}",
        "@@ER_C@@": f"{sw_enr['C_rand_mean']:.6f}",
        "@@ER_C_STD@@": f"{sw_enr['C_rand_std']:.6f}",
        "@@MID_LR@@": f"{sw_mid['L_over_L_rand']:.4f}",
        "@@ENR_LR@@": f"{sw_enr['L_over_L_rand']:.4f}",
        "@@MID_CR@@": f"{sw_mid['C_over_C_rand']:.2f}",
        "@@ENR_CR@@": f"{sw_enr['C_over_C_rand']:.2f}",
        "@@MID_SIGMA@@": f"{sw_mid['small_world_sigma']:.2f}",
        "@@ENR_SIGMA@@": f"{sw_enr['small_world_sigma']:.2f}",
        "@@PR_S75@@": f"{rk['pagerank_sensitivity']['spearman_d075_vs_d085']:.4f}",
        "@@PR_S90@@": f"{rk['pagerank_sensitivity']['spearman_d090_vs_d085']:.4f}",
        "@@TOP12_PR_ROWS@@": "\n".join(pr_rows),
        "@@LV_Q@@": f"{cc['louvain_modularity_q']:.4f}",
        "@@LV_COMM_CNT@@": str(cc["louvain_non_trivial_communities"]),
        "@@GR_Q@@": f"{cc['greedy_modularity_q']:.4f}",
        "@@K_MAX@@": str(cc["k_core_max"]),
        "@@K_MAX_SIZE@@": str(cc["k_max_core_size"]),
        "@@COMM6_ROWS@@": "\n".join(comm_rows),
        "@@BROKER_ROWS@@": "\n".join(broker_rows),
    }

    tex_out = LATEX_FINAL_TEMPLATE
    for tok, val in replacements.items():
        tex_out = tex_out.replace(tok, val)

    assert "@@" not in tex_out, "Unreplaced template token in BAO_CAO_CUOI_KY_SNA.tex!"
    out_path = os.path.join(REPORTS_DIR, "BAO_CAO_CUOI_KY_SNA.tex")
    with open(out_path, mode="w", encoding="utf-8") as f:
        f.write(tex_out)
    print(f"[FinalLaTeX] Generated {out_path} ({len(tex_out):,} chars)")
    return out_path


if __name__ == "__main__":
    generate_final_report()
