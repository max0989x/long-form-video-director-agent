#!/usr/bin/env python3
"""Compile a dense one-minute story into H3 Director, state ledger and EDL.

Unlike the v2 prompt compiler, this compiler treats the film as a deterministic
state machine.  Every shot declares preconditions and state changes.  A broken
prop, location, knowledge or character-state handoff blocks GPU submission.
"""

from __future__ import annotations

import argparse
import copy
import json
from pathlib import Path
from typing import Any


STYLE = (
    "photorealistic restrained live-action micro-thriller, consistent cast and wardrobe, "
    "physically plausible hands and prop contact, motivated cinematic lighting, coherent "
    "screen direction, natural 35mm texture, no glamour retouching, no visible text, "
    "no subtitles, no logos, no watermark"
)


def args() -> argparse.Namespace:
    p = argparse.ArgumentParser()
    p.add_argument("story", type=Path)
    p.add_argument("manifest", type=Path)
    p.add_argument("registry", type=Path)
    p.add_argument("output_dir", type=Path)
    p.add_argument("--profile", choices=("draft", "final"), default="draft")
    p.add_argument("--seed", type=int, default=2026083116)
    return p.parse_args()


def transition_family(text: str) -> set[str]:
    value = text.lower()
    found = set()
    if "hard_cut" in value or "cut_on" in value or value.startswith("cut_"):
        found.add("hard_cut")
    if "match" in value:
        found.add("match_cut")
    if "wipe" in value:
        found.add("foreground_wipe")
    if "blackout" in value or "black" in value:
        found.add("blackout")
    if "sound" in value or "j_cut" in value or "l_cut" in value:
        found.add("sound_bridge")
    if "eyeline" in value:
        found.add("eyeline_cut")
    return found


def simulate(story: dict[str, Any], manifest: dict[str, Any]) -> tuple[list[dict], list[dict]]:
    fps = int(story["fps"])
    shots = manifest["shots"]
    if not 24 <= len(shots) <= 28:
        raise ValueError(f"shot density must be 24-28, got {len(shots)}")
    frames = sum(int(s["frames"]) for s in shots)
    if frames != int(manifest["total_frames"]) or frames != int(story["duration_seconds"] * fps):
        raise ValueError(f"frame contract mismatch: computed={frames}")

    state = copy.deepcopy(story["initial_state"])
    ledger: list[dict] = []
    edl: list[dict] = []
    cursor = 0
    locations = set()
    families = set()
    previous_audio_out = None
    seen_ids = set()

    for index, shot in enumerate(shots):
        sid = shot["shot_id"]
        if sid in seen_ids:
            raise ValueError(f"duplicate shot id {sid}")
        seen_ids.add(sid)
        if int(shot["frames"]) < 24:
            raise ValueError(f"{sid}: shots under one second are forbidden")
        refs = shot.get("refs", [])
        if len(refs) > 3:
            raise ValueError(f"{sid}: at most three image references")
        for key, expected in shot.get("requires", {}).items():
            actual = state.get(key, "<MISSING>")
            if actual != expected:
                raise ValueError(f"{sid}: state precondition {key}={expected!r}, actual={actual!r}")

        transition = shot.get("transition", {})
        audio_in = transition.get("audio_in")
        if index and previous_audio_out and audio_in and previous_audio_out != audio_in:
            raise ValueError(
                f"{sid}: audio bridge mismatch; previous out={previous_audio_out}, in={audio_in}"
            )
        before = copy.deepcopy(state)
        state.update(shot.get("sets", {}))
        after = copy.deepcopy(state)
        duration = int(shot["frames"]) / fps
        start = cursor
        end = cursor + int(shot["frames"]) - 1
        ledger.append({
            "order": index, "shot_id": sid, "stage": shot["stage"],
            "state_before": before, "requirements": shot.get("requires", {}),
            "state_changes": shot.get("sets", {}), "state_after": after,
        })
        edl.append({
            "order": index, "shot_id": sid, "stage": shot["stage"],
            "shot_role": shot["shot_role"], "location": shot["location"],
            "start_frame": start, "end_frame": end,
            "start_seconds": round(start / fps, 3), "duration_seconds": duration,
            "transition_in": transition.get("in"), "transition_out": transition.get("out"),
            "audio_in": audio_in, "audio_out": transition.get("audio_out"),
            "action": shot["action"],
        })
        cursor = end + 1
        locations.add(shot["location"])
        families |= transition_family(str(transition.get("in", "")))
        families |= transition_family(str(transition.get("out", "")))
        if transition.get("audio_in") or transition.get("audio_out"):
            families.add("sound_bridge")
        previous_audio_out = transition.get("audio_out")

    required_locations = set(story["narrative_contract"]["required_locations"])
    if missing := required_locations - locations:
        raise ValueError(f"missing required locations: {sorted(missing)}")
    required_families = set(story["narrative_contract"]["required_transition_families"])
    if missing := required_families - families:
        raise ValueError(f"missing transition families: {sorted(missing)}")
    return ledger, edl


