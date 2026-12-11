# Hướng dẫn Thuyết trình & Bộ Câu hỏi Phản biện Q&A — Nhóm 10 (Cuối kỳ SNA)

**Đề tài:** Hệ thống Lắng nghe Mạng xã hội (Social Listening) Điện ảnh & Sân khấu Việt Nam tích hợp Đồ thị Tri thức, GraphRAG Multi-hop và SLM `XHToken/Spark-X2.6-4B` trên `google-colab-cli`.  
**Thành viên Nhóm 10:** Vũ Tiến Tuấn Trung (23020576) & Đặng Anh Quế (23020565).  
**Thời lượng dự kiến:** **30 phút** theo đúng quy định (20 phút trình bày Slide + 5 phút Demo ứng dụng trực tiếp + 5 phút Hỏi đáp Q&A).  
**Hạn nộp bài:** Link GitHub (code + dữ liệu), Báo cáo chuẩn arXiv (`BAO_CAO_CUOI_KY_ARXIV.pdf` / `arxiv_submission.zip`) và Slide (`SLIDE_CUOI_KY_SNA_NHOM10.pdf`) trước **23h59 ngày 20/12/2026**.

---

## Phần 1: Phân vai Thuyết trình 21 Slides (20 phút Slide + 5 phút Demo + 5 phút Q&A)

| Slide | Người trình bày | Thời lượng | Trọng tâm cần nói rõ |
| :--- | :--- | :---: | :--- |
| **1–5** | Vũ Tiến Tuấn Trung | 5.0 phút | Mở đầu bài toán, **Slide 2 nêu rõ Phân công & Tỷ lệ đóng góp (50% / 50%, 100% hoàn thành)**, động lực nâng cấp từ đồ thị giữa kỳ (2.928 nút, 21.383 cạnh) lên hệ thống Social Listening sống, 4 thách thức kỹ thuật và sơ đồ kiến trúc 4 tầng. |
| **6–9** | Vũ Tiến Tuấn Trung | 4.5 phút | **Phần Làm giàu & Đánh giá (2.0đ):** Quét tin RSS từ 10 kênh báo VN $\to$ 180 bài điện ảnh + 666 cạnh `AWARDED_AT` Wikipedia (ràng buộc viết hoa tiếng Việt tránh nhận nhầm *"khả năng"* thành *"NSƯT Khả Năng"*). Gộp 55 đỉnh trùng, bỏ 1 nhiễu `#`. NER Hybrid F1 = **97,03%**, Supervised RE + Directional Guard Acc = **96,05%** (*Hữu Châu $\to$ 5 học trò* đúng 1 chiều). Audit 420/420 mẫu (**100%**, `PABAK=1.0`, `Balanced Kappa=1.0`), giảm **103 đỉnh cô lập** (`558 -> 455`). |
| **10–13** | Đặng Anh Quế | 5.0 phút | **Phần Thuật toán SNA (1.5đ):** Chứng minh *Thế giới nhỏ* đối chứng 10 đồ thị ngẫu nhiên Erdős–Rényi: `L = 3.4135` (`ER = 3.2336`), `C = 0.4516` (gấp **73,77 lần** ER), `σ = 69,88 >> 1`, và **99,44%** cặp kết nối trong **$\le 6$ bước**. Nêu rõ tác động làm giàu làm giảm `L` từ `3.5755 -> 3.4135`. Trình bày Spearman Ranking (`In-Degree ↔ PageRank = 0.9249`), Louvain `Q = 0.5144` vs Greedy `0.4645`, lõi `k_max = 18` (54 đỉnh) và Top Brokers (*Kim Xuân* `P=0.7534`, *Hồng Ánh* nối 8 cụm, *Thành Lộc* nối 10 cụm). |
| **14–16** | Vũ Tiến Tuấn Trung | 3.5 phút | **SLM $\le 9$B & GraphRAG (4.5đ):** Giải thích chọn `XHToken/Spark-X2.6-4B` (~4.1B $\le$ 9B, `<think>` controllable, Apache 2.0), cài `google-colab-cli==0.8.0`, cơ chế Fallback có căn cứ khi Colab offline. So sánh GraphRAG Multi-hop vs Naive RAG, công thức `Social Buzz Impact Score` & kết quả Social Listening trên 180 bài báo. |
| **17–19 + Live Demo** | Đặng Anh Quế | 5.0 phút *(Demo)* | **Demo Web App trực tiếp (`demo_cuoi_ky.cmd` $\to$ `http://127.0.0.1:8010`):** (1) Tab 1 xem KPI & lọc tin theo chủ đề/cảm xúc; (2) Tab 2 gõ truy vấn *Trấn Thành & Ninh Dương Lan Ngọc* xem đồ thị 2-hop; (3) Tab 3 & Tab 4 soi Case Study *Hữu Châu $\to$ Ma Ran Đô $\to$ Doãn Quốc Đam* (2 bước, nối tin Tuổi Trẻ 21/11 với Wikipedia) và bảng Thế giới nhỏ / $k$-Core. |
| **20–21 + Q&A** | Cả hai | 2.0 phút *(Slide)* + 5.0 phút *(Q&A)* | Kết luận kiểm thử (`230/230` tests Pass 100%, 0 lỗi Playwright, báo cáo arXiv 15 trang & UET 19 trang), nêu thẳng thắn 3 hạn chế & hướng phát triển, trả lời câu hỏi phản biện của Thầy. |

