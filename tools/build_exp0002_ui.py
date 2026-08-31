#!/usr/bin/env python3
"""Create a loadable ComfyUI canvas for EXP-0002 from the upstream example."""

from __future__ import annotations

import argparse
import json
from pathlib import Path


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("sample", type=Path)
    parser.add_argument("api_workflow", type=Path)
    parser.add_argument("output", type=Path)
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    canvas = json.loads(args.sample.read_text(encoding="utf-8"))
    api = json.loads(args.api_workflow.read_text(encoding="utf-8"))
    prompt = api["5"]["inputs"]["global_prompt"]

    nodes = {node["type"]: node for node in canvas["nodes"] if node["type"] not in {"VAELoader", "PreviewAny"}}
    vaes = [node for node in canvas["nodes"] if node["type"] == "VAELoader"]
    director = nodes["MiniMaxH3Director"]
    widgets = director["widgets_values"]
    widgets[0] = "t2v — 文生视频(Text to Video)"
    widgets[1] = prompt
    widgets[3] = 1.0
    widgets[4] = 2026083001
    widgets[5] = "fixed"
    widgets[6] = 24.0
    widgets[7] = 864
    widgets[8] = 480
    widgets[9] = 864
    widgets[10] = 124
    timeline = json.loads(widgets[11]) if widgets[11] else {}
    timeline.update({"totalFrames": 124, "frameRate": 24.0, "width": 864, "height": 480, "refMaxSize": 864})
    timeline.setdefault("global", {})
    timeline["global"].update({"taskType": widgets[0], "prompt": prompt})
    segments = timeline.setdefault("segments", [{"id": "s0"}])
    if not segments:
        segments.append({"id": "s0"})
    segments[0].update({"start": 0, "length": 124, "frameCount": 124, "durationSec": 5.0, "prompt": ""})
    widgets[11] = json.dumps(timeline, ensure_ascii=False, separators=(",", ":"))
    widgets[13] = 25
    widgets[14] = "res_multistep"
    widgets[15] = "simple"
    widgets[16] = 12.0
    widgets[17] = 3.0
    widgets[19] = True
    widgets[20] = False

    nodes["UNETLoader"]["widgets_values"] = ["minimax_h3_fl2va_pruned_int8_convrot.safetensors", "default"]
    nodes["CLIPLoader"]["widgets_values"] = ["qwen3vl_32b_minimax_h3_nvfp4_awq.safetensors", "minimax", "default"]
    vaes[0]["widgets_values"] = "minimax_h3_video_vae_fp16.safetensors"
    vaes[1]["widgets_values"] = "minimax_h3_audio_vae_fp32.safetensors"
    nodes["SaveVideo"]["widgets_values"] = ["video/EXP-0002_lookdev_t2v", "auto", "auto"]
    note = nodes.get("MarkdownNote")
    if note:
        note["widgets_values"] = (
            "## EXP-0002｜5 秒画质与空间一致性基线\n\n"
            "- 非 Turbo，固定 seed 2026083001\n"
            "- 864×480 / 24fps / 124 frames / 25 steps\n"
            "- 单镜头慢推：先检验物理、空间、材质与音频，再做角色连续性\n"
            "- 参考母图在 input：linxia_anchor_v1.png、photo_studio_master_v1.png、intruder_anchor_v1.png\n"
            "- 飞书：EXP-0002｜H3 5 秒画质与空间一致性基线"
        )

    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(canvas, ensure_ascii=False, indent=2), encoding="utf-8")
    print(args.output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
