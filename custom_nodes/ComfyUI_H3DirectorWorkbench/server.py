from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import uuid
from datetime import datetime
from pathlib import Path

from aiohttp import ClientSession, web
from server import PromptServer

from .nodes import project_root


HERE = Path(__file__).resolve().parent
SAFE_SLUG = re.compile(r"^[A-Za-z0-9_.-]+$")


def _json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def _preset_dir(slug: str) -> Path:
    if not SAFE_SLUG.fullmatch(slug):
        raise web.HTTPBadRequest(text="invalid preset")
    root = project_root()
    folder = (root / slug).resolve()
    if root not in folder.parents or not folder.is_dir():
        raise web.HTTPNotFound(text="preset not found")
    return folder


def _run(cmd: list[str], cwd: Path) -> str:
    proc = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, check=False)
    if proc.returncode:
        raise web.HTTPBadRequest(text=(proc.stderr or proc.stdout)[-8000:])
    return proc.stdout.strip()


@PromptServer.instance.routes.get("/h3d/workbench")
async def workbench(_request):
    return web.FileResponse(HERE / "web" / "workbench.html")


@PromptServer.instance.routes.get("/h3d/api/presets")
async def presets(_request):
    root = project_root()
    items = []
    for folder in sorted(root.glob("project_*")):
        try:
            story = _json(folder / "story_bible.json")
            manifest = _json(folder / "shot_manifest.json")
            _json(folder / "asset_registry.json")
        except Exception:
            continue
        items.append({
            "slug": folder.name,
            "title": story.get("title", folder.name),
            "style": story.get("format", ""),
            "shots": len(manifest.get("shots", [])),
            "seconds": manifest.get("total_duration_seconds"),
        })
    return web.json_response({"root": str(root), "presets": items})


@PromptServer.instance.routes.get("/h3d/api/project")
async def load_project(request):
    folder = _preset_dir(request.query.get("slug", ""))
    return web.json_response({
        "story": _json(folder / "story_bible.json"),
        "registry": _json(folder / "asset_registry.json"),
        "manifest": _json(folder / "shot_manifest.json"),
    })


