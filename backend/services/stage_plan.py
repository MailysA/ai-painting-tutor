"""What each reconstructed stage adds to the canvas: where, how much, and in which colours.

The course steps are built from this, so that each step's instructions describe the change its
picture actually shows (instead of a generic plan laid over unrelated pictures).

Pillow only, deterministic. All positions are fractions of the canvas (0 = left/top, 1 = right/bottom).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

from PIL import Image, ImageChops, ImageFilter, ImageOps

WORK_W = 256  # analysis resolution (width)
DIFF_THRESHOLD = 28  # 0-255, per channel, after a light blur
MIN_COVERAGE = 0.003  # a stage that changes less than this is not worth a step
BAND_MIN = 0.02  # a row/column belongs to the area if at least 2 % of it changed


@dataclass
class StageRegion:
    position: int  # index in the list of stages given to stage_regions()
    image: Path
    mask: Path | None
    label: str | None  # the reconstruction model's own label ("Sky", "Trees"...), if any
    bbox: tuple[float, float, float, float]  # x0, y0, x1, y1
    coverage: float  # share of the canvas that changed
    colors: list[str] = field(default_factory=list)  # main colours of the changed area (#RRGGBB)
    lightness: float = 0.5  # mean lightness of the changed area, 0-1

    @property
    def center(self) -> tuple[float, float]:
        x0, y0, x1, y1 = self.bbox
        return (x0 + x1) / 2, (y0 + y1) / 2


def _load(path: Path, size: tuple[int, int] | None = None) -> Image.Image:
    img = Image.open(path).convert("RGB")
    if size is None:
        h = max(1, round(img.height * WORK_W / img.width))
        size = (WORK_W, h)
    return img.resize(size, Image.Resampling.BILINEAR)


def _changed(prev: Image.Image, cur: Image.Image) -> Image.Image:
    """Binary mask (mode L) of the pixels that visibly changed."""
    diff = ImageChops.difference(prev.filter(ImageFilter.GaussianBlur(1.5)), cur.filter(ImageFilter.GaussianBlur(1.5)))
    r, g, b = diff.split()
    strongest = ImageChops.lighter(ImageChops.lighter(r, g), b)
    return strongest.point(lambda v: 255 if v > DIFF_THRESHOLD else 0).filter(ImageFilter.MaxFilter(3))


def _band(profile: bytes) -> tuple[float, float] | None:
    """First and last index (as fractions) where the averaged mask exceeds BAND_MIN."""
    idx = [i for i, v in enumerate(profile) if v > 255 * BAND_MIN]
    if not idx:
        return None
    n = len(profile)
    return idx[0] / n, (idx[-1] + 1) / n


def _bbox(mask: Image.Image) -> tuple[float, float, float, float] | None:
    w, h = mask.size
    cols = _band(mask.resize((w, 1), Image.Resampling.BOX).tobytes())
    rows = _band(mask.resize((1, h), Image.Resampling.BOX).tobytes())
    if not cols or not rows:
        return None
    return cols[0], rows[0], cols[1], rows[1]


def _colors(img: Image.Image, mask: Image.Image, k: int = 4, min_share: float = 0.12) -> tuple[list[str], float]:
    """Main colours of `img` inside `mask`, and their mean lightness."""
    rgb, m = img.tobytes(), mask.tobytes()
    pixels = [rgb[i * 3 : i * 3 + 3] for i, v in enumerate(m) if v]
    if not pixels:
        return [], 0.5
    strip = Image.frombytes("RGB", (len(pixels), 1), b"".join(pixels))
    q = strip.quantize(colors=k, method=Image.Quantize.MEDIANCUT)
    palette = q.getpalette() or []
    counts = [0] * k
    for c in q.tobytes():
        if c < k:
            counts[c] += 1
    total = sum(counts) or 1
    out = []
    for c in sorted(range(k), key=lambda c: -counts[c]):
        if counts[c] / total >= min_share:
            r, g, b = palette[c * 3 : c * 3 + 3]
            out.append(f"#{r:02X}{g:02X}{b:02X}")
    lightness = sum(sum(p) for p in pixels) / (3 * 255 * len(pixels))
    return out[:3], lightness


def _blank_canvas(first: Image.Image) -> Image.Image:
    """The canvas the model starts from: its most common light, greyish colour (it is rarely pure
    white), or white if the first stage has none."""
    q = first.quantize(colors=8, method=Image.Quantize.MEDIANCUT)
    palette = q.getpalette() or []
    counts = [0] * 8
    for c in q.tobytes():
        if c < 8:
            counts[c] += 1
    for c in sorted(range(8), key=lambda c: -counts[c]):
        r, g, b = palette[c * 3 : c * 3 + 3]
        if min(r, g, b) > 185 and max(r, g, b) - min(r, g, b) < 30 and counts[c] > 0.05 * sum(counts):
            return Image.new("RGB", first.size, (r, g, b))
    return Image.new("RGB", first.size, (255, 255, 255))


def stage_regions(images: list[Path], masks: list[Path | None] | None = None,
                  labels: list[str | None] | None = None) -> list[StageRegion]:
    """One region per stage that visibly changes the canvas (stages that change nothing are skipped).

    The first stage is compared with the blank canvas the model started from."""
    masks = masks or [None] * len(images)
    labels = labels or [None] * len(images)
    regions: list[StageRegion] = []
    prev: Image.Image | None = None
    for i, path in enumerate(images):
        cur = _load(path)
        if prev is None or prev.size != cur.size:
            prev = _blank_canvas(cur) if prev is None else prev.resize(cur.size)
        changed = _changed(prev, cur)
        coverage = sum(changed.resize((64, 64), Image.Resampling.BOX).tobytes()) / (255 * 64 * 64)
        if coverage < MIN_COVERAGE and masks[i] is not None and Path(masks[i]).exists():
            # Nearly invisible change: fall back on the model's own region mask.
            changed = Image.open(masks[i]).convert("L").resize(cur.size).point(lambda v: 255 if v > 127 else 0)
            coverage = sum(changed.resize((64, 64), Image.Resampling.BOX).tobytes()) / (255 * 64 * 64)
        bbox = _bbox(changed)
        if coverage >= MIN_COVERAGE and bbox:
            colors, lightness = _colors(cur, changed)
            regions.append(StageRegion(position=i, image=path, mask=masks[i], label=labels[i] or None,
                                       bbox=bbox, coverage=round(coverage, 4), colors=colors,
                                       lightness=round(lightness, 3)))
        prev = cur
    return regions


def sketch_image(reference: Path, size: tuple[int, int], dst: Path) -> Path:
    """A light pencil-like drawing of the main contours, for the composition step."""
    img = Image.open(reference).convert("L").resize(size, Image.Resampling.LANCZOS)
    edges = img.filter(ImageFilter.GaussianBlur(1.2)).filter(ImageFilter.FIND_EDGES)
    edges = ImageOps.autocontrast(edges, cutoff=2).point(lambda v: 0 if v < 40 else v)
    sketch = ImageOps.invert(edges).point(lambda v: 255 - int((255 - v) * 0.55))  # light grey lines
    paper = Image.new("RGB", size, (250, 248, 243))
    paper.paste((90, 86, 80), mask=ImageOps.invert(sketch))
    dst.parent.mkdir(parents=True, exist_ok=True)
    paper.save(dst)
    return dst
