#!/usr/bin/env python3
"""Summarize the nvidia-smi CSV captured during an experiment."""

from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("csv_path", type=Path)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()

    rows: list[dict[str, float | str]] = []
    with args.csv_path.open(encoding="utf-8") as handle:
        for row in csv.reader(handle):
            if len(row) < 5:
                continue
            rows.append(
                {
                    "timestamp": row[0].strip(),
                    "memory_used_mib": float(row[1].strip()),
                    "memory_total_mib": float(row[2].strip()),
                    "gpu_util_percent": float(row[3].strip()),
                    "power_w": float(row[4].strip()),
                }
            )
    if not rows:
        raise SystemExit("no valid metric rows")

    summary = {
        "samples": len(rows),
        "start": rows[0]["timestamp"],
        "end": rows[-1]["timestamp"],
        "memory_peak_mib": max(float(row["memory_used_mib"]) for row in rows),
        "memory_total_mib": max(float(row["memory_total_mib"]) for row in rows),
        "gpu_util_mean_percent": sum(float(row["gpu_util_percent"]) for row in rows) / len(rows),
        "gpu_util_peak_percent": max(float(row["gpu_util_percent"]) for row in rows),
        "power_mean_w": sum(float(row["power_w"]) for row in rows) / len(rows),
        "power_peak_w": max(float(row["power_w"]) for row in rows),
    }
    payload = json.dumps(summary, ensure_ascii=False, indent=2)
    if args.output:
        args.output.write_text(payload, encoding="utf-8")
    print(payload)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