@PromptServer.instance.routes.post("/h3d/api/compile")
async def compile_project(request):
    body = await request.json()
    root = project_root()
    profile = body.get("profile", "draft")
    if profile not in {"draft", "final"}:
        raise web.HTTPBadRequest(text="profile must be draft or final")
    seed = int(body.get("seed", 42))
    run_id = datetime.now().strftime("%Y%m%d-%H%M%S") + "-" + uuid.uuid4().hex[:6]
    run_dir = root / "workbench_runs" / run_id
    run_dir.mkdir(parents=True, exist_ok=False)
    for name, key in (("story_bible.json", "story"), ("asset_registry.json", "registry"), ("shot_manifest.json", "manifest")):
        payload = body.get(key)
        if not isinstance(payload, dict):
            raise web.HTTPBadRequest(text=f"{key} must be a JSON object")
        (run_dir / name).write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    compiled = run_dir / "compiled"
    output = _run([
        sys.executable, str(root / "tools" / "director_compiler_v5.py"),
        "--profile", profile, "--seed", str(seed),
        str(run_dir / "story_bible.json"), str(run_dir / "shot_manifest.json"),
        str(run_dir / "asset_registry.json"), str(compiled),
    ], root)
    anchors = run_dir / "anchors"
    _run([
        sys.executable, str(root / "tools" / "build_anchor_bootstrap.py"), "--seed", str(seed),
        str(run_dir / "story_bible.json"), str(run_dir / "asset_registry.json"), str(anchors),
    ], root)
    run_meta = {
        "run_id": run_id,
        "profile": profile,
        "seed": seed,
        "created_at": datetime.now().isoformat(timespec="seconds"),
        "run_dir": str(run_dir),
        "api_workflow": str(compiled / f"workflow_{profile}.json"),
        "state_ledger": str(compiled / "state_ledger.json"),
        "edl": str(compiled / "edit_decision_list.json"),
        "anchor_index": str(anchors / "index.json"),
        "compiler": output,
    }
    (run_dir / "run.json").write_text(json.dumps(run_meta, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return web.json_response(run_meta)


async def _post_prompt(prompt: dict):
    async with ClientSession() as session:
        async with session.post("http://127.0.0.1:8188/prompt", json={"prompt": prompt, "client_id": str(uuid.uuid4())}) as response:
            text = await response.text()
            if response.status >= 400:
                raise web.HTTPBadRequest(text=text)
            return json.loads(text)


def _run_dir(run_id: str) -> Path:
    if not SAFE_SLUG.fullmatch(run_id):
        raise web.HTTPBadRequest(text="invalid run id")
    root = project_root()
    folder = (root / "workbench_runs" / run_id).resolve()
    if (root / "workbench_runs").resolve() not in folder.parents or not folder.is_dir():
        raise web.HTTPNotFound(text="run not found")
    return folder


@PromptServer.instance.routes.post("/h3d/api/queue")
async def queue_stage(request):
    body = await request.json()
    folder = _run_dir(body.get("run_id", ""))
    stage = body.get("stage", "draft")
    queued = []
    if stage == "anchors":
        index = _json(folder / "anchors" / "index.json")
        entries = index.get("workflows", []) if isinstance(index, dict) and "workflows" in index else list(index.values())
        for item in entries:
            workflow_name = item if isinstance(item, str) else item.get("workflow") or item.get("file")
            if not workflow_name:
                continue
            queued.append(await _post_prompt(_json(folder / "anchors" / Path(workflow_name).name)))
    elif stage in {"draft", "final"}:
        queued.append(await _post_prompt(_json(folder / "compiled" / f"workflow_{stage}.json")))
    elif stage == "repair":
        queued.append(await _post_prompt(_json(folder / "repair" / "workflow_repair.json")))
    else:
        raise web.HTTPBadRequest(text="stage must be anchors, draft, final or repair")
    return web.json_response({"run_id": body["run_id"], "stage": stage, "queued": queued})


@PromptServer.instance.routes.post("/h3d/api/repair")
async def build_repair(request):
    body = await request.json()
    folder = _run_dir(body.get("run_id", ""))
    shot_prompts = body.get("shots")
    if not isinstance(shot_prompts, dict) or not shot_prompts:
        raise web.HTTPBadRequest(text="shots must be a non-empty {shot_id: repair_prompt} object")
    manifest = _json(folder / "shot_manifest.json")
    known = {shot["shot_id"] for shot in manifest.get("shots", [])}
    unknown = sorted(set(shot_prompts) - known)
    if unknown:
        raise web.HTTPBadRequest(text="unknown shot ids: " + ", ".join(unknown))
    run_meta = _json(folder / "run.json")
    repair_dir = folder / "repair"
    repair_dir.mkdir(parents=True, exist_ok=True)
    plan = {
        "seed": int(body.get("seed", run_meta.get("seed", 42) + 1000)),
        "output_prefix": body.get("output_prefix") or f"video/workbench/{body['run_id']}_REPAIR",
        "shots": {sid: str(prompt).strip() for sid, prompt in shot_prompts.items()},
    }
    (repair_dir / "repair_plan.json").write_text(json.dumps(plan, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    output = repair_dir / "workflow_repair.json"
    _run([
        sys.executable, str(project_root() / "tools" / "build_repair_workflow_v5.py"),
        run_meta["api_workflow"], str(folder / "shot_manifest.json"),
        str(repair_dir / "repair_plan.json"), str(output),
    ], project_root())
    result = {
        "run_id": body["run_id"], "repair_workflow": str(output),
        "repair_manifest": str(output.with_suffix(".manifest.json")),
        "shot_ids": list(shot_prompts), "seed": plan["seed"],
    }
    (repair_dir / "review_and_repair.json").write_text(json.dumps({"review": body.get("review", {}), **result}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return web.json_response(result)


def _safe_media_path(value: str, folder: Path) -> Path:
    path = Path(value).expanduser().resolve()
    comfy_output = Path(os.environ.get("H3_DIRECTOR_COMFY_OUTPUT", "/root/autodl-tmp/ComfyUI/output")).resolve()
    if not path.is_file() or not any(base == path or base in path.parents for base in (folder.resolve(), comfy_output)):
        raise web.HTTPBadRequest(text="source video must exist inside this run or ComfyUI/output")
    return path


@PromptServer.instance.routes.post("/h3d/api/conform")
async def conform_master(request):
    body = await request.json()
    folder = _run_dir(body.get("run_id", ""))
    source = _safe_media_path(str(body.get("source", "")), folder)
    profile = body.get("profile", "draft")
    if profile not in {"draft", "final", "delivery"}:
        raise web.HTTPBadRequest(text="profile must be draft, final or delivery")
    master = folder / "master"
    master.mkdir(parents=True, exist_ok=True)
    exact_raw = master / "exact_60s_raw.mp4"
    exact_portrait = master / f"exact_60s_portrait_{profile}.mp4"
    ffmpeg = body.get("ffmpeg") or os.environ.get("H3_DIRECTOR_FFMPEG", "")
    conform_cmd = [
        sys.executable, str(project_root() / "tools" / "conform_director_cut.py"),
        str(source), str(folder / "shot_manifest.json"), str(exact_raw),
    ]
    if ffmpeg:
        conform_cmd += ["--ffmpeg", ffmpeg]
    _run(conform_cmd, project_root())
    portrait_cmd = [
        sys.executable, str(project_root() / "tools" / "conform_portrait.py"),
        str(exact_raw), str(exact_portrait), "--profile", profile,
    ]
    if ffmpeg:
        portrait_cmd += ["--ffmpeg", ffmpeg]
    _run(portrait_cmd, project_root())
    result = {"run_id": body["run_id"], "source": str(source), "exact_raw": str(exact_raw), "master": str(exact_portrait)}
    (master / "master.json").write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return web.json_response(result)


@PromptServer.instance.routes.get("/h3d/api/status")
async def status(request):
    prompt_ids = [item for item in request.query.get("prompt_ids", "").split(",") if item]
    async with ClientSession() as session:
        async with session.get("http://127.0.0.1:8188/queue") as response:
            queue = await response.json()
        history = {}
        for prompt_id in prompt_ids[:64]:
            async with session.get(f"http://127.0.0.1:8188/history/{prompt_id}") as response:
                history[prompt_id] = await response.json()
    return web.json_response({"queue": queue, "history": history})


@PromptServer.instance.routes.get("/h3d/api/runs")
async def runs(_request):
    root = project_root() / "workbench_runs"
    items = []
    if root.is_dir():
        for path in sorted(root.glob("*/run.json"), reverse=True)[:30]:
            try:
                items.append(_json(path))
            except Exception:
                pass
    return web.json_response({"runs": items})