---

## Phần 2: Hướng dẫn Chạy Demo Sống trước Hội đồng (Pre-Demo Checklist)

1. Khởi chạy Web App cục bộ trên terminal PowerShell tại `F:\Wiki` bằng `.venv`:
   ```powershell
   .\.venv\Scripts\python.exe -m uvicorn web_app:app --app-dir src --host 127.0.0.1 --port 8010
   ```
   Sau đó mở trình duyệt tại `http://127.0.0.1:8010`.
2. *(Nếu muốn demo `Spark-X2.6-4B` live trên GPU Google Colab T4):*
   - Trên Linux/macOS/WSL2: chạy `bash colab/run_colab_cli.sh` (`colab new -s spark-x26-sna --gpu T4` $\to$ `colab exec -s spark-x26-sna -f colab/spark_x26_server.py`).
   - Hoặc trên trình duyệt Windows: mở `colab/Spark_X2_6_4B_Colab_Server.ipynb` trên Google Colab (T4 GPU), chạy hết các cell, copy URL `https://xxxx.trycloudflare.com` dán vào **Tab 5 $\to$ Lưu & Kiểm tra**. Thanh trạng thái góc trên sẽ chuyển màu xanh `Colab Live: XHToken/Spark-X2.6-4B`.

---

## Phần 3: 15 Câu hỏi Phản biện Chuyên sâu & Đáp án Chuẩn xác

### 1. Về Mô hình Làm giàu NER/RE & Chất lượng (2.0 điểm)
**Câu 1:** *Nhóm huấn luyện mô hình NER và RE bằng dữ liệu Distant Supervision từ Wikipedia. Làm sao đảm bảo mô hình không "học vẹt" (overfit) tên bài viết rồi tự chấm lại chính nó?*  
- **Trả lời:** Nhóm áp dụng hai biện pháp chống rò rỉ dữ liệu nghiêm ngặt: (1) Với **NER**, nhóm tách Train/Test theo **`GroupShuffleSplit` 80%/20% theo từng bài viết Wikipedia**, tức toàn bộ câu của một nghệ sĩ/phim ở tập Test không hề xuất hiện trong tập Train, và đặc trưng học tập trung vào ngữ cảnh trái/phải 2 từ + dấu ngoặc kép chứ không học ID nút. (2) Với **RE**, nhóm **che toàn bộ tên hai thực thể thành token `[E1]` và `[E2]`** trước khi đưa qua TF-IDF $n$-gram $(1,2)$, ép mô hình học cấu trúc cú pháp/động từ nối quan hệ thay vì tên riêng. Kết quả kiểm chứng trên 180 bài báo hoàn toàn mới năm 2026 đạt Precision **100%** trên mẫu thẩm định 120 cạnh.

**Câu 2:** *Tại sao cần lớp Ràng buộc Ngữ pháp Định hướng (`passes_directional_grammar_guard`) sau khi đã có mô hình Supervised RE?*  
- **Trả lời:** Qua kiểm tra lỗi thực tế trên báo chí Việt Nam, một câu thường liệt kê nhiều thực thể (ví dụ: *"Thầy Hữu Châu đào tạo nhiều nghệ sĩ trẻ như Minh Dự, Ma Ran Đô, Lê Lộc..."*). Mô hình phân loại cặp câu ở mức câu có thể dự đoán nhầm chiều ngược (`Minh Dự -> Hữu Châu`) hoặc nối chéo giữa hai học trò. Bộ guard định hướng kiểm tra vị trí tương đối giữa hai thực thể so với động từ chủ động/bị động, nhờ đó trích xuất chính xác 100% chiều *Hữu Châu $\to$ 5 học trò* mà không phát sinh cạnh ngược.

