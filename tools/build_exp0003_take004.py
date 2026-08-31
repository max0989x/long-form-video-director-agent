#!/usr/bin/env python3
"""Create TAKE-004 by replacing only S01's location reference image."""

from __future__ import annotations

import argparse
import json
from pathlib import Path


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    workflow = json.loads(args.source.read_text(encoding="utf-8"))

    # Sole changed variable versus TAKE-003: the second reference is now the
    # matching exterior location plate instead of the interior location plate.
    workflow["11"]["inputs"]["image"] = "photo_studio_exterior_master_v1.png"
    workflow["61"]["inputs"]["filename_prefix"] = "video/EXP-0003_take004_S01_exterior_anchor"

    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(workflow, ensure_ascii=False, indent=2), encoding="utf-8")
    print(args.output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
