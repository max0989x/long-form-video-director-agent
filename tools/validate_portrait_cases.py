#!/usr/bin/env python3
"""Validate portrait case contracts, compiled API graphs and ComfyUI canvases."""

from __future__ import annotations

import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
CASES = {
    "portrait_floor13": "FLOOR13",
    "portrait_upward_rain": "UPWARD_RAIN",
}


def load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def main() -> int:
    report = {}
    for slug, ui_name in CASES.items():
        project = ROOT / f"project_{slug}"
        production = ROOT / "production" / slug
        story = load(project / "story_bible.json")
        manifest = load(project / "shot_manifest.json")
        registry = load(project / "asset_registry.json")["assets"]
        assert story["orientation"] == "portrait"
        assert story["portrait_render_policy"]["mode"] == "native_landscape_rotate_clockwise"
        assert len(manifest["shots"]) == 24
        assert sum(s["frames"] for s in manifest["shots"]) == 1440
        assert len({s["shot_id"] for s in manifest["shots"]}) == 24
        assert all(len(s.get("refs", [])) <= 3 for s in manifest["shots"])
        assert all(r in registry for s in manifest["shots"] for r in s.get("refs", []))
        profiles = {}
        for profile, expected in (("draft", (640, 352, 12)), ("final", (864, 480, 25))):
            api = load(production / f"workflow_{profile}.json")
            director = api["70"]["inputs"]
            actual = (director["width"], director["height"], director["steps"])
            assert actual == expected, (slug, profile, actual, expected)
            assert director["total_frames"] == 1440
            assert director["frame_rate"] == 24.0
            ui = load(ROOT / "workflows" / "ui" / f"H3D_PORTRAIT_{ui_name}_{profile.upper()}_60S.json")
            ui_director = next(n for n in ui["nodes"] if n["type"] == "MiniMaxH3Director")
            timeline = json.loads(ui_director["widgets_values"][11])
            assert (timeline["width"], timeline["height"], timeline["totalFrames"]) == (expected[0], expected[1], 1440)
            profiles[profile] = {
                "render_resolution": f"{expected[0]}x{expected[1]}",
                "delivery_resolution": story["portrait_render_policy"][f"{profile}_delivery"],
                "steps": expected[2], "ui_nodes": len(ui["nodes"]),
            }
        ledger = load(production / "state_ledger.json")["shots"]
        assert len(ledger) == 24 and ledger[-1]["shot_id"].endswith("24")
        report[slug] = {"shots": 24, "frames": 1440, "seconds": 60, "anchors": len(registry), "profiles": profiles, "final_state": ledger[-1]["state_after"]}
    print(json.dumps({"status": "passed", "cases": report}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
