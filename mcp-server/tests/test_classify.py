from ytwatch.pipeline.classify import classify
from ytwatch.types import Chapter, VideoMeta


def _meta(**kwargs) -> VideoMeta:
    base = dict(
        video_id="x", url="https://y", title="", channel="", duration_s=0.0,
        has_captions=False, captions_lang=None, chapters=[], description="",
    )
    base.update(kwargs)
    return VideoMeta(**base)


def test_long_video_with_chapters_is_lecture():
    meta = _meta(
        title="Lecture 4 — Backpropagation",
        duration_s=60 * 60,
        chapters=[
            Chapter(0, 200, "Intro"),
            Chapter(200, 1200, "Chain rule"),
            Chapter(1200, 3600, "Worked example"),
        ],
    )
    result = classify(meta)
    assert result.video_type == "lecture"
    assert result.confidence > 0.5


def test_short_haul_video_is_vlog():
    meta = _meta(
        title="huge clothing haul ✨",
        channel="Daily Vlogger",
        duration_s=8 * 60,
        description="my november haul, hope you enjoy!",
    )
    result = classify(meta)
    assert result.video_type == "vlog"


def test_unknown_falls_back_to_vlog():
    meta = _meta(title="random", duration_s=5 * 60)
    result = classify(meta)
    assert result.video_type == "vlog"
    assert result.confidence <= 0.5
