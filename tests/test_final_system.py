"""
test_final_system.py
Bo kiem thu toan dien cho Do an Cuoi ky SNA Nhom 10:
- Thu thap bao chi VN & phan tich cam xuc/chu de
- Mo hinh Hybrid NER + Entity Resolution + Supervised RE + Directional Grammar Guard
- Tinh toan ven & chat luong Do thi Tri thuc lam giau
- Thuat toan SNA chuyen sau (Small-World proof, Ranking, Communities & k-Core)
- Ung dung Social Listening GraphRAG Multi-hop & FastAPI Web App + SLM Spark-X2.6-4B
- Bao cao LaTeX PDF (19+ trang, 0 margin overflow) & Slide PowerPoint (16 slides)
"""

from __future__ import annotations

import csv
import json
import os
import sys

import fitz
import pytest
from fastapi.testclient import TestClient
from pptx import Presentation

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC_DIR = os.path.join(ROOT_DIR, "src")
if SRC_DIR not in sys.path:
    sys.path.insert(0, SRC_DIR)

DATA_ENRICHED_DIR = os.path.join(ROOT_DIR, "data", "enriched")
REPORTS_DIR = os.path.join(ROOT_DIR, "reports")
COLAB_DIR = os.path.join(ROOT_DIR, "colab")
WEB_DIR = os.path.join(ROOT_DIR, "web")


# ---------------------------------------------------------------------------
# 1. News Collector & Sentiment
# ---------------------------------------------------------------------------


def test_enriched_news_dataset_schema_and_volume():
    news_path = os.path.join(DATA_ENRICHED_DIR, "vietnam_cinema_news.json")
    assert os.path.exists(news_path)
    with open(news_path, mode="r", encoding="utf-8") as f:
        payload = json.load(f)

    articles = payload.get("articles", [])
    assert payload.get("total_cinema_articles") == len(articles)
    assert len(articles) >= 150
    assert len(payload.get("source_counts", {})) >= 5

    valid_sentiments = {"positive", "neutral", "negative"}
    for art in articles:
        assert art.get("id")
        assert art.get("title")
        assert art.get("url", "").startswith("http")
        assert art.get("source")
        assert art.get("sentiment_label") in valid_sentiments
        assert -1.0 <= float(art.get("sentiment_score", 0.0)) <= 1.0
        assert isinstance(art.get("topics"), list) and len(art["topics"]) >= 1


def test_vietnamese_sentiment_negation_handling():
    from final_news_collector import analyze_vietnamese_sentiment, classify_news_topics

    pos = analyze_vietnamese_sentiment("Bộ phim xuất sắc, bùng nổ doanh thu trăm tỷ, rất đáng khen ngợi.", "Phim thắng lớn")
    neg_inverted = analyze_vietnamese_sentiment("Bộ phim không xuất sắc, chẳng hấp dẫn và gây thất vọng.", "Phim gây tranh cãi")

    assert pos["score"] > 0.2
    assert pos["label"] == "positive"
    assert neg_inverted["score"] < pos["score"]

    topics = classify_news_topics("Phim điện ảnh thắng giải Cánh diều vàng tại Liên hoan phim và lập kỷ lục phòng vé")
    assert len(topics) >= 1


# ---------------------------------------------------------------------------
# 2. NER, Entity Resolution, RE & Directional Grammar Guard
# ---------------------------------------------------------------------------


