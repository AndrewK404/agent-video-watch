"""Stage 5: sample — ffmpeg uniform + scene-detect, then perceptual-hash dedup."""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from ytwatch.lib.ffmpeg import extract_frames_scene, extract_frames_uniform
from ytwatch.lib.phash import dedup_by_phash
from ytwatch.types import FrameRecord, SamplingPlan


@dataclass
class SampleResult:
    frames: list[FrameRecord]
    raw_count: int
    kept_count: int
    dropped_dedup: int


def sample_frames(
    video_path: Path,
    out_dir: Path,
    *,
    duration_s: float,
    plan: SamplingPlan,
) -> SampleResult:
    """Sample frames using uniform fps + scene change, then dedup."""
    uniform_dir = out_dir / "_uniform"
    scene_dir = out_dir / "_scene"

    uniform_files = extract_frames_uniform(
        video_path, uniform_dir, fps=plan.fps, width=plan.width
    )
    # Assign timestamps to uniform frames: index / fps gives the start of each window.
    uniform_candidates = [
        (p, (i + 0.5) / plan.fps, False)
        for i, p in enumerate(uniform_files)
        if (i + 0.5) / plan.fps <= duration_s
    ]

    scene_candidates: list[tuple[Path, float, bool]] = []
    if plan.use_scene_detect:
        scene_pairs = extract_frames_scene(
            video_path, scene_dir, threshold=plan.scene_threshold, width=plan.width
        )
        scene_candidates = [(p, ts, True) for p, ts in scene_pairs]

    merged = sorted(uniform_candidates + scene_candidates, key=lambda x: x[1])
    raw_count = len(merged)

    kept = dedup_by_phash(merged, threshold=plan.phash_threshold)

    # Rename kept files into a single sequential namespace under out_dir/frames/.
    final_dir = out_dir / "frames"
    final_dir.mkdir(parents=True, exist_ok=True)
    records: list[FrameRecord] = []
    for i, (src, ts, scene_change, phash) in enumerate(kept):
        dst = final_dir / f"{i:05d}.jpg"
        if src.resolve() != dst.resolve():
            src.replace(dst)
        records.append(
            FrameRecord(
                path=str(dst.relative_to(out_dir.parent)),
                ts=ts,
                phash=phash,
                scene_change=scene_change,
            )
        )

    # Clean up scratch dirs (kept files are already moved).
    for scratch in (uniform_dir, scene_dir):
        if scratch.exists():
            for leftover in scratch.glob("*.jpg"):
                try:
                    leftover.unlink()
                except OSError:
                    pass
            try:
                scratch.rmdir()
            except OSError:
                pass

    return SampleResult(
        frames=records,
        raw_count=raw_count,
        kept_count=len(records),
        dropped_dedup=raw_count - len(records),
    )
