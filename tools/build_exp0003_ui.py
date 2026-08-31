#!/usr/bin/env python3
"""Build a clean, loadable ComfyUI canvas for the EXP-0003 two-shot R2V test."""

from __future__ import annotations

import argparse
import json
from collections import defaultdict
from pathlib import Path


KEEP_NODE_IDS = {1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 18, 19, 32, 37, 38, 46}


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
    nodes = {node["id"]: node for node in canvas["nodes"] if node["id"] in KEEP_NODE_IDS}

    links = [
        [1, 1, 0, 5, 0, "MODEL"],
        [2, 2, 0, 5, 3, "CLIP"],
        [3, 3, 0, 5, 1, "VAE"],
        [4, 4, 0, 5, 2, "VAE"],
        [5, 5, 0, 6, 0, "IMAGE"],
        [6, 5, 1, 6, 1, "AUDIO"],
        [7, 5, 2, 6, 2, "FLOAT"],
        [8, 5, 5, 8, 0, "*"],
        [9, 6, 0, 7, 0, "VIDEO"],
        [10, 5, 2, 9, 0, "*"],
        [11, 5, 3, 10, 0, "*"],
        [64, 38, 0, 32, 0, "MMX_DIR_GROUP"],
        [65, 32, 0, 5, 5, "MMX_DIR_GROUP"],
        [66, 18, 0, 38, 0, "IMAGE"],
        [67, 18, 0, 37, 0, "IMAGE"],
        [68, 19, 0, 37, 1, "IMAGE"],
        [69, 37, 0, 32, 1, "MMX_DIR_GROUP"],
    ]

    incoming = {(target, target_slot): link_id for link_id, _, _, target, target_slot, _ in links}
    outgoing: dict[tuple[int, int], list[int]] = defaultdict(list)
    for link_id, origin, origin_slot, _, _, _ in links:
        outgoing[(origin, origin_slot)].append(link_id)

    for node in nodes.values():
        for slot, item in enumerate(node.get("inputs", [])):
            item["link"] = incoming.get((node["id"], slot))
        for slot, item in enumerate(node.get("outputs", [])):
            item["links"] = outgoing.get((node["id"], slot)) or None

    nodes[1]["title"] = "MiniMax H3 Ref2VA INT8"
    nodes[1]["widgets_values"] = ["minimax_h3_ref2va_pruned_int8_convrot.safetensors", "default"]
    nodes[1].setdefault("properties", {})["models"] = [
        {"name": "minimax_h3_ref2va_pruned_int8_convrot.safetensors", "directory": "diffusion_models"}
    ]
    nodes[2]["widgets_values"] = ["qwen3vl_32b_minimax_h3_nvfp4_awq.safetensors", "minimax", "default"]
    nodes[3]["widgets_values"] = ["minimax_h3_video_vae_fp16.safetensors"]
    nodes[4]["widgets_values"] = ["minimax_h3_audio_vae_fp32.safetensors"]

    nodes[18]["title"] = "角色母图｜林夏"
    nodes[18]["widgets_values"] = ["linxia_anchor_v1.png", "image"]
    nodes[19]["title"] = "场景母图｜废弃照相馆"
    nodes[19]["widgets_values"] = ["photo_studio_master_v1.png", "image"]

    nodes[38]["title"] = "S01｜雨中接近（角色参考）"
    nodes[38]["widgets_values"] = [api["20"]["inputs"]["prompt"], api["20"]["inputs"]["duration_sec"]]
    nodes[37]["title"] = "S02｜进入室内（角色＋场景参考）"
    nodes[37]["widgets_values"] = [api["21"]["inputs"]["prompt"], api["21"]["inputs"]["duration_sec"]]
    nodes[32]["title"] = "镜头顺序｜S01 → S02"

    director = nodes[5]
    widgets = director["widgets_values"]
    widgets[0] = "r2v — 参考主体生视频(Reference to Video)"
    widgets[1] = ""
    widgets[3] = 1.0
    widgets[4] = 2026083100
    widgets[5] = "fixed"
    widgets[6] = 24.0
    widgets[7] = 864
    widgets[8] = 480
    widgets[9] = 864
    widgets[10] = 265
    timeline = {
        "version": 5,
        "editMode": "segment",
        "timelineMode": "prompt_batch",
        "totalFrames": 265,
        "frameRate": 24.0,
        "width": 864,
        "height": 480,
        "refMaxSize": 864,
        "global": {"taskType": widgets[0], "prompt": "", "refs": []},
        "segments": [
            {"id": "S01", "start": 0, "length": 124, "frameCount": 124, "durationSec": 5.167, "prompt": api["20"]["inputs"]["prompt"]},
            {"id": "S02", "start": 124, "length": 141, "frameCount": 141, "durationSec": 5.875, "prompt": api["21"]["inputs"]["prompt"]},
        ],
        "gen": {"defaultFrameCount": 124},
        "runSelectEnabled": False,
        "liveTaePreview": True,
    }
    widgets[11] = json.dumps(timeline, ensure_ascii=False, separators=(",", ":"))
    widgets[13] = 25
    widgets[14] = "res_multistep"
    widgets[15] = "simple"
    widgets[16] = 12.0
    widgets[17] = 3.0
    widgets[19] = True
    widgets[20] = False
    director["title"] = "导演执行器｜两镜头 Ref2VA"

    nodes[7]["widgets_values"] = ["video/EXP-0003_two_shot_r2v", "auto", "auto"]
    nodes[46]["title"] = "EXP-0003 说明"
    nodes[46]["widgets_values"] = [
        "## EXP-0003｜双镜头角色与场景一致性\n\n"
        "- S01：林夏雨中走到门口，仅绑定角色母图\n"
        "- S02：同一林夏进门收伞，绑定角色＋场景母图\n"
        "- Director Groups Combine 明确镜头顺序\n"
        "- 固定 864×480 / 24fps / 265 frames / 25 steps / seed 2026083100\n"
        "- 输出后逐镜抽帧检查脸、发型、服装、屏幕方向、门和伞"
    ]

    positions = {
        18: [-1750, -350], 19: [-1750, 80], 38: [-1250, -350], 37: [-1250, 80],
        32: [-740, -20], 1: [-720, -620], 2: [-300, -620], 3: [120, -620], 4: [500, -620],
        5: [-340, 220], 6: [800, 220], 7: [1160, 220], 8: [800, 430], 9: [800, 680],
        10: [1040, 680], 46: [-1750, 480],
    }
    for node_id, pos in positions.items():
        nodes[node_id]["pos"] = pos

    canvas["nodes"] = [nodes[node_id] for node_id in sorted(nodes)]
    for order, node in enumerate(canvas["nodes"]):
        node["order"] = order
    canvas["links"] = links
    canvas["last_node_id"] = max(nodes)
    canvas["last_link_id"] = max(link[0] for link in links)
    canvas["groups"] = []

    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(canvas, ensure_ascii=False, indent=2), encoding="utf-8")
    print(args.output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
