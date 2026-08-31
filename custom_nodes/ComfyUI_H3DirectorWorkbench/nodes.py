from __future__ import annotations

import json
import os
import subprocess
import sys
from datetime import datetime
from pathlib import Path
from typing import Any


HERE = Path(__file__).resolve().parent


def project_root() -> Path:
    configured = os.environ.get("H3_DIRECTOR_PROJECT_ROOT")
    if configured:
        return Path(configured).expanduser().resolve()
    for parent in HERE.parents:
        if (parent / "tools" / "director_compiler_v5.py").is_file():
            return parent
    return HERE


def _read_preset(slug: str) -> tuple[dict[str, Any], dict[str, Any], dict[str, Any]]:
    root = project_root()
    folder = (root / slug).resolve()
    if root not in folder.parents or not folder.is_dir():
        raise ValueError(f"Unknown project preset: {slug}")
    names = ("story_bible.json", "asset_registry.json", "shot_manifest.json")
    return tuple(json.loads((folder / name).read_text(encoding="utf-8")) for name in names)  # type: ignore[return-value]


def _presets() -> list[str]:
    root = project_root()
    matches = []
    for folder in root.glob("project_*"):
        if all((folder / name).is_file() for name in ("story_bible.json", "asset_registry.json", "shot_manifest.json")):
            matches.append(folder.name)
    return sorted(matches) or ["project_portrait_upward_rain"]


class H3DirectorProjectInput:
    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "preset": (_presets(), {"default": "project_portrait_upward_rain"}),
                "profile": (["draft", "final"], {"default": "draft"}),
                "seed": ("INT", {"default": 42, "min": 0, "max": 2147483647}),
                "target_seconds": ("INT", {"default": 60, "min": 10, "max": 600}),
                "notes": ("STRING", {"default": "Open /h3d/workbench for full JSON editing, anchor generation, queueing, QA and conform.", "multiline": True}),
            }
        }

    RETURN_TYPES = ("H3D_PROJECT", "STRING", "STRING", "STRING")
    RETURN_NAMES = ("project", "story_bible_json", "asset_registry_json", "shot_manifest_json")
    FUNCTION = "load"
    CATEGORY = "H3 Director/01 Input"

    def load(self, preset: str, profile: str, seed: int, target_seconds: int, notes: str):
        story, registry, manifest = _read_preset(preset)
        project = {
            "preset": preset,
            "profile": profile,
            "seed": seed,
            "target_seconds": target_seconds,
            "notes": notes,
            "project_root": str(project_root()),
        }
        dump = lambda value: json.dumps(value, ensure_ascii=False, indent=2)
        return project, dump(story), dump(registry), dump(manifest)


class H3DirectorCompile:
    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "project": ("H3D_PROJECT",),
                "story_bible_json": ("STRING", {"multiline": True}),
                "asset_registry_json": ("STRING", {"multiline": True}),
                "shot_manifest_json": ("STRING", {"multiline": True}),
            }
        }

    RETURN_TYPES = ("H3D_RUN", "STRING", "STRING", "STRING")
    RETURN_NAMES = ("run", "api_workflow", "state_ledger", "edit_decision_list")
    FUNCTION = "compile"
    CATEGORY = "H3 Director/02 Director Brain"
    OUTPUT_NODE = True

    def compile(self, project, story_bible_json, asset_registry_json, shot_manifest_json):
        root = project_root()
        stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
        run_dir = root / "workbench_runs" / f"{stamp}-{project['profile']}-{project['seed']}"
        run_dir.mkdir(parents=True, exist_ok=False)
        payloads = {
            "story_bible.json": json.loads(story_bible_json),
            "asset_registry.json": json.loads(asset_registry_json),
            "shot_manifest.json": json.loads(shot_manifest_json),
        }
        for name, payload in payloads.items():
            (run_dir / name).write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        cmd = [
            sys.executable,
            str(root / "tools" / "director_compiler_v5.py"),
            "--profile", project["profile"],
            "--seed", str(project["seed"]),
            str(run_dir / "story_bible.json"),
            str(run_dir / "shot_manifest.json"),
            str(run_dir / "asset_registry.json"),
            str(run_dir / "compiled"),
        ]
        proc = subprocess.run(cmd, cwd=root, capture_output=True, text=True, check=False)
        if proc.returncode:
            raise RuntimeError((proc.stderr or proc.stdout)[-4000:])
        run = {**project, "run_dir": str(run_dir), "compiled_dir": str(run_dir / "compiled")}
        return (
            run,
            str(run_dir / "compiled" / f"workflow_{project['profile']}.json"),
            str(run_dir / "compiled" / "state_ledger.json"),
            str(run_dir / "compiled" / "edit_decision_list.json"),
        )


class _Stage:
    STAGE = "stage"
    CATEGORY = "H3 Director/03 Production"
    RETURN_TYPES = ("H3D_RUN", "STRING")
    RETURN_NAMES = ("run", "stage_status")
    FUNCTION = "advance"

    @classmethod
    def INPUT_TYPES(cls):
        return {"required": {"run": ("H3D_RUN",), "operator_note": ("STRING", {"default": "", "multiline": True})}}

    def advance(self, run, operator_note):
        clone = dict(run)
        stages = list(clone.get("stages", []))
        stages.append({"stage": self.STAGE, "operator_note": operator_note})
        clone["stages"] = stages
        return clone, f"{self.STAGE}: planned. Operate and inspect at /h3d/workbench"


class H3DirectorAnchorStage(_Stage):
    STAGE = "character_and_location_anchors"


class H3DirectorDraftStage(_Stage):
    STAGE = "24_shot_h3_draft"


class H3DirectorReviewGate(_Stage):
    STAGE = "identity_motion_composition_story_qa"
    CATEGORY = "H3 Director/04 Quality Gate"


class H3DirectorRepairStage(_Stage):
    STAGE = "failed_shot_selective_repair"
    CATEGORY = "H3 Director/05 Repair"


class H3DirectorConformStage(_Stage):
    STAGE = "per_shot_trim_transition_audio_and_exact_master"
    CATEGORY = "H3 Director/06 Master"
    OUTPUT_NODE = True


NODE_CLASS_MAPPINGS = {
    "H3DirectorProjectInput": H3DirectorProjectInput,
    "H3DirectorCompile": H3DirectorCompile,
    "H3DirectorAnchorStage": H3DirectorAnchorStage,
    "H3DirectorDraftStage": H3DirectorDraftStage,
    "H3DirectorReviewGate": H3DirectorReviewGate,
    "H3DirectorRepairStage": H3DirectorRepairStage,
    "H3DirectorConformStage": H3DirectorConformStage,
}

NODE_DISPLAY_NAME_MAPPINGS = {
    "H3DirectorProjectInput": "01 · Script / Project Input",
    "H3DirectorCompile": "02 · Director Brain · Compile 24 Shots",
    "H3DirectorAnchorStage": "03 · Character & Location Anchor Library",
    "H3DirectorDraftStage": "04 · Queue H3 Draft",
    "H3DirectorReviewGate": "05 · QA Gate · Identity / Camera / Story",
    "H3DirectorRepairStage": "06 · Selective Shot Repair",
    "H3DirectorConformStage": "07 · Exact 60s Master & Delivery",
}
