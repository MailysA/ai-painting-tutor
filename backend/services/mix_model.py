"""Estimates the colour of a paint mix, and finds the proportions closest to a target colour.

Paint does not mix like light, so HEX values are never averaged here. Each pigment absorbs (K) and
scatters (S) light; for a mix, the K and S of the paints add up in proportion to their parts, and
the resulting colour follows from K/S (Kubelka-Munk theory, here in three wide bands: red, green,
blue). K and S are derived from two typical looks of each paint, stored in acrylic_pigments.json:
pure from the tube (`masstone_hex`) and one part in ten parts of titanium white (`tint_hex`). The
second one carries the tinting strength: phthalo blue still colours ten parts of white strongly.

These looks are typical approximations, not measurements of the user's tubes: the result ranks and
balances recipes, it does not replace a test swatch.
"""

from __future__ import annotations

from functools import lru_cache
from itertools import product
from math import sqrt

from backend.services import knowledge

WHITE = "titanium_white"
TINT_RATIO = 10  # parts of white per part of colour in `tint_hex`
STEPS = (1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 12, 15, 20, 25, 30, 40, 60, 80)
MAX_COLOUR_PARTS = 20  # above, the parts only make sense for white

# A wrong hue spoils a painting more than a slightly wrong lightness, which is easy to adjust.
HUE_WEIGHT = 2.0

Band = tuple[float, float, float]


def _linear(hex_: str) -> Band:
    out = []
    for i in (1, 3, 5):
        c = int(hex_[i : i + 2], 16) / 255
        out.append(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4)
    return tuple(out)  # type: ignore[return-value]


def _hex(rgb: Band) -> str:
    out = "#"
    for c in rgb:
        c = min(1.0, max(0.0, c))
        c = 12.92 * c if c <= 0.0031308 else 1.055 * c ** (1 / 2.4) - 0.055
        out += f"{round(c * 255):02X}"
    return out


def _ks(reflectance: float) -> float:
    r = min(0.985, max(0.01, reflectance))  # even black paint reflects about 1 % of the light
    return (1 - r) ** 2 / (2 * r)


def _reflectance(ks: float) -> float:
    return 1 + ks - sqrt(ks * ks + 2 * ks)


def _oklab(rgb: Band) -> Band:
    r, g, b = rgb
    l_ = (0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b) ** (1 / 3)
    m = (0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b) ** (1 / 3)
    s = (0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b) ** (1 / 3)
    return (0.2104542553 * l_ + 0.7936177850 * m - 0.0040720468 * s,
            1.9779984951 * l_ - 2.4285922050 * m + 0.4505937099 * s,
            0.0259040371 * l_ + 0.7827717662 * m - 0.8086757660 * s)


def lab_distance(a: Band, b: Band) -> float:
    """Perceived difference x100 (Oklab): about 2 is just visible side by side."""
    return 100 * sqrt((a[0] - b[0]) ** 2 + HUE_WEIGHT * ((a[1] - b[1]) ** 2 + (a[2] - b[2]) ** 2))


@lru_cache
def _optics() -> dict[str, tuple[Band, float]]:
    """pigment id -> (K per band, S), with the scattering of titanium white set to 1.

    K/S is known from the masstone; S is the value that best reproduces the tint. One S for the
    three bands: separate values made browns and ochres come out green."""
    pigments = knowledge.pigments()
    white_k = tuple(_ks(c) for c in _linear(pigments[WHITE].masstone_hex))
    out: dict[str, tuple[Band, float]] = {WHITE: (white_k, 1.0)}  # type: ignore[dict-item]
    for pid, p in pigments.items():
        if pid == WHITE:
            continue
        mass = [_ks(c) for c in _linear(p.masstone_hex)]
        tint = _oklab(_linear(p.tint_hex))

        def error(s: float) -> float:
            rgb = tuple(_reflectance((TINT_RATIO * kw + m * s) / (TINT_RATIO + s)) for m, kw in zip(mass, white_k))
            return lab_distance(_oklab(rgb), tint)  # type: ignore[arg-type]

        s = min((0.02 * 1.04**i for i in range(120)), key=error)
        out[pid] = (tuple(m * s for m in mass), s)  # type: ignore[assignment]
    return out


def _mixed(parts: dict[str, int]) -> Band:
    optics = _optics()
    s = sum(n * optics[pid][1] for pid, n in parts.items())
    return tuple(  # type: ignore[return-value]
        _reflectance(sum(n * optics[pid][0][band] for pid, n in parts.items()) / s) for band in range(3))


def hex_to_oklab(hex_: str) -> Band:
    return _oklab(_linear(hex_))


def predict_hex(parts: dict[str, int]) -> str:
    """Estimated look of a mix, for display and tests."""
    return _hex(_mixed(parts))


def difference(parts: dict[str, int], target_hex: str) -> float:
    return lab_distance(_oklab(_mixed(parts)), _oklab(_linear(target_hex)))


def _neighbours(parts: tuple[int, ...], steps: list[list[int]]) -> set[tuple[int, ...]]:
    """One paint set to any amount, or every paint moved by at most one step."""
    out = {parts[:i] + (n,) + parts[i + 1 :] for i in range(len(parts)) for n in steps[i]}
    around = [s[max(0, s.index(n) - 1) : s.index(n) + 2] for n, s in zip(parts, steps)]
    return out | set(product(*around))


@lru_cache(maxsize=20000)
def best_parts(pigment_ids: tuple[str, ...], target_hex: str) -> tuple[tuple[int, ...], float]:
    """Parts of exactly these paints (same order) that come closest to the target, and the
    difference that remains."""
    target = _oklab(_linear(target_hex))
    optics = [_optics()[p] for p in pigment_ids]

    def score(parts: tuple[int, ...]) -> float:
        s = sum(n * o[1] for n, o in zip(parts, optics))
        rgb = tuple(_reflectance(sum(n * o[0][band] for n, o in zip(parts, optics)) / s) for band in range(3))
        # The tiny extra term prefers small numbers of parts when the colour is the same.
        return lab_distance(_oklab(rgb), target) + 0.005 * sum(parts)  # type: ignore[arg-type]

    count = len(pigment_ids)
    steps = [[n for n in STEPS if p == WHITE or n <= MAX_COLOUR_PARTS] for p in pigment_ids]
    if count == 1:
        return (1,), score((1,))
    best: tuple[float, tuple[int, ...]] | None = None
    for lead in range(count):  # each paint dominant in turn, then improved one paint at a time
        parts = tuple(12 if i == lead else 2 for i in range(count))
        current = score(parts)
        while True:
            top = min((score(t), t) for t in _neighbours(parts, steps))
            if top[0] >= current - 1e-9:
                break
            current, parts = top
        if best is None or (current, parts) < best:
            best = (current, parts)
    assert best is not None
    return best[1], best[0]
