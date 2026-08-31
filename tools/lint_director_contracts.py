#!/usr/bin/env python3
"""Fail fast on director contracts that are likely to produce unstable H3 shots."""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path


SEQUENCE_WORDS = re.compile(r"\b(then|after|finally|next|followed by)\b", re.IGNORECASE)
MULTI_LOCATION = re.compile(r"\b(hard cut|cut to|another location|interior cut|exterior cut)\b", re.IGNORECASE)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("manifest", type=Path)
    parser.add_argument("registry", type=Path)
    parser.add_argument("--strict", action="store_true")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    manifest = json.loads(args.manifest.read_text(encoding="utf-8"))
    registry = json.loads(args.registry.read_text(encoding="utf-8"))
    errors: list[str] = []
    warnings: list[str] = []
    assets = registry["assets"]

    total_frames = sum(shot["frames"] for shot in manifest["shots"])
    if total_frames != manifest.get("total_frames"):
        errors.append(f"manifest total_frames={manifest.get('total_frames')} but shots sum to {total_frames}")

    for shot in manifest["shots"]:
        sid = shot["shot_id"]
        if shot.get("production_status", "").startswith("blocked"):
            warnings.append(f"{sid}: {shot['production_status']}; excluded from production compiler")
        mode = shot.get("generation_mode", "r2v")
        if mode not in {"r2v", "fl2v_keyframe_bridge"}:
            errors.append(f"{sid}: unsupported generation_mode={mode}")
        if mode == "fl2v_keyframe_bridge":
            for field in ("depends_on", "last_frame_asset"):
                if not shot.get(field):
                    errors.append(f"{sid}: {mode} requires {field}")
            if not (shot.get("first_frame_from") or shot.get("first_frame_asset")):
                errors.append(f"{sid}: {mode} requires first_frame_from or first_frame_asset")
            first_asset = shot.get("first_frame_asset")
            if first_asset:
                first_path = args.manifest.parent.parent / "assets" / "continuity" / first_asset
                if not first_path.exists():
                    errors.append(f"{sid}: missing first-frame asset {first_path}")
            last_frame = shot.get("last_frame_asset")
            if last_frame:
                asset_path = args.manifest.parent.parent / "assets" / "continuity" / last_frame
                if not asset_path.exists():
                    errors.append(f"{sid}: missing last-frame asset {asset_path}")
        refs = shot.get("references", [])
        unknown = [ref for ref in refs if ref not in assets]
        if unknown:
            errors.append(f"{sid}: unknown references {unknown}")
        if len(refs) > 3:
            warnings.append(f"{sid}: {len(refs)} references may dilute reference priority")
        if MULTI_LOCATION.search(shot["action"] + " " + shot["camera"]):
            errors.append(f"{sid}: one segment requests an edit or multiple locations; split the shot")
        sequence_count = len(SEQUENCE_WORDS.findall(shot["action"]))
        if sequence_count >= 2:
            errors.append(f"{sid}: action has {sequence_count + 1} sequential phases; split into atomic shots")
        elif sequence_count == 1:
            warnings.append(f"{sid}: action has two sequential phases; validate with an A/B take")
        beats = shot.get("timed_beats", [])
        if len(beats) > 3:
            errors.append(f"{sid}: {len(beats)} timed beats exceed the three-beat ceiling")
        if not refs and mode == "r2v":
            warnings.append(f"{sid}: no visual reference; identity/geography cannot be locked")
        if "exterior" in (shot["camera"] + " " + shot["action"]).lower():
            if "STUDIO_INTERIOR_ANCHOR" in refs and "STUDIO_EXTERIOR_ANCHOR" not in refs:
                errors.append(f"{sid}: exterior action bound only to interior location anchor")

    payload = {"ok": not errors, "errors": errors, "warnings": warnings, "shots": len(manifest["shots"]), "total_frames": total_frames}
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    return 1 if errors or (args.strict and warnings) else 0


if __name__ == "__main__":
    raise SystemExit(main())
