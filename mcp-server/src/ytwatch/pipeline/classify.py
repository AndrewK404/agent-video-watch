"""Stage 2: classify — rule-based VideoType classifier for Stage 1 (lecture | vlog).

Heuristics:
- LONG (>= 15 min) + has chapters OR has lecture-ish keywords in title/channel → lecture.
- Long with low average word density (slow speech, lots of pauses) is a hint to lecture
  too, but we don't have transcripts yet at classify time; we rely on metadata.
- Everything else → vlog (Stage 1 fallback).

Returns a ClassifyResult with confidence and reasons.
"""
from __future__ import annotations

import re

from ytwatch.types import ClassifyResult, VideoMeta

LECTURE_KEYWORDS = re.compile(
    r"\b(lecture|seminar|workshop|tutorial|course|class\s*\d|chapter\s*\d|"
    r"part\s*\d|introduction\s+to|deep\s+dive|talk|keynote|conference|symposium)\b",
    re.IGNORECASE,
)

VLOG_KEYWORDS = re.compile(
    r"\b(vlog|day\s+in|haul|q&a|grwm|morning\s+routine|night\s+routine|"
    r"unboxing|reaction|prank|challenge|storytime|update)\b",
    re.IGNORECASE,
)

LECTURE_MIN_DURATION = 15 * 60


def classify(meta: VideoMeta) -> ClassifyResult:
    reasons: list[str] = []
    lecture_score = 0.0
    vlog_score = 0.0

    if meta.duration_s >= LECTURE_MIN_DURATION:
        lecture_score += 0.3
        reasons.append(f"duration {int(meta.duration_s)}s ≥ 15min")

    if meta.chapters and len(meta.chapters) >= 3:
        lecture_score += 0.35
        reasons.append(f"{len(meta.chapters)} chapters")

    text_blob = f"{meta.title}\n{meta.channel}\n{meta.description[:500]}"
    if LECTURE_KEYWORDS.search(text_blob):
        lecture_score += 0.25
        reasons.append("lecture-ish keywords in metadata")
    if VLOG_KEYWORDS.search(text_blob):
        vlog_score += 0.4
        reasons.append("vlog-ish keywords in metadata")

    if meta.duration_s < 8 * 60:
        vlog_score += 0.2
        reasons.append(f"short duration {int(meta.duration_s)}s")

    if lecture_score >= vlog_score and lecture_score >= 0.4:
        confidence = min(0.95, lecture_score)
        return ClassifyResult(video_type="lecture", confidence=confidence, reasons=reasons)
    if vlog_score >= 0.3:
        confidence = min(0.95, vlog_score)
        return ClassifyResult(video_type="vlog", confidence=confidence, reasons=reasons)
    return ClassifyResult(video_type="vlog", confidence=0.3, reasons=reasons + ["fallback"])