**Câu 3:** *Ở khâu đánh giá chất lượng, tại sao nhóm lại báo cáo thêm PABAK và Balanced Cohen's $\kappa$ bên cạnh Cohen's $\kappa$ truyền thống?*  
- **Trả lời:** Khi chỉ lấy mẫu trên tập các cạnh đã được chấp nhận (tỷ lệ dương 100% ở một thẩm định viên), Cohen's $\kappa$ kinh điển bị rơi vào **nghịch lý tỷ lệ nền (Base-Rate Paradox)** làm $p_e \approx p_o \implies \kappa \to 0$ dù độ đồng thuận quan sát đạt tới 96–100%. Nhóm đã chuẩn hóa theo hai cách: tính **PABAK** ($2p_o - 1$) và bổ sung **40 cặp âm đối chứng** (cặp đồng xuất hiện trong báo bị từ chối) để tính **Balanced Cohen's $\kappa = 1.0$** trên 160 mẫu cân bằng.

**Câu 4:** *Trong bài viết tiếng Việt, tên nghệ danh ngắn hoặc từ trùng danh từ chung (ví dụ "Khả Năng", "Mai") rất dễ khớp nhầm trên báo. Nhóm xử lý ra sao?*  
- **Trả lời:** Thực tế khi chạy thử lần đầu, danh từ *"khả năng"* trong câu báo đã khớp nhầm thành cố NSƯT Khả Năng (với 14 bài báo). Nhóm đã sửa ngay bằng quy tắc **Strict All-Syllable Capitalization** cho thực thể `Person` (yêu cầu viết hoa toàn bộ chữ cái đầu mọi âm tiết), kết hợp **Boundary Capitalization Guard** không cắt lấy 2 âm tiết cuối của tên ghép dài (tránh cắt *"Kawaii Tuấn Anh"* thành *"Tuấn Anh"*). Nhờ đó Top Buzz chuyển sạch về đúng 100% nghệ sĩ thật đang xuất hiện trên báo chí.

### 2. Về Thuật toán Phân tích Mạng Xã hội (1.5 điểm)
**Câu 5:** *Vì sao nhóm lại loại các đỉnh `NewsArticle` và `Topic` khi chứng minh Thế giới nhỏ (Small-World), mà không tính trực tiếp trên cả 3.091 nút?*  
- **Trả lời:** Để đo đúng cấu trúc *Thế giới nhỏ xã hội* và so sánh công bằng **Trước vs. Sau Làm giàu**, nếu giữ đỉnh `Topic` (vốn chỉ có 7 nút nối tới hàng trăm bài báo), mọi bài báo/nghệ sĩ sẽ đi tắt qua nút chủ đề `Topic` trong 2 bước khiến $L$ giảm giả tạo. Vì vậy, nhóm tách rạch ròi **Enriched Entity Graph (2.904 nút thực thể xã hội: Person, Artwork, Organization, AwardEvent)** để chạy Small-World/Louvain/$k$-Core, chứng minh được hiệu ứng thật của việc bổ sung tri thức giải thưởng & báo chí giúp **giảm $L$ từ 3.5755 xuống 3.4135** và tăng GCC từ **71,93% lên 77,17%**.

**Câu 6:** *So sánh mạng gốc và mạng sau làm giàu: tại sao hệ số phân cụm $C$ giảm nhẹ từ 0.4821 xuống 0.4516 nhưng $\sigma$ vẫn $\approx 70$?*  
- **Trả lời:** Bởi vì các cạnh làm giàu mới bổ sung chủ yếu là cạnh `Person -> AwardEvent` (nghệ sĩ nối tới giải thưởng lớn như *Cánh diều*, *Mai Vàng*) tạo cấu trúc hình sao (tăng thêm 135 đỉnh mới vào GCC ở rìa mạng). Các đỉnh mới gắn 1-2 cạnh có hệ số phân cụm cục bộ gần 0 làm kéo nhẹ trung bình $C$ toàn GCC, nhưng đồng thời giúp rút ngắn đường đi $L$ toàn mạng (`3.5755 -> 3.4135`) và giữ $C / C_{\text{rand}} = 73,77\times \gg 1$, khẳng định vững chắc tính chất *Thế giới nhỏ* ($\sigma = 69,88 \gg 1$).

