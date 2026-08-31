#!/usr/bin/env python3
"""Build a compact H3 rerender workflow for rejected v5 shots only."""

from __future__ import annotations

import argparse
import copy
import json
import re
from pathlib import Path


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("workflow", type=Path)
    p.add_argument("manifest", type=Path)
    p.add_argument("repair_plan", type=Path)
    p.add_argument("output", type=Path)
    a = p.parse_args()

    graph = json.loads(a.workflow.read_text(encoding="utf-8"))
    manifest = json.loads(a.manifest.read_text(encoding="utf-8"))
    plan = json.loads(a.repair_plan.read_text(encoding="utf-8"))
    shot_by_id = {shot["shot_id"]: shot for shot in manifest["shots"]}
    ordered_ids = [shot["shot_id"] for shot in manifest["shots"] if shot["shot_id"] in plan["shots"]]
    if set(ordered_ids) != set(plan["shots"]):
        raise ValueError("repair plan contains unknown shot ids")

    keep = {"1", "2", "3", "4", "60", "70", "80", "81"}
    combine = {}
    used_loaders = set()
    extra_loaders = {}
    if plan.get("negative_anchor_file"):
        extra_loaders["NEGATIVE_ANCHOR"] = plan["negative_anchor_file"]
    extra_loaders.update(plan.get("extra_loaders", {}))
    extra_loader_nodes = {}
    for offset, (alias, filename) in enumerate(extra_loaders.items(), 90):
        node_id = str(offset)
        extra_loader_nodes[alias] = node_id
        graph[node_id] = {"class_type": "LoadImage", "inputs": {"image": filename}}
    for repair_index, sid in enumerate(ordered_ids):
        original_index = next(i for i, shot in enumerate(manifest["shots"]) if shot["shot_id"] == sid)
        node_id = str(30 + original_index)
        node = graph[node_id]
        prompt = re.sub(r"\nDIALOGUE / VOICE:.*?(?=\nEND STATE LOCKS:)", "", node["inputs"]["prompt"], flags=re.S)
        if sid in plan.get("replace_reference_locks", []):
            prompt = re.sub(r"^REFERENCE LOCKS:.*?(?=\n\nATOMIC CINEMATIC SHOT)", "", prompt, flags=re.S)
        node["inputs"]["prompt"] = plan["shots"][sid] + "\n\n" + prompt
        if sid in set(plan.get("use_negative_anchor", [])):
            node["inputs"]["ref_images.ref_image_0"] = [extra_loader_nodes["NEGATIVE_ANCHOR"], 0]
        overrides = plan.get("ref_overrides", {}).get(sid)
        if overrides is not None:
            for key in list(node["inputs"]):
                if key.startswith("ref_images.ref_image_"):
                    node["inputs"].pop(key)
        for slot, alias in enumerate(overrides or []):
            if alias == "__REMOVE__":
                node["inputs"].pop(f"ref_images.ref_image_{slot}", None)
            elif alias:
                node["inputs"][f"ref_images.ref_image_{slot}"] = [extra_loader_nodes[alias], 0]
        for key, value in node["inputs"].items():
            if key.startswith("ref_images.ref_image_"):
                used_loaders.add(str(value[0]))
        keep.add(node_id)
        combine[f"groups.group_{repair_index}"] = [node_id, 0]

    keep |= used_loaders
    graph = {node_id: node for node_id, node in graph.items() if node_id in keep}
    graph["60"]["inputs"] = combine
    graph["70"]["inputs"]["seed"] = int(plan["seed"])
    graph["70"]["inputs"]["total_frames"] = sum(int(shot_by_id[sid]["frames"]) for sid in ordered_ids)
    graph["70"]["inputs"]["global_prompt"] += ", strict role exclusion, small physically plausible props, absolutely no on-screen text"
    graph["81"]["inputs"]["filename_prefix"] = plan.get(
        "output_prefix", f"video/v5/{manifest['project_id']}_DRAFT_REPAIR"
    )
    a.output.parent.mkdir(parents=True, exist_ok=True)
    a.output.write_text(json.dumps(graph, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    repair_manifest = {
        "project_id": manifest["project_id"], "fps": manifest["fps"],
        "total_frames": sum(int(shot_by_id[sid]["frames"]) for sid in ordered_ids),
        "total_duration_seconds": sum(int(shot_by_id[sid]["frames"]) for sid in ordered_ids) / manifest["fps"],
        "shots": [shot_by_id[sid] for sid in ordered_ids],
    }
    a.output.with_suffix(".manifest.json").write_text(json.dumps(repair_manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"shots": ordered_ids, "target_frames": repair_manifest["total_frames"], "workflow": str(a.output)}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
