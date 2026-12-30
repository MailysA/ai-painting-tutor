"""How much paint to put on the palette, in sizes a painter can judge, and whether a colour comes back later.

A recipe gives proportions ("80 parts of white for 3 of blue"), which nobody can measure. Here they become blobs:
a hazelnut of white, a grain of rice of blue. The volume is estimated from the area the colour covers. It stays an
estimate: paints, brushes and hands differ.

Everything is worked out when a tutorial is read, never stored: it follows the learner's own tubes.
"""

from __future__ import annotations

import re
from functools import lru_cache
from math import log

from backend.schemas.course import Course, MixRecipe, StepColour
from backend.services.texts import tr

# Two thin coats of about 0.1 mm each: 1 ml of paint per 50 cm2.
ML_PER_CM2 = 0.02
UNKNOWN_COVERAGE = 0.1
LEAST_ML = 0.5  # below, a mix cannot be stirred on a palette
SMALLEST = 0.015  # the tip of a toothpick
# (volume in ml, key of the text, how many)
SIZES = [(SMALLEST, "size_tip", 1), (0.03, "size_rice", 1), (0.06, "size_lentil", 1), (0.12, "size_lentils", 2),
         (0.2, "size_pea", 1), (0.4, "size_peas", 2), (0.6, "size_peas", 3), (1, "size_nut", 1), (2, "size_nuts", 2),
         (3, "size_nuts", 3), (4, "size_nuts", 4), (5, "size_spoon", 1), (10, "size_spoons", 2), (15, "size_spoons", 3)]


def _size(ml: float) -> tuple[float, str, int]:
    return min(SIZES, key=lambda s: abs(log(ml / s[0])))


@lru_cache(maxsize=4000)
def blobs(parts: tuple[int, ...], ml: float) -> tuple[tuple[float, str, int], ...]:
    """The size of each paint of a mix. The total may grow a little (never shrink) when the sizes then respect the
    proportions better: too much paint is a smaller problem than a wrong colour."""
    total = max(ml, LEAST_ML, SMALLEST * sum(parts) / min(parts))
    found = []
    for k in range(13):
        volumes = [total * 1.06 ** k * p / sum(parts) for p in parts]
        sizes = tuple(_size(v) for v in volumes)
        errors = [log(s[0] / v) for s, v in zip(sizes, volumes, strict=True)]
        found.append((round(max(errors) - min(errors) + 0.03 * k, 3), k, sizes))
    return min(found)[2]


def amount(size: tuple[float, str, int], lang: str) -> str:
    return tr(size[1], lang, n=size[2])


def _volume(course: Course, mix: MixRecipe) -> float:
    colours = course.analysis.dominant_colors if course.analysis else []
    coverage = next((c.coverage for c in colours if c.hex.upper() == mix.target_hex.upper() and c.coverage), UNKNOWN_COVERAGE)
    m = course.materials
    return m.canvas_width_cm * m.canvas_height_cm * coverage * ML_PER_CM2


def _list(numbers: list[int], lang: str) -> str:
    head = ", ".join(str(n) for n in numbers[:-1])
    return tr("dose_and", lang, head=head, last=numbers[-1]) if head else str(numbers[0])


def _colour(course: Course, key: str, number: int, step: int, uses: list[int], lang: str) -> StepColour:
    mix = course.palette_mixes[key]
    before, after = [n for n in uses if n < step], [n for n in uses if n > step]
    # Later on, only what the remaining steps need.
    sizes = blobs(tuple(c.parts for c in mix.components), _volume(course, mix) * (1 + len(after)) / len(uses)) if mix.components else ()
    where = tr("dose_steps" if len(after) > 1 else "dose_step", lang, steps=_list(after, lang)) if after else ""
    if len(uses) == 1:
        scope, reuse = tr("dose_this_step", lang, step=step), tr("dose_only_here", lang, step=step)
    elif not before:
        # A colour straight from the tube is not kept in a pot: the tube is there.
        scope, reuse = tr("dose_whole", lang, n=len(uses)), tr("dose_again_keep" if len(mix.components) > 1 else "dose_again", lang, where=where)
    else:
        scope = tr("dose_remake" if after else "dose_remake_last", lang)
        reuse = " ".join([tr("dose_already" if len(mix.components) > 1 else "dose_already_tube", lang, step=before[0]),
                          tr("dose_again", lang, where=where) if after else tr("dose_last", lang)])
    return StepColour(key=key, number=number, first=not before, scope=scope, reuse=reuse,
                      amounts=[tr("dose_of", lang, amount=amount(s, lang), name=c.name) for s, c in zip(sizes, mix.components, strict=True)],
                      volumes=[s[0] for s in sizes])


def with_colours(course: Course, lang: str | None = None) -> Course:
    """A copy whose steps say, for each colour: its number, how much to prepare, and when it comes back.
    A colour keeps its number for the whole tutorial, like the pots of a paint-by-numbers set."""
    lang = lang or course.materials.language
    uses: dict[str, list[int]] = {}
    for s in course.steps:
        for key in dict.fromkeys(s.color_keys):
            if key in course.palette_mixes:
                uses.setdefault(key, []).append(s.number)
    numbers = {key: n for n, key in enumerate(uses, 1)}
    steps = []
    for s in course.steps:
        colours = [_colour(course, key, numbers[key], s.number, uses[key], lang) for key in dict.fromkeys(s.color_keys) if key in uses]
        names = {course.palette_mixes[c.key].target_name: c.number for c in colours}
        steps.append(s.model_copy(update={"colours": colours, "numbered_instructions": [numbered(i, names) for i in s.instructions]}))
    return course.model_copy(update={"steps": steps})


def numbered(text: str, names: dict[str, int]) -> list[tuple[str, int | None]]:
    """An instruction cut after each colour it names: [("Paint the sky in pale blue", 2), (", then...", None)]."""
    names = {name.lower(): number for name, number in names.items()}
    # Some tutorials number the moves of a step "Step 1: ...", which reads like another step of the painting.
    text = re.sub(r"^(?:étape|step) \d+\s*: *(\w)", lambda m: m.group(1).upper(), text, flags=re.IGNORECASE)
    if not names:
        return [(text, None)]
    longest_first = "|".join(re.escape(n) for n in sorted(names, key=len, reverse=True))
    found, start = [], 0
    for m in re.finditer(rf"(?<!\w)(?:{longest_first})(?!\w)", text, re.IGNORECASE):
        found.append((text[start:m.end()], names[m.group().lower()]))
        start = m.end()
    return [*found, (text[start:], None)] if text[start:] or not found else found
