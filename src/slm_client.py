"""
slm_client.py
Client ket noi mo hinh ngon ngu nho XHToken/Spark-X2.6-4B (4.1B tham so <= 9B)
chay tren Google Colab GPU (qua google-colab-cli / Cloudflare Tunnel), ho tro doc/cau hinh dong URL
va co che GraphRAG Extractive Grounded Fallback khi chua bat server Colab.
"""

from __future__ import annotations

import json
import os
import re
import time
from typing import Any, Dict, Optional

import httpx

SRC_DIR = os.path.dirname(os.path.abspath(__file__))
ROOT_DIR = os.path.dirname(SRC_DIR)
DATA_DIR = os.path.join(ROOT_DIR, "data")
ENRICHED_DIR = os.path.join(DATA_DIR, "enriched")
SLM_CONFIG_JSON = os.path.join(ENRICHED_DIR, "slm_config.json")


class SparkSLMClient:
    """Client ket noi Spark-X2.6-4B API chuan OpenAI (/v1/chat/completions)."""

    MODEL_ID = "XHToken/Spark-X2.6-4B"
    PARAMS_BILLION = 4.1

    def __init__(self, api_base: Optional[str] = None, timeout: float = 180.0):
        self.timeout = timeout
        self._explicit = bool(api_base)
        self._cfg_mtime: Optional[float] = None
        self.api_base = self._resolve_api_base(api_base)

    def _resolve_api_base(self, explicit: Optional[str]) -> str:
        if explicit:
            return explicit.strip().rstrip("/")
        env_url = os.environ.get("SPARK_API_BASE", "").strip()
        if env_url:
            return env_url.rstrip("/")
        if os.path.exists(SLM_CONFIG_JSON):
            try:
                self._cfg_mtime = os.path.getmtime(SLM_CONFIG_JSON)
                with open(SLM_CONFIG_JSON, mode="r", encoding="utf-8") as f:
                    cfg = json.load(f)
                return str(cfg.get("api_base", "")).strip().rstrip("/")
            except Exception:
                pass
        return ""

    def _sync_from_config(self) -> None:
        if self._explicit or os.environ.get("SPARK_API_BASE", "").strip():
            return
        if os.path.exists(SLM_CONFIG_JSON):
            try:
                mtime = os.path.getmtime(SLM_CONFIG_JSON)
                if self._cfg_mtime != mtime:
                    self._cfg_mtime = mtime
                    with open(SLM_CONFIG_JSON, mode="r", encoding="utf-8") as f:
                        cfg = json.load(f)
                    self.api_base = str(cfg.get("api_base", "")).strip().rstrip("/")
            except Exception:
                pass

    def set_api_base(self, api_base: str) -> Dict[str, Any]:
        cleaned = (api_base or "").strip().rstrip("/")
        self.api_base = cleaned
        os.makedirs(ENRICHED_DIR, exist_ok=True)
        with open(SLM_CONFIG_JSON, mode="w", encoding="utf-8") as f:
            json.dump({"api_base": cleaned, "model": self.MODEL_ID, "params_billion": self.PARAMS_BILLION}, f, indent=2)
        try:
            self._cfg_mtime = os.path.getmtime(SLM_CONFIG_JSON)
        except Exception:
            pass
        return self.health_check()

    def health_check(self) -> Dict[str, Any]:
        self._sync_from_config()
        if not self.api_base:
            return {
                "connected": False,
                "mode": "graphrag_extractive_fallback",
                "api_base": "",
                "model": self.MODEL_ID,
                "params_billion": self.PARAMS_BILLION,
                "message": "Chua cau hinh SPARK_API_BASE (Colab URL). Can ket noi ban hoan chinh Colab SLM Spark-X2.6-4B (KHONG tu dong fallback neu chua dong y).",
            }
        try:
            with httpx.Client(timeout=4.0, follow_redirects=True) as client:
                r = client.get(f"{self.api_base}/health")
                if r.status_code == 200:
                    data = r.json()
                    if isinstance(data, dict) and data.get("status") == "ok":
                        return {
                            "connected": True,
                            "mode": "live_colab_spark",
                            "api_base": self.api_base,
                            "model": data.get("model", self.MODEL_ID),
                            "params_billion": data.get("params_billion", self.PARAMS_BILLION),
                            "gpu_name": data.get("gpu_name", "Colab GPU"),
                            "backend": data.get("backend", "transformers"),
                            "server_version": str(data.get("server_version", "1")),
                            "message": "Da ket noi truc tiep voi XHToken/Spark-X2.6-4B tren Google Colab!",
                        }
                    return {
                        "connected": False,
                        "mode": "graphrag_extractive_fallback",
                        "api_base": self.api_base,
                        "model": self.MODEL_ID,
                        "params_billion": self.PARAMS_BILLION,
                        "message": f"Server Colab dang o trang thai '{data.get('status', 'unknown')}' (chua san sang).",
                    }
        except Exception as e:
            return {
                "connected": False,
                "mode": "graphrag_extractive_fallback",
                "api_base": self.api_base,
                "model": self.MODEL_ID,
                "params_billion": self.PARAMS_BILLION,
                "message": f"Khong ket noi duoc toi {self.api_base} ({e}). Can ket noi ban hoan chinh Colab SLM Spark-X2.6-4B (KHONG tu dong fallback neu chua dong y).",
            }
        return {
            "connected": False,
            "mode": "graphrag_extractive_fallback",
            "api_base": self.api_base,
            "model": self.MODEL_ID,
            "params_billion": self.PARAMS_BILLION,
            "message": "Server Colab khong phan hoi 200 OK.",
        }

    def generate(
        self,
        prompt: str,
        system: str = "Bạn là chuyên gia phân tích Mạng xã hội Điện ảnh - Sân khấu Việt Nam.",
        reasoning_effort: str = "low",
        max_tokens: int = 900,
    ) -> Dict[str, Any]:
        """Gui yeu cau suy luan toi Spark-X2.6-4B; tra ve dict ro rang trang thai & thinking."""
        self._sync_from_config()
        if not self.api_base:
            return {"ok": False, "mode": "graphrag_extractive_fallback", "content": "", "reasoning_content": ""}

        t0 = time.time()
        payload = {
            "model": self.MODEL_ID,
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": prompt},
            ],
            "max_tokens": max_tokens,
            "temperature": 0.35,
            "reasoning_effort": reasoning_effort,
        }
        try:
            with httpx.Client(timeout=self.timeout, follow_redirects=True) as client:
                r = client.post(f"{self.api_base}/v1/chat/completions", json=payload)
                if r.status_code == 200:
                    data = r.json()
                    msg = data["choices"][0]["message"]
                    raw_c = msg.get("content", "")
                    think = msg.get("reasoning_content", "")
                    if not think and "<think>" in raw_c:
                        m = re.search(r"<think>(.*?)</think>(.*)", raw_c, flags=re.DOTALL)
                        if m:
                            think, raw_c = m.group(1).strip(), m.group(2).strip()
                    return {
                        "ok": True,
                        "mode": "live_colab_spark",
                        "model": data.get("model", self.MODEL_ID),
                        "content": raw_c.strip(),
                        "reasoning_content": think,
                        "latency_ms": round((time.time() - t0) * 1000, 1),
                    }
        except Exception as e:
            return {
                "ok": False,
                "mode": "graphrag_extractive_fallback",
                "error": str(e),
                "content": "",
                "reasoning_content": "",
            }
        return {
            "ok": False,
            "mode": "graphrag_extractive_fallback",
            "error": f"Server Colab tra ve HTTP {r.status_code}: {r.text[:240]}" if 'r' in locals() else "Server Colab khong phan hoi 200 OK.",
            "content": "",
            "reasoning_content": "",
        }
