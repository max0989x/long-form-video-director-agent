#!/usr/bin/env python3
"""Replace selected exact-frame segments in a conformed master."""

from __future__ import annotations

import argparse
import json
import subprocess
from pathlib import Path


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("base", type=Path)
    p.add_argument("repair", type=Path)
    p.add_argument("manifest", type=Path)
    p.add_argument("repair_manifest", type=Path)
    p.add_argument("output", type=Path)
    p.add_argument("--ffmpeg", required=True, type=Path)
    p.add_argument("--repair-shot-ids", nargs="*")
    a = p.parse_args()
    manifest = json.loads(a.manifest.read_text(encoding="utf-8"))
    repair_manifest = json.loads(a.repair_manifest.read_text(encoding="utf-8"))
    fps = float(manifest.get("fps", 24))
    available_repair_ids = {shot["shot_id"] for shot in repair_manifest["shots"]}
    repair_ids = set(a.repair_shot_ids or available_repair_ids)
    if missing := repair_ids - available_repair_ids:
        raise ValueError(f"requested repair ids absent from repair source: {sorted(missing)}")
    repair_starts = {}
    cursor = 0
    for shot in repair_manifest["shots"]:
        repair_starts[shot["shot_id"]] = cursor
        cursor += int(shot["frames"])

    filters, inputs = [], []
    base_cursor = 0
    for i, shot in enumerate(manifest["shots"]):
        frames = int(shot["frames"])
        if shot["shot_id"] in repair_ids:
            source, start = 1, repair_starts[shot["shot_id"]]
        else:
            source, start = 0, base_cursor
        end = start + frames
        filters.append(f"[{source}:v]trim=start_frame={start}:end_frame={end},setpts=PTS-STARTPTS[v{i}]")
        filters.append(f"[{source}:a]atrim=start={start/fps:.9f}:end={end/fps:.9f},asetpts=PTS-STARTPTS[a{i}]")
        inputs.append(f"[v{i}][a{i}]")
        base_cursor += frames
    filters.append("".join(inputs) + f"concat=n={len(inputs)}:v=1:a=1[vout][aout]")
    a.output.parent.mkdir(parents=True, exist_ok=True)
    command = [str(a.ffmpeg), "-y", "-i", str(a.base), "-i", str(a.repair),
               "-filter_complex", ";".join(filters), "-map", "[vout]", "-map", "[aout]",
               "-r", str(fps), "-c:v", "libx264", "-preset", "fast", "-crf", "18",
               "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", str(a.output)]
    subprocess.run(command, check=True)
    print(json.dumps({"output": str(a.output), "replaced": sorted(repair_ids), "available_repairs": sorted(available_repair_ids), "frames": base_cursor, "seconds": base_cursor/fps}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
