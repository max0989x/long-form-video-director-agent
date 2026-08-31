#!/usr/bin/env python3
"""Reflow one-row-per-shot review sheets into readable per-shot grids."""

from __future__ import annotations

import argparse
from pathlib import Path

from PIL import Image


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("sheet", type=Path)
    parser.add_argument("--shot-ids", nargs="+", required=True)
    parser.add_argument("--samples", type=int, default=8)
    parser.add_argument("--columns", type=int, default=4)
    args = parser.parse_args()

    image = Image.open(args.sheet).convert("RGB")
    tile_w = image.width // args.samples
    tile_h = image.height // len(args.shot_ids)
    rows = (args.samples + args.columns - 1) // args.columns
    output_dir = args.sheet.parent
    for shot_row, shot_id in enumerate(args.shot_ids):
        grid = Image.new("RGB", (tile_w * args.columns, tile_h * rows), "black")
        for index in range(args.samples):
            tile = image.crop((index * tile_w, shot_row * tile_h, (index + 1) * tile_w, (shot_row + 1) * tile_h))
            grid.paste(tile, ((index % args.columns) * tile_w, (index // args.columns) * tile_h))
        output = output_dir / f"{shot_id}_grid.jpg"
        grid.save(output, quality=95)
        print(output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
