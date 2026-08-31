#!/usr/bin/env python3
"""Build deterministic H3 Director performance A/B workflows.

The source workflow and all semantic inputs remain unchanged.  Variants only
touch explicitly named performance parameters and the output prefix so results
can be compared without accidental prompt/seed drift.
"""

from __future__ import annotations

import copy
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "workflows" / "api" / "exp0009_highrisk_v3.json"
OUT = ROOT / "workflows" / "api" / "performance"


def _director(workflow: dict) -> dict:
    matches = [node for node in workflow.values() if node.get("class_type") == "MiniMaxH3Director"]
    if len(matches) != 1:
        raise RuntimeError(f"expected exactly one Director node, found {len(matches)}")
    return matches[0]["inputs"]


def _save_video(workflow: dict) -> dict:
    matches = [node for node in workflow.values() if node.get("class_type") == "SaveVideo"]
    if len(matches) != 1:
        raise RuntimeError(f"expected exactly one SaveVideo node, found {len(matches)}")
    return matches[0]["inputs"]


def _single_s02c(workflow: dict) -> None:
    """Keep the first R2V card only, preserving prompt, refs and seed."""
    for node_id in ("31", "32", "33"):
        workflow.pop(node_id, None)
    workflow["60"]["inputs"] = {"groups.group_0": ["30", 0]}
    _director(workflow)["total_frames"] = 56


def build(name: str, *, single: bool, steps: int, width: int, height: int,
          clear_vram: bool) -> Path:
    workflow = copy.deepcopy(json.loads(SOURCE.read_text(encoding="utf-8")))
    if single:
        _single_s02c(workflow)
    director = _director(workflow)
    director["steps"] = int(steps)
    director["width"] = int(width)
    director["height"] = int(height)
    director["ref_max_size"] = int(width)
    director["clear_vram_between_segments"] = bool(clear_vram)
    _save_video(workflow)["filename_prefix"] = f"video/{name}"
    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / f"{name.lower()}.json"
    path.write_text(json.dumps(workflow, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return path


def main() -> None:
    variants = [
        # Model-residency test: exact four-shot EXP-0009 workload.
        ("EXP-0015A_resident_4shot_25", False, 25, 864, 480, False),
        # Same-shot, same-seed final-quality step ladder.
        ("EXP-0015B_S02C_25", True, 25, 864, 480, False),
        ("EXP-0015C_S02C_20", True, 20, 864, 480, False),
        ("EXP-0015D_S02C_18", True, 18, 864, 480, False),
        # Review-only proxy; never used as a final render.
        ("EXP-0015E_S02C_draft12", True, 12, 640, 352, False),
    ]
    for args in variants:
        print(build(args[0], single=args[1], steps=args[2], width=args[3],
                    height=args[4], clear_vram=args[5]))


if __name__ == "__main__":
    main()