def prompt_for(
    shot: dict[str, Any], assets: dict[str, Any], state_row: dict[str, Any],
    fps: int = 24, orientation: str = "landscape",
) -> tuple[str, list[str]]:
    definitions = []
    files = []
    for i, asset_id in enumerate(shot.get("refs", []), 1):
        if asset_id not in assets:
            raise ValueError(f"{shot['shot_id']}: unknown asset {asset_id}")
        asset = assets[asset_id]
        definitions.append(f"<Picture {i}> LOCKS {asset['role']}: {asset['canonical_prompt']}.")
        files.append(asset.get("render_file", asset["file"]))
    req = "; ".join(f"{k}={v}" for k, v in shot.get("requires", {}).items()) or "none"
    changes = "; ".join(f"{k}={v}" for k, v in shot.get("sets", {}).items()) or "none"
    tr = shot["transition"]
    dialogue = f"\nDIALOGUE / VOICE: {shot['dialogue']}" if shot.get("dialogue") else ""
    portrait_policy = (
        "PORTRAIT RAW-ORIENTATION CONTRACT: the landscape raw tensor will be rotated 90 degrees clockwise "
        "after generation. Stage the intended upright portrait composition 90 degrees counter-clockwise in "
        "the raw tensor: heads point toward raw-frame left and feet toward raw-frame right. Preserve all faces, "
        "hands, bodies, props, contacts, architecture, and story action for the no-crop rotation. Do not add "
        "background people, bystanders, duplicate subjects, signs, labels, lettering, or symbols.\n"
        if orientation == "portrait" else ""
    )
    prompt = (
        "REFERENCE LOCKS:\n" + "\n".join(definitions)
        + f"\n\nATOMIC CINEMATIC SHOT {shot['shot_id']} — {shot['stage']} / {shot['shot_role']} — "
        + f"{shot['frames'] / fps:.3f}s.\n"
        + f"LOCATION: {shot['location']}.\n"
        + f"START STATE LOCKS: {req}.\n"
        + f"PRIMARY ACTION: {shot['action']}\n"
        + f"CAMERA AND AXIS: {shot['camera']}; preserve established screen direction and spatial geography.\n"
        + portrait_policy
        + f"ENTRY TRANSITION: {tr.get('in')}. EXIT TRANSITION: {tr.get('out')}.\n"
        + f"SOUND BRIDGE: enter={tr.get('audio_in', 'none')}; leave={tr.get('audio_out', 'none')}."
        + dialogue
        + f"\nEND STATE LOCKS: {changes}.\n"
        + "PASS ONLY IF: " + "; ".join(shot.get("pass", [])) + ".\n"
        + "FAIL IF: " + "; ".join(shot.get("fail", []))
        + "; visible text; subtitles; logos; watermarks; identity or wardrobe drift."
    )
    words = len(prompt.split())
    if not 95 <= words <= 360:
        raise ValueError(f"{shot['shot_id']}: prompt budget {words}, expected 95-360")
    return prompt, files