def test_ner_and_re_models_loaded_and_metrics():
    from final_ner_model import NER_MODEL_PATH, TrainedVietnameseNER
    from final_re_model import RE_MODEL_PATH, TrainedRelationExtractor

    assert os.path.exists(NER_MODEL_PATH)
    assert os.path.exists(RE_MODEL_PATH)

    ner_model = TrainedVietnameseNER.load(NER_MODEL_PATH)
    re_model = TrainedRelationExtractor.load(RE_MODEL_PATH)
    assert ner_model is not None and re_model is not None

    rel_pred, rel_conf = re_model.predict_relation(
        "NSƯT Hữu Châu đã đào tạo nhiều diễn viên trẻ như Minh Dự và Ma Ran Đô.",
        "Hữu Châu",
        "Person",
        "Minh Dự",
        "Person",
    )
    assert isinstance(rel_pred, str) and len(rel_pred) > 0
    assert 0.0 <= float(rel_conf) <= 1.0

    metrics_path = os.path.join(REPORTS_DIR, "final_enrichment_metrics.json")
    assert os.path.exists(metrics_path)
    with open(metrics_path, mode="r", encoding="utf-8") as f:
        metrics = json.load(f)

    assert metrics["ner_metrics"]["macro_f1"] >= 0.90
    assert metrics["ner_metrics"]["accuracy"] >= 0.95
    assert metrics["re_metrics"]["accuracy"] >= 0.90
    assert metrics["re_metrics"]["macro_f1"] >= 0.90
    assert metrics["entity_resolution"]["merged_duplicate_persons"] >= 50
    assert metrics["entity_resolution"]["filtered_noise_nodes"] >= 1


def test_canonical_entity_linker_and_directional_guard():
    from final_ner_model import CanonicalEntityLinker
    from final_re_model import passes_directional_grammar_guard

    linker = CanonicalEntityLinker()
    assert "lê_phương_(diễn_viên)" in linker.nodes
    assert "lê_phương" not in linker.nodes

    linked = linker.link_entities_in_text("Nghệ sĩ Lê Phương chia sẻ về khả năng diễn xuất trên sân khấu.")
    linked_names = [item["name"] for item in linked]
    assert "Lê Phương (diễn viên)" in linked_names
    assert not any("khả năng" in n.lower() for n in linked_names)

    sent = "Thầy Hữu Châu là người đã đào tạo ra nhiều nghệ sĩ trẻ như Minh Dự và Ma Ran Đô."
    p_teacher = sent.index("Hữu Châu")
    p_student = sent.index("Minh Dự")
    assert passes_directional_grammar_guard(sent, "MENTORED", "Hữu Châu", "Minh Dự", p_teacher, p_student) is True
    assert passes_directional_grammar_guard(sent, "MENTORED", "Minh Dự", "Hữu Châu", p_student, p_teacher) is False


# ---------------------------------------------------------------------------
# 3. Enriched KG Integrity & Quality Audit
# ---------------------------------------------------------------------------


def test_enriched_kg_exports_schema_integrity():
    nodes_path = os.path.join(DATA_ENRICHED_DIR, "enriched_nodes.csv")
    edges_path = os.path.join(DATA_ENRICHED_DIR, "enriched_edges.csv")
    triples_path = os.path.join(DATA_ENRICHED_DIR, "knowledge_graph_triples.jsonl")
    cypher_path = os.path.join(DATA_ENRICHED_DIR, "import_enriched_neo4j.cypher")

    for p in (nodes_path, edges_path, triples_path, cypher_path):
        assert os.path.exists(p), f"Missing KG export: {p}"

    node_ids = set()
    labels = set()
    with open(nodes_path, mode="r", encoding="utf-8-sig") as f:
        for row in csv.DictReader(f):
            nid = row["id"].strip()
            assert nid and "#" not in row["name"]
            node_ids.add(nid)
            labels.add(row["label"].strip())

    assert labels == {"Person", "Artwork", "Organization", "AwardEvent", "NewsArticle", "Topic"}
    assert len(node_ids) >= 3000

    rel_types = set()
    seen_edges = set()
    edge_count = 0
    with open(edges_path, mode="r", encoding="utf-8-sig") as f:
        for row in csv.DictReader(f):
            src, tgt, rel = row["source_id"].strip(), row["target_id"].strip(), row["rel_type"].strip()
            assert src in node_ids, f"Dangling source: {src}"
            assert tgt in node_ids, f"Dangling target: {tgt}"
            assert src != tgt, f"Self-loop found: {src} -[{rel}]-> {tgt}"
            key = (src, tgt, rel)
            assert key not in seen_edges, f"Duplicate edge: {key}"
            seen_edges.add(key)
            rel_types.add(rel)
            edge_count += 1

    assert len(rel_types) == 14
    assert edge_count >= 23000

    with open(triples_path, mode="r", encoding="utf-8") as f:
        first_line = json.loads(f.readline())
        assert {"subject_id", "predicate", "object_id"} <= set(first_line.keys())


