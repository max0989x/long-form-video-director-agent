#!/usr/bin/env bash
set -euo pipefail

ROOT="/root/autodl-tmp"
COMFY="$ROOT/ComfyUI"
PYTHON="$ROOT/comfy-env/bin/python"
LOG="$ROOT/comfyui.log"

if pgrep -f "$PYTHON main.py --listen 127.0.0.1 --port 8188" >/dev/null; then
  echo "ComfyUI is already running."
  exit 0
fi

cd "$COMFY"
nohup "$PYTHON" main.py \
  --listen 127.0.0.1 \
  --port 8188 \
  --disable-auto-launch \
  >> "$LOG" 2>&1 &

echo "ComfyUI PID=$! log=$LOG"
