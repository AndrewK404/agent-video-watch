"""Thin wrappers around ffmpeg/ffprobe subprocesses."""
from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path


class FFmpegError(RuntimeError):
    pass


def _require(binary: str) -> str:
    path = shutil.which(binary)
    if not path:
        raise FFmpegError(f"{binary} not found on PATH")
    return path


def probe_duration(path: Path) -> float:
    """Return media duration in seconds via ffprobe."""
    ffprobe = _require("ffprobe")
    proc = subprocess.run(
        [
            ffprobe,
            "-v", "error",
            "-show_entries", "format=duration",
            "-of", "json",
            str(path),
        ],
        capture_output=True,
        text=True,
    )
    if proc.returncode != 0:
        raise FFmpegError(f"ffprobe failed: {proc.stderr.strip()}")
    return float(json.loads(proc.stdout)["format"]["duration"])


def extract_frames_uniform(
    source: Path,
    out_dir: Path,
    *,
    fps: float,
    width: int,
    quality: int = 3,
) -> list[Path]:
    """Extract frames at a uniform fps. Returns paths sorted by index."""
    ffmpeg = _require("ffmpeg")
    out_dir.mkdir(parents=True, exist_ok=True)
    pattern = out_dir / "u_%05d.jpg"
    proc = subprocess.run(
        [
            ffmpeg, "-y", "-hide_banner", "-loglevel", "error",
            "-i", str(source),
            "-vf", f"fps={fps},scale={width}:-1",
            "-q:v", str(quality),
            str(pattern),
        ],
        capture_output=True,
        text=True,
    )
    if proc.returncode != 0:
        raise FFmpegError(f"ffmpeg uniform extract failed: {proc.stderr.strip()}")
    return sorted(out_dir.glob("u_*.jpg"))


def extract_frames_scene(
    source: Path,
    out_dir: Path,
    *,
    threshold: float,
    width: int,
    quality: int = 3,
) -> list[tuple[Path, float]]:
    """Extract one frame per detected scene change. Returns (path, ts) pairs.

    Uses ffmpeg `select` filter and `showinfo` to recover timestamps.
    """
    ffmpeg = _require("ffmpeg")
    out_dir.mkdir(parents=True, exist_ok=True)
    pattern = out_dir / "s_%05d.jpg"
    proc = subprocess.run(
        [
            ffmpeg, "-y", "-hide_banner",
            "-i", str(source),
            "-vf", (
                f"select='gt(scene,{threshold})',"
                f"scale={width}:-1,"
                "showinfo"
            ),
            "-vsync", "vfr",
            "-q:v", str(quality),
            str(pattern),
        ],
        capture_output=True,
        text=True,
    )
    if proc.returncode != 0:
        raise FFmpegError(f"ffmpeg scene extract failed: {proc.stderr.strip()}")

    timestamps: list[float] = []
    for line in proc.stderr.splitlines():
        idx = line.find("pts_time:")
        if idx != -1:
            try:
                ts = float(line[idx + len("pts_time:"):].split()[0])
                timestamps.append(ts)
            except (ValueError, IndexError):
                continue

    files = sorted(out_dir.glob("s_*.jpg"))
    n = min(len(files), len(timestamps))
    return list(zip(files[:n], timestamps[:n]))
