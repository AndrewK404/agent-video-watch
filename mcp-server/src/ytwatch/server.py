"""FastMCP server — Stage 1 tools: yt_inspect, yt_process, yt_frames."""
from __future__ import annotations

import json
import logging
from dataclasses import asdict
from pathlib import Path
from typing import Any

from fastmcp import FastMCP

from ytwatch.cache import manifest
from ytwatch.config import POLICY_VERSION, session_dir
from ytwatch.lib.ffmpeg import probe_duration
from ytwatch.pipeline import align, classify, discover, fetch, policy, sample, transcribe
from ytwatch.store import sqlite as store
from ytwatch.types import SamplingPlan, VideoMeta

log = logging.getLogger("ytwatch")
mcp = FastMCP("ytwatch")


def _session_id(video_id: str) -> str:
    return f"yt_{video_id}_v{POLICY_VERSION}"


def _meta_dict(meta: VideoMeta) -> dict[str, Any]:
    d = asdict(meta)
    d["chapters"] = [asdict(c) for c in meta.chapters]
    return d


@mcp.tool()
def yt_inspect(url: str) -> dict[str, Any]:
    """Discover metadata, classify the video type, and return the planned sampling
    strategy + frame estimate. Does NOT download anything.

    Returns:
        {meta, video_type, type_confidence, plan, estimated_frames, would_use_captions}
    """
    meta = discover.discover(url)
    cls = classify.classify(meta)
    base_plan = policy.plan_for(cls.video_type)
    tuned = policy.tighten_to_budget(base_plan, meta.duration_s)
    est = policy.estimate_frames(tuned, meta.duration_s)
    return {
        "meta": _meta_dict(meta),
        "video_type": cls.video_type,
        "type_confidence": cls.confidence,
        "classify_reasons": cls.reasons,
        "plan": tuned.to_dict(),
        "estimated_frames_upper_bound": est,
        "would_use_captions": meta.has_captions,
        "captions_lang": meta.captions_lang,
    }


@mcp.tool()
def yt_process(url: str, plan_override: dict[str, Any] | None = None) -> dict[str, Any]:
    """Run the full pipeline: discover → classify → policy → fetch → sample →
    transcribe → align. Idempotent per (url, policy_version).

    Args:
        url: YouTube URL.
        plan_override: optional partial SamplingPlan dict (e.g. {"fps": 0.5}).

    Returns:
        {session_id, index_path, header}
    """
    meta = discover.discover(url)
    cls = classify.classify(meta)
    base_plan = policy.plan_for(cls.video_type)
    plan = policy.tighten_to_budget(base_plan, meta.duration_s)
    if plan_override:
        plan = SamplingPlan(**{**plan.to_dict(), **plan_override})

    sid = _session_id(meta.video_id)
    sdir = session_dir(sid)
    index_path = sdir / "index.jsonl"

    if manifest.is_done(sdir, "align", plan) and index_path.exists():
        header = _read_header(index_path)
        return {
            "session_id": sid,
            "index_path": str(index_path),
            "header": header,
            "cache": "hit",
        }

    audio_path = fetch.fetch_audio(url, sdir)
    manifest.mark_done(sdir, "fetch_audio")

    video_path = fetch.fetch_video_low_res(url, sdir)
    duration_s = meta.duration_s or probe_duration(video_path)

    sample_result = sample.sample_frames(
        video_path, sdir, duration_s=duration_s, plan=plan
    )
    manifest.mark_done(sdir, "sample", plan)

    transcript_segments = transcribe.transcribe(
        url,
        audio_path,
        sdir,
        has_captions=meta.has_captions,
        captions_lang=meta.captions_lang,
        whisper_model=plan.whisper_model,
    )
    manifest.mark_done(sdir, "transcribe", plan)

    text_sources = {s.source for s in transcript_segments}
    header = {
        "session_id": sid,
        "url": url,
        "video_id": meta.video_id,
        "title": meta.title,
        "channel": meta.channel,
        "duration_s": meta.duration_s,
        "video_type": cls.video_type,
        "type_confidence": cls.confidence,
        "plan": plan.to_dict(),
        "chapters": [asdict(c) for c in meta.chapters],
        "stats": {
            "frames_raw": sample_result.raw_count,
            "frames_kept": sample_result.kept_count,
            "frames_dropped_dedup": sample_result.dropped_dedup,
            "transcript_sources": sorted(text_sources),
            "transcript_segments": len(transcript_segments),
        },
    }
    align.write_video_index(
        out_path=index_path,
        header=header,
        transcript=transcript_segments,
        frames=sample_result.frames,
        chapters=meta.chapters,
    )
    manifest.mark_done(sdir, "align", plan)

    store.upsert_session(
        session_id=sid,
        url=url,
        video_id=meta.video_id,
        title=meta.title,
        channel=meta.channel,
        video_type=cls.video_type,
        duration_s=meta.duration_s,
    )

    return {
        "session_id": sid,
        "index_path": str(index_path),
        "header": header,
        "cache": "miss",
    }


@mcp.tool()
def yt_frames(
    session_id: str,
    start_ts: float,
    end_ts: float,
    max_n: int = 20,
) -> dict[str, Any]:
    """Return frames whose timestamps fall in [start_ts, end_ts], up to max_n.

    Frame paths are returned relative to session_dir; use them directly in vision
    LLM calls.
    """
    sdir = session_dir(session_id)
    index_path = sdir / "index.jsonl"
    if not index_path.exists():
        return {"error": f"no index for session {session_id}", "frames": []}

    frames: list[dict[str, Any]] = []
    with index_path.open() as fh:
        for line in fh:
            try:
                rec = json.loads(line)
            except json.JSONDecodeError:
                continue
            if rec.get("kind") == "header":
                continue
            for f in rec.get("frames", []):
                if start_ts <= f["ts"] <= end_ts:
                    frames.append({
                        "absolute_path": str((sdir.parent / f["path"]).resolve()),
                        "ts": f["ts"],
                        "phash": f["phash"],
                        "scene_change": f.get("scene_change", False),
                        "segment_id": rec.get("id"),
                        "chapter": rec.get("chapter"),
                    })
    frames.sort(key=lambda x: x["ts"])
    if len(frames) > max_n:
        # Even sampling across the range
        step = len(frames) / max_n
        frames = [frames[int(i * step)] for i in range(max_n)]
    return {"frames": frames, "count": len(frames)}


def _read_header(index_path: Path) -> dict[str, Any]:
    with index_path.open() as fh:
        first = fh.readline()
    try:
        return json.loads(first)
    except json.JSONDecodeError:
        return {}


def main() -> None:
    logging.basicConfig(level=logging.INFO)
    mcp.run()


if __name__ == "__main__":
    main()
