"""Stage 7: align — merge frames + transcript + chapters into the VideoIndex JSONL."""
from __future__ import annotations

import json
from dataclasses import asdict
from pathlib import Path

from ytwatch.pipeline.transcribe import TranscriptSegment
from ytwatch.types import Chapter, FrameRecord, Segment


def write_video_index(
    *,
    out_path: Path,
    header: dict,
    transcript: list[TranscriptSegment],
    frames: list[FrameRecord],
    chapters: list[Chapter],
) -> int:
    """Write JSONL with one header record + one record per transcript segment.

    Frames are attached to whichever transcript segment contains their timestamp.
    Orphan frames (no transcript segment) are attached to the nearest segment.
    """
    seg_records: list[Segment] = []
    for i, tseg in enumerate(transcript):
        seg_records.append(
            Segment(
                id=f"seg_{i:04d}",
                ts_start=tseg.ts_start,
                ts_end=tseg.ts_end,
                text=tseg.text,
                text_source=tseg.source,
                chapter=_chapter_of(tseg.ts_start, chapters),
                frames=[],
            )
        )

    if seg_records:
        for f in frames:
            idx = _find_segment_index(f.ts, seg_records)
            seg_records[idx].frames.append(f)

    with out_path.open("w", encoding="utf-8") as fh:
        fh.write(json.dumps({"kind": "header", **header}, ensure_ascii=False) + "\n")
        for seg in seg_records:
            fh.write(json.dumps(asdict(seg), ensure_ascii=False) + "\n")

    return len(seg_records)


def _chapter_of(ts: float, chapters: list[Chapter]) -> str | None:
    for ch in chapters:
        if ch.start <= ts < ch.end:
            return ch.title
    return None


def _find_segment_index(ts: float, segs: list[Segment]) -> int:
    for i, s in enumerate(segs):
        if s.ts_start <= ts < s.ts_end:
            return i
    # Before first or after last → clamp
    if ts < segs[0].ts_start:
        return 0
    return len(segs) - 1
