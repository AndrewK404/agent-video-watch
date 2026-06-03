"""Stage 3: policy — VideoType → SamplingPlan, with budget tightening."""
from __future__ import annotations

from dataclasses import replace

from ytwatch.config import MAX_FRAMES_DEFAULT
from ytwatch.types import SamplingPlan, VideoType

_PLANS: dict[VideoType, SamplingPlan] = {
    "lecture": SamplingPlan(
        fps=0.2,
        width=1600,
        phash_threshold=4,
        whisper_model="medium",
        use_scene_detect=True,
        scene_threshold=0.15,
    ),
    "vlog": SamplingPlan(
        fps=0.4,
        width=640,
        phash_threshold=18,
        whisper_model="small",
        use_scene_detect=False,
        scene_threshold=0.4,
    ),
    "unknown": SamplingPlan(
        fps=0.3,
        width=854,
        phash_threshold=10,
        whisper_model="small",
        use_scene_detect=True,
        scene_threshold=0.3,
    ),
}


def plan_for(video_type: VideoType) -> SamplingPlan:
    return _PLANS[video_type]


def estimate_frames(plan: SamplingPlan, duration_s: float) -> int:
    """Pre-dedup upper bound — actual kept count will be lower after pHash dedup."""
    uniform = int(plan.fps * duration_s)
    scene = int(duration_s * 0.05) if plan.use_scene_detect else 0
    return uniform + scene


def tighten_to_budget(
    plan: SamplingPlan,
    duration_s: float,
    max_frames: int = MAX_FRAMES_DEFAULT,
) -> SamplingPlan:
    """Reduce fps and raise dedup threshold until estimate ≤ max_frames."""
    current = plan
    for _ in range(6):
        if estimate_frames(current, duration_s) <= max_frames:
            return current
        new_fps = current.fps / 2 if current.fps > 0.05 else current.fps
        new_threshold = min(current.phash_threshold + 4, 24)
        current = replace(current, fps=new_fps, phash_threshold=new_threshold)
    return current
