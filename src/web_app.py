"""
web_app.py
Ung dung Web Social Listening GraphRAG Multi-hop (FastAPI Backend)
Phuc vu giam sat tin tuc dien anh/san khau VN, phan tich SNA, suy luan Multi-hop & ket noi Spark-X2.6-4B tren Colab.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import threading
from typing import Any, Dict, Optional

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass

SRC_DIR = os.path.dirname(os.path.abspath(__file__))
if SRC_DIR not in sys.path:
    sys.path.insert(0, SRC_DIR)

from final_graphrag import CinemaGraphRAGEngine, SLMUnavailableError

ROOT_DIR = os.path.dirname(SRC_DIR)
WEB_DIR = os.path.join(ROOT_DIR, "web")

app = FastAPI(
    title="Vietnam Cinema Social Listening & GraphRAG Studio",
    description="Hệ thống Lắng nghe Mạng xã hội Điện ảnh - Sân khấu VN trên Đồ thị Tri thức & Spark-X2.6-4B",
    version="1.0.0",
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def disable_static_cache(request, call_next):
    response = await call_next(request)
    if request.url.path == "/" or request.url.path.startswith("/static"):
        response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
    return response

if os.path.isdir(WEB_DIR):
    app.mount("/static", StaticFiles(directory=WEB_DIR), name="static")

_ENGINE_LOCK = threading.Lock()
_ENGINE: Optional[CinemaGraphRAGEngine] = None


def get_engine() -> CinemaGraphRAGEngine:
    global _ENGINE
    with _ENGINE_LOCK:
        if _ENGINE is None:
            _ENGINE = CinemaGraphRAGEngine()
        return _ENGINE


class GraphRAGQueryReq(BaseModel):
    question: str
    max_hops: int = 2
    reasoning_effort: str = "none"
    allow_fallback: bool = False


class SLMConfigReq(BaseModel):
    api_base: str


@app.get("/")
def serve_index():
    index_path = os.path.join(WEB_DIR, "index.html")
    if not os.path.exists(index_path):
        raise HTTPException(status_code=404, detail="Frontend web/index.html not found")
    return FileResponse(index_path)


@app.get("/api/overview")
def api_overview() -> Dict[str, Any]:
    return get_engine().get_overview()


@app.get("/api/news")
def api_news(
    topic: Optional[str] = Query(None),
    sentiment: Optional[str] = Query(None),
    source: Optional[str] = Query(None),
    q: Optional[str] = Query(None),
    limit: int = Query(60, ge=1, le=200),
) -> Dict[str, Any]:
    eng = get_engine()
    items = eng.get_news(topic=topic, sentiment=sentiment, source=source, q=q, limit=limit)
    return {"total": len(items), "articles": items}


@app.post("/api/news/refresh")
def api_refresh_news() -> Dict[str, Any]:
    from final_news_collector import collect_and_save_news
    from final_ner_model import CanonicalEntityLinker, TrainedVietnameseNER, NER_MODEL_PATH, NODES_CSV
    from final_re_model import TrainedRelationExtractor, RE_MODEL_PATH, enrich_and_export_knowledge_graph
    from final_quality_eval import run_quality_evaluation

    news_payload = collect_and_save_news(max_fulltext=180)
    linker = CanonicalEntityLinker(NODES_CSV)
    ner_model = TrainedVietnameseNER.load(NER_MODEL_PATH)
    re_model = TrainedRelationExtractor.load(RE_MODEL_PATH)
    summary = enrich_and_export_knowledge_graph(linker=linker, ner_model=ner_model, re_model=re_model)
    run_quality_evaluation()
    get_engine().reload()
    return {
        "status": "ok",
        "total_cinema_articles": news_payload["total_cinema_articles"],
        "full_kg_nodes": summary["after_enrichment"]["full_kg_nodes"],
        "full_kg_edges": summary["after_enrichment"]["full_kg_edges"],
    }


@app.post("/api/graphrag/query")
def api_graphrag_query(req: GraphRAGQueryReq):
    if not req.question.strip():
        raise HTTPException(status_code=400, detail="Câu hỏi không được để trống")
    try:
        return get_engine().query(
            question=req.question.strip(),
            max_hops=req.max_hops,
            reasoning_effort=req.reasoning_effort,
            allow_fallback=req.allow_fallback,
        )
    except SLMUnavailableError as exc:
        return JSONResponse(status_code=503, content=exc.payload)


@app.post("/api/graphrag/stream")
def api_graphrag_stream(req: GraphRAGQueryReq):
    if not req.question.strip():
        raise HTTPException(status_code=400, detail="Câu hỏi không được để trống")
    try:
        gen = get_engine().prepare_stream(
            question=req.question.strip(),
            max_hops=req.max_hops,
            reasoning_effort=req.reasoning_effort,
            allow_fallback=req.allow_fallback,
        )
    except SLMUnavailableError as exc:
        return JSONResponse(status_code=503, content=exc.payload)

    def _ndjson_iter():
        for ev in gen:
            yield json.dumps(ev, ensure_ascii=False) + "\n"

    return StreamingResponse(
        _ndjson_iter(),
        media_type="application/x-ndjson",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


@app.get("/api/entity/search")
def api_entity_search(q: str = Query(""), limit: int = Query(15, ge=1, le=50)) -> Dict[str, Any]:
    return {"results": get_engine().search_entities(q=q, limit=limit)}


@app.get("/api/entity/{node_id}")
def api_entity_profile(node_id: str, hops: int = Query(2, ge=1, le=3)) -> Dict[str, Any]:
    prof = get_engine().get_entity_profile(node_id=node_id, hops=hops)
    if prof is None:
        raise HTTPException(status_code=404, detail=f"Không tìm thấy thực thể '{node_id}'")
    return prof


@app.get("/api/path")
def api_shortest_path(
    source: str = Query(...),
    target: str = Query(...),
    max_hops: int = Query(4, ge=1, le=6),
) -> Dict[str, Any]:
    return get_engine().find_multihop_paths(source_id=source, target_id=target, max_hops=max_hops)


@app.get("/api/sna")
def api_sna() -> Dict[str, Any]:
    return get_engine().sna_results


@app.get("/api/evaluation")
def api_evaluation() -> Dict[str, Any]:
    eng = get_engine()
    return {
        "enrichment": eng.enrichment_results,
        "quality": eng.quality_results,
    }


@app.get("/api/slm/status")
def api_slm_status() -> Dict[str, Any]:
    return get_engine().slm.health_check()


@app.post("/api/slm/config")
def api_slm_config(req: SLMConfigReq) -> Dict[str, Any]:
    return get_engine().slm.set_api_base(req.api_base)


@app.post("/api/slm/reconnect")
def api_slm_reconnect(target: str = Query("local")) -> Dict[str, Any]:
    if target == "colab":
        script = os.path.join(ROOT_DIR, "colab", "deploy_colab_cli.py")
        args = [sys.executable, script, "--ensure-live"]
        wait_lim = 660
    else:
        script = os.path.join(SRC_DIR, "local_slm_runner.py")
        args = [sys.executable, script, "--ensure-running"]
        wait_lim = 360
    proc = subprocess.run(
        args,
        cwd=ROOT_DIR,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=wait_lim,
    )
    status = get_engine().slm.health_check()
    status["reconnect_rc"] = proc.returncode
    status["log_tail"] = (proc.stdout or "")[-600:]
    return status


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("web_app:app", host="127.0.0.1", port=8010, reload=False)
