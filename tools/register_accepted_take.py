#!/usr/bin/env python3
"""Register a QA-approved final clip for exact-fingerprint reuse."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import tempfile
from datetime import datetime, timezone
from pathlib import Path


def file_sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("speed_plan", type=Path)
    p.add_argument("shot_id")
    p.add_argument("clip", type=Path)
    p.add_argument("--notes", default="manual semantic and visual QA passed")
    a = p.parse_args()

    if not a.clip.is_file():
        raise SystemExit(f"clip not found: {a.clip}")
    plan = json.loads(a.speed_plan.read_text(encoding="utf-8"))
    matches = [row for row in plan["shots"] if row["shot_id"] == a.shot_id]
    if len(matches) != 1:
        raise SystemExit(f"shot not found or ambiguous: {a.shot_id}")
    row = matches[0]
    fingerprint = row.get("final_fingerprint")
    if not fingerprint:
        raise SystemExit(f"{a.shot_id} has no final workflow fingerprint")

    registry_path = a.speed_plan.parent / "accepted_takes.json"
    registry = json.loads(registry_path.read_text(encoding="utf-8")) if registry_path.exists() else {"version": 1, "takes": {}}
    registry.setdefault("takes", {})[a.shot_id] = {
        "fingerprint": fingerprint,
        "clip": str(a.clip.resolve()),
        "clip_sha256": file_sha256(a.clip),
        "accepted_at": datetime.now(timezone.utc).isoformat(),
        "notes": a.notes,
    }

    registry_path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(prefix=registry_path.name + ".", suffix=".tmp", dir=registry_path.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            json.dump(registry, handle, ensure_ascii=False, indent=2)
            handle.write("\n")
        os.replace(tmp_name, registry_path)
    finally:
        if os.path.exists(tmp_name):
            os.unlink(tmp_name)
    print(json.dumps({"registered": a.shot_id, "clip": str(a.clip), "fingerprint": fingerprint}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
