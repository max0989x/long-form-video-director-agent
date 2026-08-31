#!/usr/bin/env python3
"""Extract one atomic H3 Director segment from a compiled long-form workflow."""

from __future__ import annotations

import argparse
import json
from pathlib import Path


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("workflow", type=Path)
    parser.add_argument("shot_index", type=int, help="zero-based shot index")
    parser.add_argument("output", type=Path)
    parser.add_argument("--prefix", required=True)
    args = parser.parse_args()
    graph = json.loads(args.workflow.read_text(encoding="utf-8"))
    group_id = str(30 + args.shot_index)
    if group_id not in graph:
        raise ValueError(f"missing group node {group_id}")
    duration = float(graph[group_id]["inputs"]["duration_sec"])
    frames = round(duration * float(graph["70"]["inputs"]["frame_rate"]))
    graph["60"]["inputs"] = {"groups.group_0": [group_id, 0]}
    graph["70"]["inputs"]["total_frames"] = frames
    graph["70"]["inputs"]["seed"] = int(graph["70"]["inputs"]["seed"]) + args.shot_index + 1000
    graph["81"]["inputs"]["filename_prefix"] = args.prefix
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(graph, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"output": str(args.output), "group": group_id, "frames": frames}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