def test_quality_evaluation_report():
    eval_path = os.path.join(REPORTS_DIR, "final_quality_evaluation.json")
    assert os.path.exists(eval_path)
    with open(eval_path, mode="r", encoding="utf-8") as f:
        ev = json.load(f)

    integrity = ev["schema_integrity_audit"]
    assert integrity["all_checks_passed"] is True
    assert integrity["self_loops"] == 0
    assert integrity["dangling_edges"] == 0
    assert integrity["duplicate_edges"] == 0
    assert integrity["invalid_node_labels"] == 0
    assert integrity["invalid_edge_domains"] == 0

    audit = ev["stratified_quality_audit"]
    assert 400 <= audit["combined_audit"]["total_sample_size"] <= 450
    assert audit["combined_audit"]["overall_precision_pct"] >= 90.0
    assert audit["enrichment_audit"]["pabak"] >= 0.80
    assert audit["enrichment_audit"]["cohens_kappa"] >= 0.80

    cmp_data = ev["before_vs_after_comparison"]
    assert cmp_data["delta_entity_isolated_reduced"] > 50
    assert cmp_data["enriched_entity_graph"]["isolated_nodes"] < cmp_data["midterm_core"]["isolated_nodes"]


# ---------------------------------------------------------------------------
# 4. SNA Algorithms (Small-World, Ranking, Communities & Cores)
# ---------------------------------------------------------------------------


def test_sna_small_world_ranking_and_communities():
    sna_path = os.path.join(REPORTS_DIR, "final_sna_results.json")
    assert os.path.exists(sna_path)
    with open(sna_path, mode="r", encoding="utf-8") as f:
        sna = json.load(f)

    mid = sna["midterm_core"]
    enr = sna["enriched_entity"]

    sw = enr["small_world"]
    assert sw["is_small_world"] is True
    assert sw["er_trials"] == 10
    assert sw["small_world_sigma"] > 10.0
    assert sw["pct_within_6_hops"] > 90.0
    assert sw["avg_shortest_path_length_L"] < 4.0
    assert sw["C_over_C_rand"] > 20.0
    assert sw["avg_shortest_path_length_L"] < mid["small_world"]["avg_shortest_path_length_L"]

    rk = enr["ranking"]
    assert rk["pagerank_sensitivity"]["spearman_d075_vs_d085"] > 0.99
    assert rk["pagerank_sensitivity"]["spearman_d090_vs_d085"] > 0.99
    assert len(rk["spearman_correlation_matrix"]) == 5
    assert len(rk["top20_pagerank"]) == 20

    cc = enr["communities_and_cores"]
    assert cc["louvain_modularity_q"] > 0.45
    assert cc["greedy_modularity_q"] > 0.40
    assert cc["k_core_max"] >= 15
    assert cc["k_max_core_size"] >= 20
    assert len(cc["top12_brokers"]) == 12
    assert all(b["communities_bridged"] >= 5 for b in cc["top12_brokers"][:5])


# ---------------------------------------------------------------------------
# 5. GraphRAG Multi-hop & FastAPI Web App
# ---------------------------------------------------------------------------


@pytest.fixture(scope="module")
def web_client():
    from web_app import app

    return TestClient(app)


def test_webapp_overview_and_news_endpoints(web_client: TestClient):
    res_home = web_client.get("/")
    assert res_home.status_code == 200
    assert "CinemaPulse VN" in res_home.text

    res_ov = web_client.get("/api/overview")
    assert res_ov.status_code == 200
    ov = res_ov.json()
    assert ov["kpis"]["full_kg_nodes"] >= 3000
    assert ov["kpis"]["full_kg_edges"] >= 24000
    assert ov["kpis"]["news_articles"] >= 150
    assert len(ov["trending_entities"]) >= 10
    assert len(ov["topics"]) >= 5

    res_news = web_client.get("/api/news", params={"sentiment": "positive", "limit": 10})
    assert res_news.status_code == 200
    news_data = res_news.json()
    assert news_data["total"] <= 10 and news_data["total"] >= 1
    assert all(a["sentiment_label"] == "positive" for a in news_data["articles"])


