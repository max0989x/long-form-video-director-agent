#!/usr/bin/env python3
"""Build a hard-start-frame H3 FL2VA bridge shot from an accepted prior take."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from prompt_compiler_v2 import STYLE, compile_prompt


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser()
    p.add_argument("manifest", type=Path)
    p.add_argument("registry", type=Path)
    p.add_argument("shot_id")
    p.add_argument("first_frame")
    p.add_argument("output", type=Path)
    p.add_argument("--seed", type=int, default=2026083100)
    p.add_argument("--filename-prefix", default="video/H3D_I2V_BRIDGE")
    p.add_argument("--last-frame", default="", help="Optional approved target keyframe for a hard FL2V end lock.")
    return p.parse_args()


def main() -> int:
    a = parse_args()
    manifest = json.loads(a.manifest.read_text(encoding="utf-8"))
    registry = json.loads(a.registry.read_text(encoding="utf-8"))
    shot = next((s for s in manifest["shots"] if s["shot_id"] == a.shot_id), None)
    if not shot:
        raise SystemExit(f"unknown shot_id: {a.shot_id}")
    bridge_shot = dict(shot)
    bridge_shot["references"] = []
    prompt, _ = compile_prompt(bridge_shot, registry)
    group_inputs = {"prompt": prompt, "duration_sec": shot["duration_seconds"], "first_frame": ["10", 0]}
    graph = {
        "1": {"class_type": "UNETLoader", "inputs": {"unet_name": "minimax_h3_fl2va_pruned_int8_convrot.safetensors", "weight_dtype": "default"}},
        "2": {"class_type": "CLIPLoader", "inputs": {"clip_name": "qwen3vl_32b_minimax_h3_nvfp4_awq.safetensors", "type": "minimax", "device": "default"}},
        "3": {"class_type": "VAELoader", "inputs": {"vae_name": "minimax_h3_video_vae_fp16.safetensors"}},
        "4": {"class_type": "VAELoader", "inputs": {"vae_name": "minimax_h3_audio_vae_fp32.safetensors"}},
        "10": {"class_type": "LoadImage", "inputs": {"image": a.first_frame}},
        "20": {"class_type": "MiniMaxH3DirectorGroupImageToVideo", "inputs": group_inputs},
        "40": {"class_type": "MiniMaxH3DirectorGroupsCombine", "inputs": {"groups.group_0": ["20", 0]}},
        "50": {"class_type": "MiniMaxH3Director", "inputs": {
            "model": ["1", 0], "video_vae": ["3", 0], "audio_vae": ["4", 0], "clip": ["2", 0],
            "i2v_groups": ["40", 0], "task_type": "fl2v — 首尾帧生视频(First-Last Frame)",
            "global_prompt": STYLE + "; begin from the supplied first frame exactly; no visible text, subtitles, logos or watermarks",
            "bd_grp_sample": "采样设置", "cfg": 1.0, "seed": a.seed, "frame_rate": 24.0,
            "width": 864, "height": 480, "ref_max_size": 864, "total_frames": shot["frames"], "timeline_data": "",
            "bd_grp_advanced": "高级采样 Advanced", "steps": 25, "sampler": "res_multistep", "scheduler": "simple",
            "shift_video": 12.0, "shift_audio": 3.0, "bd_grp_perf": "性能 Performance",
            "clear_vram_between_segments": True, "export_source_images": False
        }},
        "60": {"class_type": "CreateVideo", "inputs": {"images": ["50", 0], "audio": ["50", 1], "fps": ["50", 2], "bit_depth": 8}},
        "61": {"class_type": "SaveVideo", "inputs": {"video": ["60", 0], "filename_prefix": a.filename_prefix, "format": "auto", "codec": "auto"}}
    }
    if a.last_frame:
        graph["11"] = {"class_type": "LoadImage", "inputs": {"image": a.last_frame}}
        group_inputs["last_frame"] = ["11", 0]
    a.output.parent.mkdir(parents=True, exist_ok=True)
    a.output.write_text(json.dumps(graph, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({"output": str(a.output), "shot": a.shot_id, "frames": shot["frames"], "prompt_words": len(prompt.split()), "end_locked": bool(a.last_frame)}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
