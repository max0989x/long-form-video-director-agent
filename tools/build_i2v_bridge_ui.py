#!/usr/bin/env python3
"""Render one FL2V first/last-frame bridge as an inspectable ComfyUI canvas."""

from __future__ import annotations

import argparse
import copy
import json
from collections import defaultdict
from pathlib import Path


def args() -> argparse.Namespace:
    p = argparse.ArgumentParser()
    p.add_argument("sample", type=Path)
    p.add_argument("api", type=Path)
    p.add_argument("output", type=Path)
    p.add_argument("--shot-id", default="S02A")
    return p.parse_args()


def main() -> int:
    a = args()
    sample = json.loads(a.sample.read_text(encoding="utf-8"))
    api = json.loads(a.api.read_text(encoding="utf-8"))
    source = {node["id"]: node for node in sample["nodes"]}
    nodes = {i: copy.deepcopy(source[i]) for i in (1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 18, 19, 23, 32, 36)}

    first_id, last_id = 10, 11
    group_id = next(int(i) for i, n in api.items() if n["class_type"] == "MiniMaxH3DirectorGroupImageToVideo")
    director_id = next(int(i) for i, n in api.items() if n["class_type"] == "MiniMaxH3Director")
    save_id = next(int(i) for i, n in api.items() if n["class_type"] == "SaveVideo")
    first_file = api[str(first_id)]["inputs"]["image"]
    last_file = api[str(last_id)]["inputs"]["image"]

    nodes[18]["title"] = f"{a.shot_id}｜已验收上镜尾帧（像素级起点）"
    nodes[18]["widgets_values"] = [first_file, "image"]
    nodes[19]["title"] = f"{a.shot_id}｜导演批准目标尾帧（像素级终点）"
    nodes[19]["widgets_values"] = [last_file, "image"]
    nodes[23]["title"] = f"{a.shot_id}｜FL2V 关键物理转场"
    nodes[23]["widgets_values"] = [api[str(group_id)]["inputs"]["prompt"], api[str(group_id)]["inputs"]["duration_sec"]]
    nodes[32]["title"] = f"关键帧桥接｜{a.shot_id}"
    nodes[32]["inputs"] = [{"label": "group_0", "localized_name": "groups.group_0", "name": "groups.group_0", "shape": 7, "type": "MMX_DIR_GROUP", "link": None}]

    for ui_id, api_id in ((1, 1), (2, 2), (3, 3), (4, 4)):
        node = nodes[ui_id]
        values = api[str(api_id)]["inputs"]
        if ui_id == 1:
            node["widgets_values"] = [values["unet_name"], values["weight_dtype"]]
        elif ui_id == 2:
            node["widgets_values"] = [values["clip_name"], values["type"], values["device"]]
        else:
            node["widgets_values"] = [values["vae_name"]]

    d = api[str(director_id)]["inputs"]
    director = nodes[5]
    director["title"] = f"导演执行器｜{a.shot_id}｜首尾帧硬约束"
    w = director["widgets_values"]
    w[0], w[1], w[3], w[4], w[5] = d["task_type"], d["global_prompt"], d["cfg"], d["seed"], "fixed"
    w[6], w[7], w[8], w[9], w[10] = d["frame_rate"], d["width"], d["height"], d["ref_max_size"], d["total_frames"]
    timeline = {
        "version": 5,
        "editMode": "segment",
        "timelineMode": "fl2v",
        "totalFrames": d["total_frames"],
        "frameRate": d["frame_rate"],
        "width": d["width"],
        "height": d["height"],
        "refMaxSize": d["ref_max_size"],
        "global": {"taskType": d["task_type"], "prompt": d["global_prompt"], "refs": []},
        "segments": [{
            "id": a.shot_id,
            "start": 0,
            "length": d["total_frames"],
            "frameCount": d["total_frames"],
            "durationSec": api[str(group_id)]["inputs"]["duration_sec"],
            "prompt": api[str(group_id)]["inputs"]["prompt"],
            "negativePrompt": "",
            "isStartFrame": True,
            "isEndFrame": True,
            "genImage": {"imageFile": first_file, "width": 0, "height": 0},
            "endImage": {"imageFile": last_file, "width": 0, "height": 0},
        }],
        "shots": [{
            "id": a.shot_id,
            "durationSec": api[str(group_id)]["inputs"]["duration_sec"],
            "prompt": api[str(group_id)]["inputs"]["prompt"],
            "negativePrompt": "",
            "startImage": {"imageFile": first_file, "width": 0, "height": 0},
            "endImage": {"imageFile": last_file, "width": 0, "height": 0},
        }],
        "runSelectEnabled": False,
        "runSelection": [],
        "gen": {"defaultFrameCount": d["total_frames"]},
        "liveTaePreview": True,
        "durationSec": api[str(group_id)]["inputs"]["duration_sec"],
    }
    w[11] = json.dumps(timeline, ensure_ascii=False, separators=(",", ":"))
    w[13], w[14], w[15], w[16], w[17], w[19], w[20] = d["steps"], d["sampler"], d["scheduler"], d["shift_video"], d["shift_audio"], d["clear_vram_between_segments"], d["export_source_images"]
    nodes[7]["widgets_values"] = [api[str(save_id)]["inputs"]["filename_prefix"], "auto", "auto"]
    nodes[36]["title"] = "为什么必须用 FL2V"
    nodes[36]["widgets_values"] = ["## S02A 门槛跨越\n\nRef2V 和首帧 I2V 两次测试都停在门口。\n\n本分支把已验收的 S01 尾帧作为起点，把导演批准的室内落位画面作为终点，让 H3 只负责生成连续且物理合理的中间运动。\n\n这是导演层的关键帧 storyboard，不是把所有动作继续塞进 prompt。"]

    links = [
        [1, 1, 0, 5, 0, "MODEL"], [2, 2, 0, 5, 3, "CLIP"], [3, 3, 0, 5, 1, "VAE"], [4, 4, 0, 5, 2, "VAE"],
        [5, 5, 0, 6, 0, "IMAGE"], [6, 5, 1, 6, 1, "AUDIO"], [7, 5, 2, 6, 2, "FLOAT"], [8, 5, 5, 8, 0, "*"],
        [9, 6, 0, 7, 0, "VIDEO"], [10, 5, 2, 9, 0, "*"], [11, 5, 3, 10, 0, "*"],
        [30, 18, 0, 23, 0, "IMAGE"], [31, 19, 0, 23, 1, "IMAGE"], [48, 23, 0, 32, 0, "MMX_DIR_GROUP"], [51, 32, 0, 5, 4, "MMX_DIR_GROUP"],
    ]
    incoming = {(target, slot): lid for lid, _, _, target, slot, _ in links}
    outgoing: dict[tuple[int, int], list[int]] = defaultdict(list)
    for lid, origin, slot, _, _, _ in links:
        outgoing[(origin, slot)].append(lid)
    for node in nodes.values():
        for slot, item in enumerate(node.get("inputs", [])):
            item["link"] = incoming.get((node["id"], slot))
        for slot, item in enumerate(node.get("outputs", [])):
            item["links"] = outgoing.get((node["id"], slot)) or None

    positions = {1: [-500, -700], 2: [-60, -700], 3: [380, -700], 4: [760, -700], 18: [-1600, -80], 19: [-1600, 360], 23: [-1100, 120], 32: [-560, 180], 5: [-100, 60], 6: [1020, 60], 7: [1370, 60], 8: [1020, 300], 9: [1020, 500], 10: [1260, 500], 36: [-1600, 760]}
    for node_id, pos in positions.items():
        nodes[node_id]["pos"] = pos

    canvas = copy.deepcopy(sample)
    canvas["nodes"] = [nodes[i] for i in sorted(nodes)]
    for order, node in enumerate(canvas["nodes"]):
        node["order"] = order
    canvas["links"], canvas["last_node_id"], canvas["last_link_id"], canvas["groups"] = links, max(nodes), max(l[0] for l in links), []
    a.output.parent.mkdir(parents=True, exist_ok=True)
    a.output.write_text(json.dumps(canvas, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({"output": str(a.output), "nodes": len(nodes), "links": len(links), "shot": a.shot_id}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
