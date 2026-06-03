"""Data types shared across pipeline stages."""
from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any, Literal

VideoType = Literal["lecture", "vlog", "unknown"]
TextSource = Literal["captions", "whisper"]


@dataclass
class Chapter:
    start: float
    end: float
    title: str


@dataclass
class VideoMeta:
    video_id: str
    url: str
    title: str
    channel: str
    duration_s: float
    has_captions: bool
    captions_lang: str | None = None
    chapters: list[Chapter] = field(default_factory=list)
    description: str = ""
    avg_words_per_second: float | None = None


@dataclass
class SamplingPlan:
    fps: float
    width: int
    phash_threshold: int
    whisper_model: str
    use_scene_detect: bool = True
    scene_threshold: float = 0.25

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class ClassifyResult:
    video_type: VideoType
    confidence: float
    reasons: list[str] = field(default_factory=list)


@dataclass
class FrameRecord:
    path: str
    ts: float
    phash: str
    scene_change: bool = False


@dataclass
class Segment:
    id: str
    ts_start: float
    ts_end: float
    text: str
    text_source: TextSource
    chapter: str | None = None
    frames: list[FrameRecord] = field(default_factory=list)
