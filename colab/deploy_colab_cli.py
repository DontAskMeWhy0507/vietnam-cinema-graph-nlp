"""
colab/deploy_colab_cli.py
Trinh dieu phoi trien khai XHToken/Spark-X2.6-4B len Google Colab GPU qua google-colab-cli.
Tu dong kiem tra OS / kha dung `colab` CLI va in lenh hoac chay pipeline Colab CLI.
"""

from __future__ import annotations

import argparse
import os
import platform
import shutil
import subprocess
import sys

if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass


def main() -> int:
    parser = argparse.ArgumentParser(description="Trien khai Spark-X2.6-4B qua google-colab-cli")
    parser.add_argument("--session", default="spark-x26-sna", help="Ten phien Colab")
    parser.add_argument("--gpu", default="T4", choices=["T4", "L4", "A100"], help="Loai GPU Colab")
    parser.add_argument("--dry-run", action="store_true", help="Chi kiem tra moi truong va in cac buoc")
    args = parser.parse_args()

    colab_bin = shutil.which("colab")
    system = platform.system()
    print(f"[Deploy] OS={system} | Session={args.session} | GPU={args.gpu} | colab CLI={colab_bin or 'NOT FOUND'}")

    cmds = [
        f"colab new -s {args.session} --gpu {args.gpu}",
        f"colab install -s {args.session} transformers==4.57.1 fastapi uvicorn accelerate pydantic huggingface_hub",
        f"colab exec -s {args.session} -f colab/spark_x26_server.py",
    ]
    if args.dry_run or not colab_bin:
        print("\nCac buoc thuc thi google-colab-cli:")
        for c in cmds:
            print("  $", c)
        if not colab_bin:
            print(
                "\n[Luu y] Goi PyPI `google-colab-cli==0.8.0` yeu cau Python >= 3.12 va ho tro chinh thuc Linux/macOS/WSL2."
                "\nTren Windows khong co WSL2, ban co the mo trực tiep file `colab/Spark_X2_6_4B_Colab_Server.ipynb` "
                "tren Google Colab Browser va chay cell duy nhat de lay URL `https://...trycloudflare.com`."
            )
        return 0

    for c in cmds:
        print(f"[Exec] {c}")
        rc = subprocess.call(c, shell=True)
        if rc != 0:
            print(f"[Error] Lenh that bai voi ma {rc}: {c}")
            return rc
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
