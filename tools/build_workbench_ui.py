#!/usr/bin/env python3
"""Build the explanatory, runnable ComfyUI canvas for the H3 Director workbench."""

from __future__ import annotations

import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "workflows" / "ui" / "H3D_END_TO_END_DIRECTOR_WORKBENCH.json"


def port(name, kind, link=None, widget=False):
    value = {"name": name, "localized_name": name, "type": kind, "link": link}
    if widget:
        value["widget"] = {"name": name}
    return value


def output(name, kind, links=None):
    return {"name": name, "localized_name": name, "type": kind, "links": links}


def node(node_id, node_type, title, pos, size, inputs, outputs, widgets):
    return {
        "id": node_id, "type": node_type, "pos": pos, "size": size, "flags": {},
        "order": node_id - 1, "mode": 0, "inputs": inputs, "outputs": outputs,
        "title": title, "properties": {"Node name for S&R": node_type}, "widgets_values": widgets,
    }


def main():
    links = [
        [1, 1, 0, 2, 0, "H3D_PROJECT"], [2, 1, 1, 2, 1, "STRING"],
        [3, 1, 2, 2, 2, "STRING"], [4, 1, 3, 2, 3, "STRING"],
        [5, 2, 0, 3, 0, "H3D_RUN"], [6, 3, 0, 4, 0, "H3D_RUN"],
        [7, 4, 0, 5, 0, "H3D_RUN"], [8, 5, 0, 6, 0, "H3D_RUN"],
        [9, 6, 0, 7, 0, "H3D_RUN"],
    ]
    nodes = [
        node(1, "H3DirectorProjectInput", "01｜剧本与项目输入", [-1700, -120], [430, 300],
             [port("preset", "COMBO", widget=True), port("profile", "COMBO", widget=True), port("seed", "INT", widget=True), port("target_seconds", "INT", widget=True), port("notes", "STRING", widget=True)],
             [output("project", "H3D_PROJECT", [1]), output("story_bible_json", "STRING", [2]), output("asset_registry_json", "STRING", [3]), output("shot_manifest_json", "STRING", [4])],
             ["project_portrait_upward_rain", "draft", 42, 60, "点击右上角 🎬 H3 Director 打开完整 JSON 编辑、锚图、排队与状态工作台。"]),
        node(2, "H3DirectorCompile", "02｜导演大脑：24 镜状态机编译", [-1080, -120], [470, 235],
             [port("project", "H3D_PROJECT", 1), port("story_bible_json", "STRING", 2), port("asset_registry_json", "STRING", 3), port("shot_manifest_json", "STRING", 4)],
             [output("run", "H3D_RUN", [5]), output("api_workflow", "STRING"), output("state_ledger", "STRING"), output("edit_decision_list", "STRING")], []),
        node(3, "H3DirectorAnchorStage", "03｜角色 / 服装 / 场景锚图库", [-450, -120], [420, 150], [port("run", "H3D_RUN", 5), port("operator_note", "STRING", widget=True)], [output("run", "H3D_RUN", [6]), output("stage_status", "STRING")], ["先逐张检查身份、服装、道具、空间地理；不合格锚图不可进入 Draft。"]),
        node(4, "H3DirectorDraftStage", "04｜H3 Draft：24 个 2.5 秒原子镜头", [120, -120], [420, 150], [port("run", "H3D_RUN", 6), port("operator_note", "STRING", widget=True)], [output("run", "H3D_RUN", [7]), output("stage_status", "STRING")], ["每镜独立 Prompt 合同；模型常驻；原始合法窗口 73 帧，剪辑窗口 60 帧。"]),
        node(5, "H3DirectorReviewGate", "05｜四重质检 Gate", [690, -120], [420, 175], [port("run", "H3D_RUN", 7), port("operator_note", "STRING", widget=True)], [output("run", "H3D_RUN", [8]), output("stage_status", "STRING")], ["Identity：脸/服装/角色数\nReality：动作与物理常理\nCinema：构图/轴线/运动\nStory：状态与因果推进"]),
        node(6, "H3DirectorRepairStage", "06｜选择性单镜返工", [1260, -120], [420, 165], [port("run", "H3D_RUN", 8), port("operator_note", "STRING", widget=True)], [output("run", "H3D_RUN", [9]), output("stage_status", "STRING")], ["只重跑失败 Shot ID；修复 Prompt、锚图次序或动作复杂度，禁止整片盲目重跑。"]),
        node(7, "H3DirectorConformStage", "07｜逐镜 Trim / 转场 / 声音 / 精确 60 秒", [1830, -120], [440, 175], [port("run", "H3D_RUN", 9), port("operator_note", "STRING", widget=True)], [output("run", "H3D_RUN"), output("stage_status", "STRING")], ["逐镜 73→60 帧，不在拼接末尾暴力截断；按 EDL 处理转场与声画桥；输出 1440 帧竖屏 master。"]),
    ]
    groups = [
        {"id": 1, "title": "A｜导演前期：剧本、角色库、场景库、分镜与连续性状态机", "bounding": [-1780, -230, 1840, 520], "color": "#6652cc", "font_size": 24, "flags": {}},
        {"id": 2, "title": "B｜GPU 制片：锚图 → H3 Draft", "bounding": [40, -230, 600, 520], "color": "#26735b", "font_size": 24, "flags": {}},
        {"id": 3, "title": "C｜后期闭环：QA → 单镜返工 → 精确成片", "bounding": [620, -230, 1740, 520], "color": "#925a27", "font_size": 24, "flags": {}},
    ]
    canvas = {
        "id": "h3-director-end-to-end-workbench", "revision": 0, "last_node_id": 7, "last_link_id": 9,
        "nodes": nodes, "links": links, "groups": groups, "config": {}, "extra": {"ds": {"scale": 0.64, "offset": [1170, 500]}}, "version": 0.4,
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(canvas, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"output": str(OUT), "nodes": len(nodes), "links": len(links)}, ensure_ascii=False))


if __name__ == "__main__":
    main()
