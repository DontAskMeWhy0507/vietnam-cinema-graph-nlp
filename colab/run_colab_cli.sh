#!/usr/bin/env bash
# Script trien khai tu dong XHToken/Spark-X2.6-4B tren Google Colab GPU bang google-colab-cli
# Ho tro Linux / macOS / WSL2 (khuyen nghi Python >= 3.12 cho google-colab-cli)
set -euo pipefail

SESSION_NAME="${COLAB_SESSION:-spark-x26-sna}"
GPU_TYPE="${COLAB_GPU:-T4}"

echo "[1/4] Kiem tra google-colab-cli..."
if ! command -v colab >/dev/null 2>&1; then
  echo "Cai dat google-colab-cli bang uv..."
  uv tool install --python 3.12 google-colab-cli
fi

echo "[2/4] Khoi tao phien Google Colab GPU ($GPU_TYPE)..."
colab new -s "$SESSION_NAME" --gpu "$GPU_TYPE"

echo "[3/4] Cai dat transformers==4.57.1, fastapi, uvicorn, accelerate tren Colab..."
colab install -s "$SESSION_NAME" transformers==4.57.1 fastapi uvicorn accelerate pydantic huggingface_hub

echo "[4/4] Khoi chay Spark-X2.6-4B Server + Cloudflare Tunnel..."
echo "Sau khi thay dong COLAB SPARK-X2.6-4B PUBLIC API URL, dan vao Web App!"
colab exec -s "$SESSION_NAME" -f colab/spark_x26_server.py
