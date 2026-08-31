#!/usr/bin/env python3
"""Build one two-reference H3 Ref2V character-pair anchor workflow."""

from __future__ import annotations

import argparse
import json
from pathlib import Path


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("story", type=Path)
    parser.add_argument("registry", type=Path)
    parser.add_argument("duo_asset_id")
    parser.add_argument("first_asset_id")
    parser.add_argument("second_asset_id")
    parser.add_argument("output", type=Path)
    parser.add_argument("--seed", type=int, default=2026090200)
    parser.add_argument("--raw-reference-orientation", action="store_true")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    story = json.loads(args.story.read_text(encoding="utf-8"))
    assets = json.loads(args.registry.read_text(encoding="utf-8"))["assets"]
    duo, first, second = (assets[key] for key in (
        args.duo_asset_id, args.first_asset_id, args.second_asset_id
    ))
    orientation = (
        "The 640x352 raw tensor will be rotated 90 degrees clockwise into an exact 352x640 portrait. "
        "Stage the upright portrait 90 degrees counter-clockwise in raw space: heads toward the raw left edge, "
        "feet toward the raw right edge. Fill the final portrait edge-to-edge; no black bars, letterbox or matte."
    )
    prompt = (
        f"<Picture 1> strictly locks {first['canonical_prompt']}.\n"
        f"<Picture 2> strictly locks {second['canonical_prompt']}.\n\n"
        f"Create exactly one pair-anchor shot containing only those two referenced subjects. {duo['lookdev_prompt']}. "
        "Preserve each reference face, hairstyle, wardrobe, body scale, palette and material. "
        "No third person, no duplicate, no crowd, no bystander, no extra animal, no background face. "
        "No text, labels, signs, symbols, subtitles, logos or watermark. " + orientation
    )
    def reference_file(asset: dict) -> str:
        path = Path(asset["file"])
        return f"{path.stem}_rawref{path.suffix}" if args.raw_reference_orientation else asset["file"]

    if args.raw_reference_orientation:
        prompt += (
            " Both input references are intentionally rotated 90 degrees counter-clockwise into raw-tensor "
            "orientation. Keep that raw orientation; do not turn them upright inside the 640x352 tensor."
        )

    workflow = {
        "1": {"class_type": "UNETLoader", "inputs": {"unet_name": "minimax_h3_ref2va_pruned_int8_convrot.safetensors", "weight_dtype": "default"}},
        "2": {"class_type": "CLIPLoader", "inputs": {"clip_name": "qwen3vl_32b_minimax_h3_nvfp4_awq.safetensors", "type": "minimax", "device": "default"}},
        "3": {"class_type": "VAELoader", "inputs": {"vae_name": "minimax_h3_video_vae_fp16.safetensors"}},
        "4": {"class_type": "VAELoader", "inputs": {"vae_name": "minimax_h3_audio_vae_fp32.safetensors"}},
        "5": {"class_type": "LoadImage", "inputs": {"image": reference_file(first)}},
        "6": {"class_type": "LoadImage", "inputs": {"image": reference_file(second)}},
        "7": {"class_type": "MiniMaxH3DirectorGroupReferenceToVideo", "inputs": {
            "prompt": prompt, "duration_sec": 2.5,
            "ref_images.ref_image_0": ["5", 0], "ref_images.ref_image_1": ["6", 0],
        }},
        "8": {"class_type": "MiniMaxH3DirectorGroupsCombine", "inputs": {"groups.group_0": ["7", 0]}},
        "9": {"class_type": "MiniMaxH3Director", "inputs": {
            "model": ["1", 0], "video_vae": ["3", 0], "audio_vae": ["4", 0], "clip": ["2", 0],
            "r2v_groups": ["8", 0], "task_type": "r2v — 参考主体生视频(Reference to Video)",
            "global_prompt": story.get("anchor_style_prompt", story["style_prompt"]),
            "bd_grp_sample": "采样设置", "cfg": 1.0, "seed": args.seed, "frame_rate": 24.0,
            "width": 640, "height": 352, "ref_max_size": 640, "total_frames": 60,
            "timeline_data": "", "bd_grp_advanced": "高级采样 Advanced", "steps": 16,
            "sampler": "res_multistep", "scheduler": "simple", "shift_video": 12.0, "shift_audio": 3.0,
            "bd_grp_perf": "性能 Performance", "clear_vram_between_segments": False,
            "export_source_images": False,
        }},
        "10": {"class_type": "CreateVideo", "inputs": {"images": ["9", 0], "audio": ["9", 1], "fps": ["9", 2], "bit_depth": 8}},
        "11": {"class_type": "SaveVideo", "inputs": {"video": ["10", 0], "filename_prefix": f"video/bootstrap/{Path(duo['file']).stem}_r2v", "format": "auto", "codec": "auto"}},
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(workflow, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"output": str(args.output), "duo": args.duo_asset_id}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
