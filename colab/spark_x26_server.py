"""
colab/spark_x26_server.py
Chay mo hinh ngon ngu nho XHToken/Spark-X2.6-4B (<= 9B tham so, ~4.1B) tren Google Colab GPU
qua google-colab-cli (`colab exec -f colab/spark_x26_server.py`) hoac Notebook Colab,
mo OpenAI-compatible REST API + Cloudflare Quick Tunnel de ket noi voi Web App Social Listening.
"""

from __future__ import annotations

import gc
import os
import re
import subprocess
import sys
import threading
import time
import urllib.request
from typing import Any, Dict, List, Optional

# Cai dat nhanh phu thuoc neu chay truc tiep tren Colab kernel moi
def _ensure_deps() -> None:
    backend = os.environ.get("SPARK_BACKEND", "transformers").lower()
    pkgs = ["fastapi", "uvicorn", "pydantic", "accelerate"]
    if backend == "transformers":
        pkgs.append("transformers==4.57.1")
    else:
        pkgs.extend(["huggingface_hub", "llama-cpp-python"])
    for mod_check, pkg in [
        ("fastapi", "fastapi"),
        ("uvicorn", "uvicorn"),
        ("accelerate", "accelerate"),
    ]:
        try:
            __import__(mod_check)
        except ImportError:
            subprocess.check_call([sys.executable, "-m", "pip", "install", "-q", *pkgs])
            break


_ensure_deps()

import torch
import uvicorn
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

MODEL_ID = os.environ.get("SPARK_MODEL_ID", "XHToken/Spark-X2.6-4B")
BACKEND = os.environ.get("SPARK_BACKEND", "transformers").lower()
PORT = int(os.environ.get("SPARK_PORT", "8000"))

