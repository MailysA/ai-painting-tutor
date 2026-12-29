"""Difficulty of an artwork for an acrylic copy, on a 1–5 scale.

1–2: beginner, 3: intermediate, 4–5: experienced.

Two things are measured on the pixels, so the score exists offline and cannot drift:
- detail: the share of the image covered by edges (many small shapes and sharp transitions);
- colour: how many colour families cover a visible part of the canvas (each one is another mix).
With an AI analysis, the model's own 1–5 judgement (which sees figures, perspective, reflections,
transparency... that pixel statistics cannot) is blended in, weighted 60 %.
"""
from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageFilter

from backend.schemas.artwork import DifficultyEstimate
from backend.services import color_engine
from backend.services.texts import tr

EDGE_LEVELS = (0.04, 0.08, 0.14, 0.22)  # edge share -> 1..5
FAMILY_LEVELS = (2, 3, 5, 7)  # number of colour families -> 1..5
MIN_STEPS, MAX_STEPS = 8, 15  # length of a tutorial
LEGACY = {"easy": 2, "medium": 3, "hard": 4}


def _bucket(value: float, levels: tuple) -> int:
    return 1 + sum(value > lv for lv in levels)


def _round(x: float) -> int:
    return max(1, min(5, int(x + 0.5)))


def measure(image_path: Path) -> tuple[float, int]:
    """(edge share 0-1, number of colour families covering at least 2 % of the canvas)."""
    img = Image.open(image_path).convert("RGB")
    img.thumbnail((256, 256))
    edges = img.convert("L").filter(ImageFilter.FIND_EDGES)
    hist = edges.histogram()
    edge_share = sum(hist[41:]) / max(1, sum(hist))

    q = img.quantize(colors=16, method=Image.Quantize.MEDIANCUT)
    pal = q.getpalette() or []
    total = img.size[0] * img.size[1]
    families = set()
    for count, i in q.getcolors() or []:
        if count / total >= 0.02:
            families.add(color_engine.classify("#%02X%02X%02X" % tuple(pal[i * 3: i * 3 + 3])))
    return edge_share, len(families)


def step_count(image_path: Path, ai_score: int | None = None) -> int:
    """How many steps this painting needs, sketch included: 8 for a few plain masses, up to 15 for many
    details and colours. The AI's judgement moves it by one."""
    edge_share, n_families = measure(image_path)
    detail = min(1.0, max(0.0, (edge_share - 0.03) / 0.2))
    colour = min(1.0, max(0.0, (n_families - 2) / 5))
    steps = MIN_STEPS + round((MAX_STEPS - MIN_STEPS) * (0.6 * detail + 0.4 * colour))
    if ai_score:
        steps += (ai_score >= 4) - (ai_score <= 2)
    return max(MIN_STEPS, min(MAX_STEPS, steps))


def level_of(score: int) -> str:
    return "beginner" if score <= 2 else "intermediate" if score == 3 else "experienced"


def legacy_label(score: int) -> str:
    return "easy" if score <= 2 else "medium" if score == 3 else "hard"


def estimate(image_path: Path, lang: str = "en", ai_score: int | None = None,
             ai_reasons: list[str] | None = None) -> DifficultyEstimate:
    edge_share, n_families = measure(image_path)
    detail, colour = _bucket(edge_share, EDGE_LEVELS), _bucket(n_families, FAMILY_LEVELS)
    measured = 0.6 * detail + 0.4 * colour
    score = _round(0.6 * ai_score + 0.4 * measured) if ai_score else _round(measured)
    reasons = [tr(f"diff_detail_{detail}", lang), (tr("diff_colours", lang, n=n_families) if n_families > 1 else tr("diff_colours_one", lang))]
    reasons += [r for r in (ai_reasons or []) if r][:3]
    return DifficultyEstimate(score=score, level=level_of(score), detail=detail, colour=colour,
                              ai_score=ai_score, reasons=reasons)
