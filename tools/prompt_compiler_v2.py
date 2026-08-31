#!/usr/bin/env python3
"""Compile H3 Director prompts from explicit assets and atomic shot contracts.

The compiler makes reference selection data-driven and puts execution priorities,
timed beats, camera rules and start/end continuity into a stable prompt schema.
It deliberately refuses ambiguous references and leaves semantic linting to
``lint_director_contracts.py`` so a failed contract never reaches the GPU.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any


STYLE = (
    "photorealistic restrained live-action suspense, natural skin and anatomy, "
    "physically plausible object contact and weight, lighting must follow the bound location reference and continuity state exactly, "
    "subtle 35mm grain, controlled contrast, no glamour retouching"
)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("manifest", type=Path)
    parser.add_argument("registry", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--seed", type=int, default=2026083100)
    parser.add_argument("--filename-prefix", default="video/H3D_1MIN_V2")
    parser.add_argument("--limit", type=int, default=0)
    parser.add_argument("--shot-ids", nargs="*", default=[], help="Compile only these exact shot IDs, in manifest order.")
    parser.add_argument("--generation-modes", nargs="*", default=["r2v"], help="Compile shots whose generation_mode matches; missing mode means r2v.")
    parser.add_argument(
        "--profile", choices=("final", "draft"), default="final",
        help="final=864x480/25 steps; draft=640x352/12 steps for semantic preflight only.",
    )
    return parser.parse_args()


def select_shots(manifest: dict[str, Any], args: argparse.Namespace) -> list[dict[str, Any]]:
    allowed_modes = set(args.generation_modes)
    shots = [
        shot for shot in manifest["shots"]
        if shot.get("generation_mode", "r2v") in allowed_modes
        and not shot.get("production_status", "").startswith("blocked")
    ]
    if args.shot_ids:
        requested = set(args.shot_ids)
        shots = [shot for shot in shots if shot["shot_id"] in requested]
        found = {shot["shot_id"] for shot in shots}
        missing = requested - found
        if missing:
            raise ValueError(f"unknown or production-blocked --shot-ids: {sorted(missing)}")
    return shots[: args.limit or None]


def compile_prompt(shot: dict[str, Any], registry: dict[str, Any]) -> tuple[str, list[str]]:
    ref_ids = shot.get("references", [])
    definitions: list[str] = []
    files: list[str] = []
    for index, asset_id in enumerate(ref_ids, start=1):
        asset = registry["assets"].get(asset_id)
        if not asset:
            raise ValueError(f"{shot['shot_id']}: unknown reference {asset_id}")
        picture = f"<Picture {index}>"
        definitions.append(f"{picture} LOCKS {asset['role']}: {asset['canonical_prompt']}.")
        files.append(asset["file"])

    beats = shot.get("timed_beats") or [{"time": f"0.0-{shot['duration_seconds']:.3f}s", "action": shot["action"]}]
    beat_lines = [f"- {beat['time']}: {beat['action']}" for beat in beats]
    state_locks = shot.get("state_locks", [])
    state_block = "\nSTATE LOCKS:\n" + "\n".join(f"- {item}" for item in state_locks) if state_locks else ""
    gates = shot.get("quality_checks", [])
    forbidden = shot.get("relevant_forbidden", [])
    dialogue = f"\nDIALOGUE / VOCALIZATION:\n{shot['dialogue']}" if shot.get("dialogue") else ""
    forbidden_text = "; ".join(forbidden) if forbidden else "readable text, logos, watermarks, duplicated people, broken anatomy, impossible object contact"

    prompt = (
        "REFERENCE LOCKS:\n"
        + ("\n".join(definitions) if definitions else "No image reference.")
        + state_block
        + f"\n\nONE CONTINUOUS SHOT — {shot['shot_id']}, {shot['duration_seconds']:.3f}s:\n"
        + "ACTION BEATS:\n"
        + "\n".join(beat_lines)
        + "\nCAMERA: "
        + shot["camera"]
        + " Preserve screen direction and the 180-degree axis."
        + "\nCONTINUITY START: "
        + shot["continuity_in"]
        + "\nCONTINUITY END: "
        + shot["continuity_out"]
        + "\nSOUND: "
        + shot["audio"]
        + dialogue
        + "\nPASS ONLY IF: "
        + "; ".join(gates)
        + "\nFAIL IF: "
        + forbidden_text
        + "; visible text, subtitles, logos or watermarks."
    )
    word_count = len(prompt.split())
    if not 120 <= word_count <= 300:
        raise ValueError(f"{shot['shot_id']}: compiled prompt has {word_count} words; required budget is 120-300")
    return prompt, files


def compile_workflow(manifest: dict[str, Any], registry: dict[str, Any], args: argparse.Namespace) -> dict[str, Any]:
    shots = select_shots(manifest, args)
    profile = getattr(args, "profile", "final")
    if profile == "draft":
        width, height, steps = 640, 352, 12
    else:
        width, height, steps = 864, 480, 25
    graph: dict[str, Any] = {
        "1": {"class_type": "UNETLoader", "inputs": {"unet_name": "minimax_h3_ref2va_pruned_int8_convrot.safetensors", "weight_dtype": "default"}},
        "2": {"class_type": "CLIPLoader", "inputs": {"clip_name": "qwen3vl_32b_minimax_h3_nvfp4_awq.safetensors", "type": "minimax", "device": "default"}},
        "3": {"class_type": "VAELoader", "inputs": {"vae_name": "minimax_h3_video_vae_fp16.safetensors"}},
        "4": {"class_type": "VAELoader", "inputs": {"vae_name": "minimax_h3_audio_vae_fp32.safetensors"}}
    }

    used_assets = list(dict.fromkeys(asset for shot in shots for asset in shot.get("references", [])))
    asset_nodes: dict[str, str] = {}
    for index, asset_id in enumerate(used_assets, start=10):
        asset = registry["assets"].get(asset_id)
        if not asset:
            raise ValueError(f"unknown asset in manifest: {asset_id}")
        node_id = str(index)
        asset_nodes[asset_id] = node_id
        graph[node_id] = {"class_type": "LoadImage", "inputs": {"image": asset["file"]}}

    combine_inputs: dict[str, Any] = {}
    for index, shot in enumerate(shots):
        prompt, _ = compile_prompt(shot, registry)
        inputs: dict[str, Any] = {"prompt": prompt, "duration_sec": shot["duration_seconds"]}
        for ref_index, asset_id in enumerate(shot.get("references", [])):
            inputs[f"ref_images.ref_image_{ref_index}"] = [asset_nodes[asset_id], 0]
        node_id = str(30 + index)
        graph[node_id] = {"class_type": "MiniMaxH3DirectorGroupReferenceToVideo", "inputs": inputs}
        combine_inputs[f"groups.group_{index}"] = [node_id, 0]

    graph["60"] = {"class_type": "MiniMaxH3DirectorGroupsCombine", "inputs": combine_inputs}
    graph["70"] = {
        "class_type": "MiniMaxH3Director",
        "inputs": {
            "model": ["1", 0], "video_vae": ["3", 0], "audio_vae": ["4", 0], "clip": ["2", 0],
            "r2v_groups": ["60", 0], "task_type": "r2v — 参考主体生视频(Reference to Video)",
            "global_prompt": STYLE + "; no visible text, subtitles, logos or watermarks", "bd_grp_sample": "采样设置", "cfg": 1.0, "seed": args.seed,
            "frame_rate": 24.0, "width": width, "height": height, "ref_max_size": width,
            "total_frames": sum(shot["frames"] for shot in shots), "timeline_data": "",
            "bd_grp_advanced": "高级采样 Advanced", "steps": steps, "sampler": "res_multistep",
            "scheduler": "simple", "shift_video": 12.0, "shift_audio": 3.0,
            # On the tested RTX 5090 32GB, ComfyUI's own memory manager is stable
            # and 30.9% faster than forcing a full model unload between shots.
            "bd_grp_perf": "性能 Performance", "clear_vram_between_segments": False,
            "export_source_images": False
        }
    }
    graph["80"] = {"class_type": "CreateVideo", "inputs": {"images": ["70", 0], "audio": ["70", 1], "fps": ["70", 2], "bit_depth": 8}}
    graph["81"] = {"class_type": "SaveVideo", "inputs": {"video": ["80", 0], "filename_prefix": args.filename_prefix, "format": "auto", "codec": "auto"}}
    return graph


def main() -> int:
    args = parse_args()
    manifest = json.loads(args.manifest.read_text(encoding="utf-8"))
    registry = json.loads(args.registry.read_text(encoding="utf-8"))
    workflow = compile_workflow(manifest, registry, args)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(workflow, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({"output": str(args.output), "shots": [s["shot_id"] for s in select_shots(manifest, args)], "nodes": len(workflow)}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
