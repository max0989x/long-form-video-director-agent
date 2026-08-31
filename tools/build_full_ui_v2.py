#!/usr/bin/env python3
"""Render the Ref2V side of a mixed production plan as a ComfyUI canvas."""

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
    p.add_argument("manifest", type=Path)
    p.add_argument("registry", type=Path)
    p.add_argument("output", type=Path)
    return p.parse_args()


def main() -> int:
    a = args()
    sample = json.loads(a.sample.read_text(encoding="utf-8"))
    api = json.loads(a.api.read_text(encoding="utf-8"))
    manifest = json.loads(a.manifest.read_text(encoding="utf-8"))
    registry = json.loads(a.registry.read_text(encoding="utf-8"))["assets"]
    fps_manifest = float(manifest.get("fps") or 24)
    project_id = manifest.get("project_id", "H3_DIRECTOR")
    project_title = manifest.get("title", "第十三张底片" if "NEGATIVE_13" in project_id else project_id)

    def shot_duration(shot: dict) -> float:
        return float(shot.get("duration_seconds") or int(shot["frames"]) / fps_manifest)
    source = {n["id"]: n for n in sample["nodes"]}

    def template_id(node_type: str) -> int:
        for node in sample["nodes"]:
            if node.get("type") == node_type:
                return int(node["id"])
        raise ValueError(f"sample canvas has no {node_type} template node")

    load_template_id = template_id("LoadImage")
    group_template_id = template_id("MiniMaxH3DirectorGroupReferenceToVideo")
    core_ids = (1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 32, 46)
    missing_core = [i for i in core_ids if i not in source]
    if missing_core:
        raise ValueError(f"sample canvas is missing core nodes: {missing_core}")
    nodes = {i: copy.deepcopy(source[i]) for i in core_ids}

    load_api_ids = sorted(int(i) for i, n in api.items() if n["class_type"] == "LoadImage")
    asset_by_file = {}
    for asset_id, asset in registry.items():
        asset_by_file[asset["file"]] = (asset_id, asset)
        if asset.get("render_file"):
            asset_by_file[asset["render_file"]] = (asset_id, asset)
    ui_load_by_api: dict[int, int] = {}
    for offset, api_id in enumerate(load_api_ids):
        ui_id = 200 + offset
        node = copy.deepcopy(source[load_template_id])
        node["id"] = ui_id
        filename = api[str(api_id)]["inputs"]["image"]
        asset_id, asset = asset_by_file[filename]
        node["title"] = f"锚图｜{asset_id}｜{asset.get('viewpoint', asset['type'])}"
        node["widgets_values"] = [filename, "image"]
        nodes[ui_id] = node
        ui_load_by_api[api_id] = ui_id

    group_api_ids = sorted(int(i) for i, n in api.items() if n["class_type"] == "MiniMaxH3DirectorGroupReferenceToVideo")
    shots = [
        shot for shot in manifest["shots"]
        if shot.get("generation_mode", "r2v") == "r2v"
        and not shot.get("production_status", "").startswith("blocked")
    ]
    if len(group_api_ids) != len(shots):
        raise ValueError(f"API has {len(group_api_ids)} R2V groups but manifest has {len(shots)} R2V shots")
    group_ui_ids: list[int] = []
    for index, (api_id, shot) in enumerate(zip(group_api_ids, shots)):
        ui_id = 300 + index
        node = copy.deepcopy(source[group_template_id])
        node["id"] = ui_id
        beat = shot.get("story_beat") or f"{shot.get('stage', 'SHOT')} / {shot.get('shot_role', 'atomic')}"
        node["title"] = f"{shot['shot_id']}｜{shot_duration(shot):.2f}s｜{beat}"
        node["widgets_values"] = [api[str(api_id)]["inputs"]["prompt"], api[str(api_id)]["inputs"]["duration_sec"]]
        nodes[ui_id] = node
        group_ui_ids.append(ui_id)

    combine = nodes[32]
    combine["title"] = "Ref2V 执行顺序｜" + " → ".join(s["shot_id"] for s in shots)
    combine["inputs"] = [{"label": f"group_{i}", "localized_name": f"groups.group_{i}", "name": f"groups.group_{i}", "shape": 7, "type": "MMX_DIR_GROUP", "link": None} for i in range(len(group_ui_ids))]

    links = [
        [1, 1, 0, 5, 0, "MODEL"], [2, 2, 0, 5, 3, "CLIP"], [3, 3, 0, 5, 1, "VAE"], [4, 4, 0, 5, 2, "VAE"],
        [5, 5, 0, 6, 0, "IMAGE"], [6, 5, 1, 6, 1, "AUDIO"], [7, 5, 2, 6, 2, "FLOAT"], [8, 5, 5, 8, 0, "*"],
        [9, 6, 0, 7, 0, "VIDEO"], [10, 5, 2, 9, 0, "*"], [11, 5, 3, 10, 0, "*"]
    ]
    next_link = 100
    for index, (api_id, ui_id) in enumerate(zip(group_api_ids, group_ui_ids)):
        links.append([next_link, ui_id, 0, 32, index, "MMX_DIR_GROUP"])
        next_link += 1
        ref_pairs = sorted((name, value) for name, value in api[str(api_id)]["inputs"].items() if name.startswith("ref_images.ref_image_"))
        for ref_slot, (_, value) in enumerate(ref_pairs):
            links.append([next_link, ui_load_by_api[int(value[0])], 0, ui_id, ref_slot, "IMAGE"])
            next_link += 1
    links.append([next_link, 32, 0, 5, 5, "MMX_DIR_GROUP"])

    incoming = {(target, slot): lid for lid, _, _, target, slot, _ in links}
    outgoing: dict[tuple[int, int], list[int]] = defaultdict(list)
    for lid, origin, slot, _, _, _ in links:
        outgoing[(origin, slot)].append(lid)
    for node in nodes.values():
        for slot, item in enumerate(node.get("inputs", [])):
            item["link"] = incoming.get((node["id"], slot))
        for slot, item in enumerate(node.get("outputs", [])):
            item["links"] = outgoing.get((node["id"], slot)) or None

    nodes[1]["title"] = "MiniMax H3 Ref2VA INT8"
    nodes[1]["widgets_values"] = [api["1"]["inputs"]["unet_name"], "default"]
    nodes[2]["widgets_values"] = [api["2"]["inputs"]["clip_name"], "minimax", "default"]
    nodes[3]["widgets_values"] = [api["3"]["inputs"]["vae_name"]]
    nodes[4]["widgets_values"] = [api["4"]["inputs"]["vae_name"]]
    director = nodes[5]
    profile_label = "最终档" if int(api["70"]["inputs"]["steps"]) >= 25 else "语义预演档"
    director["title"] = f"导演执行器｜《{project_title}》｜{profile_label}｜{len(shots)} 镜 / {float(manifest.get('total_duration_seconds', 60)):.0f} 秒"
    w = director["widgets_values"]
    d = api["70"]["inputs"]
    w[0], w[1], w[3], w[4], w[5] = d["task_type"], d["global_prompt"], d["cfg"], d["seed"], "fixed"
    w[6], w[7], w[8], w[9], w[10] = d["frame_rate"], d["width"], d["height"], d["ref_max_size"], d["total_frames"]
    start, segments = 0, []
    for shot, api_id in zip(shots, group_api_ids):
        segments.append({"id": shot["shot_id"], "start": start, "length": shot["frames"], "frameCount": shot["frames"], "durationSec": shot_duration(shot), "prompt": api[str(api_id)]["inputs"]["prompt"]})
        start += shot["frames"]
    timeline = {"version": 5, "editMode": "segment", "timelineMode": "prompt_batch", "totalFrames": start, "frameRate": fps_manifest, "width": d["width"], "height": d["height"], "refMaxSize": d["ref_max_size"], "global": {"taskType": w[0], "prompt": w[1], "refs": []}, "segments": segments, "gen": {"defaultFrameCount": 48}, "runSelectEnabled": False, "liveTaePreview": False}
    w[11], w[13], w[14], w[15], w[16], w[17], w[19], w[20] = json.dumps(timeline, ensure_ascii=False, separators=(",", ":")), d["steps"], d["sampler"], d["scheduler"], d["shift_video"], d["shift_audio"], d["clear_vram_between_segments"], False
    nodes[7]["widgets_values"] = [api["81"]["inputs"]["filename_prefix"], "auto", "auto"]
    ref_frames = sum(shot["frames"] for shot in shots)
    bridge_ids = [shot["shot_id"] for shot in manifest["shots"] if shot.get("generation_mode", "r2v") == "fl2v_keyframe_bridge"]
    blocked_ids = [shot["shot_id"] for shot in manifest["shots"] if shot.get("production_status", "").startswith("blocked")]
    nodes[46]["title"] = "v5 状态机导演台｜剧情、连续性、剪辑与声音桥"
    nodes[46]["widgets_values"] = [f"## 《{project_title}》v5 / {profile_label}\n\n- 目标不是拼接长片：本画布是 {len(shots)} 个原子镜头、{ref_frames} 帧、{ref_frames / fps_manifest:.1f} 秒的三幕微型悬疑片\n- 当前参数：{d['width']}×{d['height']} / {d['steps']} steps / H3 模型常驻 / 逐步 TAE 预览关闭\n- 送入 GPU 前，编译器逐镜校验人物位置、左右手、电话、底片、雨伞、门、灯光和角色知识状态；状态不吻合即阻断\n- 每镜 Prompt 合同包含 Reference / Start State / Atomic Action / Camera-Axis / Transition / Sound Bridge / End State / Pass-Fail\n- 剪辑语法覆盖硬切、动作匹配、视线切、前景遮挡、黑场和声画桥；五个空间阶段维持统一入口、柜台、暗房与侧巷地理关系\n- 语义预演档只用于淘汰人物、场景、轴线和动作错误；最终档保持 25 steps\n- 质量阻断镜头：{'、'.join(blocked_ids) if blocked_ids else '无'}；任何失败镜头单独返工，不允许污染整片\n- 角色锚图区分 identity / lighting / pose；场景锚图锁定 exterior / lit interior / dark interior / rear exit / side alley\n- 模型常驻策略已在 5090 32GB 实测，无 OOM；同条件四镜头耗时降低 30.9%"]

    pos = {1: [-500, -800], 2: [-80, -800], 3: [340, -800], 4: [720, -800], 32: [100, 560], 5: [560, 420], 6: [1660, 420], 7: [2010, 420], 8: [1660, 630], 9: [1660, 880], 10: [1900, 880], 46: [-2450, 1260]}
    for i, ui_id in enumerate(ui_load_by_api.values()):
        pos[ui_id] = [-2450 + (i % 2) * 520, -700 + (i // 2) * 410]
    for i, ui_id in enumerate(group_ui_ids):
        pos[ui_id] = [-1400 + (i % 2) * 590, -620 + (i // 2) * 310]
    for node_id, p in pos.items():
        nodes[node_id]["pos"] = p

    canvas = copy.deepcopy(sample)
    canvas["nodes"] = [nodes[i] for i in sorted(nodes)]
    for order, node in enumerate(canvas["nodes"]):
        node["order"] = order
    canvas["links"], canvas["last_node_id"], canvas["last_link_id"], canvas["groups"] = links, max(nodes), max(l[0] for l in links), []
    a.output.parent.mkdir(parents=True, exist_ok=True)
    a.output.write_text(json.dumps(canvas, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({"output": str(a.output), "nodes": len(nodes), "links": len(links), "shots": len(group_ui_ids)}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