def test_webapp_entity_multihop_path_and_graphrag_query(web_client: TestClient):
    search_res = web_client.get("/api/entity/search", params={"q": "Trấn Thành", "limit": 5})
    assert search_res.status_code == 200
    hits = search_res.json()["results"]
    assert len(hits) >= 1
    tranthanh_id = hits[0]["id"]

    prof_res = web_client.get(f"/api/entity/{tranthanh_id}", params={"hops": 2})
    assert prof_res.status_code == 200
    prof = prof_res.json()
    assert prof["entity"]["id"] == tranthanh_id
    assert len(prof["subgraph"]["nodes"]) >= 5
    assert prof["propagation"]["total_reach_within_hops"] >= prof["propagation"]["hop1_count"]
    assert prof["propagation"]["hop2_count"] >= prof["propagation"]["hop1_count"]

    missing_res = web_client.get("/api/entity/__nonexistent_node__")
    assert missing_res.status_code == 404

    path_res = web_client.get("/api/path", params={"source": "hữu_châu", "target": "doãn_quốc_đam", "max_hops": 3})
    assert path_res.status_code == 200
    path_data = path_res.json()
    assert path_data["found"] is True
    assert path_data["shortest_hops"] <= 2
    assert len(path_data["paths"]) >= 1

    bad_q = web_client.post("/api/graphrag/query", json={"question": "   ", "max_hops": 2})
    assert bad_q.status_code == 400

    slm_cfg_path = os.path.join(DATA_ENRICHED_DIR, "slm_config.json")
    had_cfg = os.path.exists(slm_cfg_path)
    orig_cfg = open(slm_cfg_path, encoding="utf-8").read() if had_cfg else None
    orig_url = web_client.get("/api/slm/status").json().get("api_base", "")
    try:
        web_client.post("/api/slm/config", json={"api_base": ""})
        blocked_res = web_client.post(
            "/api/graphrag/query",
            json={
                "question": "Phân tích tin tức mới nhất và mạng lưới 2-hop của Trấn Thành",
                "max_hops": 2,
                "reasoning_effort": "low",
            },
        )
        assert blocked_res.status_code == 503
        bd = blocked_res.json()
        assert bd["code"] == "SLM_UNAVAILABLE"
        assert bd["requires_user_consent"] is True
        assert bd["can_fallback"] is True
        assert bd["slm_mode"] == "slm_unavailable"
        assert len(bd["subgraph"]["nodes"]) >= 3

        q_res = web_client.post(
            "/api/graphrag/query",
            json={
                "question": "Phân tích tin tức mới nhất và mạng lưới 2-hop của Trấn Thành",
                "max_hops": 2,
                "reasoning_effort": "low",
                "allow_fallback": True,
            },
        )
        assert q_res.status_code == 200
        qd = q_res.json()
        assert len(qd["answer"].strip()) > 50
        assert len(qd["subgraph"]["nodes"]) >= 3
        assert len(qd["subgraph"]["edges"]) >= 2
        assert qd["model_name"] == "XHToken/Spark-X2.6-4B"
        assert qd["slm_mode"] == "graphrag_extractive_fallback"
        assert qd["fallback_used"] is True
    finally:
        web_client.post("/api/slm/config", json={"api_base": orig_url})
        if had_cfg and orig_cfg is not None:
            with open(slm_cfg_path, "w", encoding="utf-8") as f:
                f.write(orig_cfg)
        elif os.path.exists(slm_cfg_path):
            os.remove(slm_cfg_path)


def test_webapp_sna_eval_and_slm_config(web_client: TestClient):
    assert web_client.get("/api/sna").status_code == 200
    assert web_client.get("/api/evaluation").status_code == 200

    status_res = web_client.get("/api/slm/status")
    assert status_res.status_code == 200
    assert status_res.json()["params_billion"] <= 9.0

    slm_cfg_path = os.path.join(DATA_ENRICHED_DIR, "slm_config.json")
    had_cfg = os.path.exists(slm_cfg_path)
    orig_cfg = open(slm_cfg_path, encoding="utf-8").read() if had_cfg else None
    try:
        cfg_res = web_client.post("/api/slm/config", json={"api_base": ""})
        assert cfg_res.status_code == 200
        assert cfg_res.json()["mode"] == "graphrag_extractive_fallback"
    finally:
        if had_cfg and orig_cfg is not None:
            with open(slm_cfg_path, "w", encoding="utf-8") as f:
                f.write(orig_cfg)
        elif os.path.exists(slm_cfg_path):
            os.remove(slm_cfg_path)


