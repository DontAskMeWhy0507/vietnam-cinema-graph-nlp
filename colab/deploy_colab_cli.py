"""
colab/deploy_colab_cli.py
Trinh dieu phoi & ket noi Live SLM XHToken/Spark-X2.6-4B (4.1B <= 9B) tren Google Colab GPU
qua google-colab-cli (`colab.exe`), phuc vu demo 1-click ket noi truoc khi mo WebApp.
"""

from __future__ import annotations

import argparse
import os
import platform
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path
from typing import Optional
from urllib.parse import urlparse

import httpx

ROOT_DIR = Path(__file__).resolve().parent.parent
SRC_DIR = ROOT_DIR / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from slm_client import SparkSLMClient  # noqa: E402

if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass

TUNNEL_RE = re.compile(r"https://[a-zA-Z0-9-]+\.trycloudflare\.com")


def _colab_path_env() -> dict[str, str]:
    env = os.environ.copy()
    extra = [
        os.path.expandvars(r"%APPDATA%\uv\tools\google-colab-cli\Scripts"),
        os.path.expandvars(r"%USERPROFILE%\.local\bin"),
    ]
    env["PATH"] = os.pathsep.join([p for p in extra if p] + [env.get("PATH", "")])
    env["PYTHONUTF8"] = "1"
    env["PYTHONIOENCODING"] = "utf-8"
    return env


