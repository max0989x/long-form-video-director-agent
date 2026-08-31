#!/usr/bin/env bash
set -euo pipefail

if [[ $# -ne 3 ]]; then
  echo "usage: run_api_experiment.sh RUN_NAME WORKFLOW_JSON OUTPUT_GLOB" >&2
  exit 2
fi

RUN_NAME="$1"
WORKFLOW_JSON="$2"
OUTPUT_GLOB="$3"
ROOT="/root/autodl-tmp"
COMFY="$ROOT/ComfyUI"
ENV_PY="$ROOT/comfy-env/bin/python"
PROJECT="$ROOT/H3-Director-1min"
RUN_DIR="$PROJECT/runs/$RUN_NAME"
SERVER="http://127.0.0.1:8188"

mkdir -p "$RUN_DIR"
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
  "$PROJECT/workflows/api/$WORKFLOW_JSON" \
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
find "$COMFY/output" -type f -path "$OUTPUT_GLOB" -printf '%TY-%Tm-%Td %TH:%TM:%TS %s %p\n' | sort
exit "$STATUS"
