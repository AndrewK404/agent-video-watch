"""Stage 4: fetch — yt-dlp -f ba audio-only download.

Stage 1 only fetches audio; frames in Stage 1 are extracted by downloading a
low-resolution video stream once and reusing it. This keeps the file under control
without forcing 'best quality' downloads for talking-head vlogs.
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from yt_dlp import YoutubeDL


@dataclass
class FetchedMedia:
    audio_path: Path
    video_path: Path


def fetch_audio(url: str, out_dir: Path) -> Path:
    out_dir.mkdir(parents=True, exist_ok=True)
    target = out_dir / "audio.m4a"
    if target.exists() and target.stat().st_size > 0:
        return target
    opts = {
        "quiet": True,
        "no_warnings": True,
        "format": "ba[ext=m4a]/ba/bestaudio",
        "outtmpl": str(out_dir / "audio.%(ext)s"),
        "noplaylist": True,
        "overwrites": True,
    }
    with YoutubeDL(opts) as ydl:
        ydl.download([url])
    # yt-dlp may pick a different ext; normalise to audio.m4a
    cands = sorted(out_dir.glob("audio.*"))
    if not cands:
        raise RuntimeError("yt-dlp completed but no audio file found")
    src = cands[0]
    if src.suffix != ".m4a":
        src.rename(target)
        return target
    return src


def fetch_video_low_res(url: str, out_dir: Path) -> Path:
    """Download a single low-res video file for frame extraction.

    Uses `yt-dlp -S +res` to prefer the SMALLEST available video stream — for vlogs
    we don't need 4K. Lecture/tutorial policies will re-fetch a higher-res segment
    later if the agent requests it via Stage-2 yt_segment.
    """
    out_dir.mkdir(parents=True, exist_ok=True)
    target = out_dir / "video.mp4"
    if target.exists() and target.stat().st_size > 0:
        return target
    opts = {
        "quiet": True,
        "no_warnings": True,
        "format": "bv*[vcodec^=avc1][height<=480]+ba/bv*[height<=480]+ba/best[height<=480]/best",
        "format_sort": ["+res", "+size"],
        "outtmpl": str(out_dir / "video.%(ext)s"),
        "noplaylist": True,
        "merge_output_format": "mp4",
        "overwrites": True,
    }
    with YoutubeDL(opts) as ydl:
        ydl.download([url])
    cands = sorted(out_dir.glob("video.*"))
    if not cands:
        raise RuntimeError("yt-dlp completed but no video file found")
    src = cands[0]
    if src.suffix != ".mp4":
        src.rename(target)
        return target
    return src
