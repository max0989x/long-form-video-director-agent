#!/usr/bin/env python3
"""Create short H3 T2V look-dev jobs used to bootstrap cartoon Ref2V anchors."""

from __future__ import annotations

import json
from pathlib import Path


STYLE = (
    "Premium original cinematic 3D animated short, handcrafted miniature-world feeling, "
    "soft rounded appealing shapes, painted wood and paper textures, physically plausible "
    "cartoon motion, warm coral sunset shifting toward indigo, unified rust-orange navy "
    "mustard teal and brass palette, expressive clean silhouettes, no visible text, no "
    "subtitles, no logos, no watermark, no photorealism, no style change. "
)

ASSETS = {
    "cartoon_pip_anchor": (
        "One and only one small young red-panda mail courier Pip stands centered in a calm "
        "three-quarter full-body pose on a plain warm-gray studio floor. Rust-orange fur, cream "
        "muzzle and cheeks, dark brown legs and ringed tail, amber eyes, mustard scarf, navy "
        "cross-body satchel with brass crescent clasp, teal courier cap. He breathes gently, "
        "blinks once and keeps both four-finger paws visible. Locked 70mm camera, no cut, no turn."
    ),
    "cartoon_tick_anchor": (
        "One and only one tiny round clockwork bluebird Tick hovers centered against a plain warm-"
        "gray studio backdrop. Enamel-blue body, cream face plate, brass beak and wing hinges, one "
        "short winding key, cyan glass eyes. Wings move minimally and the body does not redesign. "
        "Locked 85mm full-body product-like camera, no cut, no extra bird."
    ),
    "cartoon_post_square_anchor": (
        "An empty handcrafted floating-town post square at sunset: rounded painted-wood houses on "
        "small cloud islands, tiny red post office with circular door at frame-left, brass postbox "
        "and wind chimes near the steps, one rope bridge leading toward the market at background-"
        "right. Slow five-percent 28mm push-in, no characters, no readable signs, fixed geography."
    ),
    "cartoon_market_bridge_anchor": (
        "An empty whimsical wind market with striped canvas awnings, one round fruit cart, paper "
        "pinwheels, and a lane narrowing into one wooden rope bridge between cloud islands. Warm "
        "sunset from frame-right. Locked 28mm wide, only pinwheels move gently, no characters, no "
        "crowds, no readable signs, fixed geography."
    ),
    "cartoon_rooftops_tower_anchor": (
        "Empty layered painted-wood rooftops rising lower-left to upper-right toward one huge round "
        "brass clock face. One broad minute hand is reachable from the roof ridge; a small external "
        "crank landing and folded spiral stair panels sit on the tower wall. Slow 32mm upward tilt, "
        "no characters, no clock numbers or readable text, fixed architecture."
    ),
    "cartoon_tower_top_anchor": (
        "An empty tiny circular clock-tower platform above clouds with a crescent-shaped brass sky "
        "mailbox on a short pedestal, one side lever, simple railing, distant floating town below "
        "and open sky toward the first crescent moon. Locked 35mm wide, gentle cloud motion only, "
        "no characters, no readable text, fixed geography."
    ),
}


def graph(prompt: str, prefix: str, seed: int) -> dict:
    return {
        "1": {"class_type": "UNETLoader", "inputs": {"unet_name": "minimax_h3_fl2va_pruned_int8_convrot.safetensors", "weight_dtype": "default"}},
        "2": {"class_type": "CLIPLoader", "inputs": {"clip_name": "qwen3vl_32b_minimax_h3_nvfp4_awq.safetensors", "type": "minimax", "device": "default"}},
        "3": {"class_type": "VAELoader", "inputs": {"vae_name": "minimax_h3_video_vae_fp16.safetensors"}},
        "4": {"class_type": "VAELoader", "inputs": {"vae_name": "minimax_h3_audio_vae_fp32.safetensors"}},
        "5": {"class_type": "MiniMaxH3Director", "inputs": {
            "model": ["1", 0], "video_vae": ["3", 0], "audio_vae": ["4", 0], "clip": ["2", 0],
            "task_type": "t2v — 文生视频(Text to Video)", "global_prompt": STYLE + prompt,
            "bd_grp_sample": "采样设置", "cfg": 1.0, "seed": seed, "frame_rate": 24.0,
            "width": 640, "height": 352, "ref_max_size": 640, "total_frames": 60, "timeline_data": "",
            "bd_grp_advanced": "高级采样 Advanced", "steps": 16, "sampler": "res_multistep",
            "scheduler": "simple", "shift_video": 12.0, "shift_audio": 3.0,
            "bd_grp_perf": "性能 Performance", "clear_vram_between_segments": False,
            "export_source_images": False,
        }},
        "6": {"class_type": "CreateVideo", "inputs": {"images": ["5", 0], "audio": ["5", 1], "fps": ["5", 2], "bit_depth": 8}},
        "7": {"class_type": "SaveVideo", "inputs": {"video": ["6", 0], "filename_prefix": f"video/cartoon_bootstrap/{prefix}", "format": "auto", "codec": "auto"}},
    }


def main() -> int:
    output = Path("production/cartoon/bootstrap")
    output.mkdir(parents=True, exist_ok=True)
    index = {}
    for i, (name, prompt) in enumerate(ASSETS.items()):
        path = output / f"{name}.json"
        path.write_text(json.dumps(graph(prompt, name, 2026083200 + i), ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        index[name] = {"workflow": str(path), "anchor_file": f"{name}.png", "extract_frame": 36}
    (output / "index.json").write_text(json.dumps(index, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"workflows": len(index), "output": str(output)}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