**Câu 7:** *Ý nghĩa thực tế của `k-Core` ($k_{\max}=18$) so với `PageRank` là gì khi phân tích mạng nghệ sĩ Việt Nam?*  
- **Trả lời:** `PageRank` tôn vinh cá nhân có tổng uy tín liên kết lớn nhất (như NSND *Kim Xuân*, *Lương Thế Thành*, *Quang Tuấn*). Trong khi đó, **$k$-Core decomposition** xác định "tập hạt nhân gắn kết bền vững" nơi mỗi thành viên đều có ít nhất $k$ kết nối với chính các thành viên khác trong lõi. Với $k_{\max} = 18$, ta tìm ra đúng **54 đỉnh hạt nhân** cộng tác qua lại dày đặc (lõi VFC + giao thoa Bắc-Nam như *Doãn Quốc Đam*, *Trọng Trinh*, *Như Quỳnh*, *Lan Phương*), giúp bài toán Social Listening biết được tin tức nào chạm vào **hạt nhân kết nối sâu** thay vì chỉ nổi đơn lẻ ở ngoại vi.

**Câu 8:** *Nhóm có kiểm tra độ nhạy của thuật toán PageRank không? Tham số $d = 0.85$ thay đổi thì thứ hạng có đảo lộn không?*  
- **Trả lời:** Nhóm đã kiểm tra độ nhạy với $d = 0.75$ và $d = 0.90$. Tương quan thứ hạng Spearman giữa $d=0.75$ vs $d=0.85$ đạt **$\rho = 0.9995$** và $d=0.90$ vs $d=0.85$ đạt **$\rho = 0.9998$**, chứng tỏ bảng xếp hạng PageRank hoàn toàn ổn định và không nhạy cảm với tham số.

### 3. Về SLM `Spark-X2.6-4B`, GraphRAG Multi-hop & Ứng dụng Social Listening (4.5 điểm)
**Câu 9:** *Vì sao nhóm chọn `XHToken/Spark-X2.6-4B` mà không dùng các model 7B–8B phổ biến như Qwen2.5-7B hay Llama-3-8B?*  
- **Trả lời:** Theo yêu cầu đề bài ($\le 9$B tham số), `Spark-X2.6-4B` chỉ có ~4,1 tỷ tham số nhưng đạt hiệu năng suy luận agentic và tool/structured JSON ngang tầm nhiều model ~9B, đồng thời nổi bật với cơ chế **`reasoning_effort` (`none`/`low`/`high`)** và context window rất rộng. Nhờ dung lượng GGUF `Q4_K_M` chỉ 3,54 GB (hoặc `bfloat16` trên T4 16GB qua `google-colab-cli`), model chạy cực mượt trên GPU miễn phí của Google Colab.

**Câu 10:** *Điểm khác biệt cốt lõi giữa GraphRAG Multi-hop của nhóm so với RAG vector thông thường (Naive RAG) là gì?*  
- **Trả lời:** Naive RAG chỉ tìm đoạn văn bản có từ khóa giống câu hỏi, nên hoàn toàn thất bại nếu câu hỏi yêu cầu tìm cầu nối gián tiếp chưa từng viết chung trong một bài báo (ví dụ: *"Hữu Châu kết nối thế nào tới Doãn Quốc Đam?"*). Ngược lại, **GraphRAG Multi-hop** của nhóm thực hiện: (1) tìm đường đi ngắn nhất trên đồ thị liên nguồn (`nx.all_shortest_paths`), nối chặng 1 từ báo *Tuổi Trẻ 21/11/2026* (`Hữu Châu -> MENTORED -> Ma Ran Đô`) sang chặng 2 từ *Wikipedia* (`Ma Ran Đô -> CO_STARRED -> Doãn Quốc Đam`), (2) kết hợp ngữ cảnh cộng đồng Louvain và chỉ số PageRank/$k$-Core vào prompt cho SLM.

