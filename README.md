# Long-Form Video Director Agent

[简体中文](README.zh-CN.md)

A reproducible director layer for building coherent one-minute narrative videos with MiniMax H3 and ComfyUI. Instead of asking a video model to improvise for 60 seconds, this project compiles a script into atomic shots, explicit world-state transitions, reusable identity/location anchors, per-shot prompts, render tiers, review gates, and an exact edit decision list.

> This repository contains workflows, orchestration code, experiment evidence, and small preview assets. It does **not** redistribute MiniMax H3 model weights. Both portrait cases have now been rendered on an RTX 5090 and are reported with their actual visual-gate outcomes.

## What this project adds

The project-authored director layer introduces four mechanisms on top of MiniMax H3 and the AIMixer ComfyUI node.

1. **Script-to-shot compiler.** A script becomes explicit shot contracts with preconditions, end-state changes, and asset locks.
2. **Continuity ledger.** A world-state check catches incompatible handoffs before GPU work. Shared character, location, and prop anchors carry identity across shots.
3. **Selective rerender.** Shot-level review gates track identity, action, physical continuity, light, and story. An isolated rejected shot can be re-rendered while accepted shots remain available.
4. **ComfyUI workbench and exact cuts.** The project's [compiler](tools/director_compiler_v5.py) and [workbench nodes](custom_nodes/ComfyUI_H3DirectorWorkbench) expose the workflow and produce an edit decision list with an exact frame count.

MiniMax H3 supplies video generation. The AIMixer node supplies the upstream H3 interface. See the [director architecture](DIRECTOR_ARCHITECTURE_V5.md) and the recorded previews below for the scope and results of the director layer.

## What works today

| Milestone | Status | Scale | Evidence-backed result |
|---|---|---:|---|
| Single-shot H3 baseline | Pass | 864×480, 5.17 s | Generated in about 97.42 s on an RTX 5090 |
| Cross-shot identity | Pass | 2 shots, 11.04 s | Multi-view character and location anchors held in TAKE-004 |
| First 60-second baseline | Technical pass / quality fail | 10 shots, 59.46 s | Proved that concatenation alone is not a director system |
| Draft performance architecture | Pass | 640×352, 12 steps | Model residency improved a 4-shot batch from 382.4 s to 264.3 s (-30.9%) |
| Complex one-minute director preview | Pass | 26 shots, 1440 frames, 60 s | Draft assembled at 640×352; first pass took 317.16 s, then only rejected shots were repaired |
| Portrait live-action thriller | Technical pass / quality fail | 24 shots, exact 1440 frames | Identity and direction held, but too many scripted actions failed; selective repair remains in progress |
| Portrait watercolor fantasy | Director preview conditional | 24 shots, exact 60 s | 23 pass, 1 choreography downgrade, 0 reject after seven shot-level repairs |
| End-to-end ComfyUI workbench | Pass | 7 visible stages, 24-shot compiler | Editable story/asset/shot JSON, anchor jobs, H3 queueing, state ledger, EDL and run status are available inside the 8188 instance |

The selected 60-second director preview and its review sheet are checked in as experiment evidence:

[Open the selected preview](runs/EXP-0017-SELECTED/H3D_v5_60S_SELECTED_PREVIEW.mp4)

![EXP-0017 full-cut review sheet](runs/EXP-0017-SELECTED/full_cut_shot_review.jpg)

The latest portrait result is EXP-0020 V3. It is a 352×640, 24 fps, exact 60.00-second Draft preview; it is not mislabeled as a 25-step Final master.

[Open EXP-0020 V3](runs/EXP-0020-FINAL-V3/upward_rain_exact_60s_portrait.mp4)

![EXP-0020 V3 24-shot review sheet](runs/EXP-0020-FINAL-V3/overview_24shots.jpg)

## Director architecture

```mermaid
flowchart TD
    A[Script / Story idea] --> B[Story bible and beat contract]
    B --> C[Character, location and prop registry]
    C --> D[24-28 atomic shot contracts]
    D --> E[World-state simulation]
    E -->|invalid handoff| X[Block GPU submission]
    E -->|valid| F[Per-shot prompt compiler]
    F --> G[Anchor look-dev]
    G --> H[Draft render: 12 steps]
    H --> I{Identity, action, physics, light, story gates}
    I -->|reject| J[Repair only the failed shot]
    J --> H
    I -->|accept| K[Final render: 25 steps]
    K --> L[Per-shot H3 window conform: 73 to 60 frames]
    L --> M[EDL splice to exactly 1440 frames / 60 s]
```

