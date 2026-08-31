#!/usr/bin/env python3
"""Promote the validated S01 exterior contract into the full one-minute graph."""

from __future__ import annotations

import argparse
import json
from pathlib import Path


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("full_source", type=Path)
    parser.add_argument("take004", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()

    full = json.loads(args.full_source.read_text(encoding="utf-8"))
    validated = json.loads(args.take004.read_text(encoding="utf-8"))
    full["13"] = {
        "class_type": "LoadImage",
        "inputs": {"image": "photo_studio_exterior_master_v1.png"},
    }
    full["20"]["inputs"]["prompt"] = validated["20"]["inputs"]["prompt"]
    full["20"]["inputs"]["ref_images.ref_image_1"] = ["13", 0]
    full["61"]["inputs"]["filename_prefix"] = "video/H3D_1min_r2v_v2"

    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(full, ensure_ascii=False, indent=2), encoding="utf-8")
    print(args.output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
