"""Stage 1: discover — pull metadata, chapters, caption availability via yt-dlp.

No audio/video download here; we only call extract_info.
"""
from __future__ import annotations

from yt_dlp import YoutubeDL

from ytwatch.types import Chapter, VideoMeta

_YDL_INFO_OPTS = {
    "quiet": True,
    "no_warnings": True,
    "skip_download": True,
    "extract_flat": False,
}


def discover(url: str) -> VideoMeta:
    with YoutubeDL(_YDL_INFO_OPTS) as ydl:
        info = ydl.extract_info(url, download=False)
    return _to_meta(url, info)


def _to_meta(url: str, info: dict) -> VideoMeta:
    chapters_raw = info.get("chapters") or []
    chapters = [
        Chapter(
            start=float(c.get("start_time") or 0.0),
            end=float(c.get("end_time") or 0.0),
            title=str(c.get("title") or "").strip(),
        )
        for c in chapters_raw
        if c.get("title")
    ]

    subtitles = info.get("subtitles") or {}
    auto = info.get("automatic_captions") or {}
    captions_lang = _pick_caption_lang(subtitles) or _pick_caption_lang(auto)
    has_captions = captions_lang is not None

    return VideoMeta(
        video_id=str(info.get("id") or ""),
        url=url,
        title=str(info.get("title") or "").strip(),
        channel=str(info.get("channel") or info.get("uploader") or "").strip(),
        duration_s=float(info.get("duration") or 0.0),
        has_captions=has_captions,
        captions_lang=captions_lang,
        chapters=chapters,
        description=str(info.get("description") or ""),
    )


def _pick_caption_lang(tracks: dict) -> str | None:
    if not tracks:
        return None
    for pref in ("en", "en-US", "en-GB", "en-orig"):
        if pref in tracks:
            return pref
    return next(iter(tracks.keys()), None)
