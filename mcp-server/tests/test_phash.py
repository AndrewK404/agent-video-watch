from pathlib import Path

from PIL import Image, ImageDraw

from ytwatch.lib.phash import dedup_by_phash


def _checkerboard(path: Path, *, tile: int = 8, color: tuple[int, int, int] = (255, 255, 255)) -> None:
    img = Image.new("RGB", (64, 64), (0, 0, 0))
    draw = ImageDraw.Draw(img)
    for y in range(0, 64, tile):
        for x in range(0, 64, tile):
            if ((x // tile) + (y // tile)) % 2 == 0:
                draw.rectangle([x, y, x + tile - 1, y + tile - 1], fill=color)
    img.save(path)


def _stripes(path: Path) -> None:
    img = Image.new("RGB", (64, 64), (0, 0, 0))
    draw = ImageDraw.Draw(img)
    for x in range(0, 64, 4):
        draw.line([(x, 0), (x, 64)], fill=(255, 255, 255), width=2)
    img.save(path)


def test_dedup_drops_near_identical(tmp_path: Path):
    p1 = tmp_path / "a.jpg"
    p2 = tmp_path / "b.jpg"  # identical structure
    p3 = tmp_path / "c.jpg"  # different structure
    _checkerboard(p1)
    _checkerboard(p2)
    _stripes(p3)

    kept = dedup_by_phash(
        [(p1, 0.0, False), (p2, 1.0, False), (p3, 2.0, False)],
        threshold=6,
    )
    paths = [k[0].name for k in kept]
    assert "a.jpg" in paths
    assert "c.jpg" in paths
    assert "b.jpg" not in paths


def test_scene_change_frames_are_always_kept(tmp_path: Path):
    p1 = tmp_path / "a.jpg"
    p2 = tmp_path / "b.jpg"
    _checkerboard(p1)
    _checkerboard(p2)

    kept = dedup_by_phash(
        [(p1, 0.0, False), (p2, 1.0, True)],
        threshold=6,
    )
    assert len(kept) == 2
