"""Perceptual-hash dedup."""
from __future__ import annotations

from pathlib import Path

import imagehash
from PIL import Image


def phash_of(path: Path) -> imagehash.ImageHash:
    with Image.open(path) as img:
        return imagehash.phash(img)


def dedup_by_phash(
    candidates: list[tuple[Path, float, bool]],
    *,
    threshold: int,
) -> list[tuple[Path, float, bool, str]]:
    """Drop near-duplicate frames.

    Args:
        candidates: list of (path, ts, scene_change).
        threshold: max hamming distance to consider a duplicate.

    Returns: list of (path, ts, scene_change, phash_hex) kept frames, in input order.
        Scene-change frames are kept even if they would dedup against the previous one,
        because they often mark genuine cuts whose phash is coincidentally close.
    """
    kept: list[tuple[Path, float, bool, str]] = []
    kept_hashes: list[imagehash.ImageHash] = []

    for path, ts, scene_change in candidates:
        try:
            h = phash_of(path)
        except Exception:
            continue
        is_dup = False
        if not scene_change:
            for prev in kept_hashes:
                if (h - prev) <= threshold:
                    is_dup = True
                    break
        if is_dup:
            try:
                path.unlink(missing_ok=True)
            except OSError:
                pass
            continue
        kept.append((path, ts, scene_change, str(h)))
        kept_hashes.append(h)

    return kept
