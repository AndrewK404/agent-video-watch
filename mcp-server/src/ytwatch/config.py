"""Defaults and paths."""
from __future__ import annotations

import os
from pathlib import Path

from platformdirs import user_data_dir

POLICY_VERSION = 1

DATA_ROOT = Path(os.environ.get("YTWATCH_DATA_DIR") or user_data_dir("ytwatch"))
SESSIONS_DIR = DATA_ROOT / "sessions"
SQLITE_PATH = DATA_ROOT / "index.sqlite"

MAX_FRAMES_DEFAULT = 400
LONG_VIDEO_SECONDS = 30 * 60


def session_dir(session_id: str) -> Path:
    d = SESSIONS_DIR / session_id
    d.mkdir(parents=True, exist_ok=True)
    return d


def ensure_dirs() -> None:
    SESSIONS_DIR.mkdir(parents=True, exist_ok=True)
