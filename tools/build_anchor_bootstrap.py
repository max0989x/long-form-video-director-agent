#!/usr/bin/env python3
"""Compile portrait H3 T2V look-dev jobs from a story and asset registry."""

from __future__ import annotations

import argparse
import json
from pathlib import Path


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("story", type=Path)
    parser.add_argument("registry", type=Path)
    parser.add_argument("output_dir", type=Path)
    parser.add_argument("--seed", type=int, default=2026090100)
    return parser.parse_args()


def graph(style: str, prompt: str, prefix: str, seed: int, portrait: bool) -> dict:
    width, height = ((352, 640) if portrait else (640, 352))
    return {
        "1": {"class_type": "UNETLoader", "inputs": {"unet_name": "minimax_h3_fl2va_pruned_int8_convrot.safetensors", "weight_dtype": "default"}},
        "2": {"class_type": "CLIPLoader", "inputs": {"clip_name": "qwen3vl_32b_minimax_h3_nvfp4_awq.safetensors", "type": "minimax", "device": "default"}},
        "3": {"class_type": "VAELoader", "inputs": {"vae_name": "minimax_h3_video_vae_fp16.safetensors"}},
        "4": {"class_type": "VAELoader", "inputs": {"vae_name": "minimax_h3_audio_vae_fp32.safetensors"}},
        "5": {"class_type": "MiniMaxH3Director", "inputs": {
            "model": ["1", 0], "video_vae": ["3", 0], "audio_vae": ["4", 0], "clip": ["2", 0],
            "task_type": "t2v — 文生视频(Text to Video)", "global_prompt": f"{style}. {prompt}",
            "bd_grp_sample": "采样设置", "cfg": 1.0, "seed": seed, "frame_rate": 24.0,
            "width": width, "height": height, "ref_max_size": max(width, height), "total_frames": 60,
            "timeline_data": "", "bd_grp_advanced": "高级采样 Advanced", "steps": 16,
            "sampler": "res_multistep", "scheduler": "simple", "shift_video": 12.0, "shift_audio": 3.0,
            "bd_grp_perf": "性能 Performance", "clear_vram_between_segments": False,
            "export_source_images": False,
        }},
        "6": {"class_type": "CreateVideo", "inputs": {"images": ["5", 0], "audio": ["5", 1], "fps": ["5", 2], "bit_depth": 8}},
        "7": {"class_type": "SaveVideo", "inputs": {"video": ["6", 0], "filename_prefix": f"video/bootstrap/{prefix}", "format": "auto", "codec": "auto"}},
    }


def main() -> int:
    args = parse_args()
    story = json.loads(args.story.read_text(encoding="utf-8"))
    registry = json.loads(args.registry.read_text(encoding="utf-8"))["assets"]
    args.output_dir.mkdir(parents=True, exist_ok=True)
    index = {}
    for offset, (asset_id, asset) in enumerate(registry.items()):
        prefix = Path(asset["file"]).stem
        path = args.output_dir / f"{prefix}.json"
        payload = graph(
            story["style_prompt"], asset["lookdev_prompt"], prefix,
            args.seed + offset, story.get("orientation") == "portrait",
        )
        path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        index[asset_id] = {"workflow": str(path), "anchor_file": asset["file"], "extract_frame": 36}
    (args.output_dir / "index.json").write_text(json.dumps(index, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"project": story["project_id"], "workflows": len(index), "output": str(args.output_dir)}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
