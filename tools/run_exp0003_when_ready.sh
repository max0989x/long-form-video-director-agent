#!/usr/bin/env bash
set -euo pipefail

DOWNLOAD_PID="${1:?usage: run_exp0003_when_ready.sh DOWNLOAD_PID}"
ROOT="/root/autodl-tmp"
COMFY="$ROOT/ComfyUI"
ENV_PY="$ROOT/comfy-env/bin/python"
PROJECT="$ROOT/H3-Director-1min"
RUN_DIR="$PROJECT/runs/EXP-0003"
SERVER="http://127.0.0.1:8188"

mkdir -p "$RUN_DIR"
echo "waiting_for_download_pid=$DOWNLOAD_PID"
while kill -0 "$DOWNLOAD_PID" 2>/dev/null; do
  sleep 30
done

FILES=(
  "$COMFY/models/diffusion_models/minimax_h3_ref2va_pruned_int8_convrot.safetensors"
  "$COMFY/models/text_encoders/qwen3vl_32b_minimax_h3_nvfp4_awq.safetensors"
  "$COMFY/models/vae/minimax_h3_video_vae_fp16.safetensors"
  "$COMFY/models/vae/minimax_h3_audio_vae_fp32.safetensors"
)

for path in "${FILES[@]}"; do
  if [[ ! -s "$path" ]]; then
    echo "missing_or_empty=$path" >&2
    exit 10
  fi
done

"$ENV_PY" - "${FILES[@]}" <<'PY'
import sys
from safetensors import safe_open

for path in sys.argv[1:]:
    with safe_open(path, framework="pt", device="cpu") as handle:
        keys = list(handle.keys())
    print(f"safetensors_ok={path}\tkeys={len(keys)}")
PY

curl --fail --silent --show-error "$SERVER/system_stats" > "$RUN_DIR/system_stats_before.json"
nvidia-smi --query-gpu=timestamp,memory.used,memory.total,utilization.gpu,power.draw --format=csv,noheader,nounits > "$RUN_DIR/gpu_metrics.csv"
(
  while true; do
    nvidia-smi --query-gpu=timestamp,memory.used,memory.total,utilization.gpu,power.draw --format=csv,noheader,nounits
    sleep 2
  done
) >> "$RUN_DIR/gpu_metrics.csv" &
MONITOR_PID=$!

set +e
START_EPOCH=$(date +%s)
"$ENV_PY" "$PROJECT/tools/submit_and_wait.py" \
  "$PROJECT/workflows/api/exp0003_two_shot_r2v.json" \
  --server "$SERVER" \
  --timeout 7200 \
  --result "$RUN_DIR/history.json"
STATUS=$?
END_EPOCH=$(date +%s)
kill "$MONITOR_PID" 2>/dev/null
wait "$MONITOR_PID" 2>/dev/null
set -e

echo "elapsed_seconds=$((END_EPOCH - START_EPOCH))"
echo "submit_status=$STATUS"
find "$COMFY/output" -type f -path '*/video/EXP-0003_two_shot_r2v*' -printf '%TY-%Tm-%Td %TH:%TM:%TS %s %p\n' | sort
exit "$STATUS"
