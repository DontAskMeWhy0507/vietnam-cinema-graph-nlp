"""
colab/remote_bootstrap.py
Chay ben trong Colab VM qua `colab exec -s <session> --timeout 0 -f colab/remote_bootstrap.py`.
Khoi chay `spark_x26_server.py` thanh tien trinh nen doc lap (tranh treo kernel & xung dot event loop),
theo doi log nap model Spark-X2.6-4B + Cloudflare Tunnel, va in SPARK_READY_TUNNEL_URL=<url> khi san sang.
"""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import time
import urllib.request

SERVER_PATH = "/content/spark_x26_server.py"
LOG_PATH = "/content/spark_x26.log"
HEALTH_URL = "http://127.0.0.1:8000/health"
MAX_WAIT_SECONDS = 600


def _read_health() -> dict:
    try:
        with urllib.request.urlopen(HEALTH_URL, timeout=2) as resp:
            if resp.status == 200:
                return json.loads(resp.read().decode("utf-8"))
    except Exception:
        pass
    return {}


def main() -> int:
    existing = _read_health()
    if existing.get("status") == "ok" and str(existing.get("tunnel_url", "")).startswith("https://"):
        print(f"[Colab-Bootstrap] Server da chay san ({existing.get('gpu_name', 'GPU')}).", flush=True)
        print(f"SPARK_READY_TUNNEL_URL={existing['tunnel_url']}", flush=True)
        return 0

    if not os.path.exists(SERVER_PATH):
        print(f"[Colab-Bootstrap][ERR] Khong tim thay {SERVER_PATH}. Hay upload truoc khi exec.", flush=True)
        return 1

    # Don dep tien trinh cu neu con treo tren cong 8000
    subprocess.run(["pkill", "-f", "spark_x26_server.py"], check=False)
    subprocess.run(["pkill", "-f", "cloudflared"], check=False)
    time.sleep(1.0)

    log_file = open(LOG_PATH, "w", encoding="utf-8")
    proc = subprocess.Popen(
        [sys.executable, "-u", SERVER_PATH],
        stdout=log_file,
        stderr=subprocess.STDOUT,
        stdin=subprocess.DEVNULL,
        start_new_session=True,
    )
    print(f"[Colab-Bootstrap] Da bat daemon spark_x26_server.py (PID={proc.pid}). Dang tai/nap Spark-X2.6-4B...", flush=True)

    log_pos = 0
    tunnel_url = ""
    t0 = time.time()
    last_hb = t0

    while time.time() - t0 < MAX_WAIT_SECONDS:
        if os.path.exists(LOG_PATH):
            with open(LOG_PATH, "r", encoding="utf-8", errors="replace") as rf:
                rf.seek(log_pos)
                chunk = rf.read()
                log_pos = rf.tell()
            if chunk:
                for line in chunk.splitlines():
                    clean = line.strip()
                    if clean:
                        safe_line = clean.encode("ascii", "replace").decode("ascii")
                        print(f"  [remote] {safe_line}", flush=True)
                    m = re.search(r"https://[a-zA-Z0-9-]+\.trycloudflare\.com", line)
                    if m:
                        tunnel_url = m.group(0)

        if proc.poll() is not None:
            print(f"[Colab-Bootstrap][ERR] spark_x26_server.py thoat som voi ma {proc.returncode}.", flush=True)
            return proc.returncode or 1

        health = _read_health()
        if health.get("status") == "ok":
            candidate = str(health.get("tunnel_url") or tunnel_url or "").strip()
            if candidate.startswith("https://"):
                print(f"[Colab-Bootstrap] GPU={health.get('gpu_name', 'GPU')} | status=ok", flush=True)
                print(f"SPARK_READY_TUNNEL_URL={candidate}", flush=True)
                return 0

        if time.time() - last_hb >= 12.0:
            elapsed = int(time.time() - t0)
            print(f"[Colab-Bootstrap] Dang cho Spark-X2.6-4B + Cloudflare Tunnel ({elapsed}s)...", flush=True)
            last_hb = time.time()

        time.sleep(2.0)

    print(f"[Colab-Bootstrap][ERR] Qua thoi gian cho ({MAX_WAIT_SECONDS}s) ma server chua san sang.", flush=True)
    return 1


if __name__ == "__main__":
    _rc = main()
    if _rc != 0:
        raise SystemExit(_rc)
