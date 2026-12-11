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
from typing import Any, Dict, Iterator, Optional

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
        self.active_model = self.MODEL_ID
        self.active_params_billion = self.PARAMS_BILLION
        self.active_backend = ""
        self.active_gpu_name = ""
        self.api_base = self._resolve_api_base(api_base)

    def _is_local(self) -> bool:
        b = (self.api_base or "").lower()
        return b.startswith("http://127.0.0.1") or b.startswith("http://localhost")

    def _apply_cfg_dict(self, cfg: Dict[str, Any]) -> str:
        url = str(cfg.get("api_base", "")).strip().rstrip("/")
        if url:
            self.active_model = str(cfg.get("model") or self.MODEL_ID)
            try:
                self.active_params_billion = float(cfg.get("params_billion") or self.PARAMS_BILLION)
            except Exception:
                self.active_params_billion = self.PARAMS_BILLION
            self.active_backend = str(cfg.get("backend") or "")
            self.active_gpu_name = str(cfg.get("gpu_name") or "")
        else:
            self.active_model = self.MODEL_ID
            self.active_params_billion = self.PARAMS_BILLION
            self.active_backend = ""
            self.active_gpu_name = ""
        return url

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
                return self._apply_cfg_dict(cfg)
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
                    self.api_base = self._apply_cfg_dict(cfg)
            except Exception:
                pass

    def set_api_base(
        self,
        api_base: str,
        model: Optional[str] = None,
        params_billion: Optional[float] = None,
        backend: Optional[str] = None,
        gpu_name: Optional[str] = None,
    ) -> Dict[str, Any]:
        cleaned = (api_base or "").strip().rstrip("/")
        self.api_base = cleaned
        if cleaned:
            self.active_model = model or self.MODEL_ID
            self.active_params_billion = float(params_billion) if params_billion is not None else self.PARAMS_BILLION
            self.active_backend = backend or ""
            self.active_gpu_name = gpu_name or ""
        else:
            self.active_model = self.MODEL_ID
            self.active_params_billion = self.PARAMS_BILLION
            self.active_backend = ""
            self.active_gpu_name = ""
        os.makedirs(ENRICHED_DIR, exist_ok=True)
        cfg_data = {
            "api_base": cleaned,
            "model": self.active_model,
            "params_billion": self.active_params_billion,
            "backend": self.active_backend,
            "gpu_name": self.active_gpu_name,
        }
        with open(SLM_CONFIG_JSON, mode="w", encoding="utf-8") as f:
            json.dump(cfg_data, f, indent=2)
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
                "model": self.active_model,
                "params_billion": self.active_params_billion,
                "message": "Chua ket noi Local SLM (RTX 5060) hay Colab URL. He thong KHONG tu dong fallback neu chua dong y.",
            }
        try:
            is_local = self._is_local()
            with httpx.Client(timeout=4.0, follow_redirects=True, trust_env=(not is_local)) as client:
                r = client.get(f"{self.api_base}/health")
                if r.status_code == 200:
                    data = r.json()
                    if isinstance(data, dict) and data.get("status") == "ok":
                        mode_name = "live_local_spark" if is_local else "live_colab_spark"
                        gpu_label = data.get("gpu_name") or self.active_gpu_name or ("Local RTX GPU" if is_local else "Colab GPU")
                        model_name = data.get("model") or self.active_model
                        return {
                            "connected": True,
                            "mode": mode_name,
                            "api_base": self.api_base,
                            "model": model_name,
                            "params_billion": data.get("params_billion", self.active_params_billion),
                            "gpu_name": gpu_label,
                            "backend": data.get("backend") or self.active_backend or ("llama.cpp-vulkan" if is_local else "transformers"),
                            "server_version": str(data.get("server_version", "1")),
                            "message": (
                                f"Da ket noi truc tiep voi {model_name} tren {gpu_label}!"
                                if is_local
                                else f"Da ket noi truc tiep voi {model_name} tren Google Colab!"
                            ),
                        }
                    return {
                        "connected": False,
                        "mode": "graphrag_extractive_fallback",
                        "api_base": self.api_base,
                        "model": self.active_model,
                        "params_billion": self.active_params_billion,
                        "message": f"Server SLM dang o trang thai '{data.get('status', 'unknown')}' (chua san sang).",
                    }
        except Exception as e:
            return {
                "connected": False,
                "mode": "graphrag_extractive_fallback",
                "api_base": self.api_base,
                "model": self.active_model,
                "params_billion": self.active_params_billion,
                "message": f"Khong ket noi duoc toi {self.api_base} ({e}). Can ket noi ban hoan chinh SLM (KHONG tu dong fallback neu chua dong y).",
            }
        return {
            "connected": False,
            "mode": "graphrag_extractive_fallback",
            "api_base": self.api_base,
            "model": self.active_model,
            "params_billion": self.active_params_billion,
            "message": "Server SLM khong phan hoi 200 OK.",
        }

    def _build_payload(
        self,
        prompt: str,
        system: str,
        reasoning_effort: str,
        max_tokens: int,
        stream: bool = False,
    ) -> Dict[str, Any]:
        use_thinking = reasoning_effort != "none"
        eff_max_tokens = max(max_tokens, 2800 if reasoning_effort == "low" else 3400 if reasoning_effort == "high" else 2400)
        template_kwargs: Dict[str, Any] = {"enable_thinking": use_thinking}
        if use_thinking:
            template_kwargs["reasoning_effort"] = reasoning_effort

        return {
            "model": self.active_model,
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": prompt},
            ],
            "max_tokens": eff_max_tokens,
            "temperature": 0.35,
            "stream": stream,
            "reasoning_effort": reasoning_effort,
            "chat_template_kwargs": template_kwargs,
        }

    def generate(
        self,
        prompt: str,
        system: str = "Bạn là chuyên gia phân tích Mạng xã hội Điện ảnh - Sân khấu Việt Nam.",
        reasoning_effort: str = "low",
        max_tokens: int = 900,
    ) -> Dict[str, Any]:
        """Gui yeu cau suy luan toi SLM; tra ve dict ro rang trang thai & thinking."""
        self._sync_from_config()
        if not self.api_base:
            return {"ok": False, "mode": "graphrag_extractive_fallback", "content": "", "reasoning_content": ""}

        is_local = self._is_local()
        t0 = time.time()
        payload = self._build_payload(prompt, system, reasoning_effort, max_tokens, stream=False)
        try:
            with httpx.Client(timeout=self.timeout, follow_redirects=True, trust_env=(not is_local)) as client:
                r = client.post(f"{self.api_base}/v1/chat/completions", json=payload)
                if r.status_code == 200:
                    data = r.json()
                    msg = data["choices"][0]["message"]
                    raw_c = (msg.get("content") or "").strip()
                    think = (msg.get("reasoning_content") or "").strip()
                    if not think and "<think>" in raw_c:
                        m = re.search(r"<think>(.*?)</think>(.*)", raw_c, flags=re.DOTALL)
                        if m:
                            think, raw_c = m.group(1).strip(), m.group(2).strip()
                    if not raw_c and think:
                        raw_c = think
                    return {
                        "ok": True,
                        "mode": "live_local_spark" if is_local else "live_colab_spark",
                        "model": data.get("model", self.active_model),
                        "content": raw_c,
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
            "error": f"Server SLM tra ve HTTP {r.status_code}: {r.text[:240]}" if 'r' in locals() else "Server SLM khong phan hoi 200 OK.",
            "content": "",
            "reasoning_content": "",
        }

    def stream_generate(
        self,
        prompt: str,
        system: str = "Bạn là chuyên gia phân tích Mạng xã hội Điện ảnh - Sân khấu Việt Nam.",
        reasoning_effort: str = "none",
        max_tokens: int = 900,
    ) -> Iterator[Dict[str, Any]]:
        """Stream tung token/chu tu OpenAI-compatible SLM (/v1/chat/completions stream=true)."""
        self._sync_from_config()
        if not self.api_base:
            yield {"type": "error", "error": "Chua ket noi Local SLM (RTX 5060) hay Colab URL."}
            return

        is_local = self._is_local()
        mode_name = "live_local_spark" if is_local else "live_colab_spark"
        t0 = time.time()
        payload = self._build_payload(prompt, system, reasoning_effort, max_tokens, stream=True)
        in_think_tag = False

        try:
            with httpx.Client(timeout=self.timeout, follow_redirects=True, trust_env=(not is_local)) as client:
                with client.stream("POST", f"{self.api_base}/v1/chat/completions", json=payload) as r:
                    if r.status_code != 200:
                        body = r.read().decode("utf-8", errors="replace")[:240]
                        yield {"type": "error", "error": f"Server SLM tra ve HTTP {r.status_code}: {body}"}
                        return
                    for line in r.iter_lines():
                        if not line:
                            continue
                        clean = line.strip()
                        if not clean.startswith("data:"):
                            continue
                        data_str = clean[5:].strip()
                        if data_str == "[DONE]":
                            break
                        try:
                            chunk = json.loads(data_str)
                        except json.JSONDecodeError:
                            continue
                        choices = chunk.get("choices") or []
                        if not choices:
                            continue
                        delta = choices[0].get("delta") or {}
                        r_tok = delta.get("reasoning_content")
                        if r_tok:
                            yield {"type": "thinking_delta", "delta": r_tok}
                        c_tok = delta.get("content")
                        if c_tok:
                            if "<think>" in c_tok:
                                in_think_tag = True
                                c_tok = c_tok.replace("<think>", "")
                            if "</think>" in c_tok:
                                before, _, after = c_tok.partition("</think>")
                                if before:
                                    yield {"type": "thinking_delta", "delta": before}
                                in_think_tag = False
                                if after:
                                    yield {"type": "content_delta", "delta": after}
                            elif in_think_tag:
                                yield {"type": "thinking_delta", "delta": c_tok}
                            else:
                                yield {"type": "content_delta", "delta": c_tok}
            yield {
                "type": "done",
                "mode": mode_name,
                "model": self.active_model,
                "latency_ms": round((time.time() - t0) * 1000, 1),
            }
        except Exception as e:
            yield {"type": "error", "error": str(e)}