# ---------------------------------------------------------------------------
# 6. Colab Infrastructure, Final Report PDF & Slides Deliverables
# ---------------------------------------------------------------------------


def test_colab_and_web_assets_exist():
    required = [
        os.path.join(COLAB_DIR, "spark_x26_server.py"),
        os.path.join(COLAB_DIR, "remote_bootstrap.py"),
        os.path.join(COLAB_DIR, "deploy_colab_cli.py"),
        os.path.join(COLAB_DIR, "run_colab_cli.sh"),
        os.path.join(COLAB_DIR, "Spark_X2_6_4B_Colab_Server.ipynb"),
        os.path.join(WEB_DIR, "index.html"),
        os.path.join(WEB_DIR, "styles.css"),
        os.path.join(WEB_DIR, "app.js"),
        os.path.join(REPORTS_DIR, "HUONG_DAN_THUYET_TRINH_VA_QA.md"),
    ]
    for p in required:
        assert os.path.exists(p), f"Missing asset: {p}"

    with open(os.path.join(COLAB_DIR, "Spark_X2_6_4B_Colab_Server.ipynb"), encoding="utf-8") as f:
        nb = json.load(f)
    assert len(nb.get("cells", [])) >= 3


def test_final_pdf_and_slides_quality():
    pdf_path = os.path.join(REPORTS_DIR, "BAO_CAO_CUOI_KY_SNA.pdf")
    pptx_path = os.path.join(REPORTS_DIR, "SLIDE_CUOI_KY_SNA_NHOM10.pptx")
    assert os.path.exists(pdf_path)
    assert os.path.exists(pptx_path)

    doc = fitz.open(pdf_path)
    assert len(doc) >= 15
    margin_violations = [
        (i + 1, b[0], b[2])
        for i, page in enumerate(doc)
        for b in page.get_text("blocks")
        if b[0] < 35 or b[2] > page.rect.width - 35
    ]
    assert len(margin_violations) == 0, f"PDF margin violations: {margin_violations[:5]}"

    prs = Presentation(pptx_path)
    assert len(prs.slides) == 21
    for idx, slide in enumerate(prs.slides, 1):
        has_text = any(getattr(s, "has_text_frame", False) and s.text_frame.text.strip() for s in slide.shapes)
        assert has_text, f"Slide {idx} has no text"
        for shp in slide.shapes:
            if getattr(shp, "has_text_frame", False):
                assert "@@" not in shp.text_frame.text, f"Unresolved placeholder on Slide {idx}"

    slide_pdf_path = os.path.join(REPORTS_DIR, "SLIDE_CUOI_KY_SNA_NHOM10.pdf")
    if os.path.exists(slide_pdf_path):
        sdoc = fitz.open(slide_pdf_path)
        assert len(sdoc) == 21

    arxiv_pdf = os.path.join(REPORTS_DIR, "BAO_CAO_CUOI_KY_ARXIV.pdf")
    arxiv_zip = os.path.join(REPORTS_DIR, "arxiv_submission.zip")
    assert os.path.exists(arxiv_pdf)
    assert os.path.exists(arxiv_zip)
    adoc = fitz.open(arxiv_pdf)
    assert len(adoc) >= 10
    arxiv_margin_viols = [
        (i + 1, b[0], b[2])
        for i, page in enumerate(adoc)
        for b in page.get_text("blocks")
        if b[0] < 35 or b[2] > page.rect.width - 35
    ]
    assert len(arxiv_margin_viols) == 0, f"arXiv PDF margin violations: {arxiv_margin_viols[:5]}"