def workflow(story: dict, manifest: dict, registry: dict, ledger: list[dict], *, profile: str, seed: int) -> dict:
    if profile == "draft":
        width, height, steps = 640, 352, 12
    else:
        width, height, steps = 864, 480, 25
    orientation = story.get("orientation", "landscape")
    if orientation not in {"landscape", "portrait"}:
        raise ValueError(f"unsupported orientation: {orientation}")
    assets = registry["assets"]
    graph: dict[str, Any] = {
        "1": {"class_type": "UNETLoader", "inputs": {"unet_name": "minimax_h3_ref2va_pruned_int8_convrot.safetensors", "weight_dtype": "default"}},
        "2": {"class_type": "CLIPLoader", "inputs": {"clip_name": "qwen3vl_32b_minimax_h3_nvfp4_awq.safetensors", "type": "minimax", "device": "default"}},
        "3": {"class_type": "VAELoader", "inputs": {"vae_name": "minimax_h3_video_vae_fp16.safetensors"}},
        "4": {"class_type": "VAELoader", "inputs": {"vae_name": "minimax_h3_audio_vae_fp32.safetensors"}},
    }
    used = list(dict.fromkeys(a for shot in manifest["shots"] for a in shot.get("refs", [])))
    asset_nodes = {}
    for offset, asset_id in enumerate(used, 10):
        node_id = str(offset)
        asset_nodes[asset_id] = node_id
        graph[node_id] = {"class_type": "LoadImage", "inputs": {"image": assets[asset_id].get("render_file", assets[asset_id]["file"])}}
    combine = {}
    for index, (shot, state_row) in enumerate(zip(manifest["shots"], ledger)):
        prompt, _ = prompt_for(shot, assets, state_row, int(story["fps"]), orientation)
        inputs: dict[str, Any] = {"prompt": prompt, "duration_sec": shot["frames"] / story["fps"]}
        for ref_index, asset_id in enumerate(shot.get("refs", [])):
            inputs[f"ref_images.ref_image_{ref_index}"] = [asset_nodes[asset_id], 0]
        node_id = str(30 + index)
        graph[node_id] = {"class_type": "MiniMaxH3DirectorGroupReferenceToVideo", "inputs": inputs}
        combine[f"groups.group_{index}"] = [node_id, 0]
    graph["60"] = {"class_type": "MiniMaxH3DirectorGroupsCombine", "inputs": combine}
    graph["70"] = {
        "class_type": "MiniMaxH3Director",
        "inputs": {
            "model": ["1", 0], "video_vae": ["3", 0], "audio_vae": ["4", 0], "clip": ["2", 0],
            "r2v_groups": ["60", 0], "task_type": "r2v — 参考主体生视频(Reference to Video)",
            "global_prompt": story.get("style_prompt", STYLE), "bd_grp_sample": "采样设置", "cfg": 1.0, "seed": seed,
            "frame_rate": float(story["fps"]), "width": width, "height": height,
            "ref_max_size": max(width, height), "total_frames": manifest["total_frames"], "timeline_data": "",
            "bd_grp_advanced": "高级采样 Advanced", "steps": steps, "sampler": "res_multistep",
            "scheduler": "simple", "shift_video": 12.0, "shift_audio": 3.0,
            "bd_grp_perf": "性能 Performance", "clear_vram_between_segments": False,
            "export_source_images": False,
        },
    }
    graph["80"] = {"class_type": "CreateVideo", "inputs": {"images": ["70", 0], "audio": ["70", 1], "fps": ["70", 2], "bit_depth": 8}}
    safe_project = "".join(c if c.isalnum() or c in "_-" else "_" for c in story["project_id"])
    graph["81"] = {"class_type": "SaveVideo", "inputs": {"video": ["80", 0], "filename_prefix": f"video/v5/{safe_project}_{profile.upper()}_60S", "format": "auto", "codec": "auto"}}
    return graph


def main() -> int:
    a = args()
    story = json.loads(a.story.read_text(encoding="utf-8"))
    manifest = json.loads(a.manifest.read_text(encoding="utf-8"))
    registry = json.loads(a.registry.read_text(encoding="utf-8"))
    if story["project_id"] != manifest["project_id"]:
        raise ValueError("project id mismatch")
    ledger, edl = simulate(story, manifest)
    graph = workflow(story, manifest, registry, ledger, profile=a.profile, seed=a.seed)
    a.output_dir.mkdir(parents=True, exist_ok=True)
    (a.output_dir / "state_ledger.json").write_text(json.dumps({"project_id": story["project_id"], "shots": ledger}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (a.output_dir / "edit_decision_list.json").write_text(json.dumps({"project_id": story["project_id"], "fps": story["fps"], "total_frames": manifest["total_frames"], "shots": edl}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    workflow_path = a.output_dir / f"workflow_{a.profile}.json"
    workflow_path.write_text(json.dumps(graph, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({
        "project": story["project_id"], "profile": a.profile,
        "shots": len(manifest["shots"]), "frames": manifest["total_frames"],
        "seconds": manifest["total_duration_seconds"], "workflow": str(workflow_path),
        "final_state": ledger[-1]["state_after"],
    }, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
