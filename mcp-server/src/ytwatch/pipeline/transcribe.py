"""Stage 6: transcribe — captions first, faster-whisper fallback.

Each transcript segment is a (ts_start, ts_end, text, source) tuple. Whisper segments
are emitted directly from faster-whisper. Caption segments come from yt-dlp's
subtitle download (json3 format) — we parse them into the same shape.
"""
from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

from yt_dlp import YoutubeDL

from ytwatch.types import TextSource


@dataclass
class TranscriptSegment:
    ts_start: float
    ts_end: float
    text: str
    source: TextSource


def transcribe(
    url: str,
    audio_path: Path,
    work_dir: Path,
    *,
    has_captions: bool,
    captions_lang: str | None,
    whisper_model: str,
) -> list[TranscriptSegment]:
    if has_captions and captions_lang:
        segments = _try_captions(url, work_dir, captions_lang)
        if segments:
            return segments
    return _whisper(audio_path, whisper_model)


def _try_captions(url: str, work_dir: Path, lang: str) -> list[TranscriptSegment]:
    sub_dir = work_dir / "_subs"
    sub_dir.mkdir(parents=True, exist_ok=True)
    opts = {
        "quiet": True,
        "no_warnings": True,
        "skip_download": True,
        "writesubtitles": True,
        "writeautomaticsub": True,
        "subtitleslangs": [lang],
        "subtitlesformat": "json3",
        "outtmpl": str(sub_dir / "%(id)s.%(ext)s"),
    }
    try:
        with YoutubeDL(opts) as ydl:
            ydl.download([url])
    except Exception:
        return []

    json_files = list(sub_dir.glob("*.json3")) + list(sub_dir.glob("*.json"))
    if not json_files:
        return []

    try:
        data = json.loads(json_files[0].read_text())
    except Exception:
        return []

    events = data.get("events") or []
    out: list[TranscriptSegment] = []
    for ev in events:
        start_ms = ev.get("tStartMs")
        dur_ms = ev.get("dDurationMs") or 0
        segs = ev.get("segs") or []
        text = "".join(s.get("utf8", "") for s in segs).strip()
        if not text or start_ms is None:
            continue
        ts_start = float(start_ms) / 1000.0
        ts_end = ts_start + float(dur_ms) / 1000.0
        out.append(
            TranscriptSegment(
                ts_start=ts_start, ts_end=ts_end, text=text, source="captions"
            )
        )
    return out


def _whisper(audio_path: Path, model_name: str) -> list[TranscriptSegment]:
    from faster_whisper import WhisperModel

    model = WhisperModel(model_name, device="cpu", compute_type="int8")
    segments_iter, _info = model.transcribe(str(audio_path), vad_filter=True)
    out: list[TranscriptSegment] = []
    for seg in segments_iter:
        text = (seg.text or "").strip()
        if not text:
            continue
        out.append(
            TranscriptSegment(
                ts_start=float(seg.start),
                ts_end=float(seg.end),
                text=text,
                source="whisper",
            )
        )
    return out
