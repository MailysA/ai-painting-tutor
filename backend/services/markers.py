"""Where each colour of a step goes: a point on the picture of the step, to print the number of the colour there.

Drawn tutorials have flat colours, so the places are found: the picture is compared with the one of the step before,
each changed pixel goes to its colour, and the number to the middle of the widest area.

This does not work on the reconstructed paintings: their intermediate pictures do not have the colours of the
palette, and most numbers would be at a wrong place. Their places are set by hand, picture and text side by side, in
knowledge/colour_places.json. A colour that is not visible on the picture gets no number.
"""

from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image, ImageChops, ImageFilter
from pydantic import BaseModel

from backend.config import PROJECT_ROOT
from backend.schemas.course import Course
from backend.services import storage

PLACES = PROJECT_ROOT / "knowledge" / "colour_places.json"
SIZE = 360  # longest side of the pictures compared
CHANGED = 8  # difference (0-255) above which a pixel was painted in this step (Chrome smooths the same edge a little differently from one sheet to the next)
SAME = 10  # above, a pixel is none of the colours of the step (the soft edges between two shapes)
APART = 0.085  # numbers never overlap (share of the longest side)
EDGE = 0.035  # and stay whole inside the picture
SECOND = 0.6  # a second area gets the number too when it is at least this wide, compared with the first


class Marker(BaseModel):
    number: int
    key: str
    x: float  # 0-1, from the left
    y: float  # 0-1, from the top


def _pixels(path: Path) -> np.ndarray:
    with Image.open(path) as img:
        img = img.convert("RGB")
        img.thumbnail((SIZE, SIZE))
        return np.asarray(img, dtype=int)


def _depth(mask: np.ndarray) -> np.ndarray:
    """How far each pixel is from the edge of its area (the edge of the picture counts as one)."""
    img = Image.fromarray(np.pad(mask, 1).astype(np.uint8) * 255)
    outside = Image.fromarray(np.pad(np.ones(mask.shape, dtype=np.uint8) * 255, 1))
    depth = np.zeros(mask.shape, dtype=float)
    while (inside := np.asarray(img)[1:-1, 1:-1] > 0).any():
        depth += inside
        img = ImageChops.multiply(img.filter(ImageFilter.MinFilter(3)), outside)
    return depth


@lru_cache(maxsize=1500)
def _find(picture: str, before: str | None, hexes: tuple[str, ...], stamp: float) -> tuple[tuple[int, float, float], ...]:
    """((index of the colour, x, y), ...). stamp: date of the picture, so that a new version is read again."""
    now = _pixels(Path(picture))
    old = _pixels(Path(before)) if before else np.full(now.shape, 255)
    h, w = now.shape[:2]
    changed = np.abs(now - old).max(axis=2) > CHANGED if old.shape == now.shape else np.ones((h, w), dtype=bool)
    far = np.stack([np.abs(now - [int(c[i:i + 2], 16) for i in (1, 3, 5)]).max(axis=2) for c in hexes])
    nearest, close = far.argmin(axis=0), far.min(axis=0) < SAME
    areas = [_depth(changed & close & (nearest == i)) for i in range(len(hexes))]
    widest = [a.max() for a in areas]
    ys, xs = np.mgrid[0:h, 0:w]
    edge = EDGE * max(h, w)
    free = (ys > edge) & (ys < h - 1 - edge) & (xs > edge) & (xs < w - 1 - edge)
    placed = []

    def place(i: int, least: float) -> bool:
        depth = areas[i] * free
        if depth.max() < least:
            return False
        y, x = np.unravel_index(depth.argmax(), depth.shape)
        away = np.hypot(ys - y, xs - x)
        free[away < APART * max(h, w)] = False
        areas[i][away < 0.3 * max(h, w)] = 0
        placed.append((i, round((x + .5) / w, 4), round((y + .5) / h, 4)))
        return True

    # The smallest areas choose first: the wide ones have room elsewhere.
    for i in [i for i in sorted(range(len(hexes)), key=lambda i: widest[i]) if place(i, 1)]:
        place(i, max(6, SECOND * widest[i]))
    return tuple(placed)


@lru_cache
def places() -> dict[str, dict[str, dict[str, list[list[float]]]]]:
    """{tutorial: {step: {key of the colour: [[x, y], ...]}}}"""
    return json.loads(PLACES.read_text("utf-8"))


def of_step(course: Course, number: int) -> list[Marker]:
    """course: as read, with the colours of its steps (doses.with_colours)."""
    step = next((s for s in course.steps if s.number == number), None)
    if step is None or not step.stage_image or not step.colours or step.stage_position == -1:
        return []
    numbers = {c.key: c.number for c in step.colours}
    if not course.drawn:
        found = places().get(course.id, {}).get(str(number), {})
        return [Marker(number=numbers[key], key=key, x=x, y=y) for key, points in found.items() if key in numbers for x, y in points]
    earlier = [s.stage_image for s in course.steps if s.number < number and s.stage_image]
    try:
        picture = storage.course_file(course.id, step.stage_image)
        before = storage.course_file(course.id, earlier[-1]) if earlier else None
        spots = _find(str(picture), str(before) if before else None, tuple(course.palette_mixes[k].target_hex for k in numbers), picture.stat().st_mtime)
    except (storage.NotFoundError, OSError):
        return []
    keys = list(numbers)
    return [Marker(number=numbers[keys[i]], key=keys[i], x=x, y=y) for i, x, y in spots]
