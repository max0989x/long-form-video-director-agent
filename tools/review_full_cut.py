#!/usr/bin/env python3
"""Build a per-shot review sheet and objective warning report for a full cut.

This tool intentionally does not claim that pixel metrics can judge acting,
identity or story. It finds technical anomalies and emits the semantic gates
that must still be scored by visual review.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import cv2
import numpy as np


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("video", type=Path)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("output_dir", type=Path)
    parser.add_argument("--samples-per-shot", type=int, default=4)
    parser.add_argument("--shot-ids", nargs="*", default=[], help="Review only these manifest shots, in manifest order.")
    return parser.parse_args()


def label(frame: np.ndarray, text: str) -> np.ndarray:
    target = (240, 432) if frame.shape[0] > frame.shape[1] else (432, 240)
    frame = cv2.resize(frame, target, interpolation=cv2.INTER_AREA)
    cv2.rectangle(frame, (0, 0), (target[0], 32), (0, 0, 0), -1)
    cv2.putText(frame, text, (8, 23), cv2.FONT_HERSHEY_SIMPLEX, 0.58, (255, 255, 255), 1, cv2.LINE_AA)
    return frame


def main() -> int:
    args = parse_args()
    manifest = json.loads(args.manifest.read_text(encoding="utf-8"))
    cap = cv2.VideoCapture(str(args.video))
    if not cap.isOpened():
        raise SystemExit(f"cannot open {args.video}")
    fps = float(cap.get(cv2.CAP_PROP_FPS))
    decoded_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    shots = manifest["shots"]
    if args.shot_ids:
        requested = set(args.shot_ids)
        shots = [shot for shot in shots if shot["shot_id"] in requested]
        missing = requested - {shot["shot_id"] for shot in shots}
        if missing:
            raise SystemExit(f"unknown --shot-ids: {sorted(missing)}")
    expected_frames = sum(s["frames"] for s in shots)
    args.output_dir.mkdir(parents=True, exist_ok=True)

    cursor = 0
    rows: list[np.ndarray] = []
    reports: list[dict] = []
    checklists: list[dict] = []
    for shot in shots:
        start, end = cursor, cursor + shot["frames"] - 1
        sample_ids = np.linspace(start, end, args.samples_per_shot, dtype=int)
        thumbnails: list[np.ndarray] = []
        brightness: list[float] = []
        sharpness: list[float] = []
        deltas: list[float] = []
        previous: np.ndarray | None = None

        # Sample every fourth frame for technical anomaly detection.
        for frame_id in range(start, min(end + 1, decoded_frames), 4):
            cap.set(cv2.CAP_PROP_POS_FRAMES, frame_id)
            ok, frame = cap.read()
            if not ok:
                continue
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            brightness.append(float(gray.mean()))
            sharpness.append(float(cv2.Laplacian(gray, cv2.CV_64F).var()))
            small = cv2.resize(gray, (160, 90), interpolation=cv2.INTER_AREA)
            if previous is not None:
                deltas.append(float(cv2.absdiff(small, previous).mean()))
            previous = small

        for frame_id in sample_ids:
            cap.set(cv2.CAP_PROP_POS_FRAMES, int(frame_id))
            ok, frame = cap.read()
            if not ok:
                frame = np.zeros((480, 864, 3), dtype=np.uint8)
            thumbnails.append(label(frame, f"{shot['shot_id']}  f{frame_id}  {frame_id / fps:.2f}s"))
        rows.append(np.hstack(thumbnails))

        warnings: list[str] = []
        if brightness and min(brightness) < 8:
            warnings.append("near-crushed blacks")
        if brightness and max(brightness) > 247:
            warnings.append("near-clipped highlights")
        if sharpness and np.percentile(sharpness, 20) < 12:
            warnings.append("sustained low edge detail / blur")
        if deltas and np.median(deltas) < 0.22:
            warnings.append("possible frozen or near-static output")
        if deltas and np.percentile(deltas, 95) > 42:
            warnings.append("possible unintended cut, flash or severe geometry jump")

        reports.append({
            "shot_id": shot["shot_id"], "start_frame": start, "end_frame": end,
            "brightness_mean": float(np.mean(brightness)) if brightness else None,
            "brightness_range": [float(min(brightness)), float(max(brightness))] if brightness else None,
            "sharpness_p20": float(np.percentile(sharpness, 20)) if sharpness else None,
            "motion_delta_median": float(np.median(deltas)) if deltas else None,
            "motion_delta_p95": float(np.percentile(deltas, 95)) if deltas else None,
            "technical_warnings": warnings
        })
        checklists.append({
            "shot_id": shot["shot_id"], "decision": "UNREVIEWED", "take": None,
            "semantic_gates": {
                "identity_and_wardrobe": None, "location_geography": None,
                "primary_action_completed": None, "timed_beats_in_order": None,
                "camera_and_screen_direction": None, "first_frame_continuity": None,
                "last_frame_continuity": None, "anatomy_and_object_physics": None,
                "lighting_and_exposure": None, "unwanted_text_or_logo": None,
                "sound_and_dialogue": None
            },
            "acceptance_gates": shot.get("quality_checks", []), "notes": []
        })
        cursor = end + 1

    cap.release()
    sheet = np.vstack(rows)
    cv2.imwrite(str(args.output_dir / "full_cut_shot_review.jpg"), sheet, [cv2.IMWRITE_JPEG_QUALITY, 92])
    report = {
        "video": str(args.video), "fps": fps, "decoded_frames": decoded_frames,
        "expected_frames": expected_frames, "frame_count_match": decoded_frames == expected_frames,
        "shots": reports
    }
    (args.output_dir / "qc_auto.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    (args.output_dir / "qc_semantic_checklist.json").write_text(json.dumps(checklists, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({"sheet": str(args.output_dir / 'full_cut_shot_review.jpg'), "shots": len(reports), "frame_count_match": report["frame_count_match"]}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
