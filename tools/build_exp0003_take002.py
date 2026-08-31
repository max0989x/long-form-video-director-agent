#!/usr/bin/env python3
"""Create EXP-0003 TAKE-002 by changing only S01's reference binding."""

from __future__ import annotations

import argparse
import json
from pathlib import Path


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()

    source = json.loads(args.source.read_text(encoding="utf-8"))
    keep = {"1", "2", "3", "4", "10", "11", "20", "50", "60", "61"}
    workflow = {node_id: source[node_id] for node_id in source if node_id in keep}

    # The sole experimental variable: S01 now receives the same geography/art
    # reference already used by S02. Prompt, seed, duration and sampler stay fixed.
    workflow["20"]["inputs"]["ref_images.ref_image_1"] = ["11", 0]
    workflow["50"]["inputs"]["r2v_groups"] = ["20", 0]
    workflow["50"]["inputs"]["total_frames"] = 124
    workflow["61"]["inputs"]["filename_prefix"] = "video/EXP-0003_take002_S01_scene_ref"

    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(workflow, ensure_ascii=False, indent=2), encoding="utf-8")
    print(args.output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

