"""
export_final_figures.py
Xuat 6 bieu do hoc thuat vector PDF + PNG (300 DPI) cho Bao cao Cuoi ky va Slide thuyet trinh
tu 100% so lieu thuc do trong final_enrichment_metrics.json, final_quality_evaluation.json,
final_sna_results.json va CinemaGraphRAGEngine.
"""

from __future__ import annotations

import json
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import numpy as np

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
FIG_DIR = os.path.join(REPORTS_DIR, "figures")
os.makedirs(FIG_DIR, exist_ok=True)

plt.rcParams["font.family"] = "DejaVu Sans"
plt.rcParams["axes.edgecolor"] = "#CBD5E1"
plt.rcParams["axes.linewidth"] = 0.8


def save_fig(fig, stem: str) -> None:
    pdf_path = os.path.join(FIG_DIR, f"{stem}.pdf")
    png_path = os.path.join(FIG_DIR, f"{stem}.png")
    fig.savefig(pdf_path, dpi=300, bbox_inches="tight")
    fig.savefig(png_path, dpi=220, bbox_inches="tight")
    plt.close(fig)
    print(f"[Figure] Saved {stem}.pdf & .png")


def export_all_final_figures() -> None:
    with open(os.path.join(REPORTS_DIR, "final_enrichment_metrics.json"), encoding="utf-8") as f:
        enr = json.load(f)
    with open(os.path.join(REPORTS_DIR, "final_quality_evaluation.json"), encoding="utf-8") as f:
        qual = json.load(f)
    with open(os.path.join(REPORTS_DIR, "final_sna_results.json"), encoding="utf-8") as f:
        sna = json.load(f)

    eng = CinemaGraphRAGEngine()
    ov = eng.get_overview()

    # ------------------------------------------------------------------
    # Hinh 1: So sanh Truoc vs Sau lam giau & Chi so NER/RE F1
    # ------------------------------------------------------------------
    cmp = qual["before_vs_after_comparison"]
    mid = cmp["midterm_core"]
    ee = cmp["enriched_entity_graph"]
    fkg = cmp["full_knowledge_graph"]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.8, 4.4))
    cats = ["Tổng nút\n(Nodes)", "Cạnh ÷ 10\n(Edges/10)", "Đỉnh cô lập\n(Isolated)", "Loại quan hệ\n×100"]
    v_mid = [mid["nodes"], mid["edges"] / 10.0, mid["isolated_nodes"], mid["relation_types"] * 100.0]
    v_fkg = [fkg["nodes"], fkg["edges"] / 10.0, fkg["isolated_nodes"], fkg["relation_types"] * 100.0]

    x = np.arange(len(cats))
    w = 0.34
    b1 = ax1.bar(x - w / 2, v_mid, w, label="Giữa kỳ (Gốc)", color="#64748B")
    b2 = ax1.bar(x + w / 2, v_fkg, w, label="Sau Làm giàu (Full KG)", color="#2563EB")
    ax1.set_xticks(x)
    ax1.set_xticklabels(cats, fontsize=8.5)
    ax1.set_title("So sánh Đồ thị Trước vs. Sau Làm giàu", fontsize=10.5, fontweight="bold")
    ax1.grid(axis="y", linestyle="--", alpha=0.4)
    ax1.legend(fontsize=8.5)
    lbls_mid = [f"{mid['nodes']:,}".replace(",", "."), f"{mid['edges']:,}".replace(",", "."), str(mid["isolated_nodes"]), str(mid["relation_types"])]
    lbls_fkg = [f"{fkg['nodes']:,}".replace(",", "."), f"{fkg['edges']:,}".replace(",", "."), str(fkg["isolated_nodes"]), str(fkg["relation_types"])]
    for bar, txt in zip(b1, lbls_mid):
        ax1.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 45, txt, ha="center", va="bottom", fontsize=7.5)
    for bar, txt in zip(b2, lbls_fkg):
        ax1.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 45, txt, ha="center", va="bottom", fontsize=7.5, fontweight="bold", color="#1E40AF")
    ax1.set_ylim(0, max(v_fkg) * 1.18)

    nm = enr["ner_metrics"]
    rm = enr["re_metrics"]
    m_cats = ["Accuracy", "Macro\nPrecision", "Macro\nRecall", "Macro\nF1", "Weighted\nF1"]
    ner_vals = [nm["accuracy"] * 100, nm["macro_precision"] * 100, nm["macro_recall"] * 100, nm["macro_f1"] * 100, nm["weighted_f1"] * 100]
    re_vals = [rm["accuracy"] * 100, rm["macro_precision"] * 100, rm["macro_recall"] * 100, rm["macro_f1"] * 100, rm["weighted_f1"] * 100]
    x2 = np.arange(len(m_cats))
    b3 = ax2.bar(x2 - w / 2, ner_vals, w, label="NER Hybrid (Test 2.978)", color="#0D9488")
    b4 = ax2.bar(x2 + w / 2, re_vals, w, label="RE Hybrid (Test 506)", color="#7C3AED")
    ax2.set_xticks(x2)
    ax2.set_xticklabels(m_cats, fontsize=8.5)
    ax2.set_ylim(82, 102)
    ax2.set_ylabel("Tỷ lệ (%)")
    ax2.set_title("Hiệu năng Mô hình NER & RE trên Tập Kiểm thử Độc lập", fontsize=10.5, fontweight="bold")
    ax2.grid(axis="y", linestyle="--", alpha=0.4)
    ax2.legend(fontsize=8.5, loc="lower right")
    for bar in list(b3) + list(b4):
        ax2.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 0.35, f"{bar.get_height():.1f}%", ha="center", va="bottom", fontsize=7.2)

    fig.tight_layout(pad=1.6)
    save_fig(fig, "final_enrichment_and_ner_re")

    # ------------------------------------------------------------------
    # Hinh 2: Chung minh The gioi nho (Hop distribution + C/C_rand & L/L_rand)
    # ------------------------------------------------------------------
    sw_enr = sna["enriched_entity"]["small_world"]
    sw_mid = sna["midterm_core"]["small_world"]
    hops = sw_enr["hop_distribution"]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.8, 4.4))
    h_lbls = [f"{h['hop']} bước" for h in hops]
    h_pcts = [h["pct"] for h in hops]
    colors_h = ["#0D9488" if h["hop"] != "7+" else "#94A3B8" for h in hops]
    bars = ax1.bar(h_lbls, h_pcts, color=colors_h, width=0.58)
    ax1.set_title(f"Phân bố Khoảng cách Ngắn nhất GCC ({sw_enr['pct_within_6_hops']}% ≤ 6 bước)", fontsize=10.2, fontweight="bold")
    ax1.set_ylabel("Tỷ lệ cặp đỉnh (%)")
    ax1.set_ylim(0, max(h_pcts) * 1.18)
    ax1.grid(axis="y", linestyle="--", alpha=0.4)
    for bar, p in zip(bars, h_pcts):
        ax1.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 0.8, f"{p:.2f}%", ha="center", va="bottom", fontsize=8)
    ax1.annotate(
        f"L = {sw_enr['avg_shortest_path_length_L']} bước\nĐường kính D = {sw_enr['diameter_D']}",
        xy=(0.97, 0.92), xycoords="axes fraction", ha="right", va="top",
        fontsize=8.5, bbox=dict(boxstyle="round,pad=0.4", fc="#F1F5F9", ec="#94A3B8"),
    )

    sw_cats = ["L / L_rand\n(≈ 1: Đường ngắn)", "C / C_rand\n(>> 1: Cụm chặt)", "Hệ số σ\n(Small-World > 1)"]
    v_s_mid = [sw_mid["L_over_L_rand"], sw_mid["C_over_C_rand"], sw_mid["small_world_sigma"]]
    v_s_enr = [sw_enr["L_over_L_rand"], sw_enr["C_over_C_rand"], sw_enr["small_world_sigma"]]
    x3 = np.arange(len(sw_cats))
    bs1 = ax2.bar(x3 - w / 2, v_s_mid, w, label="Mạng Gốc", color="#64748B")
    bs2 = ax2.bar(x3 + w / 2, v_s_enr, w, label="Sau Làm giàu", color="#2563EB")
    ax2.set_xticks(x3)
    ax2.set_xticklabels(sw_cats, fontsize=8.5)
    ax2.set_title("Đối chứng với 10 Mạng Ngẫu nhiên Erdős-Rényi G(n, m)", fontsize=10.2, fontweight="bold")
    ax2.set_ylabel("Tỷ số so với Erdős-Rényi")
    ax2.set_ylim(0, max(v_s_mid + v_s_enr) * 1.18)
    ax2.grid(axis="y", linestyle="--", alpha=0.4)
    ax2.legend(fontsize=8.5)
    for bar in list(bs1) + list(bs2):
        ax2.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 1.2, f"{bar.get_height():.2f}", ha="center", va="bottom", fontsize=8)

    fig.tight_layout(pad=1.6)
    save_fig(fig, "final_small_world_proof")

    # ------------------------------------------------------------------
    # Hinh 3: Heatmap tuong quan Spearman & Top 10 PageRank
    # ------------------------------------------------------------------
    sp = sna["enriched_entity"]["ranking"]["spearman_correlation_matrix"]
    m_names = list(sp.keys())
    mat = np.array([[sp[r][c] for c in m_names] for r in m_names])

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.8, 4.6), gridspec_kw={"width_ratios": [1.0, 1.15]})
    im = ax1.imshow(mat, cmap="YlGnBu", vmin=0.45, vmax=1.0)
    ax1.set_xticks(range(len(m_names)))
    ax1.set_yticks(range(len(m_names)))
    ax1.set_xticklabels(m_names, rotation=22, ha="right", fontsize=8)
    ax1.set_yticklabels(m_names, fontsize=8)
    ax1.set_title("Tương quan Thứ hạng Spearman (5 độ đo)", fontsize=10.2, fontweight="bold")
    for i in range(len(m_names)):
        for j in range(len(m_names)):
            val = mat[i, j]
            ax1.text(j, i, f"{val:.2f}", ha="center", va="center", color="white" if val > 0.78 else "#0F172A", fontsize=8.2, fontweight="bold")
    fig.colorbar(im, ax=ax1, fraction=0.046, pad=0.04)

    top10_pr = sna["enriched_entity"]["ranking"]["top20_pagerank"][:10][::-1]
    pr_names = [p["name"].replace(" (diễn viên)", "").replace(" (nghệ sĩ)", "") for p in top10_pr]
    pr_vals = [p["pagerank"] * 1000.0 for p in top10_pr]  # x10^-3
    pr_k = [p["k_core"] for p in top10_pr]
    bars_pr = ax2.barh(pr_names, pr_vals, color="#1D4ED8", height=0.62)
    ax2.set_title("Top 10 Nghệ sĩ theo PageRank (×10⁻³) & Bậc lõi k-Core", fontsize=10.2, fontweight="bold")
    ax2.set_xlabel("Điểm PageRank (×10⁻³)")
    ax2.set_xlim(0, max(pr_vals) * 1.28)
    ax2.grid(axis="x", linestyle="--", alpha=0.4)
    for bar, val, kv in zip(bars_pr, pr_vals, pr_k):
        ax2.text(val + 0.04, bar.get_y() + bar.get_height() / 2, f"{val:.3f} (k={kv})", va="center", fontsize=8)

    fig.tight_layout(pad=1.6)
    save_fig(fig, "final_ranking_correlation")

    # ------------------------------------------------------------------
    # Hinh 4: k-Core Decomposition & Top 6 Cong dong Louvain
    # ------------------------------------------------------------------
    cc = sna["enriched_entity"]["communities_and_cores"]
    shells = cc["k_shell_distribution"]
    # Gop hoac ve het các mức k >= 1 để thấy phân tầng từ vỏ tới lõi cực đại k=18
    shells_nz = [s for s in shells if s["k"] >= 1]
    ks = [str(s["k"]) for s in shells_nz]
    k_cnts = [s["nodes"] for s in shells_nz]
    k_colors = ["#DC2626" if s["k"] == cc["k_core_max"] else ("#F59E0B" if s["k"] >= cc["inner_core_threshold"] else "#3B82F6") for s in shells_nz]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.8, 4.4))
    bk = ax1.bar(ks, k_cnts, color=k_colors)
    ax1.set_title(f"Phân tầng Hạt nhân k-Core (Lõi cực đại k={cc['k_core_max']}: {cc['k_max_core_size']} đỉnh)", fontsize=10, fontweight="bold")
    ax1.set_xlabel("Bậc lõi k (k-shell)")
    ax1.set_ylabel("Số đỉnh")
    ax1.grid(axis="y", linestyle="--", alpha=0.4)
    ax1.tick_params(axis="x", labelsize=8)
    for bar, cnt in zip(bk, k_cnts):
        ax1.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 4, str(cnt), ha="center", va="bottom", fontsize=7.2)

    top6_c = cc["top6_communities"][::-1]
    c_lbls = [f"C{c['community_id']}: {c['top_nuclei'][0]['name'].split(' (')[0]}" for c in top6_c]
    c_sizes = [c["size"] for c in top6_c]
    c_mentions = [c["news_mentions"] for c in top6_c]
    y_c = np.arange(len(c_lbls))
    bc = ax2.barh(y_c, c_sizes, color="#0D9488", height=0.58)
    ax2.set_yticks(y_c)
    ax2.set_yticklabels(c_lbls, fontsize=8.5)
    ax2.set_title(f"Top 6 Cộng đồng Louvain (Q={cc['louvain_modularity_q']}) & Tin tức", fontsize=10, fontweight="bold")
    ax2.set_xlabel("Số đỉnh trong cộng đồng")
    ax2.set_xlim(0, max(c_sizes) * 1.32)
    ax2.grid(axis="x", linestyle="--", alpha=0.4)
    for bar, sz, nm_cnt in zip(bc, c_sizes, c_mentions):
        ax2.text(sz + 8, bar.get_y() + bar.get_height() / 2, f"{sz} đỉnh ({nm_cnt} tin)", va="center", fontsize=8)

    fig.tight_layout(pad=1.6)
    save_fig(fig, "final_kcore_and_communities")

    # ------------------------------------------------------------------
    # Hinh 5: Social Listening Buzz & Chu de nong
    # ------------------------------------------------------------------
    buzz10 = ov["trending_entities"][:10][::-1]
    b_names = [f"{b['name']} ({b['news_mentions']} tin)" for b in buzz10]
    b_scores = [b["buzz_score"] for b in buzz10]
    b_cols = ["#059669" if b["sentiment_label"] == "positive" else ("#E11D48" if b["sentiment_label"] == "negative" else "#64748B") for b in buzz10]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.8, 4.4))
    bb = ax1.barh(b_names, b_scores, color=b_cols, height=0.6)
    ax1.set_title("Top 10 Nghệ sĩ theo Social Buzz Impact Score", fontsize=10.2, fontweight="bold")
    ax1.set_xlabel("Social Buzz Impact Score")
    ax1.set_xlim(0, max(b_scores) * 1.36)
    ax1.grid(axis="x", linestyle="--", alpha=0.4)
    for bar, b in zip(bb, buzz10):
        ax1.text(b["buzz_score"] + 0.25, bar.get_y() + bar.get_height() / 2, f"{b['buzz_score']} ({b['avg_sentiment']:+.2f})", va="center", fontsize=8)
    leg_patches = [mpatches.Patch(color="#059669", label="Tích cực"), mpatches.Patch(color="#64748B", label="Trung tính"), mpatches.Patch(color="#E11D48", label="Tiêu cực")]
    ax1.legend(handles=leg_patches, fontsize=8, loc="upper center", bbox_to_anchor=(0.5, -0.18), ncol=3, frameon=True)

    tps = ov["topics"][::-1]
    tp_names = [t["topic"] for t in tps]
    tp_pos = [t["positive"] for t in tps]
    tp_neu = [t["neutral"] for t in tps]
    tp_neg = [t["negative"] for t in tps]
    y_t = np.arange(len(tp_names))
    ax2.barh(y_t, tp_pos, color="#10B981", height=0.58, label="Tích cực")
    ax2.barh(y_t, tp_neu, left=tp_pos, color="#94A3B8", height=0.58, label="Trung tính")
    left_neg = [p + n for p, n in zip(tp_pos, tp_neu)]
    ax2.barh(y_t, tp_neg, left=left_neg, color="#F43F5E", height=0.58, label="Tiêu cực")
    ax2.set_yticks(y_t)
    ax2.set_yticklabels(tp_names, fontsize=8.2)
    ax2.set_title("Cơ cấu Chủ đề & Sắc thái Báo chí VN (180 bài)", fontsize=10.2, fontweight="bold")
    ax2.set_xlabel("Số bài báo")
    ax2.set_xlim(0, max(t["count"] for t in tps) * 1.24)
    ax2.grid(axis="x", linestyle="--", alpha=0.4)
    for idx_t, t in enumerate(tps):
        ax2.text(t["count"] + 1.0, idx_t, str(t["count"]), va="center", fontsize=8, fontweight="bold")
    ax2.legend(fontsize=8, loc="upper center", bbox_to_anchor=(0.5, -0.18), ncol=3, frameon=True)

    fig.tight_layout(pad=1.6)
    save_fig(fig, "final_social_listening_buzz")

    # ------------------------------------------------------------------
    # Hinh 6: So do kien truc he thong GraphRAG + Spark-X2.6-4B
    # ------------------------------------------------------------------
    fig, ax = plt.subplots(figsize=(11.8, 3.3))
    ax.axis("off")
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 34)

    boxes = [
        (2, 5, 21, 24, "#EFF6FF", "#2563EB", "1. DỮ LIỆU ĐA NGUỒN\n(Data Ingestion)",
         "• 2.253 bài Wikipedia VN\n• 10 kênh RSS báo chí VN\n  (180 bài điện ảnh 2026)\n• Sentiment & 7 chủ đề"),
        (27, 5, 22, 24, "#ECFDF5", "#059669", "2. LÀM GIÀU NER & RE\n(Knowledge Extraction)",
         "• Entity Resolution (gộp 55)\n• Hybrid NER (F1 = 97.03%)\n• Supervised RE + Guard\n  (Acc = 96.05%, 100% Audit)"),
        (53, 5, 22, 24, "#FFF7ED", "#D97706", "3. ĐỒ THỊ & SNA\n(KG 3.091 nút / 24.193 cạnh)",
         "• Neo4j + Triples JSONL\n• Small-World (σ = 69.88)\n• PageRank, Louvain (Q=0.51)\n• k-Core (k=18) & Brokers"),
        (79, 5, 19, 24, "#F5F3FF", "#7C3AED", "4. ỨNG DỤNG GRAPHRAG\n(Spark-X2.6-4B + Web)",
         "• SLM 4.1B (≤9B) trên\n  google-colab-cli (T4 GPU)\n• Truy xuất 1–3 hop + Path\n• FastAPI Social Listening"),
    ]
    for x0, y0, bw, bh, fc, ec, title, body in boxes:
        rect = mpatches.FancyBboxPatch((x0, y0), bw, bh, boxstyle="round,pad=0.6", facecolor=fc, edgecolor=ec, linewidth=1.8)
        ax.add_patch(rect)
        ax.text(x0 + bw / 2, y0 + bh - 4.2, title, ha="center", va="center", fontsize=8.4, fontweight="bold", color=ec)
        ax.text(x0 + 1.0, y0 + bh - 9.2, body, ha="left", va="top", fontsize=7.6, color="#0F172A", linespacing=1.45)

    for ax_x in (23.8, 49.8, 75.8):
        ax.annotate("", xy=(ax_x + 2.5, 17), xytext=(ax_x, 17), arrowprops=dict(arrowstyle="->", lw=2.0, color="#334155"))

    fig.tight_layout(pad=0.4)
    save_fig(fig, "final_graphrag_architecture")


if __name__ == "__main__":
    export_all_final_figures()
