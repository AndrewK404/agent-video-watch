"""Per-session manifest — records which pipeline stages have produced outputs.

Stage 1 keeps it minimal: just a JSON file with flags + plan hash. Stage 2 will
expand this into a richer cache key system (resolution, fps, segment ranges).
"""
from __future__ import annotations

import hashlib
import json
from dataclasses import asdict
from pathlib import Path

from ytwatch.types import SamplingPlan


def plan_hash(plan: SamplingPlan) -> str:
    payload = json.dumps(plan.to_dict(), sort_keys=True).encode()
    return hashlib.sha256(payload).hexdigest()[:12]


def load(session_dir: Path) -> dict:
    p = session_dir / "manifest.json"
    if not p.exists():
        return {}
    try:
        return json.loads(p.read_text())
    except Exception:
        return {}


def save(session_dir: Path, manifest: dict) -> None:
    p = session_dir / "manifest.json"
    p.write_text(json.dumps(manifest, indent=2, ensure_ascii=False))


def mark_done(session_dir: Path, stage: str, plan: SamplingPlan | None = None) -> None:
    m = load(session_dir)
    m.setdefault("stages", {})[stage] = {
        "done": True,
        "plan_hash": plan_hash(plan) if plan else None,
    }
    save(session_dir, m)


def is_done(session_dir: Path, stage: str, plan: SamplingPlan | None = None) -> bool:
    m = load(session_dir)
    entry = (m.get("stages") or {}).get(stage)
    if not entry or not entry.get("done"):
        return False
    if plan is None:
        return True
    return entry.get("plan_hash") == plan_hash(plan)
