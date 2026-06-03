"""SQLite session index — quick lookup by URL or session_id."""
from __future__ import annotations

import sqlite3
import time
from contextlib import contextmanager

from ytwatch.config import SQLITE_PATH, ensure_dirs

_SCHEMA = """
CREATE TABLE IF NOT EXISTS sessions (
    session_id  TEXT PRIMARY KEY,
    url         TEXT NOT NULL,
    video_id    TEXT NOT NULL,
    title       TEXT,
    channel     TEXT,
    video_type  TEXT,
    duration_s  REAL,
    created_at  REAL NOT NULL,
    updated_at  REAL NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_sessions_url ON sessions(url);
CREATE INDEX IF NOT EXISTS idx_sessions_video_id ON sessions(video_id);
"""


@contextmanager
def _conn():
    ensure_dirs()
    SQLITE_PATH.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(SQLITE_PATH)
    try:
        con.executescript(_SCHEMA)
        yield con
        con.commit()
    finally:
        con.close()


def upsert_session(
    *,
    session_id: str,
    url: str,
    video_id: str,
    title: str,
    channel: str,
    video_type: str,
    duration_s: float,
) -> None:
    now = time.time()
    with _conn() as con:
        con.execute(
            """
            INSERT INTO sessions(session_id, url, video_id, title, channel,
                                 video_type, duration_s, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(session_id) DO UPDATE SET
                title=excluded.title,
                channel=excluded.channel,
                video_type=excluded.video_type,
                duration_s=excluded.duration_s,
                updated_at=excluded.updated_at
            """,
            (session_id, url, video_id, title, channel, video_type, duration_s, now, now),
        )


def find_by_url(url: str) -> dict | None:
    with _conn() as con:
        cur = con.execute(
            "SELECT session_id, url, video_id, title, channel, video_type, duration_s "
            "FROM sessions WHERE url = ? ORDER BY updated_at DESC LIMIT 1",
            (url,),
        )
        row = cur.fetchone()
    if not row:
        return None
    keys = ["session_id", "url", "video_id", "title", "channel", "video_type", "duration_s"]
    return dict(zip(keys, row))