app = FastAPI(title="Spark-X2.6-4B Social Listening Inference Server", version="1.0.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

_STATE: Dict[str, Any] = {
    "tokenizer": None,
    "model": None,
    "llm_gguf": None,
    "loaded": False,
    "device": "cuda" if torch.cuda.is_available() else "cpu",
    "tunnel_url": "",
}
_GEN_LOCK = threading.Lock()


class ChatMessage(BaseModel):
    role: str
    content: str


class ChatRequest(BaseModel):
    model: Optional[str] = MODEL_ID
    messages: List[ChatMessage]
    max_tokens: int = 1024
    temperature: float = 0.4
    top_p: float = 0.9
    reasoning_effort: str = "low"  # none | low | high
    enable_thinking: Optional[bool] = None


def load_spark_model() -> None:
    if _STATE["loaded"]:
        return
    print(f"[Colab-Spark] Dang nap mo hinh {MODEL_ID} (backend={BACKEND}, device={_STATE['device']})...")
    if BACKEND == "gguf":
        from huggingface_hub import hf_hub_download
        from llama_cpp import Llama

        gguf_path = hf_hub_download(
            repo_id="XHToken/Spark-X2.6-4B-GGUF",
            filename="Spark-X2.6-4B-Q4_K_M.gguf",
        )
        _STATE["llm_gguf"] = Llama(
            model_path=gguf_path,
            n_ctx=8192,
            n_gpu_layers=-1 if torch.cuda.is_available() else 0,
            verbose=False,
        )
    else:
        from transformers import AutoModelForCausalLM, AutoTokenizer

        dtype = torch.bfloat16 if torch.cuda.is_available() and torch.cuda.is_bf16_supported() else torch.float16
        tok = AutoTokenizer.from_pretrained(MODEL_ID, trust_remote_code=True)
        mdl = AutoModelForCausalLM.from_pretrained(
            MODEL_ID,
            trust_remote_code=True,
            torch_dtype=dtype if torch.cuda.is_available() else torch.float32,
            device_map="auto",
        )
        mdl.eval()
        if getattr(mdl.generation_config, "top_k", None) is not None and mdl.generation_config.top_k < 0:
            mdl.generation_config.top_k = 0
        _STATE["tokenizer"] = tok
        _STATE["model"] = mdl
    _STATE["loaded"] = True
    print("[Colab-Spark] Nap mo hinh thanh cong!")


def parse_thinking_and_answer(raw_text: str) -> Dict[str, str]:
    m = re.search(r"<think>(.*?)</think>(.*)", raw_text, flags=re.DOTALL)
    if m:
        return {
            "reasoning_content": m.group(1).strip(),
            "content": m.group(2).strip(),
        }
    return {"reasoning_content": "", "content": raw_text.strip()}


@app.get("/health")
def health() -> Dict[str, Any]:
    return {
        "status": "ok" if _STATE["loaded"] else "loading",
        "model": MODEL_ID,
        "backend": BACKEND,
        "device": _STATE["device"],
        "gpu_name": torch.cuda.get_device_name(0) if torch.cuda.is_available() else "CPU",
        "params_billion": 4.1,
        "server_version": "3",
        "tunnel_url": _STATE["tunnel_url"],
    }


@app.get("/v1/models")
def list_models() -> Dict[str, Any]:
    return {
        "object": "list",
        "data": [
            {
                "id": MODEL_ID,
                "object": "model",
                "owned_by": "XHToken",
                "params_billion": 4.1,
            }
        ],
    }


@app.post("/v1/chat/completions")
def chat_completions(req: ChatRequest) -> Dict[str, Any]:
    if not _STATE["loaded"]:
        load_spark_model()

    t0 = time.time()
    msgs = [{"role": m.role, "content": m.content} for m in req.messages]
    use_thinking = req.enable_thinking if req.enable_thinking is not None else (req.reasoning_effort != "none")

    with _GEN_LOCK:
        if BACKEND == "gguf":
            out = _STATE["llm_gguf"].create_chat_completion(
                messages=msgs,
                max_tokens=req.max_tokens,
                temperature=req.temperature,
                top_p=req.top_p,
            )
            raw_text = out["choices"][0]["message"]["content"]
        else:
            tok = _STATE["tokenizer"]
            mdl = _STATE["model"]
            try:
                inputs = tok.apply_chat_template(
                    msgs,
                    tokenize=True,
                    add_generation_prompt=True,
                    enable_thinking=use_thinking,
                    reasoning_effort=req.reasoning_effort,
                    return_dict=True,
                    return_tensors="pt",
                )
            except TypeError:
                inputs = tok.apply_chat_template(
                    msgs,
                    tokenize=True,
                    add_generation_prompt=True,
                    enable_thinking=use_thinking,
                    return_dict=True,
                    return_tensors="pt",
                )
            inputs = {k: (v.to(mdl.device) if hasattr(v, "to") else v) for k, v in inputs.items()}
            out_ids = None
            try:
                with torch.no_grad():
                    out_ids = mdl.generate(
                        **inputs,
                        max_new_tokens=min(req.max_tokens, 640),
                        do_sample=req.temperature > 0.05,
                        temperature=max(0.01, req.temperature),
                        top_p=req.top_p,
                        top_k=0,
                    )
                gen_ids = out_ids[0][inputs["input_ids"].shape[-1] :]
                raw_text = tok.decode(gen_ids, skip_special_tokens=True)
            finally:
                del inputs, out_ids
                gc.collect()
                if torch.cuda.is_available():
                    torch.cuda.empty_cache()

    parsed = parse_thinking_and_answer(raw_text)
    return {
        "id": f"chatcmpl-{int(time.time())}",
        "object": "chat.completion",
        "created": int(time.time()),
        "model": MODEL_ID,
        "latency_ms": round((time.time() - t0) * 1000, 1),
        "choices": [
            {
                "index": 0,
                "message": {
                    "role": "assistant",
                    "content": parsed["content"],
                    "reasoning_content": parsed["reasoning_content"],
                },
                "finish_reason": "stop",
            }
        ],
    }


def start_cloudflare_tunnel(port: int) -> None:
    bin_path = "/usr/local/bin/cloudflared"
    if not os.path.exists(bin_path):
        url = "https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-linux-amd64"
        print("[Colab-Spark] Dang tai cloudflared tunnel...")
        urllib.request.urlretrieve(url, bin_path)
        os.chmod(bin_path, 0o755)

    proc = subprocess.Popen(
        [bin_path, "tunnel", "--url", f"http://localhost:{port}", "--no-autoupdate"],
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
    )
    for line in iter(proc.stdout.readline, ""):
        m = re.search(r"https://[a-zA-Z0-9-]+\.trycloudflare\.com", line)
        if m:
            _STATE["tunnel_url"] = m.group(0)
            print("=" * 72)
            print(f"  COLAB SPARK-X2.6-4B PUBLIC API URL: {m.group(0)}")
            print(f"  Hay dan URL nay vao Web App Social Listening (Tab 5 -> Cau hinh SLM)")
            print(f"  Hoac chay: $env:SPARK_API_BASE=\"{m.group(0)}\"")
            print("=" * 72, flush=True)


if __name__ == "__main__":
    load_spark_model()
    t = threading.Thread(target=start_cloudflare_tunnel, args=(PORT,), daemon=True)
    t.start()
    uvicorn.run(app, host="0.0.0.0", port=PORT, log_level="info")
