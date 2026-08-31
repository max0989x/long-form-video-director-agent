#!/usr/bin/env python3
"""Create TAKE-003 by changing only the failed S01 shot prompt."""

from __future__ import annotations

import argparse
import json
from pathlib import Path


PROMPT = """Reference definitions:
<Picture 1> is the immutable identity and wardrobe anchor for the woman: 27-year-old East Asian woman, shoulder-length straight black hair tucked behind the right ear, charcoal-gray wool coat, off-white knit sweater, black straight-leg trousers, worn black ankle boots. Preserve her face, age, hair, body proportions, garments, colors, and realistic skin texture.
<Picture 2> is the immutable geography and art-direction anchor for the abandoned late-1990s portrait studio. Extend the exact same glass entrance, rain window, muted-green corded telephone, tungsten lamp, paper backdrop and darkroom layout to a believable exterior view. Use Picture 2 for location continuity only; do not begin with the woman already inside.

Target shot:
ID: S01. Story beat: establish the rainy-night location immediately before the woman enters the studio.
Visual style: photorealistic restrained live-action suspense; natural anatomy and object physics; physically plausible cold rain light outside and warm practical light visible through glass; fine film grain; no glamour retouching.
Camera: the camera is physically OUTSIDE on the rain-soaked sidewalk, facing the studio glass entrance from the street; locked 35mm medium-wide, eye-level, extremely slow push-in; one unbroken shot.
Action: At the first frame the woman is fully OUTSIDE at screen-right under one open deep-red umbrella. She walks leftward along the wet sidewalk toward the glass entrance while remaining outside for the entire shot. She slows, turns three-quarters away from camera, and only in the final second extends her right hand to grip the EXTERIOR door handle. She does not open the door and does not cross the threshold. The same green telephone and warm table lamp are faintly visible through the glass.
Continuity at first frame: heavy rain already falling; woman and open umbrella entirely outside; warm studio interior visible through glass.
Continuity required at last frame: woman still entirely outside; right hand firmly on exterior door handle; umbrella remains open above her; door remains closed, ready for S02 to begin opening inward.
Synchronized sound: heavy rain, distant traffic, wet footsteps, one subtle metal handle contact at the end, restrained low suspense tone.
Hard quality gates: exterior viewpoint and exterior subject position in every frame; exactly one woman and one deep-red umbrella; same glass door and interior geography as Picture 2; natural walking and hand contact; plain unbranded facade with absolutely no letters, characters, numbers, signs or logos. No text, no subtitles, no watermark, no duplicated people, no teleporting props, no unmotivated camera orbit, no fisheye distortion, no melting surfaces, no extra fingers."""


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("source", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    workflow = json.loads(args.source.read_text(encoding="utf-8"))

    # The sole changed variable versus TAKE-002 is the S01 prompt.
    workflow["20"]["inputs"]["prompt"] = PROMPT
    workflow["61"]["inputs"]["filename_prefix"] = "video/EXP-0003_take003_S01_exterior_prompt"

    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(workflow, ensure_ascii=False, indent=2), encoding="utf-8")
    print(args.output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
