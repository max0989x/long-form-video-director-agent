#!/usr/bin/env python3
"""Decode two videos and report deterministic frame-level A/B metrics."""

from __future__ import annotations

import argparse
import json
import math
from pathlib import Path

import cv2
import numpy as np


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("baseline", type=Path)
    parser.add_argument("candidate", type=Path)
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()

    a = cv2.VideoCapture(str(args.baseline))
    b = cv2.VideoCapture(str(args.candidate))
    if not a.isOpened() or not b.isOpened():
        raise SystemExit("could not open one or both videos")

    n = 0
    abs_sum = 0.0
    sq_sum = 0.0
    pixel_count = 0
    max_abs = 0
    correlation = []
    while True:
        ok_a, fa = a.read()
        ok_b, fb = b.read()
        if ok_a != ok_b:
            raise SystemExit(f"frame count mismatch after frame {n}")
        if not ok_a:
            break
        if fa.shape != fb.shape:
            raise SystemExit(f"frame shape mismatch at {n}: {fa.shape} vs {fb.shape}")
        da = fa.astype(np.float32)
        db = fb.astype(np.float32)
        diff = np.abs(da - db)
        abs_sum += float(diff.sum())
        sq_sum += float(np.square(da - db).sum())
        pixel_count += int(diff.size)
        max_abs = max(max_abs, int(diff.max()))
        ga = cv2.cvtColor(fa, cv2.COLOR_BGR2GRAY).astype(np.float64).ravel()
        gb = cv2.cvtColor(fb, cv2.COLOR_BGR2GRAY).astype(np.float64).ravel()
        if ga.std() > 1e-9 and gb.std() > 1e-9:
            correlation.append(float(np.corrcoef(ga, gb)[0, 1]))
        n += 1

    a.release()
    b.release()
    mse = sq_sum / max(1, pixel_count)
    result = {
        "baseline": str(args.baseline),
        "candidate": str(args.candidate),
        "frames": n,
        "mean_absolute_error_8bit": abs_sum / max(1, pixel_count),
        "max_absolute_error_8bit": max_abs,
        "mse_8bit": mse,
        "psnr_db": None if mse == 0 else 10.0 * math.log10((255.0 ** 2) / mse),
        "mean_luma_correlation": float(np.mean(correlation)) if correlation else None,
        "decoded_pixels_identical": max_abs == 0,
    }
    text = json.dumps(result, ensure_ascii=False, indent=2)
    print(text)
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(text + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