def _flush_windows_dns() -> None:
    if sys.platform == "win32":
        try:
            subprocess.run(["ipconfig", "/flushdns"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=False)
        except Exception:
            pass


def _wait_for_doh_dns(url: str, max_wait: float = 60.0) -> bool:
    """Cho DNS toan cau qua Google DoH truoc khi Windows truy van (tranh cache NXDOMAIN)."""
    host = urlparse(url).hostname or ""
    if not host:
        return False
    deadline = time.time() + max_wait
    while time.time() < deadline:
        try:
            r = httpx.get(
                "https://dns.google/resolve",
                params={"name": host, "type": "A"},
                headers={"accept": "application/dns-json"},
                timeout=4.0,
            )
            if r.status_code == 200 and r.json().get("Answer"):
                _flush_windows_dns()
                return True
        except Exception:
            pass
        time.sleep(2.5)
    return False


def check_live_slm(url: Optional[str] = None, wait_seconds: int = 0, initial_delay: float = 0.0) -> tuple[bool, dict]:
    """Kiem tra /health cua server Colab SLM va luu URL neu ket noi thanh cong."""
    if initial_delay > 0:
        time.sleep(initial_delay)
    deadline = time.time() + max(0, wait_seconds)
    last_status: dict = {}
    while True:
        client = SparkSLMClient(api_base=url)
        last_status = client.health_check()
        if last_status.get("connected"):
            if url:
                last_status = client.set_api_base(url)
            return True, last_status
        if time.time() >= deadline:
            return False, last_status
        if "getaddrinfo" in str(last_status.get("message", "")).lower():
            _flush_windows_dns()
        time.sleep(3.0)


def _session_exists(colab_bin: str, session: str, env: dict[str, str]) -> bool:
    res = subprocess.run(
        [colab_bin, "sessions"],
        env=env,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    return session in (res.stdout or "")


def _run_stream(cmd: list[str], env: dict[str, str]) -> tuple[int, str]:
    proc = subprocess.Popen(
        cmd,
        env=env,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    lines: list[str] = []
    assert proc.stdout is not None
    for line in proc.stdout:
        print(line, end="", flush=True)
        lines.append(line)
    rc = proc.wait()
    return rc, "".join(lines)


def ensure_live_colab(session: str, gpu: str) -> int:
    """Dam bao Live Colab SLM da bat & /health OK, tu dong luu vao data/enriched/slm_config.json."""
    ok, st = check_live_slm()
    if ok and st.get("server_version") == "2":
        print(f"[SLM][OK] Da ket noi san Live Colab SLM v2: {st.get('api_base')} ({st.get('gpu_name', 'GPU')})")
        return 0
    if ok:
        print(f"[SLM] Phat hien server Colab phien ban cu (v{st.get('server_version', '1')}), dang nang cap len v2 (sua top_k=0)...")

    if st.get("api_base"):
        print(f"[SLM] URL cu ({st['api_base']}) khong con phan hoi: {st.get('message')}")
    else:
        print("[SLM] Chua co ket noi Colab SLM dang hoat dong.")

    env = _colab_path_env()
    colab_bin = shutil.which("colab", path=env.get("PATH"))
    if not colab_bin:
        print("[SLM][ERR] Khong tim thay 'colab' CLI (google-colab-cli) tren PATH.")
        return 2

    print(f"[SLM] Dang khoi dong Colab GPU ({gpu}) qua google-colab-cli (session='{session}')...")
    if not _session_exists(colab_bin, session, env):
        rc, _ = _run_stream([colab_bin, "new", "-s", session, "--gpu", gpu], env)
        if rc != 0:
            print("[SLM][ERR] Khong tao duoc phien Colab GPU (co the het quota GPU hoac chua login `colab login`).")
            return 1
    else:
        print(f"[SLM] Tai su dung phien Colab '{session}' dang hoat dong.")

    server_local = str(ROOT_DIR / "colab" / "spark_x26_server.py")
    bootstrap_local = str(ROOT_DIR / "colab" / "remote_bootstrap.py")

    print("[SLM] Tai spark_x26_server.py len Colab...")
    rc, _ = _run_stream([colab_bin, "upload", "-s", session, server_local, "/content/spark_x26_server.py"], env)
    if rc != 0:
        print("[SLM][ERR] Tai spark_x26_server.py len Colab that bai.")
        return 1

    print("[SLM] Kiem tra/cai dat thu vien tren Colab GPU...")
    rc, _ = _run_stream(
        [
            colab_bin,
            "install",
            "-s",
            session,
            "transformers==4.57.1",
            "fastapi",
            "uvicorn",
            "accelerate",
            "pydantic",
            "huggingface_hub",
        ],
        env,
    )
    if rc != 0:
        print("[SLM][ERR] Cai dat thu vien tren Colab that bai.")
        return 1

    print("[SLM] Khoi chay server Spark-X2.6-4B & Cloudflare Tunnel tren Colab (cho model nap xong)...")
    rc, out = _run_stream([colab_bin, "exec", "-s", session, "--timeout", "0", "-f", bootstrap_local], env)
    if rc != 0:
        print("[SLM][ERR] Khoi chay server Spark-X2.6-4B tren Colab that bai.")
        return 1

    ready_match = re.search(r"SPARK_READY_TUNNEL_URL=(https://[a-zA-Z0-9-]+\.trycloudflare\.com)", out)
    tunnel_url = ready_match.group(1) if ready_match else ""
    if not tunnel_url:
        urls = TUNNEL_RE.findall(out)
        tunnel_url = urls[-1] if urls else ""

    if not tunnel_url:
        print("[SLM][ERR] Khong bat duoc URL trycloudflare.com tu Colab.")
        return 1

    print(f"[SLM] Da nhan URL Cloudflare: {tunnel_url}. Dang cho DNS lan truyen qua DoH & xac minh /health...")
    _wait_for_doh_dns(tunnel_url, max_wait=60.0)
    ok, final_st = check_live_slm(url=tunnel_url, wait_seconds=60, initial_delay=3.0)
    if not ok:
        print(f"[SLM][ERR] Tunnel {tunnel_url} chua phan hoi /health 200 OK: {final_st.get('message')}")
        return 1

    print(
        f"[SLM][OK] Ket noi thanh cong {final_st.get('model')} ({final_st.get('gpu_name', gpu)}) "
        f"tai {tunnel_url} -> da luu vao data/enriched/slm_config.json!"
    )
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Ket noi/trien khai Spark-X2.6-4B tren Google Colab")
    parser.add_argument("--session", default="spark-x26-sna", help="Ten phien Colab")
    parser.add_argument("--gpu", default="T4", choices=["T4", "L4", "G4", "A100", "H100"], help="Loai GPU Colab")
    parser.add_argument("--ensure-live", action="store_true", help="Kiem tra/tu dong bat Colab SLM cho den khi /health OK")
    parser.add_argument("--verify-url", default="", help="Kiem tra URL thu cong va luu vao slm_config.json neu OK")
    parser.add_argument("--dry-run", action="store_true", help="Chi kiem tra moi truong va in cac buoc")
    args = parser.parse_args()

    if args.verify_url:
        url = args.verify_url.strip().rstrip("/")
        if not url.startswith("http"):
            print("[SLM][ERR] URL khong hop le (phai bat dau bang https://...).")
            return 1
        ok, st = check_live_slm(url=url, wait_seconds=6)
        if not ok:
            print(f"[SLM][ERR] Khong ket noi duoc toi {url}/health: {st.get('message')}")
            return 1
        print(f"[SLM][OK] Da xac minh & luu URL {url} ({st.get('gpu_name', 'GPU')}).")
        return 0

    if args.ensure_live:
        return ensure_live_colab(args.session, args.gpu)

    env = _colab_path_env()
    colab_bin = shutil.which("colab", path=env.get("PATH"))
    system = platform.system()
    print(f"[Deploy] OS={system} | Session={args.session} | GPU={args.gpu} | colab CLI={colab_bin or 'NOT FOUND'}")

    cmds = [
        f"colab new -s {args.session} --gpu {args.gpu}",
        f"colab upload -s {args.session} colab/spark_x26_server.py /content/spark_x26_server.py",
        f"colab install -s {args.session} transformers==4.57.1 fastapi uvicorn accelerate pydantic huggingface_hub",
        f"colab exec -s {args.session} --timeout 0 -f colab/remote_bootstrap.py",
    ]
    if args.dry_run or not colab_bin:
        print("\nCac buoc thuc thi google-colab-cli:")
        for c in cmds:
            print("  $", c)
        return 0 if args.dry_run else 1

    return ensure_live_colab(args.session, args.gpu)


if __name__ == "__main__":
    raise SystemExit(main())
