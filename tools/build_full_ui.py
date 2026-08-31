#!/usr/bin/env python3
"""Build a loadable ComfyUI canvas that exposes all ten one-minute shot contracts."""

from __future__ import annotations

import argparse
import copy
import json
from collections import defaultdict
from pathlib import Path


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("sample", type=Path)
    parser.add_argument("api_workflow", type=Path)
    parser.add_argument("output", type=Path)
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    sample = json.loads(args.sample.read_text(encoding="utf-8"))
    api = json.loads(args.api_workflow.read_text(encoding="utf-8"))
    source = {node["id"]: node for node in sample["nodes"]}

    nodes: dict[int, dict] = {}
    for node_id in (1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 18, 19, 32, 46):
        nodes[node_id] = copy.deepcopy(source[node_id])
    nodes[20] = copy.deepcopy(source[18])
    nodes[20]["id"] = 20

    anchor_map = {"10": 18, "11": 19, "12": 20}
    anchor_data = {
        18: ("角色母图｜林夏", "linxia_anchor_v1.png"),
        19: ("场景母图｜废弃照相馆", "photo_studio_master_v1.png"),
        20: ("角色母图｜闯入者", "intruder_anchor_v1.png"),
    }
    for node_id, (title, filename) in anchor_data.items():
        nodes[node_id]["title"] = title
        nodes[node_id]["widgets_values"] = [filename, "image"]

    group_ids = list(range(100, 110))
    for index, (api_id, node_id) in enumerate(zip(range(20, 30), group_ids), start=1):
        group = copy.deepcopy(source[37])
        group["id"] = node_id
        group["title"] = f"S{index:02d}｜{api[str(api_id)]['inputs']['duration_sec']:.2f}s"
        group["widgets_values"] = [
            api[str(api_id)]["inputs"]["prompt"],
            api[str(api_id)]["inputs"]["duration_sec"],
        ]
        nodes[node_id] = group

    combine = nodes[32]
    combine["id"] = 32
    combine["title"] = "镜头顺序｜S01 → S10"
    combine["inputs"] = [
        {
            "label": f"group_{index}",
            "localized_name": f"groups.group_{index}",
            "name": f"groups.group_{index}",
            "shape": 7,
            "type": "MMX_DIR_GROUP",
            "link": None,
        }
        for index in range(10)
    ]

    links: list[list] = [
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
    ]
    next_link = 100
    for index, (api_id, group_id) in enumerate(zip(range(20, 30), group_ids)):
        links.append([next_link, group_id, 0, 32, index, "MMX_DIR_GROUP"])
        next_link += 1
        ref_inputs = [
            value[0]
            for name, value in api[str(api_id)]["inputs"].items()
            if name.startswith("ref_images.ref_image_")
        ]
        for ref_slot, api_anchor_id in enumerate(ref_inputs):
            links.append([next_link, anchor_map[str(api_anchor_id)], 0, group_id, ref_slot, "IMAGE"])
            next_link += 1
    links.append([next_link, 32, 0, 5, 5, "MMX_DIR_GROUP"])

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

    director = nodes[5]
    director["title"] = "导演执行器｜《别出声》一分钟"
    widgets = director["widgets_values"]
    widgets[0] = "r2v — 参考主体生视频(Reference to Video)"
    widgets[1] = ""
    widgets[3] = api["50"]["inputs"]["cfg"]
    widgets[4] = api["50"]["inputs"]["seed"]
    widgets[5] = "fixed"
    widgets[6] = api["50"]["inputs"]["frame_rate"]
    widgets[7] = api["50"]["inputs"]["width"]
    widgets[8] = api["50"]["inputs"]["height"]
    widgets[9] = api["50"]["inputs"]["ref_max_size"]
    widgets[10] = api["50"]["inputs"]["total_frames"]

    segments = []
    start = 0
    for index, api_id in enumerate(range(20, 30), start=1):
        duration = float(api[str(api_id)]["inputs"]["duration_sec"])
        frames = round(duration * 24)
        segments.append(
            {
                "id": f"S{index:02d}",
                "start": start,
                "length": frames,
                "frameCount": frames,
                "durationSec": duration,
                "prompt": api[str(api_id)]["inputs"]["prompt"],
            }
        )
        start += frames
    timeline = {
        "version": 5,
        "editMode": "segment",
        "timelineMode": "prompt_batch",
        "totalFrames": start,
        "frameRate": 24.0,
        "width": 864,
        "height": 480,
        "refMaxSize": 864,
        "global": {"taskType": widgets[0], "prompt": "", "refs": []},
        "segments": segments,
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

    nodes[7]["widgets_values"] = ["video/H3D_1min_r2v", "auto", "auto"]
    nodes[46]["title"] = "一分钟导演图说明"
    nodes[46]["widgets_values"] = [
        "## 《别出声》｜一分钟导演生产图\n\n"
        "- 10 个镜头，1427 帧，约 59.46 秒\n"
        "- 每镜头有独立故事节拍、摄影机、动作、声音和 continuity_in/out\n"
        "- 林夏、闯入者、照相馆三份母图按镜头显式绑定\n"
        "- 单镜失败只重做该 Group，不让随机重跑污染整片\n"
        "- 正式批量前先通过 EXP-0002 画质基线与 EXP-0003 双镜一致性"
    ]

    positions = {
        18: [-2200, -500], 19: [-2200, -80], 20: [-2200, 340], 46: [-2200, 780],
        1: [-600, -780], 2: [-180, -780], 3: [240, -780], 4: [620, -780],
        32: [-40, 380], 5: [380, 260], 6: [1500, 260], 7: [1850, 260],
        8: [1500, 470], 9: [1500, 720], 10: [1740, 720],
    }
    for index, group_id in enumerate(group_ids):
        column = index % 2
        row = index // 2
        positions[group_id] = [-1650 + column * 540, -520 + row * 300]
    for node_id, pos in positions.items():
        nodes[node_id]["pos"] = pos

    canvas = copy.deepcopy(sample)
    canvas["nodes"] = [nodes[node_id] for node_id in sorted(nodes)]
    for order, node in enumerate(canvas["nodes"]):
        node["order"] = order
    canvas["links"] = links
    canvas["last_node_id"] = max(nodes)
    canvas["last_link_id"] = max(link[0] for link in links)
    canvas["groups"] = []

    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(canvas, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"{args.output} nodes={len(canvas['nodes'])} links={len(links)} total_frames={start}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
