#!/usr/bin/env python3
"""Conform an H3 Director export to the exact per-shot EDL frame counts.

H3 rounds each requested duration to a legal latent window.  Cropping the tail
of the complete movie would destroy the ending, so this tool trims every
generated segment at its own boundary and then concatenates the conformed
picture and sound.
"""

from __future__ import annotations

import argparse
import json
import subprocess
from pathlib import Path


def legal_h3_frames(requested: int) -> int:
    """Return the observed H3 legal window: 39, 56, 73, ... frames."""
    if requested < 1:
        raise ValueError("requested frames must be positive")
    return ((max(requested - 5, 0) + 16) // 17) * 17 + 5


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("source", type=Path)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--ffmpeg", required=True, type=Path)
    parser.add_argument("--report", type=Path)
    args = parser.parse_args()

    manifest = json.loads(args.manifest.read_text(encoding="utf-8"))
    fps = float(manifest.get("fps", 24))
    shots = manifest["shots"]
    wanted = [int(shot["frames"]) for shot in shots]
    generated = [legal_h3_frames(frames) for frames in wanted]

    filters: list[str] = []
    concat_inputs: list[str] = []
    source_cursor = 0
    boundaries: list[dict] = []
    for index, (shot, source_frames, target_frames) in enumerate(zip(shots, generated, wanted)):
        source_end = source_cursor + source_frames
        target_end = source_cursor + target_frames
        filters.append(
            f"[0:v]trim=start_frame={source_cursor}:end_frame={target_end},"
            f"setpts=PTS-STARTPTS[v{index}]"
        )
        filters.append(
            f"[0:a]atrim=start={source_cursor / fps:.9f}:end={target_end / fps:.9f},"
            f"asetpts=PTS-STARTPTS[a{index}]"
        )
        concat_inputs.append(f"[v{index}][a{index}]")
        boundaries.append(
            {
                "shot_id": shot["shot_id"],
                "source_start_frame": source_cursor,
                "source_generated_frames": source_frames,
                "source_end_frame": source_end,
                "kept_frames": target_frames,
                "discarded_tail_frames": source_frames - target_frames,
            }
        )
        source_cursor = source_end

    filters.append(
        "".join(concat_inputs)
        + f"concat=n={len(shots)}:v=1:a=1[vout][aout]"
    )
    args.output.parent.mkdir(parents=True, exist_ok=True)
    command = [
        str(args.ffmpeg), "-y", "-i", str(args.source),
        "-filter_complex", ";".join(filters),
        "-map", "[vout]", "-map", "[aout]",
        "-r", str(fps), "-c:v", "libx264", "-preset", "fast", "-crf", "18",
        "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", str(args.output),
    ]
    subprocess.run(command, check=True)

    report = {
        "source": str(args.source),
        "output": str(args.output),
        "fps": fps,
        "source_frames_expected": sum(generated),
        "target_frames": sum(wanted),
        "target_seconds": sum(wanted) / fps,
        "shots": boundaries,
    }
    report_path = args.report or args.output.with_suffix(".conform.json")
    report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({k: report[k] for k in ("source_frames_expected", "target_frames", "target_seconds")}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
