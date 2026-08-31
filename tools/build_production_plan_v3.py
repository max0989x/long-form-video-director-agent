#!/usr/bin/env python3
"""Compile a mixed Ref2VA/FL2VA production plan with per-shot retry boundaries."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from types import SimpleNamespace

from prompt_compiler_v2 import compile_workflow


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser()
    p.add_argument("manifest", type=Path)
    p.add_argument("registry", type=Path)
    p.add_argument("output_dir", type=Path)
    p.add_argument("--seed", type=int, default=2026083100)
    return p.parse_args()


def main() -> int:
    a = parse_args()
    manifest = json.loads(a.manifest.read_text(encoding="utf-8"))
    registry = json.loads(a.registry.read_text(encoding="utf-8"))
    workflows = a.output_dir / "workflows"
    workflows.mkdir(parents=True, exist_ok=True)
    plan_shots: list[dict] = []

    for index, shot in enumerate(manifest["shots"]):
        sid = shot["shot_id"]
        mode = shot.get("generation_mode", "r2v")
        entry = {
            "order": index, "shot_id": sid, "mode": mode, "frames": shot["frames"],
            "duration_seconds": shot["duration_seconds"], "status": shot.get("production_status", "not_generated"),
            "review_required": True, "acceptance_gates": shot.get("quality_checks", []),
            "selected_take": None, "clip_cache": f"clip_cache/{sid}"
        }
        if shot.get("production_status", "").startswith("blocked"):
            entry.update({
                "executor": "BLOCKED — no GPU workflow emitted",
                "next_action": shot.get("next_action", "split into shorter atomic shots and revalidate")
            })
            plan_shots.append(entry)
            continue
        if mode == "r2v":
            workflow_name = f"{index:02d}_{sid}_r2v.json"
            compiler_args = SimpleNamespace(
                shot_ids=[sid], generation_modes=["r2v"], limit=0, seed=a.seed,
                filename_prefix=f"video/v3/{sid}/TAKE", profile="final",
            )
            graph = compile_workflow(manifest, registry, compiler_args)
            (workflows / workflow_name).write_text(json.dumps(graph, ensure_ascii=False, indent=2), encoding="utf-8")
            entry.update({"executor": "MiniMax H3 Ref2VA INT8", "workflow": f"workflows/{workflow_name}", "references": shot.get("references", [])})
        elif mode == "fl2v_keyframe_bridge":
            entry.update({
                "executor": "MiniMax H3 FL2VA INT8",
                "depends_on": [shot["depends_on"]],
                "last_frame_asset": f"assets/continuity/{shot['last_frame_asset']}",
                "workflow_builder": "tools/build_i2v_bridge_workflow.py"
            })
            if shot.get("first_frame_asset"):
                entry["first_frame_asset"] = f"assets/continuity/{shot['first_frame_asset']}"
            else:
                entry["first_frame_from"] = shot["first_frame_from"]
        else:
            raise ValueError(f"{sid}: unsupported mode {mode}")
        plan_shots.append(entry)

    plan = {
        "version": 3,
        "project_id": manifest["project_id"],
        "total_frames": manifest["total_frames"],
        "duration_seconds": manifest["total_duration_seconds"],
        "fps": 24,
        "execution_policy": {
            "gpu": "one RTX 5090, serial shot execution",
            "cache": "never overwrite a TAKE; select one accepted take per shot",
            "semantic_gate": "a dependent shot may run only after its source shot has an accepted take",
            "assembly": "concatenate only selected accepted takes in order; no generation-time hard cuts"
        },
        "shots": plan_shots,
        "assembly_order": [shot["shot_id"] for shot in manifest["shots"]]
    }
    (a.output_dir / "production_plan.json").write_text(json.dumps(plan, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({"plan": str(a.output_dir / 'production_plan.json'), "shots": len(plan_shots), "ready_r2v": sum(s['mode'] == 'r2v' and not s['status'].startswith('blocked') for s in plan_shots), "fl2v": sum(s['mode'] == 'fl2v_keyframe_bridge' for s in plan_shots), "blocked": sum(s['status'].startswith('blocked') for s in plan_shots), "total_frames": plan['total_frames']}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
