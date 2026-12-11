"""
local_slm_runner.py
Khoi chay may chu SLM Local (llama-server.exe Vulkan GPU) cho XHToken/Spark-X2.6-1.7B (Q4_K_M, ~1.65 GB)
ngay tren GPU NVIDIA RTX 5060 cuc bo (OpenAI API tai http://127.0.0.1:8001), loai bo hoan toan do tre va quota Colab.
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import time
import zipfile
from pathlib import Path
from typing import Optional

import httpx

SRC_DIR = Path(__file__).resolve().parent
ROOT_DIR = SRC_DIR.parent
TOOLS_DIR = ROOT_DIR / "tools"
LLAMA_DIR = TOOLS_DIR / "llama_cpp"
SLM_MODELS_DIR = TOOLS_DIR / "slm_models"
LLAMA_SERVER_EXE = LLAMA_DIR / "llama-server.exe"
GGUF_PATH = SLM_MODELS_DIR / "Spark-X2.6-1.7B-Q4_K_M.gguf"

MODEL_ID = "XHToken/Spark-X2.6-1.7B"
PARAMS_BILLION = 1.7
DEFAULT_PORT = 8001

LLAMA_VULKAN_URL = (
    "https://github.com/ggml-org/llama.cpp/releases/download/b13171/"
    "llama-b13171-bin-win-vulkan-x64.zip"
)
SPARK_1_7B_GGUF_URL = (
    "https://huggingface.co/XHToken/Spark-X2.6-1.7B-GGUF/resolve/main/"
    "Spark-X2.6-1.7B-Q4_K_M.gguf"
)

if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from slm_client import SparkSLMClient  # noqa: E402

if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass


def detect_local_gpu_name() -> str:
    try:
        res = subprocess.run(
            ["nvidia-smi", "--query-gpu=name", "--format=csv,noheader"],
            capture_output=True,
            text=True,
            timeout=5,
        )
        if res.returncode == 0 and res.stdout.strip():
            return res.stdout.strip().splitlines()[0].strip()
    except Exception:
        pass
    return "Local GPU (Vulkan)"


def _download_file(url: str, dest: Path, label: str) -> None:
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_suffix(dest.suffix + ".part")
    print(f"[Local-SLM] Dang tai {label}...", flush=True)
    downloaded = 0
    last_mb = -250
    with httpx.stream("GET", url, follow_redirects=True, timeout=300.0) as resp:
        resp.raise_for_status()
        total = int(resp.headers.get("content-length") or 0)
        with open(tmp, "wb") as f:
            for chunk in resp.iter_bytes(262144):
                f.write(chunk)
                downloaded += len(chunk)
                mb = downloaded // (1024 * 1024)
                if total > 50 * 1024 * 1024 and mb - last_mb >= 250:
                    last_mb = mb
                    print(f"  -> {mb} / {total // (1024 * 1024)} MB", flush=True)
    os.replace(tmp, dest)


def ensure_local_assets() -> bool:
    """Dam bao llama-server.exe va Spark-X2.6-1.7B-Q4_K_M.gguf da san sang tren o dia."""
    LLAMA_DIR.mkdir(parents=True, exist_ok=True)
    SLM_MODELS_DIR.mkdir(parents=True, exist_ok=True)

    if not LLAMA_SERVER_EXE.exists():
        zip_path = LLAMA_DIR / "llama_vulkan.zip"
        _download_file(LLAMA_VULKAN_URL, zip_path, "llama-server Vulkan (~37 MB)")
        with zipfile.ZipFile(zip_path, "r") as zf:
            zf.extractall(LLAMA_DIR)
        zip_path.unlink(missing_ok=True)

    if not LLAMA_SERVER_EXE.exists():
        print(f"[Local-SLM][ERR] Khong tim thay {LLAMA_SERVER_EXE}", flush=True)
        return False

    if not GGUF_PATH.exists() or GGUF_PATH.stat().st_size < 1_000_000_000:
        _download_file(SPARK_1_7B_GGUF_URL, GGUF_PATH, "Spark-X2.6-1.7B-Q4_K_M.gguf (~1.65 GB)")

    return GGUF_PATH.exists() and GGUF_PATH.stat().st_size >= 1_000_000_000


def _local_health_ok(base_url: str) -> bool:
    try:
        r = httpx.get(f"{base_url}/health", trust_env=False, timeout=2.0)
        if r.status_code == 200 and r.json().get("status") == "ok":
            return True
    except Exception:
        pass
    return False


def _save_local_config(base_url: str, gpu_name: str) -> dict:
    client = SparkSLMClient(api_base=base_url)
    return client.set_api_base(
        base_url,
        model=MODEL_ID,
        params_billion=PARAMS_BILLION,
        backend="llama.cpp-vulkan",
        gpu_name=gpu_name,
    )


def ensure_running(port: int = DEFAULT_PORT, wait_seconds: int = 60) -> int:
    """Dam bao llama-server Local dang chay va tra loi /health 200 OK truoc khi mo WebApp."""
    base_url = f"http://127.0.0.1:{port}"
    gpu_name = detect_local_gpu_name()

    if _local_health_ok(base_url):
        st = _save_local_config(base_url, gpu_name)
        print(f"[Local-SLM][OK] May chu {st.get('model')} da chay san tai {base_url} ({gpu_name}).", flush=True)
        return 0

    try:
        if not ensure_local_assets():
            return 1
    except Exception as exc:
        print(f"[Local-SLM][ERR] Tai runtime/model that bai: {exc}", flush=True)
        return 1

    log_path = SLM_MODELS_DIR / "llama_server.log"
    log_f = open(log_path, "w", encoding="utf-8")
    cmd = [
        str(LLAMA_SERVER_EXE),
        "-m",
        str(GGUF_PATH),
        "--host",
        "127.0.0.1",
        "--port",
        str(port),
        "-ngl",
        "99",
        "-c",
        "4096",
        "--jinja",
        "--no-webui",
        "--alias",
        MODEL_ID,
    ]
    creationflags = 0
    if sys.platform == "win32":
        creationflags = subprocess.DETACHED_PROCESS | subprocess.CREATE_NEW_PROCESS_GROUP

    print(f"[Local-SLM] Dang nap {MODEL_ID} (1.7B) len GPU {gpu_name}...", flush=True)
    proc = subprocess.Popen(
        cmd,
        cwd=str(LLAMA_DIR),
        stdout=log_f,
        stderr=subprocess.STDOUT,
        stdin=subprocess.DEVNULL,
        creationflags=creationflags,
    )

    deadline = time.time() + max(10, wait_seconds)
    while time.time() < deadline:
        if _local_health_ok(base_url):
            st = _save_local_config(base_url, gpu_name)
            print(
                f"[Local-SLM][OK] Da nap thanh cong {st.get('model')} ({st.get('params_billion')}B <= 9B) "
                f"tren {gpu_name} tai {base_url}!",
                flush=True,
            )
            return 0
        if proc.poll() is not None:
            print(f"[Local-SLM][ERR] llama-server thoat som voi ma {proc.returncode}. Xem {log_path}", flush=True)
            return 1
        time.sleep(0.5)

    print(f"[Local-SLM][ERR] Qua thoi gian cho ({wait_seconds}s) ma llama-server chua san sang.", flush=True)
    return 1


def main(argv: Optional[list[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Chay may chu SLM Spark-X2.6-1.7B Local GPU")
    parser.add_argument("--ensure-running", action="store_true", help="Bat llama-server neu chua chay va doi /health OK")
    parser.add_argument("--port", type=int, default=DEFAULT_PORT, help="Cong HTTP OpenAI-compatible cuc bo")
    args = parser.parse_args(argv)

    return ensure_running(port=args.port)


if __name__ == "__main__":
    raise SystemExit(main())