**Câu 11:** *Social Listening truyền thống hay đếm số lần nhắc tên. Hệ thống của nhóm tận dụng được yếu tố Phân tích Mạng Xã hội (SNA) ở chỗ nào?*  
- **Trả lời:** Nhóm giải quyết bài toán này qua 3 tính năng SNA đặc thù trên Web App:
  1. **Chỉ số `Social Buzz Impact Score`:** Không chỉ đếm `news_mentions`, mà nhân trọng số với `PageRank` chuẩn hóa và hạng $k$-Core để ưu tiên các nghệ sĩ có sức ảnh hưởng cấu trúc.
  2. **Sentiment theo Cộng đồng Louvain:** Tổng hợp sắc thái báo chí theo từng cụm nghệ thuật (`C0`, `C4`, `C2`...), phát hiện cộng đồng nào đang được truyền thông chú ý nhất.
  3. **Bản đồ Lan tỏa 1–3 hop (`compute_news_propagation`):** Cho biết tin nóng về một nghệ sĩ (vd *Trấn Thành* hoặc *Lan Ngọc*) sẽ lan qua bao nhiêu bạn diễn/đạo diễn 1-hop (`137` thực thể), 2-hop (`1.248` thực thể) và vượt qua bao nhiêu cộng đồng Louvain (`12` cụm).

**Câu 12:** *Nếu khi Demo trên lớp mạng Colab gặp trục trặc hoặc chưa kịp bật tunnel GPU, hệ thống có bị lỗi không?*  
- **Trả lời:** Không. `SparkSLMClient` (`src/slm_client.py`) có cơ chế kiểm tra `/health` nhanh và minh bạch hoàn toàn chế độ chạy trên giao diện (`live_colab_spark` vs `graphrag_extractive_fallback`). Khi offline Colab, chế độ fallback tổng hợp câu trả lời **100% grounded** từ đúng các thực thể, đường đi Multi-hop, chỉ số SNA và trích đoạn bài báo thật truy xuất được — đảm bảo độ tin cậy zero-hallucination khi demo và kiểm thử.

### 4. Về Triển khai, Kiểm thử & Thực tiễn (2.0 điểm)
**Câu 13:** *Làm thế nào nhóm xử lý các trường hợp người dùng tìm kiếm nghệ sĩ không gõ dấu hoa hay gõ tên ngắn gọn?*  
- **Trả lời:** Hàm `_detect_seed_entities` kết hợp 3 lớp: `CanonicalEntityLinker`, so khớp biểu thức chính quy không phân biệt hoa thường trên tên chuẩn hóa (đã bỏ hậu tố ngoặc đơn của Wikipedia), và fallback sang `TfidfVectorizer` trên hồ sơ thực thể (gồm vai trò, chủ đề, hàng xóm 1-hop) khi câu hỏi mang tính chủ đề rộng.

**Câu 14:** *Đồ thị có được nạp lên Neo4j không? Nếu cần chạy thuật toán trên Neo4j GDS cho bài toán lớn hơn thì kịch bản nào đảm nhiệm?*  
- **Trả lời:** Có. Hệ thống xuất tự động toàn bộ đồ thị làm giàu ra script Cypher chuẩn hóa an toàn (`data/enriched/import_enriched_neo4j.cypher`, đã tạo sẵn 6 ràng buộc `IS UNIQUE` cho 6 nhãn đỉnh và `MERGE` đầy đủ thuộc tính `news_mentions`, `avg_sentiment`, `timestamp`, `confidence`). Khi chạy Neo4j 5.x + GDS, chỉ cần nạp file Cypher này thông qua `cypher-shell` hoặc `src/load_to_neo4j.py`.

**Câu 15:** *Những hạn chế lớn nhất của hệ thống hiện tại là gì nếu muốn đưa vào vận hành thực tế cho doanh nghiệp truyền thông?*  
- **Trả lời:** Có 3 hướng cải tiến chính: (1) Bổ sung thu thập bình luận khán giả mạng xã hội (YouTube comments, TikTok/Facebook public posts) song song với báo chí chính thống; (2) Dùng `Spark-X2.6-4B` để chạy **Aspect-based Sentiment** tách sắc thái riêng cho từng nghệ sĩ khi nhiều người cùng xuất hiện trong 1 bài báo tranh cãi; (3) Triển khai hàng đợi thu thập RSS định kỳ (Cron/Airflow) đồng bộ trực tiếp với Neo4j Aura/Docker.
