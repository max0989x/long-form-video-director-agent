#!/usr/bin/env python3
"""Compile a shot manifest into one visible MiniMax H3 Director node graph.

The generated graph deliberately uses one Reference-to-Video group per shot.
That keeps timing, references, continuity contracts, and retry boundaries visible
in ComfyUI while allowing the Director node to execute and concatenate the groups.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any


CHARACTER_ANCHOR = "linxia_anchor_v1.png"
LOCATION_ANCHOR = "photo_studio_master_v1.png"
INTRUDER_ANCHOR = "intruder_anchor_v1.png"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("manifest", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--seed", type=int, default=2026083100)
    parser.add_argument("--filename-prefix", default="video/H3D_1MIN_001")
    parser.add_argument("--intruder-anchor", action="store_true")
    parser.add_argument("--limit", type=int, default=0, help="Compile only the first N shots; 0 means all shots.")
    return parser.parse_args()


def references_for(shot: dict[str, Any], include_intruder: bool) -> list[str]:
    shot_id = shot["shot_id"]
    refs: list[str] = []
    if shot_id not in {"S06", "S07", "S09"}:
        refs.append(CHARACTER_ANCHOR)
    if shot_id != "S01":
        refs.append(LOCATION_ANCHOR)
    if include_intruder and shot_id in {"S06", "S07", "S09"}:
        refs.append(INTRUDER_ANCHOR)
    return refs


def build_prompt(shot: dict[str, Any], refs: list[str]) -> str:
    tags = {name: f"<Picture {index + 1}>" for index, name in enumerate(refs)}
    definitions: list[str] = []
    if CHARACTER_ANCHOR in tags:
        definitions.append(
            f"{tags[CHARACTER_ANCHOR]} is the immutable identity and wardrobe anchor for Lin Xia: "
            "27-year-old East Asian woman, shoulder-length straight black hair tucked behind the right ear, "
            "charcoal-gray wool coat, off-white knit sweater, black straight-leg trousers, worn black ankle boots. "
            "Preserve her face, age, hair, body proportions, garments, colors, and realistic skin texture."
        )
    if LOCATION_ANCHOR in tags:
        definitions.append(
            f"{tags[LOCATION_ANCHOR]} is the immutable geography and art-direction anchor for the abandoned "
            "late-1990s portrait studio: rainy glass entrance at frame-left side of the room, faded paper backdrop "
            "and stool in the center, reception desk with muted-green corded telephone and tungsten lamp at frame-right, "
            "darkroom side door at rear-right, deep-red umbrella as the only saturated accent. Preserve this floor plan."
        )
    if INTRUDER_ANCHOR in tags:
        definitions.append(
            f"{tags[INTRUDER_ANCHOR]} is the intruder anchor. Preserve the tall silhouette, plain black raincoat, "
            "black boots and black gloves. His face must remain completely unseen."
        )

    checks = "; ".join(shot.get("quality_checks", []))
    dialogue = shot.get("dialogue")
    dialogue_line = f"\nDialogue: {dialogue}" if dialogue else ""
    return (
        "Reference definitions:\n"
        + "\n".join(definitions)
        + "\n\nTarget shot:\n"
        + f"ID: {shot['shot_id']}. Story beat: {shot['story_beat']}\n"
        + "Visual style: photorealistic restrained live-action suspense; natural anatomy and object physics; "
        + "physically plausible mixed cold rain light and warm practical light; fine film grain; no glamour retouching.\n"
        + f"Camera: {shot['camera']}\n"
        + f"Action: {shot['action']}\n"
        + f"Continuity at first frame: {shot['continuity_in']}\n"
        + f"Continuity required at last frame: {shot['continuity_out']}\n"
        + f"Synchronized sound: {shot['audio']}"
        + dialogue_line
        + "\nHard quality gates: "
        + checks
        + ". No text, no subtitles, no logos, no watermark, no duplicated people, no teleporting props, "
        + "no unmotivated camera orbit, no fisheye distortion, no melting surfaces, no extra fingers."
    )


def load_image_node(name: str) -> dict[str, Any]:
    return {"class_type": "LoadImage", "inputs": {"image": name}}


def compile_workflow(manifest: dict[str, Any], args: argparse.Namespace) -> dict[str, Any]:
    shots = manifest["shots"][: args.limit or None]
    total_frames = sum(shot["frames"] for shot in shots)
    graph: dict[str, Any] = {
        "1": {
            "class_type": "UNETLoader",
            "inputs": {
                "unet_name": "minimax_h3_ref2va_pruned_int8_convrot.safetensors",
                "weight_dtype": "default",
            },
        },
        "2": {
            "class_type": "CLIPLoader",
            "inputs": {
                "clip_name": "qwen3vl_32b_minimax_h3_nvfp4_awq.safetensors",
                "type": "minimax",
                "device": "default",
            },
        },
        "3": {"class_type": "VAELoader", "inputs": {"vae_name": "minimax_h3_video_vae_fp16.safetensors"}},
        "4": {"class_type": "VAELoader", "inputs": {"vae_name": "minimax_h3_audio_vae_fp32.safetensors"}},
        "10": load_image_node(CHARACTER_ANCHOR),
        "11": load_image_node(LOCATION_ANCHOR),
    }
    image_node_ids = {CHARACTER_ANCHOR: "10", LOCATION_ANCHOR: "11"}
    if args.intruder_anchor:
        graph["12"] = load_image_node(INTRUDER_ANCHOR)
        image_node_ids[INTRUDER_ANCHOR] = "12"

    combine_inputs: dict[str, Any] = {}
    for index, shot in enumerate(shots):
        node_id = str(20 + index)
        refs = references_for(shot, args.intruder_anchor)
        inputs: dict[str, Any] = {
            "prompt": build_prompt(shot, refs),
            "duration_sec": shot["duration_seconds"],
        }
        for ref_index, name in enumerate(refs):
            inputs[f"ref_images.ref_image_{ref_index}"] = [image_node_ids[name], 0]
        graph[node_id] = {
            "class_type": "MiniMaxH3DirectorGroupReferenceToVideo",
            "inputs": inputs,
        }
        combine_inputs[f"groups.group_{index}"] = [node_id, 0]

    graph["40"] = {
        "class_type": "MiniMaxH3DirectorGroupsCombine",
        "inputs": combine_inputs,
    }
    graph["50"] = {
        "class_type": "MiniMaxH3Director",
        "inputs": {
            "model": ["1", 0],
            "video_vae": ["3", 0],
            "audio_vae": ["4", 0],
            "clip": ["2", 0],
            "r2v_groups": ["40", 0],
            "task_type": "r2v — 参考主体生视频(Reference to Video)",
            "global_prompt": "",
            "bd_grp_sample": "采样设置",
            "cfg": 1.0,
            "seed": args.seed,
            "frame_rate": 24.0,
            "width": 864,
            "height": 480,
            "ref_max_size": 864,
            "total_frames": total_frames,
            "timeline_data": "",
            "bd_grp_advanced": "高级采样 Advanced",
            "steps": 25,
            "sampler": "res_multistep",
            "scheduler": "simple",
            "shift_video": 12.0,
            "shift_audio": 3.0,
            "bd_grp_perf": "性能 Performance",
            "clear_vram_between_segments": True,
            "export_source_images": False,
        },
    }
    graph["60"] = {
        "class_type": "CreateVideo",
        "inputs": {"images": ["50", 0], "audio": ["50", 1], "fps": ["50", 2], "bit_depth": 8},
    }
    graph["61"] = {
        "class_type": "SaveVideo",
        "inputs": {
            "video": ["60", 0],
            "filename_prefix": args.filename_prefix,
            "format": "auto",
            "codec": "auto",
        },
    }
    return graph


def main() -> int:
    args = parse_args()
    manifest = json.loads(args.manifest.read_text(encoding="utf-8"))
    workflow = compile_workflow(manifest, args)
    shots = manifest["shots"][: args.limit or None]
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(workflow, ensure_ascii=False, indent=2), encoding="utf-8")
    print(
        json.dumps(
            {
                "output": str(args.output),
                "shots": len(shots),
                "total_frames": sum(shot["frames"] for shot in shots),
                "duration_seconds": sum(shot["duration_seconds"] for shot in shots),
                "nodes": len(workflow),
            },
            ensure_ascii=False,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