def test_colab_deployer_and_health_status_guard(monkeypatch):
    import sys

    if COLAB_DIR not in sys.path:
        sys.path.insert(0, COLAB_DIR)
    import deploy_colab_cli
    from slm_client import SparkSLMClient

    # Rejects server whose /health still says status=loading
    class _FakeResp:
        status_code = 200

        @staticmethod
        def json():
            return {"status": "loading", "model": "XHToken/Spark-X2.6-4B"}

    class _FakeClient:
        def __init__(self, *args, **kwargs):
            pass

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def get(self, url):
            return _FakeResp()

    env_map = deploy_colab_cli._colab_path_env()
    assert env_map["PYTHONUTF8"] == "1"
    assert env_map["PYTHONIOENCODING"] == "utf-8"

    monkeypatch.setattr("httpx.Client", _FakeClient)
    ok, st = deploy_colab_cli.check_live_slm(url=None)
    assert ok is False
    # Explicitly test with mock explicit base URL
    client = SparkSLMClient(api_base="https://fake-loading.trycloudflare.com")
    assert client.timeout >= 180.0
    hst = client.health_check()
    assert hst["connected"] is False
    assert "loading" in hst["message"]

    # DoH wait helper succeeds cleanly when Answer is present
    class _FakeDoHResp:
        status_code = 200

        @staticmethod
        def json():
            return {"Answer": [{"data": "104.16.231.132"}]}

    monkeypatch.setattr(deploy_colab_cli.httpx, "get", lambda *a, **kw: _FakeDoHResp())
    assert deploy_colab_cli._wait_for_doh_dns("https://unit-test.trycloudflare.com", max_wait=2.0) is True


def test_local_slm_runner_and_local_mode(monkeypatch):
    import local_slm_runner
    from slm_client import SparkSLMClient

    assert local_slm_runner.MODEL_ID == "XHToken/Spark-X2.6-1.7B"
    assert local_slm_runner.PARAMS_BILLION <= 9.0

    c_local = SparkSLMClient(api_base="http://127.0.0.1:8001")
    assert c_local._is_local() is True
    c_remote = SparkSLMClient(api_base="https://example.trycloudflare.com")
    assert c_remote._is_local() is False

    class _LocalOkResp:
        status_code = 200

        @staticmethod
        def json():
            return {"status": "ok"}

    class _LocalOkClient:
        def __init__(self, *args, **kwargs):
            self.trust_env = kwargs.get("trust_env", True)

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def get(self, url):
            assert self.trust_env is False
            return _LocalOkResp()

    monkeypatch.setattr("httpx.Client", _LocalOkClient)
    st = c_local.health_check()
    assert st["connected"] is True
    assert st["mode"] == "live_local_spark"


def test_webapp_graphrag_stream_consent_and_ndjson(web_client: TestClient):
    slm_cfg_path = os.path.join(DATA_ENRICHED_DIR, "slm_config.json")
    had_cfg = os.path.exists(slm_cfg_path)
    orig_cfg = open(slm_cfg_path, encoding="utf-8").read() if had_cfg else None
    orig_url = web_client.get("/api/slm/status").json().get("api_base", "")
    try:
        web_client.post("/api/slm/config", json={"api_base": ""})
        r_block = web_client.post(
            "/api/graphrag/stream",
            json={"question": "Phân tích Trấn Thành và Lan Ngọc", "max_hops": 2, "allow_fallback": False},
        )
        assert r_block.status_code == 503
        assert r_block.json()["code"] == "SLM_UNAVAILABLE"

        r_ok = web_client.post(
            "/api/graphrag/stream",
            json={"question": "Phân tích Trấn Thành và Lan Ngọc", "max_hops": 2, "allow_fallback": True},
        )
        assert r_ok.status_code == 200
        events = [json.loads(ln) for ln in r_ok.text.splitlines() if ln.strip()]
        types = [ev["type"] for ev in events]
        assert types[0] == "evidence"
        assert "content_delta" in types
        assert types[-1] == "done"
        assert events[-1]["fallback_used"] is True
    finally:
        web_client.post("/api/slm/config", json={"api_base": orig_url})
        if had_cfg and orig_cfg is not None:
            with open(slm_cfg_path, "w", encoding="utf-8") as f:
                f.write(orig_cfg)
        elif os.path.exists(slm_cfg_path):
            os.remove(slm_cfg_path)