The core rule is one important state change per shot. Each shot declares:

- preconditions and end-state mutations;
- identity, wardrobe, prop, lighting, location, and screen-direction locks;
- camera size, lens intent, movement, transition, and sound bridge;
- reference images and their semantic roles;
- pass/fail criteria used by the review stage.

Risky contact, release, entry, and transformation actions can be routed to first/last-frame video instead of ordinary reference-to-video. A failed shot is regenerated without invalidating accepted shots.

## Portrait cases

### EXP-0019 — *The Thirteenth Floor That Does Not Exist*

A pharmacy courier follows a spectral child through a stalled elevator and an impossible corridor, then discovers the real child in respiratory distress. The state ledger locks the courier, child, red medical case, inhaler, toy plane, elevator state, and rescue handoff across 24 shots.

- Source: `project_portrait_floor13/`
- API workflows: `production/portrait_floor13/`
- ComfyUI canvases: `workflows/ui/H3D_PORTRAIT_FLOOR13_*_60S.json`
- Six production anchors: two characters and four locations
- Native draft: **352×640**, 12 steps
- Native final: **480×864**, 25 steps
- Delivery conform: **720×1280**, no crop

### EXP-0020 — *The Day the Rain Went Up*

A watercolor girl and an origami fox chase one glowing seed up a vertical paper city. The state ledger enforces a single fox, a single seed, discrete fold states, rain direction, bridge damage, one bell strike, and the rooftop garden payoff.

- Source: `project_portrait_upward_rain/`
- API workflows: `production/portrait_upward_rain/`
- ComfyUI canvases: `workflows/ui/H3D_PORTRAIT_UPWARD_RAIN_*_60S.json`
- Six production anchors: two characters and four locations; the repaired finale adds one state-specific bloomed-garden anchor
- Native draft: **352×640**, 12 steps
- Native final: **480×864**, 25 steps
- Delivery conform: **720×1280**, no crop

## Repository layout

```text
project*/                 story bibles, asset registries, shot manifests
production/               state ledgers, EDLs, API workflows, anchor jobs
workflows/ui/              importable ComfyUI workflow canvases
custom_nodes/              end-to-end workbench nodes, routes and UI
tools/                     compilers, validators, render/review utilities
assets/                    experiment anchor and review assets
runs/                      selected small experiment outputs and evidence
vendor/                    upstream H3 Director custom-node submodule
DIRECTOR_ARCHITECTURE_V5.md
PERFORMANCE_ARCHITECTURE.md
```

## Quick start

### 0. Install the end-to-end workbench

Link both custom-node packages into ComfyUI, set the project root, and copy the explanatory canvas into the user's workflow directory:

```bash
ln -s /path/to/long-form-video-director-agent/vendor/ComfyUI_MiniMaxH3_Director /path/to/ComfyUI/custom_nodes/ComfyUI_MiniMaxH3_Director
ln -s /path/to/long-form-video-director-agent/custom_nodes/ComfyUI_H3DirectorWorkbench /path/to/ComfyUI/custom_nodes/ComfyUI_H3DirectorWorkbench
export H3_DIRECTOR_PROJECT_ROOT=/path/to/long-form-video-director-agent
cp workflows/ui/H3D_END_TO_END_DIRECTOR_WORKBENCH.json /path/to/ComfyUI/user/default/workflows/
```

Restart ComfyUI, open `http://127.0.0.1:8188`, and load `H3D_END_TO_END_DIRECTOR_WORKBENCH` from Workflows. The purple **H3 Director** button opens `http://127.0.0.1:8188/h3d/workbench`, where the two 60-second presets can be edited and compiled. A successful compile creates six anchor jobs plus the H3 API workflow, 24-shot state ledger, and EDL under `workbench_runs/`. Queue anchors first, inspect them, and only then queue the 24-shot Draft.

### 1. Requirements

- Windows or Linux with Python 3.10+
- ComfyUI
- NVIDIA GPU with enough VRAM for the selected H3 quantization; experiments used an RTX 5090
- FFmpeg for final conform and splice tools
- OpenCV, NumPy, Pillow, and Requests for local review utilities
- MiniMax H3 model files required by the upstream custom node (not included)

