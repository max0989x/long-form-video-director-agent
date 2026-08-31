#!/usr/bin/env python3
"""Build two-lane H3 workflows with semantic fingerprints and take reuse.

Drafts are cheap decision proxies. Finals keep the validated 25-step settings.
An accepted final is skipped only when its exact workflow fingerprint and local
clip path still match, preventing stale prompt/reference reuse.
"""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from types import SimpleNamespace

from prompt_compiler_v2 import compile_workflow


def canonical_fingerprint(graph: dict) -> str:
    graph = json.loads(json.dumps(graph))
    for node in graph.values():
        if node.get("class_type") == "SaveVideo":
            node["inputs"]["filename_prefix"] = "<OUTPUT>"
    payload = json.dumps(graph, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def file_sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def args() -> argparse.Namespace:
    p = argparse.ArgumentParser()
    p.add_argument("manifest", type=Path)
    p.add_argument("registry", type=Path)
    p.add_argument("output_dir", type=Path)
    p.add_argument("--seed", type=int, default=2026083100)
    return p.parse_args()


def main() -> int:
    a = args()
    manifest = json.loads(a.manifest.read_text(encoding="utf-8"))
    registry = json.loads(a.registry.read_text(encoding="utf-8"))
    accepted_path = a.output_dir / "accepted_takes.json"
    accepted = json.loads(accepted_path.read_text(encoding="utf-8")) if accepted_path.exists() else {"version": 1, "takes": {}}
    draft_dir = a.output_dir / "workflows" / "draft"
    final_dir = a.output_dir / "workflows" / "final"
    draft_dir.mkdir(parents=True, exist_ok=True)
    final_dir.mkdir(parents=True, exist_ok=True)

    rows = []
    ready_frames = 0
    for index, shot in enumerate(manifest["shots"]):
        sid = shot["shot_id"]
        status = shot.get("production_status", "not_generated")
        mode = shot.get("generation_mode", "r2v")
        row = {
            "order": index, "shot_id": sid, "mode": mode,
            "frames": shot["frames"], "duration_seconds": shot["duration_seconds"],
            "source_status": status,
        }
        if status.startswith("blocked"):
            row.update({"action": "BLOCKED", "reason": shot.get("next_action", "contract blocked")})
            rows.append(row)
            continue
        if mode != "r2v":
            row.update({"action": "FINAL_ONLY", "reason": "FL2V endpoint physics requires full-resolution validation"})
            rows.append(row)
            continue

        ready_frames += int(shot["frames"])
        graphs = {}
        for profile, directory in (("draft", draft_dir), ("final", final_dir)):
            ns = SimpleNamespace(
                shot_ids=[sid], generation_modes=["r2v"], limit=0,
                seed=a.seed, profile=profile,
                filename_prefix=f"video/speed/{profile}/{sid}/TAKE",
            )
            graph = compile_workflow(manifest, registry, ns)
            path = directory / f"{index:02d}_{sid}.json"
            path.write_text(json.dumps(graph, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            graphs[profile] = (path, canonical_fingerprint(graph))

        selected = accepted.get("takes", {}).get(sid) or {}
        clip = Path(selected.get("clip", "")) if selected.get("clip") else None
        clip_exists = clip is not None and clip.is_file()
        stored_hash = selected.get("clip_sha256")
        hash_matches = bool(
            clip_exists and stored_hash and file_sha256(clip) == stored_hash
        )
        reusable = bool(
            selected.get("fingerprint") == graphs["final"][1]
            and hash_matches
        )
        row.update({
            "action": "REUSE_ACCEPTED" if reusable else "DRAFT_THEN_FINAL",
            "draft_workflow": str(graphs["draft"][0].relative_to(a.output_dir)).replace("\\", "/"),
            "final_workflow": str(graphs["final"][0].relative_to(a.output_dir)).replace("\\", "/"),
            "draft_fingerprint": graphs["draft"][1],
            "final_fingerprint": graphs["final"][1],
            "accepted_clip": str(clip) if reusable else None,
            "gate": "approve identity, geography, axis and action beats in draft; judge texture/detail only on final",
        })
        rows.append(row)

    # Calibrated on EXP-0015, S02C (56 frames) and four-shot residency run.
    estimates = {
        "draft_seconds_per_frame": 10.266 / 56.0,
        "final_seconds_per_frame": 35.121 / 56.0,
        "resident_4shot_measured_seconds": 264.291,
        "aggressive_cleanup_4shot_baseline_seconds": 382.4,
    }
    plan = {
        "version": 4,
        "strategy": "draft semantic preflight -> final only for approved/changed shots -> reuse accepted exact fingerprints",
        "quality_policy": {
            "draft": "640x352, 12 steps; reject semantic/camera failures only; never assemble into final",
            "final": "864x480, 25 steps; validated quality setting",
            "steps_20": "rejected as global default: changed umbrella state and pose in EXP-0015C",
            "steps_18": "candidate only; requires more high-risk-shot validation before promotion",
            "model_residency": "enabled on tested RTX 5090 32GB; ComfyUI manages pressure",
            "live_tae_preview": "off during production; enable manually only for diagnosis",
        },
        "estimates": {
            **estimates,
            "all_ready_r2v_draft_seconds": round(ready_frames * estimates["draft_seconds_per_frame"], 1),
            "all_ready_r2v_final_seconds": round(ready_frames * estimates["final_seconds_per_frame"], 1),
        },
        "shots": rows,
    }
    a.output_dir.mkdir(parents=True, exist_ok=True)
    (a.output_dir / "speed_plan.json").write_text(json.dumps(plan, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    if not accepted_path.exists():
        accepted_path.write_text(json.dumps(accepted, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({
        "plan": str(a.output_dir / "speed_plan.json"),
        "ready_r2v": sum(r["mode"] == "r2v" and r["action"] != "BLOCKED" for r in rows),
        "blocked": sum(r["action"] == "BLOCKED" for r in rows),
        "estimated_draft_seconds": plan["estimates"]["all_ready_r2v_draft_seconds"],
        "estimated_final_seconds": plan["estimates"]["all_ready_r2v_final_seconds"],
    }, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
