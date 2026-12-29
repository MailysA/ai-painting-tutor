"""Automatic checks of a generated course, grouped by the five evaluation criteria.

They catch objective errors before a person reviews the course (see docs/evaluation.md). They do not
replace that review: the decisive measure is how many human corrections a course needs."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path

from PIL import Image, ImageChops, ImageStat

from backend.schemas.course import Course, CourseStep
from backend.services import course_generator, knowledge
from backend.services.stage_plan import StageRegion, stage_regions

CRITERIA = ("couleurs", "forme_composition", "techniques", "decomposition", "pedagogie")
CRITERIA_LABELS = {
    "couleurs": "Identification des couleurs",
    "forme_composition": "Compréhension des formes et de la composition",
    "techniques": "Identification des techniques",
    "decomposition": "Décomposition en étapes",
    "pedagogie": "Cohérence pédagogique",
}

# Words that betray an untranslated English sentence in a French course.
ENGLISH = re.compile(r"\b(the|your|with|and|add|paint|colour|color|brush|step|layer|touch)\b", re.I)
POSITION_WORDS = {
    "top": ("haut", "top", "upper", "ciel", "sky"),
    "bottom": ("bas", "bottom", "lower", "premier plan", "foreground", "sol", "ground"),
    "left": ("gauche", "left"),
    "right": ("droite", "right"),
}
BIG_AREA_TECHNIQUES = {"blocking_in", "gradient_blending"}
SMALL_AREA_TECHNIQUES = {"line_work", "highlights", "stippling", "petal_strokes"}


@dataclass
class Check:
    criterion: str
    name: str
    passed: bool
    detail: str = ""


@dataclass
class Report:
    course_id: str
    variant: str
    checks: list[Check] = field(default_factory=list)
    numbers: dict[str, float] = field(default_factory=dict)

    def add(self, criterion: str, name: str, passed: bool, detail: str = "") -> None:
        self.checks.append(Check(criterion, name, bool(passed), detail))

    def score(self, criterion: str) -> float | None:
        cs = [c for c in self.checks if c.criterion == criterion]
        return sum(c.passed for c in cs) / len(cs) if cs else None


def variant_of(course: Course) -> str:
    """'llm | reconstruction | stages', also for courses made before generated_by existed."""
    g = course.generated_by
    if g:
        return f"{g.get('llm', '?')} | {g.get('reconstruction', '?')} | {g.get('num_stages', '?')} étapes modèle"
    llm = course.analysis.source if course.analysis else "?"
    sources = {s.stage_source for s in course.steps} - {"generated", "none"}
    return f"{'offline' if llm == 'mock' else llm} | {'/'.join(sorted(sources)) or '?'} | ?"


# --------------------------------------------------------------------------- pictures


def _small(path: Path, size: tuple[int, int]) -> Image.Image:
    return Image.open(path).convert("RGB").resize(size, Image.Resampling.BOX)


def _diff(a: Image.Image, b: Image.Image) -> float:
    return sum(ImageStat.Stat(ImageChops.difference(a, b)).mean) / (3 * 255)


def check_reconstruction(report: Report, stages: list[Path], original: Path) -> list[StageRegion]:
    """Is the progression plausible and aligned with the painting? Returns the measured regions."""
    if not stages:
        report.add("decomposition", "Images de progression présentes", False, "aucune image")
        return []
    final = Image.open(stages[-1])
    size = (96, max(1, round(96 * final.height / final.width)))
    imgs = [_small(p, size) for p in stages]
    last = imgs[-1]

    # Alignment: the last picture must look like the painting (a crop or zoom makes it diverge).
    ref = _small(original, size)
    gap = _diff(last, ref)
    report.numbers["ecart_final_original"] = round(gap, 3)
    report.add("forme_composition", "La dernière image correspond au tableau (cadrage, formes)", gap < 0.10,
               f"écart moyen {gap:.0%} (seuil 10 %)")
    ratio_img = final.width / final.height
    with Image.open(original) as o:
        ratio_ref = o.width / o.height
    report.add("forme_composition", "Les images gardent les proportions du tableau",
               abs(ratio_img / ratio_ref - 1) < 0.03, f"{ratio_img:.2f} contre {ratio_ref:.2f}")

    # Progress: each picture should be closer to the result than the one before.
    dists = [_diff(i, last) for i in imgs]
    back = [k + 1 for k in range(len(dists) - 1) if dists[k + 1] > dists[k] + 0.01]
    report.numbers["retours_arriere"] = len(back)
    report.add("decomposition", "La progression ne revient jamais en arrière", not back,
               f"retour arrière aux images {back}" if back else "")

    regions = stage_regions(stages, labels=None)
    useful = len(regions) / len(stages)
    report.numbers["images_utiles"] = round(useful, 2)
    report.add("decomposition", "Chaque image apporte un changement visible", useful >= 0.7,
               f"{len(regions)} images utiles sur {len(stages)}")
    if regions:
        total = sum(r.coverage for r in regions) or 1
        biggest = max(r.coverage for r in regions) / total
        report.add("decomposition", "Le travail est réparti (pas tout en une seule image)", biggest < 0.6,
                   f"la plus grosse étape fait {biggest:.0%} du travail")
        half = len(regions) // 2 or 1
        early = sum(r.coverage for r in regions[:half]) / half
        late = sum(r.coverage for r in regions[half:]) / max(1, len(regions) - half)
        report.add("decomposition", "Les grandes masses viennent avant les détails", early >= late,
                   f"surface moyenne : début {early:.0%}, fin {late:.0%}")
    return regions


# --------------------------------------------------------------------------- steps


def _lab(hex_: str) -> tuple[float, float, float]:
    rgb = [int(hex_[i : i + 2], 16) / 255 for i in (1, 3, 5)]
    r, g, b = [((c + 0.055) / 1.055) ** 2.4 if c > 0.04045 else c / 12.92 for c in rgb]
    xyz = (
        (0.4124 * r + 0.3576 * g + 0.1805 * b) / 0.95047,
        0.2126 * r + 0.7152 * g + 0.0722 * b,
        (0.0193 * r + 0.1192 * g + 0.9505 * b) / 1.08883,
    )
    fx, fy, fz = [t ** (1 / 3) if t > 0.008856 else 7.787 * t + 16 / 116 for t in xyz]
    return 116 * fy - 16, 500 * (fx - fy), 200 * (fy - fz)


def delta_e(a: str, b: str) -> float:
    return sum((x - y) ** 2 for x, y in zip(_lab(a), _lab(b))) ** 0.5


def technique_id(text: str) -> str:
    """Knowledge-base id of a technique written as its name (in English or French) or described in words."""
    t = text.split("(")[0].strip().lower()
    for tid in knowledge.methods()["techniques"]:
        if t in {tid.replace("_", " "), *(knowledge.technique(tid, lang)["name"].lower() for lang in ("en", "fr"))}:
            return tid
    return course_generator.technique_for(text, "")


def _text(step: CourseStep) -> str:
    return " ".join([step.title, step.objective, step.area, *step.instructions, step.expected_result,
                     step.drying_advice, *step.common_mistakes])


def _position_contradiction(step: CourseStep, region: StageRegion) -> str:
    """A position word in the title or area that the picture contradicts (e.g. 'haut' for a change at the bottom)."""
    t = f"{step.title} {step.area}".lower()
    x0, y0, x1, y1 = region.bbox
    cx, cy = region.center
    wrong = {"top": y0 > 0.5, "bottom": y1 < 0.5, "left": x0 > 0.5, "right": x1 < 0.5}
    for where, words in POSITION_WORDS.items():
        if wrong[where] and any(re.search(rf"\b{w}\b", t) for w in words):
            return f"« {where} » alors que l'image change autour de x={cx:.0%}, y={cy:.0%}"
    return ""


def check_steps(report: Report, course: Course, regions: list[StageRegion]) -> None:
    steps, m = course.steps, course.materials
    by_pos = {r.position: r for r in regions}
    picture_steps = [s for s in steps if s.stage_position is not None and s.stage_position >= 0]

    # Decomposition
    n = len(steps)
    report.add("decomposition", f"Entre {course_generator.MIN_STEPS} et {course_generator.MAX_STEPS} étapes",
               course_generator.MIN_STEPS <= n <= course_generator.MAX_STEPS, f"{n} étapes")
    positions = [s.stage_position for s in steps if s.stage_position is not None]
    if positions:
        report.add("decomposition", "Chaque étape est liée à sa propre image, dans l'ordre",
                   positions == sorted(positions), f"ordre des images : {positions}")
    else:
        report.add("decomposition", "Chaque étape est liée à sa propre image, dans l'ordre", False,
                   "cours ancien : images réparties sans lien avec le texte")

    # Colours: the mixes of each step must contain the colour the picture adds.
    for s in picture_steps:
        r = by_pos.get(s.stage_position)
        if not r or not r.colors:
            continue
        mixes = [course.palette_mixes[k].target_hex for k in s.color_keys if k in course.palette_mixes]
        best = min((delta_e(r.colors[0], h) for h in mixes), default=999)
        report.add("couleurs", f"Étape {s.number} : le mélange correspond à la couleur de l'image", best < 20,
                   f"écart ΔE {best:.0f} avec {r.colors[0]} (seuil 20)")
    unreproducible = [k for k, mix in course.palette_mixes.items() if not mix.reproducible]
    report.add("couleurs", "Les couleurs sont réalisables avec les peintures choisies", not unreproducible,
               f"approximatives : {', '.join(course.palette_mixes[k].target_name for k in unreproducible)}"
               if unreproducible else "")

    # Shapes and composition: the area named in the text is where the picture changes.
    for s in picture_steps:
        r = by_pos.get(s.stage_position)
        if r:
            why = _position_contradiction(s, r)
            report.add("forme_composition", f"Étape {s.number} : la zone décrite correspond à l'image", not why, why)

    # Techniques: known, suited to the size of the area, done with a suitable brush.
    brushes = knowledge.brushes()
    for s in steps:
        tech = technique_id(s.technique)
        report.add("techniques", f"Étape {s.number} : technique reconnue", bool(tech), s.technique)
        r = by_pos.get(s.stage_position) if s.stage_position is not None else None
        if tech and r:
            bad = (tech in BIG_AREA_TECHNIQUES and r.coverage < 0.03) or (tech in SMALL_AREA_TECHNIQUES and r.coverage > 0.3)
            report.add("techniques", f"Étape {s.number} : technique adaptée à la taille de la zone", not bad,
                       f"{s.technique} sur {r.coverage:.0%} de la toile")
        if tech:
            suited = tech in brushes[s.brush_id].techniques or tech == "sketching"
            report.add("techniques", f"Étape {s.number} : pinceau adapté à la technique", suited,
                       f"{s.brush_name} pour {s.technique}")

    # Pedagogy
    for s in steps:
        complete = all([s.objective, s.area, s.instructions, s.expected_result, s.drying_advice, s.common_mistakes])
        report.add("pedagogie", f"Étape {s.number} : toutes les rubriques sont remplies", complete)
        report.add("pedagogie", f"Étape {s.number} : pinceau possédé par l'élève", s.brush_id in m.brush_ids, s.brush_id)
        if m.level.value == "beginner":
            report.add("pedagogie", f"Étape {s.number} : assez détaillée pour un débutant", len(s.instructions) >= 3,
                       f"{len(s.instructions)} consignes")
        if m.language == "fr":
            hit = ENGLISH.search(_text(s))
            report.add("pedagogie", f"Étape {s.number} : entièrement en français", not hit,
                       f"mot anglais « {hit.group(0)} »" if hit else "")
    lines = [i.strip().lower() for s in steps for i in s.instructions]
    repeated = {i for i in lines if lines.count(i) >= 3 and len(i) > 40}
    generic = len(repeated) / max(1, len(set(lines)))
    report.numbers["consignes_repetees"] = round(generic, 2)
    report.add("pedagogie", "Consignes propres à ce tableau (peu de phrases répétées partout)", generic < 0.15,
               f"{len(repeated)} consignes identiques dans 3 étapes ou plus")


def evaluate(course: Course, course_dir: Path, original: Path) -> Report:
    report = Report(course.id, variant_of(course))
    stage_dir = course_dir / "stages"
    stages = sorted(stage_dir.glob("stage_*.png"))
    regions = check_reconstruction(report, stages, original)
    check_steps(report, course, regions)
    return report
