"""
capture_webapp_screenshots.py
Khoi chay FastAPI Web App, dung Playwright Chromium (1440x900) mo tung tab,
kiem tra 0 loi console/runtime JS va chup anh man hinh that vao reports/figures/.
"""

from __future__ import annotations

import os
import subprocess
import sys
import time

import httpx
from playwright.sync_api import sync_playwright

if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass

SRC_DIR = os.path.dirname(os.path.abspath(__file__))
ROOT_DIR = os.path.dirname(SRC_DIR)
FIG_DIR = os.path.join(ROOT_DIR, "reports", "figures")
os.makedirs(FIG_DIR, exist_ok=True)


def capture() -> None:
    port = 8017
    base_url = f"http://127.0.0.1:{port}"
    proc = subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "src.web_app:app", "--host", "127.0.0.1", "--port", str(port), "--log-level", "warning"],
        cwd=ROOT_DIR,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )

    try:
        # Doi server san sang (toi da 15s)
        ready = False
        for _ in range(30):
            try:
                r = httpx.get(f"{base_url}/api/slm/status", timeout=2.0)
                if r.status_code == 200:
                    ready = True
                    break
            except Exception:
                time.sleep(0.5)
        if not ready:
            raise RuntimeError("Web App server did not become ready in time")

        errors = []
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            page = browser.new_page(viewport={"width": 1440, "height": 900}, color_scheme="dark")
            page.on("pageerror", lambda err: errors.append(f"PAGEERROR: {err}"))
            page.on("console", lambda msg: errors.append(f"CONSOLE_ERR: {msg.text}") if msg.type == "error" else None)

            page.goto(base_url, wait_until="networkidle", timeout=30000)
            page.wait_for_selector("#table-buzz tbody tr", timeout=15000)
            time.sleep(0.8)

            # Tab 1: Social Listening Pulse
            p1 = os.path.join(FIG_DIR, "webapp_tab1_pulse.png")
            page.screenshot(path=p1, full_page=False)
            print("Saved:", p1)

            # Tab 2: GraphRAG Multi-hop
            page.click("#tab-graphrag")
            page.wait_for_selector("#graphrag-svg-wrap svg", timeout=10000)
            time.sleep(0.7)
            p2 = os.path.join(FIG_DIR, "webapp_tab2_graphrag.png")
            page.screenshot(path=p2, full_page=False)
            print("Saved:", p2)

            # Tab 3: Lan toa & Duong di Multi-hop
            page.click("#tab-explorer")
            page.wait_for_selector("#path-svg-wrap svg", timeout=10000)
            time.sleep(0.7)
            p3 = os.path.join(FIG_DIR, "webapp_tab3_multihop.png")
            page.screenshot(path=p3, full_page=False)
            print("Saved:", p3)

            # Tab 4: Thuat toan SNA & The gioi nho
            page.click("#tab-sna")
            page.wait_for_selector("#table-small-world tbody tr", timeout=10000)
            time.sleep(0.7)
            p4 = os.path.join(FIG_DIR, "webapp_tab4_sna.png")
            page.screenshot(path=p4, full_page=False)
            print("Saved:", p4)

            browser.close()

        print("Console/Page errors:", len(errors))
        for e in errors:
            print(" ", e)
        if errors:
            raise RuntimeError(f"Detected JS/Page errors: {errors}")

    finally:
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except Exception:
            proc.kill()


if __name__ == "__main__":
    capture()
