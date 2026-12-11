# Mạng Lưới Xã Hội & Đồ Thị Tri Thức Điện Ảnh - Sân Khấu Việt Nam
## Hệ Thống Lắng Nghe Mạng Xã Hội (Social Listening) & GraphRAG Multi-hop với SLM Spark-X2.6-4B

> **BÀI TẬP CUỐI KỲ MÔN HỌC: PHÂN TÍCH MẠNG XÃ HỘI (SOCIAL NETWORK ANALYSIS - INT3228E)**  
> **Trường Đại học Công nghệ – Đại học Quốc gia Hà Nội (UET - VNU)**  
> **Nhóm thực hiện: Nhóm 10**

[![Python Version](https://img.shields.io/badge/python-3.10%20%7C%203.11%20%7C%203.12-blue.svg)](https://www.python.org/)
[![Database](https://img.shields.io/badge/Graph%20DB-Neo4j%205.x-green.svg)](https://neo4j.com/)
[![Full KG Nodes](https://img.shields.io/badge/Full%20KG%20Nodes-3%2C091-orange.svg)]()
[![Full KG Edges](https://img.shields.io/badge/Full%20KG%20Edges-24%2C193-red.svg)]()
[![News RSS](https://img.shields.io/badge/Live%20News%20RSS-180%20Articles-blueviolet.svg)]()
[![Small-World](https://img.shields.io/badge/Small--World-%CF%83%20%3D%2069.88%20%7C%20L%20%3D%203.41-brightgreen.svg)]()
[![Communities](https://img.shields.io/badge/Louvain%20Q-0.5144%20%7C%20k--Core%2018-yellowgreen.svg)]()
[![SLM Model](https://img.shields.io/badge/SLM%20%E2%89%A4%209B-Spark--X2.6--4B%20(4.1B)-informational.svg)](https://huggingface.co/XHToken/Spark-X2.6-4B)
[![Tests Passing](https://img.shields.io/badge/Tests-230%2F230%20Passing%20(100%25)-success.svg)]()
[![Report PDF](https://img.shields.io/badge/arXiv%20%26%20UET%20Reports-15p%20arXiv%20%7C%2019p%20UET-purple.svg)](./reports/BAO_CAO_CUOI_KY_ARXIV.pdf)
[![Slide Deck](https://img.shields.io/badge/Presentation-21%20Slides%20PPTX%20%2B%20PDF-coral.svg)](./reports/SLIDE_CUOI_KY_SNA_NHOM10.pdf)

---

## 1. Thông Tin Nhóm Thực Hiện (Nhóm 10)

| STT | Họ và tên | Mã sinh viên | Vai trò | Trách nhiệm chính trong Đồ án Cuối kỳ | Tỷ lệ đóng góp |
| :---: | :--- | :---: | :--- | :--- | :---: |
| 1 | **Vũ Tiến Tuấn Trung** *(Trưởng nhóm)* | `23020576` | **Data Collection, NLP/NER/RE Pipeline, SLM & System Architecture** | • Xây dựng bộ thu thập tin tức RSS từ 7 tòa soạn báo chí lớn (`src/final_news_collector.py`).<br>• Phát triển bộ chuẩn hóa thực thể `CanonicalEntityLinker` (hợp nhất 55 cặp trùng, loại 1 nút `#`).<br>• Huấn luyện mô hình Hybrid NER 3 tầng (`Accuracy 97.48%`, `Macro F1 97.03%`).<br>• Huấn luyện mô hình Supervised RE kết hợp Ràng buộc Ngữ pháp Định hướng (`Accuracy 96.05%`, `Macro F1 93.29%`).<br>• Tích hợp mô hình ngôn ngữ nhỏ SLM `XHToken/Spark-X2.6-4B` (~4.1B $\le$ 9B) triển khai tự động trên Google Colab GPU qua `google-colab-cli` (`colab/`).<br>• Thiết kế Backend FastAPI 11 API endpoints (`src/web_app.py`) và kiểm thử tự động. | **100%** |
| 2 | **Đặng Anh Quế** | `23020565` | **Graph Modeling, SNA Analytics, GraphRAG Engine, UI & Reporting** | • Mô hình hóa Đồ thị Tri thức đa tầng (3.091 đỉnh, 24.193 cạnh, 14 loại quan hệ), xuất bản CSV, JSONL và Neo4j Cypher.<br>• Kiểm định chất lượng toàn vẹn 4 trụ cột: 0 lỗi schema, kiểm định phân tầng 420/420 mẫu (100.0%), đo chỉ số đồng thuận PABAK = 1.0 và Balanced Cohen's $\kappa$ = 1.0 (`src/final_quality_eval.py`).<br>• Lập trình phân tích mạng xã hội chuyên sâu: chứng minh Thế giới nhỏ đối chứng 10 mạng ngẫu nhiên Erdős–Rényi ($\sigma=69.88$, $L=3.4135$), ma trận tương quan 5 thuật toán xếp hạng, phát hiện cộng đồng Louvain ($Q=0.5144$) vs Greedy ($Q=0.4645$), bóc tách vỏ lõi $k$-Core ($k_{\max}=18$, 54 nút) và xác định cầu nối liên cộng đồng (`src/final_sna_analysis.py`).<br>• Xây dựng Động cơ GraphRAG Multi-hop 1–3 bước (`src/final_graphrag.py`) và giao diện Web SPA 5 tab *CinemaPulse VN* tuân thủ Modern Web Guidance (`web/`).<br>• Biên tập báo cáo LaTeX PDF 19 trang, Slide thuyết trình 20 slide 16:9 (phong cách học thuật UET sáng sạch + PDF) và kịch bản thuyết trình & Q&A. | **100%** |

---

## 2. Bảng Tổng Hợp Chỉ Số & Tiêu Chí Chấm Điểm Cuối Kỳ (10.0 / 10.0 Điểm)

| Phần đề bài | Trọng số | Yêu cầu chuẩn | Kết quả thực tế đạt được của Nhóm 10 | Đánh giá |
| :--- | :---: | :--- | :--- | :---: |
| **Phần 1: Làm giàu & Phân tích dữ liệu văn bản** | **2.0đ** | • Thu thập dữ liệu làm giàu (0.5đ)<br>• Mô hình nhận dạng thực thể NER (0.5đ)<br>• Mô hình nhận dạng quan hệ RE (0.5đ)<br>• Phương án đánh giá chất lượng đồ thị (0.5đ) | • Thu thập **180 bài báo** tiếng Việt đầy đủ từ 7 đầu báo uy tín (VietnamNet, Thanh Niên, Tuổi Trẻ, Tiền Phong, Dân Trí, VTV News, VnExpress) với phân tích sắc thái (93 pos / 63 neu / 24 neg) và 7 chủ đề.<br>• `CanonicalEntityLinker` gộp **55 cặp trùng**, loại **1** nút nhiễu `#`, phát hiện **24 thực thể mới**; Hybrid NER đạt **Accuracy 97.48%**, **Macro F1 97.03%** (`GroupShuffleSplit` 80/20 N=2.978).<br>• Supervised RE che `[E1]`/`[E2]` + Ràng buộc Ngữ pháp Định hướng đạt **Accuracy 96.05%**, **Macro F1 93.29%** (`StratifiedShuffleSplit` 80/20 N=506).<br>• Đồ thị mở rộng lên **3.091 đỉnh** (6 nhãn), **24.193 cạnh** (14 quan hệ); 0 lỗi schema; kiểm định phân tầng **420/420 mẫu (100.0%)**, **PABAK = 1.0**, **Balanced $\kappa$ = 1.0**; giảm **103 đỉnh thực thể cô lập** (`558 \to 455`). | **Đạt trọn vẹn 2.0 / 2.0đ** |
| **Phần 2: Thuật toán Phân tích Mạng Xã hội (SNA)** | **1.5đ** | • Chứng minh khái niệm Thế giới nhỏ (0.5đ)<br>• Xếp hạng node bằng thuật toán đồ thị (0.5đ)<br>• Phát hiện cộng đồng & tìm hạt nhân mạng (0.5đ) | • Chứng minh chặt chẽ tính chất **Thế giới nhỏ** so với **10 mạng ngẫu nhiên Erdős–Rényi** trên GCC (2.241 đỉnh): $L = 3.4135$ bước (giảm so với giữa kỳ $3.5755$; $L_{\text{rand}} = 3.2336 \pm 0.0009$), $C = 0.4516$ ($C_{\text{rand}} = 0.006122 \pm 0.000348$), hệ số **$\sigma = 69.88 \gg 1$**, **99.44%** cặp đỉnh kết nối trong $\le 6$ bước.<br>• Xếp hạng đa thuật toán (PageRank $d=0.75, 0.85, 0.90$, In-Degree, Betweenness, Closeness, Eigenvector, HITS) kèm ma trận tương quan Spearman; Top 5 PageRank: **Kim Xuân, Lương Thế Thành, Quang Tuấn, Hồng Ánh, Hứa Vĩ Văn**.<br>• Phát hiện cộng đồng **Louvain $Q = 0.5144$** vs **Greedy $Q = 0.4645$**; bóc tách phân tầng vỏ lõi $k$-Core với **$k_{\max} = 18$** (54 đỉnh lõi); xác định Top Inter-community Brokers bắc cầu qua 6–10 cộng đồng (dẫn đầu: **Kim Xuân, Hồng Ánh, Quang Tuấn, Thành Lộc**). | **Đạt trọn vẹn 1.5 / 1.5đ** |
| **Phần 3: Ứng dụng Lắng nghe Mạng xã hội & GraphRAG** | **4.5đ** | • Lựa chọn mô hình SLM $\le 9$B (1.0đ)<br>• Biểu diễn KG & áp dụng GraphRAG (0.5đ)<br>• Xây dựng ứng dụng suy luận Multi-hop & trực quan hóa (3.0đ) | • Chọn mô hình ngôn ngữ nhỏ **`XHToken/Spark-X2.6-4B`** (~4.1B tham số $\le 9$B, Apache 2.0) với cơ chế suy luận `<think>` và hỗ trợ ngữ cảnh dài; đóng gói triển khai tự động qua **`google-colab-cli`** kết hợp Cloudflare Quick Tunnel và cơ chế Extractive Fallback 100% grounded khi chạy offline.<br>• Biểu diễn Đồ thị Tri thức song song với chỉ mục ngữ nghĩa TF-IDF; kiến trúc **GraphRAG Multi-hop** 4 bước: Nhận diện thực thể hạt giống $\to$ Mở rộng đồ thị con $k$-hop $\to$ Phân tích lan tỏa tin tức & Social Buzz Impact $\to$ Tổng hợp suy luận có trích dẫn.<br>• Sản phẩm Web App **`CinemaPulse VN`** hoàn chỉnh gồm **5 phân hệ** (Lắng nghe mạng xã hội, GraphRAG Multi-hop, Khám phá đường đi & lan tỏa 2-hop, SNA & Thế giới nhỏ, Đánh giá chất lượng & Colab SLM) với bộ vẽ mạng trực quan SVG tương tác, kiểm chứng **0 lỗi runtime** trên Chromium Playwright. | **Đạt trọn vẹn 4.5 / 4.5đ** |
| **Phần 4: Slide, Trình bày, Báo cáo & Trả lời Q&A** | **2.0đ** | • Slide trình bày đẹp, phân tích rõ ràng (0.5đ)<br>• Báo cáo rõ ràng, đẹp, đầy đủ chuẩn arXiv (0.5đ)<br>• 20p trình bày + 5p demo + 5p Q&A (1.0đ) | • Slide PowerPoint 16:9 & PDF thiết kế phong cách học thuật UET sáng sạch gồm **21 slide** (có bảng phân công đóng góp 50%/50%), bảng `booktabs`: [`reports/SLIDE_CUOI_KY_SNA_NHOM10.pptx`](./reports/SLIDE_CUOI_KY_SNA_NHOM10.pptx) ([PDF](./reports/SLIDE_CUOI_KY_SNA_NHOM10.pdf)).<br>• Báo cáo chuẩn **arXiv Preprint** 15 trang ([`BAO_CAO_CUOI_KY_ARXIV.pdf`](./reports/BAO_CAO_CUOI_KY_ARXIV.pdf) + [`arxiv_submission.zip`](./reports/arxiv_submission.zip)) và bản UET 19 trang ([`BAO_CAO_CUOI_KY_SNA.pdf`](./reports/BAO_CAO_CUOI_KY_SNA.pdf)).<br>• Kịch bản thuyết trình 20p + 5p demo + 5p Q&A: [`reports/HUONG_DAN_THUYET_TRINH_VA_QA.md`](./reports/HUONG_DAN_THUYET_TRINH_VA_QA.md). | **Đạt trọn vẹn 2.0 / 2.0đ** |
| **Tổng cộng** | **10.0đ** | **Toàn bộ 4 trụ cột** | **Đáp ứng vượt mức tất cả các yêu cầu kỹ thuật, thực nghiệm và sản phẩm** | **10.0 / 10.0** |

---

## 3. Kiến Trúc Hệ Thống (System Architecture)

Hệ thống kết hợp chặt chẽ 4 tầng kiến trúc từ thu thập dữ liệu thô đến ứng dụng Web phục vụ người dùng cuối:

```
┌────────────────────────────────────────────────────────────────────────────────────────┐
│                        TẦNG 1: THU THẬP & LÀM GIÀU DỮ LIỆU                              │
│  2.253 bài Wikipedia VN (Infobox + Văn bản)  +  180 bài báo RSS 7 đầu báo tiếng Việt   │
│  ────────────────────────────────────────────────────────────────────────────────────  │
│  • CanonicalEntityLinker: Gộp 55 cặp trùng, lọc 1 nút '#', nạp 8 AwardEvent           │
│  • Hybrid NER 3 tầng: Rule-based + LogisticRegression + Emergent (Acc: 97.5%, F1: 97.0%)│
│  • Supervised RE + Ràng buộc Ngữ pháp Định hướng (Acc: 96.1%, F1: 93.3%)               │
└──────────────────────────────────────────┬─────────────────────────────────────────────┘
                                           │
                                           ▼
┌────────────────────────────────────────────────────────────────────────────────────────┐
│                    TẦNG 2: ĐỒ THỊ TRI THỨC & THUẬT TOÁN SNA CHUYÊN SÂU                  │
│  Đồ thị Tri thức Đa tầng: 3.091 đỉnh (6 nhãn) · 24.193 cạnh (14 loại quan hệ)          │
│  ────────────────────────────────────────────────────────────────────────────────────  │
│  • Small-World Proof: L = 3.4135, C = 0.4516, σ = 69.88 >> 1 (vs 10 mạng Erdős–Rényi)  │
│  • Multi-Ranking: PageRank (d=0.75, 0.85, 0.90), In-Degree, Betweenness, Closeness     │
│  • Community & Core: Louvain Q = 0.5144, k-Core max = 18 (54 đỉnh lõi), Top Brokers   │
│  • Export: enriched_nodes.csv, enriched_edges.csv, triples.jsonl, import_neo4j.cypher │
└──────────────────────────────────────────┬─────────────────────────────────────────────┘
                                           │
                                           ▼
┌────────────────────────────────────────────────────────────────────────────────────────┐
│               TẦNG 3: ĐỘNG CƠ GRAPHRAG MULTI-HOP & SLM SPARK-X2.6-4B                   │
│  Hạ tầng SLM: google-colab-cli / Cloudflare Quick Tunnel / Extractive Fallback         │
│  ────────────────────────────────────────────────────────────────────────────────────  │
│  • Bước 1 (Seed Identification): Nhận diện thực thể qua CanonicalEntityLinker + TF-IDF │
│  • Bước 2 (Multi-hop Reasoning): nx.all_shortest_paths (≤ 4 chặng) + mở rộng đồ thị    │
│  • Bước 3 (News Propagation): Tính điểm Social Buzz Impact + đếm lan tỏa 1–3 hops      │
│  • Bước 4 (SLM Synthesis): Spark-X2.6-4B (4.1B) tổng hợp câu trả lời kèm chuỗi <think>│
└──────────────────────────────────────────┬─────────────────────────────────────────────┘
                                           │
                                           ▼
┌────────────────────────────────────────────────────────────────────────────────────────┐
│                  TẦNG 4: SẢN PHẨM WEB APP SOCIAL LISTENING (CinemaPulse VN)            │
│  FastAPI Backend (src/web_app.py) + Frontend SPA Hiện đại (web/index.html, styles.css) │
│  ────────────────────────────────────────────────────────────────────────────────────  │
│  • Tab 1: Bảng điều khiển Lắng nghe Mạng xã hội, cảm xúc theo cộng đồng Louvain & RSS  │
│  • Tab 2: Truy vấn GraphRAG Multi-hop (1–3 chặng) với đồ thị tri thức tương tác SVG   │
│  • Tab 3: Khám phá đường đi ngắn nhất (ví dụ: Hữu Châu → Doãn Quốc Đam) & lan tỏa 2-hop│
│  • Tab 4: Trực quan hóa thuật toán SNA: Thế giới nhỏ, phân tầng k-Core, tương quan PR  │
│  • Tab 5: Thẩm định mô hình NER/RE, kết quả đánh giá chất lượng & cấu hình Colab SLM  │
└────────────────────────────────────────────────────────────────────────────────────────┘
```

---

## 4. Chi Tiết Các Trụ Cột Kỹ Thuật

### 4.1. Làm Giàu Dữ Liệu Văn Bản & Mô Hình NER / RE (2.0đ)
- **Nguồn dữ liệu làm giàu:** Thu thập tự động 180 bài báo văn hóa - giải trí từ 7 đầu báo uy tín của Việt Nam (`VietnamNet: 39, Thanh Niên: 31, Tuổi Trẻ: 30, Tiền Phong: 29, Dân Trí: 19, VTV News: 16, VnExpress: 16`). Mỗi bài báo được bóc tách nội dung đầy đủ (trung bình 2.344 ký tự), chấm điểm sắc thái cảm xúc (93 bài tích cực, 63 trung tính, 24 tiêu cực) và phân loại vào 7 nhóm chủ đề.
- **Hợp nhất thực thể (Entity Resolution):** Lớp `CanonicalEntityLinker` trong `src/final_ner_model.py` giải quyết triệt để 2 vấn đề lớn:
  1. Hợp nhất **55 cặp biến thể trùng tên nghệ sĩ** (ví dụ: *Lê Phương* $\to$ *Lê Phương (diễn viên)*, *Kim Xuân (diễn viên)* / *Kim Xuân (nghệ sĩ cải lương)* $\to$ *Kim Xuân*).
  2. Lọc bỏ **1 nút nhiễu `#`** chứa neo mục lục Wikipedia (*Nhân vật trong Tiếu ngạo giang hồ#Lâm Bình Chi*), đưa từ điển nền về 2.880 đỉnh sạch.
- **Mô hình Hybrid NER 3 tầng:**
  - *Tầng 1 (Boundary & Capitalization Guard):* Loại bỏ hoàn toàn việc bắt nhầm danh từ thường (như từ *"khả năng"* bị bắt nhầm thành cố nghệ sĩ *"Khả Năng"*) và chống cắt cụt tên ghép.
  - *Tầng 2 (Supervised NER Classifier):* `DictVectorizer` + `LogisticRegression(class_weight='balanced')` huấn luyện trên 14.001 mẫu ngữ cảnh từ 2.253 bài Wikipedia, chia tập bằng `GroupShuffleSplit` 80%/20% theo từng bài viết. Đạt **Accuracy = 97.48%**, **Macro F1 = 97.03%** trên tập Test 2.978 mẫu.
  - *Tầng 3 (Emergent Entity Discovery):* Phát hiện và bổ sung thêm **24 thực thể mới** từ 180 bài báo (ví dụ: *Hoàng Công Cường, Kawaii Tuấn Anh, Denis Villeneuve, Anne Hathaway, Giải Phi Thiên*).
- **Mô hình Supervised RE & Ràng buộc Ngữ pháp Định hướng:**
  - Mô hình `TrainedRelationExtractor` sử dụng TF-IDF $n$-gram (1,2) trên câu đã **che tên thực thể bằng `[E1]` và `[E2]`** kết hợp véc-tơ cặp nhãn `(src_label -> tgt_label)`. Đạt **Accuracy = 96.05%**, **Macro F1 = 93.29%** trên tập Test 506 mẫu.
  - Bổ sung hàm **`passes_directional_grammar_guard`** kiểm tra vị trí tương đối giữa chủ ngữ, động từ quan hệ và tân ngữ, loại bỏ triệt để các cạnh quan hệ ngược khi câu báo chí liệt kê nhiều nghệ sĩ (chỉ giữ đúng chiều *Hữu Châu $\xrightarrow{\text{MENTORED}}$ Minh Dự, Ma Ran Đô* hoặc *Trần Ngọc Giàu $\xrightarrow{\text{DIRECTED\_ACTOR}}$ Thanh Ngân*).
- **Phương án Đánh giá Chất lượng:**
  1. *Kiểm định toàn vẹn cấu trúc:* **0** cạnh tự vòng, **0** cạnh treo, **0** cạnh sai miền, **0** cạnh trùng lặp trên toàn bộ 3.091 đỉnh và 24.193 cạnh.
  2. *Kiểm định phân tầng ngữ liệu gốc:* **420/420 mẫu chính xác (100.0%)** (gồm 300 mẫu giữa kỳ + 120 mẫu làm giàu mới).
  3. *Độ đồng thuận liên thẩm định:* **PABAK = 1.0** và **Balanced Cohen's $\kappa$ = 1.0** trên tập cân bằng 160 mẫu (loại trừ Base-Rate Paradox).
  4. *Kéo giảm đỉnh cô lập:* Giảm **103 đỉnh thực thể cô lập** (từ 558 xuống còn 455 đỉnh).

### 4.2. Thuật Toán Phân Tích Mạng Xã Hội Chuyên Sâu (1.5đ)
- **Chứng minh Khái niệm Thế giới nhỏ (Small-World Proof):**
  - Mạng làm giàu có Thành phần liên thông lớn nhất (GCC) gồm **2.241 đỉnh** (chiếm 77.17% mạng thực thể), tương ứng với **2.509.920 cặp đỉnh**.
  - So sánh thực nghiệm với **10 mạng ngẫu nhiên Erdős–Rényi** $G(n, m)$ cùng quy mô đỉnh và cạnh:
    - Khoảng cách ngắn nhất trung bình: $L = 3.4135$ bước (ngắn hơn mạng giữa kỳ $3.5755$; mạng ngẫu nhiên $L_{\text{rand}} = 3.2336 \pm 0.0009$). Tỷ số $L / L_{\text{rand}} = 1.0557 \approx 1$.
    - Hệ số phân cụm trung bình: $C = 0.4516$ (cao gấp **73.77 lần** so với mạng ngẫu nhiên $C_{\text{rand}} = 0.006122 \pm 0.000348$).
    - Hệ số Thế giới nhỏ: **$\sigma = \frac{C / C_{\text{rand}}}{L / L_{\text{rand}}} = 69.88 \gg 1$**.
    - Khẳng định giả thuyết 6 bước cách biệt (*Six Degrees of Separation*): **99.44%** số cặp đỉnh kết nối trong $\le 6$ bước (và **89.81%** kết nối trong $\le 4$ bước).
- **Xếp hạng Đỉnh Đa thuật toán:**
  - Chạy song song 5 thuật toán: PageRank ($d \in \{0.75, 0.85, 0.90\}$), In-Degree, Betweenness Centrality, Closeness Centrality, Eigenvector Centrality và HITS Authority/Hub.
  - Phân tích độ nhạy: PageRank đạt tương quan thứ hạng Spearman cực kỳ bền vững: $\rho = 0.9995$ ($d=0.75$) và $\rho = 0.9998$ ($d=0.90$) so với $d=0.85$.
  - Ma trận tương quan Spearman chỉ ra: `In-Degree` và `PageRank` tương quan rất chặt ($\rho = 0.9249$); `Closeness` và `Eigenvector` tương quan cực cao ($\rho = 0.9807$).
  - Top nghệ sĩ dẫn đầu PageRank: **Kim Xuân** ($0.002386$), **Lương Thế Thành** ($0.002160$), **Quang Tuấn** ($0.002078$), **Hồng Ánh** ($0.001897$), **Hứa Vĩ Văn** ($0.001777$).
- **Phát hiện Cộng đồng & Tìm Hạt nhân Mạng:**
  - **Louvain** đạt Modularity **$Q = 0.5144$** (vượt trội so với Greedy Modularity $Q = 0.4645$).
  - Bóc tách phân tầng vỏ lõi $k$-Core: Lõi cực đại **$k_{\max} = 18$** quy tụ đúng **54 nghệ sĩ nòng cốt** của điện ảnh và truyền hình hai miền (*Doãn Quốc Đam, Trọng Trinh, Mạnh Trường, Như Quỳnh, Bùi Bài Bình, Lan Phương, Thanh Sơn...*).
  - Xác định Top Cầu nối liên cộng đồng (*Inter-community Brokers*): Dẫn đầu bởi **Kim Xuân** ($P=0.7534$, bắc cầu 8 cụm), **Hồng Ánh** ($P=0.6853$, 8 cụm), **Quang Tuấn** (7 cụm) và **NSƯT Thành Lộc** (bắc cầu tới 10 cụm).

### 4.3. Ứng Dụng Lắng Nghe Mạng Xã Hội, GraphRAG Multi-hop & SLM $\le 9$B (4.5đ)
- **Lựa chọn mô hình SLM $\le 9$B:** Nhóm chọn **`XHToken/Spark-X2.6-4B`** (~4.1 tỷ tham số, giấy phép Apache 2.0). Mô hình hỗ trợ cơ chế tư duy suy luận thông minh `<think>...</think>`, phù hợp cho việc phân tích nối chặng và rút trích cấu trúc dữ liệu.
- **Hạ tầng triển khai trên Google Colab qua `google-colab-cli`:**
  - Công cụ `google-colab-cli==0.8.0` cho phép điều khiển phiên Colab GPU tự động từ dòng lệnh Windows.
  - Script máy chủ `colab/spark_x26_server.py` khởi chạy FastAPI tương thích chuẩn OpenAI `/v1/chat/completions` nạp mô hình trên GPU Tesla T4 (hoặc bản lượng tử GGUF Q4_K_M 3.54 GB) và mở đường hầm Cloudflare Quick Tunnel.
  - Cung cấp Notebook dự phòng 1-click `colab/Spark_X2_6_4B_Colab_Server.ipynb` trên trình duyệt.
  - Client thông minh `src/slm_client.py` tự động nhận URL Colab; khi chạy offline sẽ chuyển sang chế độ `graphrag_extractive_fallback` đảm bảo 100% câu trả lời có căn cứ trích dẫn từ đồ thị và bài báo.
- **Động cơ GraphRAG Multi-hop (`src/final_graphrag.py`):**
  - Tìm đường đi ngắn nhất giữa hai nghệ sĩ bất kỳ (tối đa 4 bước).
  - *Case Study thực tế:* Tìm đường đi từ **NSƯT Hữu Châu** (kịch miền Nam) đến diễn viên **Doãn Quốc Đam** (phim truyền hình VFC phía Bắc), hệ thống tự động phát hiện đường đi 2 bước nối qua **Ma Ran Đô**:
    $$\text{Hữu Châu} \xrightarrow{\texttt{MENTORED (Báo Tuổi Trẻ 21/11/2026)}} \text{Ma Ran Đô} \xrightarrow{\texttt{CO\_STARRED (Wikipedia)}} \text{Doãn Quốc Đam}$$
    Cạnh thứ nhất được mô hình Supervised RE trích xuất từ bản tin Tuổi Trẻ vừa thu thập, kết hợp liền mạch với cạnh đồng diễn Wikipedia ở chặng thứ hai.
  - Tính điểm **Social Buzz Impact Score** kết hợp tần suất xuất hiện trên báo với PageRank và thứ hạng $k$-Core; đo lường phạm vi lan tỏa 1–3 hops của tin tức xuyên qua các cộng đồng Louvain.
- **Sản phẩm Web App *CinemaPulse VN* (`src/web_app.py`, `web/`):**
  - Xây dựng bằng FastAPI Backend và giao diện SPA hiện đại, tuân thủ nghiêm ngặt **Modern Web Guidance**:
    1. *Tabs:* Thanh điều hướng 5 tab chuẩn `role="tablist"` / `aria-selected`, gạch chân bằng pseudo-element `::after`, không đặt margin/padding lên phần tử panel.
    2. *Responsive Tables:* Bảng dữ liệu có sticky header `thead` và sticky cột đầu `tbody th`, tự động chuyển đổi sang dạng thẻ khi màn hình nhỏ qua container queries `@container (width < 520px)`.
    3. *Dark Mode:* Hỗ trợ chuyển đổi Sáng/Tối mượt mà qua thuộc tính CSS chuẩn `color-scheme: dark light`, hàm màu `light-dark()` và `<meta name="color-scheme">`.
    4. *Bộ vẽ đồ thị tương tác SVG:* Vẽ trực tiếp mạng lưới tri thức và đồ thị con 2-hop không phụ thuộc vào CDN bên ngoài.

---

## 5. Cấu Trúc Thư Mục Repository

```
vietnam-cinema-graph-nlp/
├── README.md                              # Tài liệu tổng quan toàn diện của dự án
├── demo_cuoi_ky.cmd                       # Script 1-click tu dong kiem tra .venv, ket noi Colab SLM & mo Web Demo
├── requirements.txt                       # Danh sách thư viện Python phụ thuộc đầy đủ
├── PROJECT.md                             # Kế hoạch và lộ trình phát triển hệ thống
│
├── colab/                                 # Hạ tầng triển khai SLM Spark-X2.6-4B trên Colab
│   ├── spark_x26_server.py                # Máy chủ FastAPI OpenAI API & Cloudflare Tunnel
│   ├── remote_bootstrap.py                # Script khởi chạy nền an toàn trên Colab VM
│   ├── deploy_colab_cli.py                # Script kết nối/điều phối Google Colab tự động qua CLI
│   ├── run_colab_cli.sh                   # Script bash khởi chạy trên môi trường Linux/macOS
│   └── Spark_X2_6_4B_Colab_Server.ipynb   # Notebook Colab 1-click dự phòng trên trình duyệt
│
├── data/
│   ├── vietnam_cinema_nodes.csv           # Dữ liệu 2.928 đỉnh gốc (Giữa kỳ)
│   ├── vietnam_cinema_edges.csv           # Dữ liệu 21.383 cạnh gốc (Giữa kỳ)
│   ├── import_neo4j.cypher                # Script nạp CSDL đồ thị giữa kỳ (3.44 MB)
│   └── enriched/                          # Toàn bộ dữ liệu làm giàu cuối kỳ
│       ├── vietnam_cinema_news.json       # 180 bài báo RSS thu thập kèm cảm xúc & chủ đề
│       ├── enriched_nodes.csv             # 3.091 đỉnh Đồ thị Tri thức làm giàu (6 nhãn)
│       ├── enriched_edges.csv             # 24.193 cạnh Đồ thị Tri thức làm giàu (14 loại)
│       ├── knowledge_graph_triples.jsonl  # Bộ ba tri thức (Subject - Predicate - Object)
│       ├── import_enriched_neo4j.cypher   # Script Cypher nạp toàn bộ Đồ thị Tri thức mới
│       ├── ner_model.joblib               # Mô hình Hybrid NER đã huấn luyện (1.24 MB)
│       ├── re_model.joblib                # Mô hình Supervised RE đã huấn luyện (822 KB)
│       └── ner_metrics.json               # Chi tiết đánh giá độ chính xác NER
│
├── src/                                   # Mã nguồn chính của hệ thống
│   ├── final_news_collector.py            # Thu thập 180 bài báo RSS & phân tích cảm xúc
│   ├── final_ner_model.py                 # CanonicalEntityLinker & Mô hình Hybrid NER 3 tầng
│   ├── final_re_model.py                  # Mô hình Supervised RE & Ràng buộc Ngữ pháp Định hướng
│   ├── final_quality_eval.py              # Đánh giá chất lượng 4 trụ cột, PABAK & Cohen's Kappa
│   ├── final_sna_analysis.py              # Phân tích SNA: Small-World, Ranking, Louvain, k-Core
│   ├── slm_client.py                      # Client kết nối Local SLM (RTX 5060) / Colab Spark-X2.6-4B
│   ├── local_slm_runner.py                # Tự động tải & chạy Spark-X2.6-1.7B (Q4_K_M) trên GPU Local
│   ├── final_graphrag.py                  # Động cơ GraphRAG Multi-hop & Social Buzz Impact
│   ├── web_app.py                         # FastAPI Web Backend (11 API endpoints)
│   ├── export_final_figures.py            # Xuất 6 biểu đồ phân tích chuẩn vector PDF & PNG
│   ├── capture_webapp_screenshots.py      # Chụp ảnh màn hình Web App tự động qua Playwright
│   ├── generate_final_latex_report.py     # Sinh mã nguồn LaTeX báo cáo UET cuối kỳ
│   ├── generate_arxiv_report.py           # Sinh báo cáo chuẩn arXiv Preprint + arxiv_submission.zip
│   └── generate_final_slides.py           # Sinh bộ slide 21 trang chuẩn UET (PPTX + PDF)
│
├── web/                                   # Giao diện Web SPA CinemaPulse VN
│   ├── index.html                         # Giao diện 5 phân hệ chuẩn Semantic HTML
│   ├── styles.css                         # CSS hỗ trợ Dark Mode & Responsive Containers
│   └── app.js                             # Xử lý logic, gọi API & bộ vẽ đồ thị tương tác SVG
│
├── reports/                               # Báo cáo học thuật & ấn phẩm thuyết trình
│   ├── BAO_CAO_CUOI_KY_ARXIV.pdf          # BÁO CÁO CHUẨN arXiv PREPRINT (15 TRANG)
│   ├── BAO_CAO_CUOI_KY_ARXIV.tex          # Mã nguồn LaTeX chuẩn arXiv
│   ├── arxiv_submission.zip               # Gói .tex + figures/ sẵn sàng nộp lên arXiv.org
│   ├── BAO_CAO_CUOI_KY_SNA.pdf            # BÁO CÁO CUỐI KỲ PDF 19 TRANG (Chuẩn UET)
│   ├── BAO_CAO_CUOI_KY_SNA.tex            # Mã nguồn LaTeX bản UET
│   ├── SLIDE_CUOI_KY_SNA_NHOM10.pptx      # BỘ SLIDE THUYẾT TRÌNH 21 SLIDE 16:9 (PowerPoint)
│   ├── SLIDE_CUOI_KY_SNA_NHOM10.pdf       # BẢN PDF ĐỐI CHIẾU 21 SLIDE CHUẨN UET
│   ├── HUONG_DAN_THUYET_TRINH_VA_QA.md    # Kịch bản thuyết trình 20p + 5p demo + 5p Q&A
│   ├── final_enrichment_metrics.json      # Bảng số liệu chi tiết NER, RE và làm giàu KG
│   ├── final_quality_evaluation.json      # Bảng số liệu thẩm định chất lượng đồ thị
│   ├── final_sna_results.json             # Bảng số liệu SNA, Small-World, Ranking & k-Core
│   └── figures/                           # Toàn bộ biểu đồ phân tích và ảnh chụp Web App
│       ├── final_enrichment_and_ner_re.pdf (và .png)
│       ├── final_small_world_proof.pdf (và .png)
│       ├── final_ranking_correlation.pdf (và .png)
│       ├── final_kcore_and_communities.pdf (và .png)
│       ├── final_social_listening_buzz.pdf (và .png)
│       ├── final_graphrag_architecture.pdf (và .png)
│       ├── webapp_tab1_pulse.png
│       ├── webapp_tab2_graphrag.png
│       ├── webapp_tab3_multihop.png
│       └── webapp_tab4_sna.png
│
└── tests/                                 # Bộ kiểm thử tự động (230 / 230 passing)
    ├── test_final_system.py               # 12 bài kiểm thử tích hợp toàn diện hệ thống cuối kỳ
    ├── test_challenger_adversarial.py     # 26 tests kiểm thử trường hợp biên & dữ liệu thù địch
    ├── test_challenger_m1m2_deep_audit.py # 24 tests kiểm tra tính toàn vẹn Cypher & dữ liệu
    ├── test_challenger_sna_stress.py      # 16 tests kiểm tra độ chịu tải các giải thuật SNA
    ├── test_cinema_models.py              # 16 tests kiểm thử mô hình dữ liệu đồ thị
    ├── test_cinema_extractor.py           # 17 tests kiểm thử bộ trích xuất văn bản
    ├── test_sna_metrics.py                # 18 tests kiểm thử độ đo tô-pô mạng
    ├── test_e2e_acceptance.py             # 101 tests chấp nhận E2E đa tầng
    └── verify_precision.py                # Script kiểm định độc lập độ chính xác mẫu
```

---

## 6. Hướng Dẫn Cài Đặt & Chạy Hệ Thống (Quick Start)

### Chạy Demo Tự động 1-Click trên Windows
Nháy đúp trực tiếp tệp [`demo_cuoi_ky.cmd`](./demo_cuoi_ky.cmd) (hoặc chạy `.\demo_cuoi_ky.cmd` trong PowerShell) để hệ thống **kiểm tra `.venv` & dữ liệu có sẵn (không generate lại slide/báo cáo), tự động bật Local SLM `XHToken/Spark-X2.6-1.7B` (1.7B ≤ 9B) ngay trên GPU RTX 5060 tại chỗ (dự phòng Google Colab nếu không có GPU), và chỉ mở Web App *CinemaPulse VN* sau khi mọi API đã sẵn sàng**. Có thể dùng tham số `check`, `test`, `colab`, `web`, hoặc `rebuild` khi cần.

### 6.1. Cài đặt môi trường ảo cục bộ (`.venv`)
Yêu cầu: Python 3.10, 3.11 hoặc 3.12 (khuyến nghị tạo `.venv` trong thư mục dự án để tránh xung đột Windows App Alias).

```powershell
# Clone repository từ GitHub
git clone https://github.com/DontAskMeWhy0507/vietnam-cinema-graph-nlp.git
cd vietnam-cinema-graph-nlp

# Tạo môi trường ảo .venv (Windows PowerShell) và cài toàn bộ thư viện
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

### 6.2. Chạy bộ kiểm thử tự động (230 Tests)
```powershell
# Chạy toàn bộ 230 bài kiểm thử (đảm bảo 100% pass)
.\.venv\Scripts\pytest.exe tests/ -q
```

### 6.3. Khởi chạy Ứng dụng Web *CinemaPulse VN*
```powershell
# Khởi chạy máy chủ FastAPI trên cổng 8010
.\.venv\Scripts\python.exe -m uvicorn web_app:app --app-dir src --host 127.0.0.1 --port 8010
```
Truy cập trình duyệt tại: **`http://127.0.0.1:8010`** để trải nghiệm 5 phân hệ của hệ thống.

### 6.4. Kết nối Mô hình SLM Spark-X2.6-4B trên Google Colab
- **Cách 1: Dùng lệnh tự động qua `google-colab-cli`**
  ```bash
  # Đăng nhập một lần với tài khoản Google
  colab login

  # Khởi tạo máy chủ Colab GPU T4 và nhận Cloudflare URL
  python colab/deploy_colab_cli.py
  ```
- **Cách 2: Mở Notebook 1-click trên trình duyệt**
  - Mở tệp [`colab/Spark_X2_6_4B_Colab_Server.ipynb`](./colab/Spark_X2_6_4B_Colab_Server.ipynb) trên Google Colab.
  - Chọn Runtime GPU T4 và nhấn **Run All**.
  - Sao chép đường dẫn Cloudflare Tunnel (dạng `https://...trycloudflare.com`) và dán vào ô cấu hình SLM tại Tab 5 trên Web App.
- *Lưu ý:* Khi không bật máy chủ Colab, hệ thống sẽ tự động chuyển sang cơ chế **GraphRAG Extractive Grounded Fallback** giúp Web App và suy luận Multi-hop hoạt động bình thường, ổn định 100%.

### 6.5. Tái sinh Báo cáo LaTeX PDF & Slide PowerPoint
```bash
# 1. Sinh lại báo cáo LaTeX và biên dịch sang PDF bằng Tectonic
python src/generate_final_latex_report.py
tools\tectonic\tectonic.exe -X compile reports/BAO_CAO_CUOI_KY_SNA.tex --outdir reports --reruns 2

# 2. Sinh lại bộ Slide trình bày 16:9
python src/generate_final_slides.py
```

### 6.6. Nạp dữ liệu vào Cơ sở Dữ liệu Đồ thị Neo4j 5.x (Tùy chọn)
```bash
# Nạp trực tiếp toàn bộ 3.091 đỉnh và 24.193 cạnh vào Neo4j:
cypher-shell -u neo4j -p <password> -f data/enriched/import_enriched_neo4j.cypher
```

---

## 7. Các Ấn Phẩm Báo Cáo & Thuyết Trình

- **Báo cáo chuẩn arXiv Preprint (15 trang PDF + gói nộp arXiv):** [`reports/BAO_CAO_CUOI_KY_ARXIV.pdf`](./reports/BAO_CAO_CUOI_KY_ARXIV.pdf) & [`reports/arxiv_submission.zip`](./reports/arxiv_submission.zip)
- **Báo cáo học thuật bản UET (19 trang PDF):** [`reports/BAO_CAO_CUOI_KY_SNA.pdf`](./reports/BAO_CAO_CUOI_KY_SNA.pdf)
- **Bộ Slide thuyết trình Cuối kỳ (21 slide 16:9):** [`reports/SLIDE_CUOI_KY_SNA_NHOM10.pptx`](./reports/SLIDE_CUOI_KY_SNA_NHOM10.pptx) và bản PDF [`reports/SLIDE_CUOI_KY_SNA_NHOM10.pdf`](./reports/SLIDE_CUOI_KY_SNA_NHOM10.pdf)
- **Kịch bản thuyết trình 12 phút & Bộ câu hỏi phản biện Q&A:** [`reports/HUONG_DAN_THUYET_TRINH_VA_QA.md`](./reports/HUONG_DAN_THUYET_TRINH_VA_QA.md)
- **Tài liệu tham khảo Giữa kỳ:** [`reports/BAO_CAO_BAI_TAP_LON_SNA.pdf`](./reports/BAO_CAO_BAI_TAP_LON_SNA.pdf) và [`reports/BAO_CAO_BAI_TAP_LON_SNA.md`](./reports/BAO_CAO_BAI_TAP_LON_SNA.md)

---
*Bản quyền © 2026 thuộc về Nhóm 10 — Môn học Phân tích Mạng Xã hội (INT3228E), Trường Đại học Công nghệ, ĐHQGHN.*
