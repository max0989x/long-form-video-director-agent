#!/usr/bin/env python3
"""Create a time-sampled contact sheet and lightweight video QC metrics."""

from __future__ import annotations

import argparse
import json
import math
from pathlib import Path

import cv2
import numpy as np


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("video", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--samples", type=int, default=9)
    parser.add_argument("--metrics", type=Path)
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    capture = cv2.VideoCapture(str(args.video))
    if not capture.isOpened():
        raise SystemExit(f"cannot open video: {args.video}")

    frame_count = int(capture.get(cv2.CAP_PROP_FRAME_COUNT))
    fps = float(capture.get(cv2.CAP_PROP_FPS))
    width = int(capture.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(capture.get(cv2.CAP_PROP_FRAME_HEIGHT))
    if frame_count <= 0 or fps <= 0 or width <= 0 or height <= 0:
        raise SystemExit("invalid video metadata")

    indexes = np.linspace(0, frame_count - 1, args.samples, dtype=int)
    sampled: list[np.ndarray] = []
    brightness: list[float] = []
    sharpness: list[float] = []
    sample_deltas: list[float] = []
    previous_small: np.ndarray | None = None

    for index in indexes:
        capture.set(cv2.CAP_PROP_POS_FRAMES, int(index))
        ok, frame = capture.read()
        if not ok:
            raise SystemExit(f"cannot decode frame {index}")
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        brightness.append(float(gray.mean()))
        sharpness.append(float(cv2.Laplacian(gray, cv2.CV_64F).var()))
        small = cv2.resize(gray, (160, 90), interpolation=cv2.INTER_AREA)
        if previous_small is not None:
            sample_deltas.append(float(cv2.absdiff(small, previous_small).mean()))
        previous_small = small
        label = f"f{index:04d}  {index / fps:05.2f}s"
        cv2.rectangle(frame, (0, 0), (235, 38), (0, 0, 0), thickness=-1)
        cv2.putText(frame, label, (10, 27), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2, cv2.LINE_AA)
        sampled.append(frame)
    capture.release()

    cols = int(math.ceil(math.sqrt(args.samples)))
    rows = int(math.ceil(args.samples / cols))
    while len(sampled) < rows * cols:
        sampled.append(np.zeros_like(sampled[0]))
    sheet_rows = [np.hstack(sampled[row * cols : (row + 1) * cols]) for row in range(rows)]
    sheet = np.vstack(sheet_rows)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    # ``cv2.imwrite`` still fails on some Windows non-ASCII paths. Encode in
    # memory and let NumPy write the bytes so Chinese workspace names work.
    suffix = args.output.suffix.lower() or ".jpg"
    ok, encoded = cv2.imencode(suffix, sheet)
    if not ok:
        raise SystemExit(f"cannot encode contact sheet: {args.output}")
    encoded.tofile(str(args.output))

    metrics = {
        "video": str(args.video),
        "width": width,
        "height": height,
        "fps": fps,
        "frame_count": frame_count,
        "duration_seconds": frame_count / fps,
        "sample_indexes": indexes.tolist(),
        "brightness_mean": float(np.mean(brightness)),
        "brightness_min": float(np.min(brightness)),
        "brightness_max": float(np.max(brightness)),
        "sharpness_mean": float(np.mean(sharpness)),
        "sharpness_min": float(np.min(sharpness)),
        "sample_delta_mean": float(np.mean(sample_deltas)) if sample_deltas else 0.0,
        "sample_delta_max": float(np.max(sample_deltas)) if sample_deltas else 0.0,
    }
    metrics_path = args.metrics or args.output.with_suffix(".metrics.json")
    metrics_path.write_text(json.dumps(metrics, indent=2), encoding="utf-8")
    print(json.dumps(metrics, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
