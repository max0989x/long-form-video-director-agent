#!/usr/bin/env python3
"""Rotate H3's sideways landscape tensor into an upright portrait delivery."""

from __future__ import annotations

import argparse
import shutil
import subprocess
from pathlib import Path


PROFILES = {
    "draft": "transpose=1",
    "final": "transpose=1",
    "delivery": "transpose=1,scale=720:1280:flags=lanczos",
}


def ffmpeg_executable(explicit: str | None) -> str:
    if explicit:
        return explicit
    if found := shutil.which("ffmpeg"):
        return found
    try:
        import imageio_ffmpeg

        return imageio_ffmpeg.get_ffmpeg_exe()
    except ImportError as exc:
        raise SystemExit("ffmpeg not found; install ffmpeg or imageio-ffmpeg") from exc


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--profile", choices=PROFILES, default="draft")
    parser.add_argument("--ffmpeg")
    args = parser.parse_args()
    vf = f"{PROFILES[args.profile]},setsar=1"
    args.output.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(
        [ffmpeg_executable(args.ffmpeg), "-hide_banner", "-loglevel", "error", "-y",
         "-i", str(args.source), "-vf", vf, "-c:v", "libx264", "-crf", "18",
         "-preset", "medium", "-c:a", "copy", "-movflags", "+faststart", str(args.output)],
        check=True,
    )
    print(args.output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
