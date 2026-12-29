"""What each reconstructed stage adds to the canvas: where, how much, and in which colours.

The course steps are built from this, so that each step's instructions describe the change its
picture actually shows (instead of a generic plan laid over unrelated pictures).

Pillow and NumPy only, deterministic. All positions are fractions of the canvas (0 = left/top, 1 = right/bottom).
"""

from __future__ import annotations

import io
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont, ImageOps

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
    parts: list[StageRegion] = field(default_factory=list)  # the same change, picture by picture (none or 2-3)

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
    for c in sorted(range(min(8, len(palette) // 3)), key=lambda c: -counts[c]):
        r, g, b = palette[c * 3 : c * 3 + 3]
        if min(r, g, b) > 185 and max(r, g, b) - min(r, g, b) < 30 and counts[c] > 0.05 * sum(counts):
            return Image.new("RGB", first.size, (r, g, b))
    return Image.new("RGB", first.size, (255, 255, 255))


def stage_regions(images: list[Path], masks: list[Path | None] | None = None,
                  labels: list[str | None] | None = None, before: Path | None = None) -> list[StageRegion]:
    """One region per stage that visibly changes the canvas (stages that change nothing are skipped).

    The first stage is compared with `before`, or with the blank canvas the model started from."""
    masks = masks or [None] * len(images)
    labels = labels or [None] * len(images)
    regions: list[StageRegion] = []
    prev: Image.Image | None = _load(before) if before else None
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


MIN_PICTURES = 7  # with the sketch, the shortest tutorial
MIN_STEP_CHANGE = 0.01  # a picture that changes less of the canvas than this is joined to the next one


def forward_pictures(images: list[Path], reference: Path, at_least: int = MIN_PICTURES) -> list[int]:
    """Positions of the pictures that bring the canvas closer to the finished painting than all those before.
    The model often paints over a good area, then paints it again: a learner must not follow it there."""
    def flat(img: Image.Image) -> np.ndarray:
        return np.asarray(img.filter(ImageFilter.GaussianBlur(2)), dtype=float)

    first = _load(images[0])
    wanted, best, forward = flat(_load(reference, first.size)), float("inf"), []
    for i, path in enumerate(images):
        gap = float(np.abs(flat(_load(path, first.size)) - wanted).mean())
        if gap < best:
            best = gap
            forward.append(i)
    return forward if len(forward) >= min(at_least, len(images)) else list(range(len(images)))


def choose_pictures(images: list[Path], labels: list[str | None], count: int, before: Path | None = None,
                    same_element: int = 1) -> list[int]:
    """Positions of at most `count` pictures that show the progression in even strides, the last one included.

    The model paints up to 50 pictures: some change the whole sky, others nothing. The two neighbours that
    together change the canvas least are joined, again and again; painting the same element joins more easily.
    The first one is compared with `before`, or with the blank canvas. Up to `same_element` pictures of one element
    (the sky, painted from the top in three goes) make a single step, as long as MIN_PICTURES are left."""
    frames = [_load(p) for p in images]
    frames = [_load(before, frames[0].size) if before else _blank_canvas(frames[0]), *(f.resize(frames[0].size) for f in frames)]
    names = [(x or "").strip().lower() for x in labels]

    def change(start: int, end: int) -> float:
        """Share of the canvas that differs between two frames (frame 0 is the canvas before them)."""
        return sum(_changed(frames[start], frames[end]).resize((64, 64), Image.Resampling.BOX).tobytes()) / (255 * 64 * 64)

    def joined(i: int) -> float:
        start = ends[i - 1] + 1 if i else 0
        same = names[ends[i]] and names[ends[i]] == names[ends[i + 1]]
        return change(start, ends[i + 1] + 1) ** 0.5 * (0.3 if same else 1.0)

    ends = list(range(len(images)))
    costs = [joined(i) for i in range(len(ends) - 1)]
    own = [change(i, i + 1) for i in range(len(ends))]
    while len(ends) > 1:
        idle = [i for i, c in enumerate(own) if c < MIN_STEP_CHANGE]
        if idle:
            i = min(idle[0], len(ends) - 2)  # joined to the next picture; the last one to the one before
        elif len(ends) > count:
            i = costs.index(min(costs))
        else:
            one = [j for j in range(len(costs)) if names[ends[j]] and names[ends[j]] == names[ends[j + 1]]
                   and ends[j + 1] - (ends[j - 1] if j else -1) <= same_element]
            if not one or len(ends) <= MIN_PICTURES:
                break
            i = min(one, key=costs.__getitem__)
        del ends[i], own[i], costs[i]
        own[i] = change(ends[i - 1] + 1 if i else 0, ends[i] + 1)
        for j in (i - 1, i):
            if 0 <= j < len(costs):
                costs[j] = joined(j)
    return ends


SKETCH_SIDE = 480  # resolution (longest side) at which the contours are looked for
SKETCH_MIN_LINE = 0.09  # a line shorter than this share of the longest side is a brush stroke, not a shape


def _blur(a: np.ndarray, sigma: float) -> np.ndarray:
    r = int(3 * sigma + 0.5)
    k = np.exp(-np.arange(-r, r + 1) ** 2 / (2 * sigma**2))
    k /= k.sum()
    for _ in range(2):  # rows, then columns
        p = np.pad(a, ((r, r), (0, 0)), "edge")
        a = sum(k[i] * p[i:i + a.shape[0]] for i in range(2 * r + 1)).T
    return a


def _contours(img: Image.Image) -> np.ndarray:
    """The long, clear contours of a small picture (values 0-1): what a painter would place first."""
    for _ in range(3):  # wipes out brush strokes, keeps the outline of the shapes
        img = img.filter(ImageFilter.MedianFilter(7))
    lab = np.asarray(img.convert("LAB"), np.float32).copy()
    lab[..., 0] /= 2.55
    lab[..., 1:] = (lab[..., 1:] + 128) % 256 - 128
    h, w = lab.shape[:2]
    force, dx, dy = np.zeros((h, w)), np.zeros((h, w)), np.zeros((h, w))
    for c in range(3):  # at each point, the channel that changes most
        gy, gx = np.gradient(_blur(lab[..., c], 2.2))
        g = np.hypot(gx, gy)
        dx, dy, force = np.where(g > force, gx, dx), np.where(g > force, gy, dy), np.maximum(g, force)
    dx, dy = dx / (force + 1e-6), dy / (force + 1e-6)

    yy, xx = np.mgrid[0:h, 0:w]

    def beside(sign: int) -> np.ndarray:
        y, x = np.clip(yy + sign * dy, 0, h - 1.001), np.clip(xx + sign * dx, 0, w - 1.001)
        i, j = y.astype(int), x.astype(int)
        a, b = y - i, x - j
        return (force[i, j] * (1 - a) + force[i + 1, j] * a) * (1 - b) + (force[i, j + 1] * (1 - a) + force[i + 1, j + 1] * a) * b

    ridge = (force >= beside(1)) & (force >= beside(-1)) & (force > 0.3)
    ridge[:4] = ridge[-4:] = ridge[:, :4] = ridge[:, -4:] = False
    rim = round(0.05 * max(h, w))  # a frame or the edge of a photographed canvas is not part of the drawing
    ridge &= ~((np.minimum(xx, w - 1 - xx) < rim) & (abs(dx) > 0.85) | (np.minimum(yy, h - 1 - yy) < rim) & (abs(dy) > 0.85))

    lines = np.zeros((h, w))
    if not ridge.any():
        return lines
    strong, weak = np.quantile(force[ridge], (0.82, 0.6))
    left = ridge & (force >= weak)
    for start in zip(*np.nonzero(left & (force >= strong)), strict=True):  # follow each line from its clear parts
        if not left[start]:
            continue
        left[start], line, todo = False, [], [start]
        while todo:
            y, x = todo.pop()
            line.append((y, x))
            y0, x0 = max(0, y - 1), max(0, x - 1)
            for i, j in np.argwhere(left[y0:y + 2, x0:x + 2]):
                left[y0 + i, x0 + j] = False
                todo.append((y0 + i, x0 + j))
        pts = np.array(line)
        if np.hypot(*np.ptp(pts, axis=0)) >= SKETCH_MIN_LINE * max(h, w):
            ys, xs = pts.T
            lines[ys, xs] = np.clip(0.55 + 0.22 * force[ys, xs] / strong, 0, 1)
    return lines


STRAY_CONTRAST = 14


def step_sheet(reference: Path, regions: list[StageRegion]) -> bytes:
    """One PNG for the AI teacher: the reference, then the canvas after each step, numbered as in the tutorial
    (4.1, 4.2: the pictures inside step 4)."""
    cells = []
    for n, r in enumerate(regions, start=2):
        cells += [(f"{n}.{k}", p.image) for k, p in enumerate(r.parts, start=1)] or [(f"{n}", r.image)]
    with Image.open(reference) as img:
        ref = img.convert("RGB")
    wide = ref.width >= ref.height
    cols, title = (5 if wide else 7), 26
    w = 1560 // cols
    h = round(w * ref.height / ref.width) + title
    ref = ImageOps.contain(ref, (1000, 520))
    top = ref.height + title
    sheet = Image.new("RGB", (cols * w, top + h * -(-len(cells) // cols)), "white")
    draw, font = ImageDraw.Draw(sheet), ImageFont.load_default(size=20)
    draw.text((4, 1), "REFERENCE", fill="black", font=font)
    sheet.paste(ref, (0, title))
    for i, (name, path) in enumerate(cells):
        x, y = i % cols * w, top + i // cols * h
        draw.text((x + 4, y + 1), f"STEP {name}", fill="black", font=font)
        with Image.open(path) as img:
            sheet.paste(img.convert("RGB").resize((w - 6, h - title), Image.Resampling.LANCZOS), (x, y + title))
    out = io.BytesIO()
    sheet.save(out, format="PNG")
    return out.getvalue()


def parts_of(stage: Path) -> list[Path]:
    """The pictures between the stage before and this one, then this one, in order."""
    return [*sorted(stage.parent.glob(f"{stage.stem.replace('stage_', 'part_')}_*.png")), stage]


def repair_late_pictures(pictures: list[Path], reference: Path) -> int:
    """The model sometimes leaves stray patches and marks on a nearly finished painting. They take the reference's
    paint, on the pictures where the canvas is covered and nearly done: areas still clearly wrong on the last
    picture, and marks where a picture has far more contrast than the reference (an unfinished one has less).
    Earlier pictures, and paintings that are wrong everywhere, are left alone. The untouched picture is kept
    beside it as raw_stage_XX.png. Returns how many pictures were changed."""
    if not pictures:
        return 0

    def soft(img: Image.Image) -> np.ndarray:
        return np.asarray(img.filter(ImageFilter.GaussianBlur(4)), dtype=float)

    def contrast(img: Image.Image) -> np.ndarray:
        lines = np.abs(np.asarray(img, dtype=float) - np.asarray(img.filter(ImageFilter.GaussianBlur(8)), dtype=float))
        return np.asarray(Image.fromarray(lines.max(axis=2).clip(0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(3)), dtype=float)

    def around(spots: np.ndarray, smallest: int, reach: int) -> np.ndarray:
        img = Image.fromarray(spots.astype(np.uint8) * 255).filter(ImageFilter.MinFilter(smallest))
        return np.asarray(img.filter(ImageFilter.MaxFilter(reach)).filter(ImageFilter.GaussianBlur(7)))

    images = []
    for p in pictures:
        with Image.open(p) as img:
            images.append(img.convert("RGB"))
    with Image.open(reference) as img:
        ref = img.convert("RGB").resize(images[-1].size, Image.Resampling.LANCZOS)
    wanted = soft(ref)
    lines = contrast(ref)
    wrong = around(np.abs(soft(images[-1]) - wanted).mean(axis=2) > 32, 5, 41)
    if wrong.mean() / 255 >= 0.35:
        return 0
    changed = 0
    for path, img in zip(pictures, images, strict=True):
        if img.size != ref.size or np.abs(soft(img) - wanted).mean() >= 14 or bare_share(path, reference) >= 0.02:
            continue
        mask = np.maximum(wrong, around(contrast(img) - lines > STRAY_CONTRAST, 3, 31))
        if not mask.any():
            continue
        path.rename(path.with_name(f"raw_{path.name}"))
        Image.composite(ref, img, Image.fromarray(mask)).save(path)
        changed += 1
    return changed


def bare_share(last: Path, reference: Path) -> float:
    """Share of the canvas still white on the last picture although the painting is not: the model sometimes
    stops before the end. 0 on every complete tutorial so far, 0.31 and 0.013 on the two that stopped early."""
    with Image.open(last) as a, Image.open(reference) as b:
        done, wanted = (np.asarray(i.convert("RGB").resize((96, 96), Image.Resampling.BOX), dtype=float) for i in (a, b))
    canvas = (done.min(axis=2) > 175) & (np.ptp(done, axis=2) < 25)  # light neutral grey, darker in the corners
    return float((canvas & (np.abs(done - wanted).mean(axis=2) > 50)).mean())


def sketch_image(reference: Path, size: tuple[int, int], dst: Path) -> Path:
    """A pencil drawing of the main shapes only, for the composition step: lines a learner can really copy."""
    scale = SKETCH_SIDE / max(size)
    small = (max(16, round(size[0] * scale)), max(16, round(size[1] * scale)))
    lines = _blur(_contours(Image.open(reference).convert("RGB").resize(small, Image.Resampling.LANCZOS)), 1.0) * 2.6
    drawn = Image.fromarray((np.clip(lines, 0, 1) * 255).astype(np.uint8)).resize(size, Image.Resampling.BICUBIC)
    pencil = np.clip((np.asarray(drawn, np.float32) / 255 - 0.28) * 2.2, 0, 1)
    grain = Image.fromarray(np.random.default_rng(1).integers(0, 256, size[::-1], np.uint8)).filter(ImageFilter.GaussianBlur(0.7))
    pencil = (pencil * np.clip(0.62 + (np.asarray(grain, np.float32) - 128) / 110, 0.35, 0.95))[..., None]
    paper = np.array([250, 249, 244]) * (1 - pencil) + np.array([70, 66, 64]) * pencil
    dst.parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray(paper.astype(np.uint8)).save(dst)
    return dst