Clone with the upstream custom node:

```bash
git clone --recurse-submodules https://github.com/max0989x/long-form-video-director-agent.git
cd long-form-video-director-agent
python -m pip install -r requirements.txt
```

If the repository was cloned without submodules:

```bash
git submodule update --init --recursive
```

Install or link `vendor/ComfyUI_MiniMaxH3_Director` into `ComfyUI/custom_nodes`, then place the H3 model files under the paths expected by that node.

This project also records the optional VRAM-cleanup patch used during the performance experiments. It removes duplicate between-segment cleanup calls and keeps a single pre-sample cleanup path:

```bash
git -C vendor/ComfyUI_MiniMaxH3_Director apply ../../patches/aimixer-pre-sample-cleanup.patch
```

### 2. Validate the checked-in portrait production contracts

```bash
python tools/validate_portrait_cases.py
```

Expected result: `"status": "passed"`, with 24 shots, 1440 target frames, 60 seconds, and six production anchors for each case.

H3 rounds a requested 60-frame shot to a legal 73-frame latent window. Do not trim 13×24 frames from the end of the whole movie: that would destroy the final shots. Conform each shot at its own boundary, then rotate and splice:

```bash
python tools/conform_director_cut.py raw.mp4 shot_manifest.json exact_raw.mp4 --ffmpeg /path/to/ffmpeg
python tools/conform_portrait.py exact_raw.mp4 exact_portrait.mp4 --profile draft --ffmpeg /path/to/ffmpeg
python tools/splice_repair_cut.py base.mp4 repair.mp4 shot_manifest.json repair.manifest.json output.mp4 --ffmpeg /path/to/ffmpeg
```

### 3. Rebuild a portrait API workflow

```bash
python tools/build_portrait_cases.py

python tools/director_compiler_v5.py \
  project_portrait_floor13/story_bible.json \
  project_portrait_floor13/shot_manifest.json \
  project_portrait_floor13/asset_registry.json \
  production/portrait_floor13 \
  --profile draft --seed 2026091901

python tools/build_anchor_bootstrap.py \
  project_portrait_floor13/story_bible.json \
  project_portrait_floor13/asset_registry.json \
  production/portrait_floor13/bootstrap \
  --seed 2026091900
```

Repeat with `--profile final` after the draft shots pass review. The checked-in `workflows/ui/*.json` files can be loaded directly into ComfyUI to inspect the generated graph.

### 4. Open a remote ComfyUI safely from Windows

The helper creates an SSH tunnel and never stores a password:

```powershell
.\tools\connect_remote_comfyui.ps1 `
  -HostName "your-gpu-host.example.com" `
  -SshPort 22 `
  -UserName "root"
```

ComfyUI then appears locally at `http://127.0.0.1:8188`. Keep the PowerShell window open while using it.

## Quality and performance policy

- Draft resolution and 12 steps are for story, identity, action, and geography checks only.
- Final resolution keeps 25 steps; lower-step tests changed object and pose trajectories.
- The model stays resident between segments when VRAM permits.
- Accepted takes are fingerprinted and reused; only rejected shots are rerun.
- Contact sheets and state-ledger checks are mandatory before a 60-second assembly is called successful.
- A compiled workflow is never reported as a rendered or visually accepted film.

## Upstream and licensing

Project-authored source code, workflows, and documentation are available under [Apache-2.0](LICENSE). See [NOTICE](NOTICE) for scope and upstream attribution.

The custom node under `vendor/ComfyUI_MiniMaxH3_Director` points to [AIMixer/ComfyUI_MiniMaxH3_Director](https://github.com/AIMixer/ComfyUI_MiniMaxH3_Director), licensed by its authors under Apache-2.0. Model weights and their licenses are separate and are not distributed here. Other files remain subject to their respective notices; verify model and output usage terms before production deployment.

## Experiment log

The experiment sequence is intentionally preserved, including failed attempts. EXP-0005 proved the quality failure of naive concatenation; EXP-0007 through EXP-0014 isolated transition and action failures; EXP-0015 established the speed architecture; EXP-0017 produced the first one-minute rendered milestone. EXP-0019 proved that technical completion still does not guarantee scripted action. EXP-0020 V3 validates location-first references, state-specific environment anchors, per-shot latent-window conform, and selective EDL replacement.
