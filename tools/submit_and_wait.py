#!/usr/bin/env python3
"""Submit one ComfyUI API workflow and wait for its terminal history record."""

from __future__ import annotations

import argparse
import json
import sys
import time
import uuid
from pathlib import Path

import requests


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("workflow", type=Path)
    parser.add_argument("--server", default="http://127.0.0.1:8188")
    parser.add_argument("--timeout", type=int, default=7200)
    parser.add_argument("--poll", type=float, default=5.0)
    parser.add_argument("--result", type=Path)
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    server = args.server.rstrip("/")
    prompt = json.loads(args.workflow.read_text(encoding="utf-8"))
    client_id = str(uuid.uuid4())
    response = requests.post(
        f"{server}/prompt",
        json={"prompt": prompt, "client_id": client_id},
        timeout=60,
    )
    response.raise_for_status()
    queued = response.json()
    prompt_id = queued["prompt_id"]
    print(json.dumps({"event": "queued", "prompt_id": prompt_id}, ensure_ascii=False), flush=True)

    deadline = time.monotonic() + args.timeout
    while time.monotonic() < deadline:
        history_response = requests.get(f"{server}/history/{prompt_id}", timeout=60)
        history_response.raise_for_status()
        history = history_response.json()
        if prompt_id in history:
            record = history[prompt_id]
            status = record.get("status", {})
            result_path = args.result or args.workflow.with_suffix(".result.json")
            result_path.parent.mkdir(parents=True, exist_ok=True)
            result_path.write_text(
                json.dumps(record, ensure_ascii=False, indent=2),
                encoding="utf-8",
            )
            print(
                json.dumps(
                    {
                        "event": "finished",
                        "prompt_id": prompt_id,
                        "status": status,
                        "result": str(result_path),
                    },
                    ensure_ascii=False,
                ),
                flush=True,
            )
            return 0 if status.get("status_str") == "success" else 2
        time.sleep(args.poll)

    print(json.dumps({"event": "timeout", "prompt_id": prompt_id}), file=sys.stderr)
    return 3


if __name__ == "__main__":
    raise SystemExit(main())
