"""Builds the step-by-step painting course.

Two paths share the same validation/enrichment:
- LLM path: the model writes the pedagogy but may only reference pre-computed colour keys and the
  user's own brushes (recipes always come from the deterministic colour engine).
- Template path (offline / fallback): deterministic steps derived from the artwork analysis.
"""

from __future__ import annotations

import logging
import re

from pydantic import BaseModel, Field, ValidationError

from backend.config import get_settings
from backend.schemas.artwork import ArtworkAnalysis
from backend.schemas.course import CourseStep, MixRecipe, SubStep
from backend.schemas.materials import Materials, PaintingLevel
from backend.services import knowledge
from backend.services import color_engine
from backend.services.color_engine import hex_to_hls
from backend.services.difficulty import MAX_STEPS, MIN_STEPS
from backend.services.llm import LLMError, LLMProvider
from backend.services.stage_plan import StageRegion
from backend.services.texts import label_key, model_label, tr
from backend.services.vision_analyzer import analysis_to_prompt_json, plain_name

log = logging.getLogger(__name__)

WAITS = ("wet", "touch_dry", "fully_dry")

TECHNIQUE_BRUSHES = {
    "sketching": ["detail", "round", "filbert", "flat"],
    "gradient_blending": ["flat", "filbert", "round"],
    "blocking_in": ["flat", "filbert", "round"],
    "soft_blending": ["filbert", "flat", "fan", "round"],
    "petal_strokes": ["filbert", "round", "detail"],
    "texture_tapping": ["fan", "filbert", "round", "flat"],
    "line_work": ["round", "detail", "filbert"],
    "stippling": ["round", "detail", "fan"],
    "highlights": ["detail", "round", "filbert"],
    "glazing": ["flat", "filbert", "round"],
    "scumbling": ["filbert", "flat", "round"],
    "dry_brush": ["flat", "fan", "filbert"],
    "edges": ["flat", "round"],
}

# English and French keywords ("rose" is left out in French: it is also the colour pink).
KEYWORD_TECHNIQUES = [
    (("flower", "petal", "bloom", "rose", "fleur", "pétale", "bouquet"), "petal_strokes"),
    (("tree", "foliage", "leaves", "bush", "grass", "foam",
      "arbre", "feuillage", "feuilles", "buisson", "herbe", "écume"), "texture_tapping"),
    (("branch", "stem", "trunk", "mast", "line", "branche", "tige", "tronc", "mât", "ligne"), "line_work"),
    (("cloud", "mist", "fog", "haze", "nuage", "brume", "brouillard"), "soft_blending"),
    (("sky", "sunset", "water", "sea", "gradient", "ciel", "coucher", "eau", "mer", "dégradé"), "gradient_blending"),
    (("highlight", "sparkle", "reflection", "accent", "rehaut", "éclat", "reflet", "lumière"), "highlights"),
    (("shadow", "dark", "ombre", "sombre"), "glazing"),
]

SHADOW_WORDS = ("shadow", "darkest", "ombre", "plus sombre")
HIGHLIGHT_WORDS = ("highlight", "sparkle", "rehaut", "éclat", "lumière")
REGION_WORDS = (
    ("upper part", ("upper", "sky", "background", "top", "haut", "ciel", "arrière-plan")),
    ("middle", ("middle", "horizon", "center", "centre", "milieu")),
    ("lower part", ("lower", "foreground", "ground", "bottom", "bas", "premier plan", "sol")),
)


class LLMStep(BaseModel):
    title: str
    objective: str
    area: str
    brush_id: str
    color_keys: list[str] = Field(default_factory=list)
    technique: str
    tools: list[str] = Field(default_factory=list)
    wait: str = "touch_dry"
    instructions: list[str] = Field(min_length=1)
    expected_result: str
    drying_advice: str
    common_mistakes: list[str] = Field(default_factory=list)
    substeps: list[str] = Field(default_factory=list)


class LLMCourse(BaseModel):
    steps: list[LLMStep]


# --------------------------------------------------------------------------- helpers


def pick_brush(technique: str, owned: list[str], area: str = "") -> str:
    prefs = list(TECHNIQUE_BRUSHES.get(technique, []))
    area_l = area.lower()
    for brush in knowledge.brushes().values():
        if any(a in area_l for a in brush.suitable_areas) and brush.id not in prefs:
            prefs.append(brush.id)
    for b in prefs:
        if b in owned:
            return b
    return sorted(owned, key=lambda b: knowledge.brushes()[b].priority_order)[0]


def technique_for(text: str, default: str = "blocking_in") -> str:
    t = text.split("(")[0].lower()
    for words, tech in KEYWORD_TECHNIQUES:
        if any(w in t for w in words):
            return tech
    return default


def _lightness(mix: MixRecipe) -> float:
    return hex_to_hls(mix.target_hex)[1]


def _canvas_marks(materials: Materials) -> dict[str, str]:
    """Canvas size and its thirds, in cm, for the composition step."""
    w, h = materials.canvas_width_cm, materials.canvas_height_cm
    return dict(w=f"{w:g}", h=f"{h:g}", w1=f"{round(w / 3)}", w2=f"{round(2 * w / 3)}",
                h1=f"{round(h / 3)}", h2=f"{round(2 * h / 3)}")


def _canvas_hint(materials: Materials, region: str) -> str:
    h = materials.canvas_height_cm
    third = round(h / 3)
    key = {"upper part": "hint_upper", "middle": "hint_middle", "lower part": "hint_lower"}.get(region)
    if not key:
        return ""
    return tr(key, materials.language, w=f"{materials.canvas_width_cm:g}", h=f"{h:g}", third=third, two_thirds=2 * third)


# --------------------------------------------------------------------------- template path


def _make_step(n: int, title: str, objective: str, area: str, technique: str, color_keys: list[str],
               materials: Materials, palette: dict[str, MixRecipe], expected: str, extra: list[str] | None = None) -> CourseStep:
    lang = materials.language
    if technique not in knowledge.methods()["techniques"]:
        technique = "blocking_in"
    tech = knowledge.technique(technique, lang)
    dry = knowledge.drying(lang)
    brush_id = pick_brush(technique, materials.brush_ids, area)
    b_name = knowledge.brush_text(brush_id, "name", lang)
    level = materials.level.value
    names = list(dict.fromkeys(palette[k].target_name for k in color_keys if k in palette))

    instructions = []
    if names:
        instructions.append(tr("prepare_colours", lang, names=", ".join(names)))
    instructions += extra or []
    sep = " : " if lang == "fr" else ": "
    instructions.append(f"{tech['name']}{sep}{tech['levels'][level]}")
    if materials.level == PaintingLevel.beginner:
        instructions.append(tr("with_brush", lang, brush=b_name.lower(), tip=knowledge.brush_text(brush_id, "beginner_tip", lang)))

    if technique == "gradient_blending":
        drying = dry["wet_in_wet"] + " " + tr("dry_before_next", lang)
    elif technique in {"blocking_in", "scumbling"}:
        drying = dry["thin_layer"] + " " + dry["thick_layer"]
    else:
        drying = dry["thin_layer"]

    return CourseStep(
        number=n, title=title, objective=objective, area=area, brush_id=brush_id, brush_name=b_name,
        color_keys=[k for k in color_keys if k in palette], technique=tech["name"], instructions=instructions,
        expected_result=expected, drying_advice=drying, common_mistakes=tech.get("common_mistakes", [])[:3],
    )


def template_steps(analysis: ArtworkAnalysis, materials: Materials, palette: dict[str, MixRecipe]) -> list[CourseStep]:
    keys_by_region: dict[str, list[str]] = {}
    for key, color in zip(palette, analysis.dominant_colors):
        keys_by_region.setdefault(color.where, []).append(key)
    by_light = sorted(palette, key=lambda k: _lightness(palette[k]))
    darkest, lightest = by_light[:2], by_light[-2:]
    mid = min(palette, key=lambda k: abs(_lightness(palette[k]) - 0.6))

    lang = materials.language

    def region_keys(text: str, fallback_index: int) -> tuple[list[str], str]:
        t = text.split("(")[0].lower()  # ignore colour names like "(light red)"
        if any(w in t for w in SHADOW_WORDS):
            return darkest, ""
        if any(w in t for w in HIGHLIGHT_WORDS):
            return lightest, ""
        for region, words in REGION_WORDS:
            if any(w in t for w in words) and keys_by_region.get(region):
                return keys_by_region[region][:3], region
        ordered = list(palette)
        return ordered[fallback_index % len(ordered) : fallback_index % len(ordered) + 2], ""

    plan: list[dict] = [dict(
        title=tr("s_sketch_title", lang),
        objective=tr("s_sketch_obj", lang),
        area=tr("s_sketch_area", lang, composition=analysis.composition),
        technique="sketching", keys=[mid],
        expected=tr("s_sketch_expected", lang),
        extra=[tr("s_sketch_thirds", lang, **_canvas_marks(materials)),
               tr("s_sketch_only", lang, elements=", ".join(analysis.main_elements[:5]))],
    )]
    for i, item in enumerate(analysis.painting_order[:7]):
        keys, region = region_keys(item, i)
        default_tech = "gradient_blending" if i == 0 else "blocking_in"
        tech = technique_for(item, default_tech)
        hint = _canvas_hint(materials, region)
        plan.append(dict(
            title=tr("s_paint_title", lang, item=item),
            objective=tr("s_paint_obj", lang, item=item if lang == "fr" else item.lower()),
            area=item, technique=tech, keys=keys,
            expected=tr("s_paint_expected", lang, item=item),
            extra=[hint] if hint else [],
        ))
    if not any(w in p["title"].lower() for p in plan for w in ("shadow", "ombre")):
        plan.append(dict(
            title=tr("s_shadow_title", lang), objective=tr("s_shadow_obj", lang),
            area=analysis.shadows, technique="glazing", keys=darkest,
            expected=tr("s_shadow_expected", lang), extra=[],
        ))
    plan.append(dict(
        title=tr("s_details_title", lang), objective=tr("s_details_obj", lang),
        area=", ".join(analysis.important_details) or tr("s_details_area", lang),
        technique="line_work", keys=darkest[:1] + lightest[-1:],
        expected=tr("s_details_expected", lang), extra=[],
    ))
    plan.append(dict(
        title=tr("s_final_title", lang), objective=tr("s_final_obj", lang),
        area=analysis.lighting, technique="highlights", keys=lightest,
        expected=tr("s_final_expected", lang),
        extra=[tr("s_final_step_back", lang)],
    ))
    # Pad to the minimum length with a mid-level detail pass on the largest masses.
    while len(plan) < MIN_STEPS:
        plan.insert(-2, dict(
            title=tr("s_refine_title", lang), objective=tr("s_refine_obj", lang),
            area=analysis.middle_ground, technique="soft_blending", keys=list(palette)[:3],
            expected=tr("s_refine_expected", lang), extra=[],
        ))
    plan = plan[:MAX_STEPS]
    return [
        _make_step(n, p["title"], p["objective"], p["area"], p["technique"], p["keys"], materials, palette, p["expected"], p["extra"])
        for n, p in enumerate(plan, start=1)
    ]


# --------------------------------------------------------------------------- steps written from the pictures

SMOOTH_LABELS = {"sky", "water", "sea", "ocean", "lake", "river", "background", "mist", "fog"}


def _palette_key(hex_: str, palette: dict[str, MixRecipe], materials: Materials) -> str:
    """Key of the palette colour closest to hex_, adding a new mix when none is close enough."""
    def dist(a: str, b: str) -> float:
        ra, ga, ba = (int(a[i : i + 2], 16) for i in (1, 3, 5))
        rb, gb, bb = (int(b[i : i + 2], 16) for i in (1, 3, 5))
        return ((ra - rb) * 0.3) ** 2 + ((ga - gb) * 0.59) ** 2 + ((ba - bb) * 0.11) ** 2
    if palette:
        best = min(palette, key=lambda k: dist(palette[k].target_hex, hex_))
        if dist(palette[best].target_hex, hex_) < 22 ** 2:
            return best
    key = f"c{len(palette) + 1}"
    while key in palette:
        key = f"c{int(key[1:]) + 1}"
    lang = materials.language
    palette[key] = color_engine.mix(hex_, materials.pigment_ids, plain_name(hex_, lang), lang)
    return key


def _zone(region: StageRegion, lang: str) -> str:
    x0, y0, x1, y1 = region.bbox
    if (y1 - y0) > 0.8 and (x1 - x0) > 0.8:
        return tr("zone_whole", lang)
    cx, cy = region.center
    zone = tr("zone_top" if cy < 0.36 else "zone_bottom" if cy > 0.64 else "zone_middle", lang)
    if x1 - x0 < 0.6:
        side = tr("side_left" if cx < 0.36 else "side_right" if cx > 0.64 else "side_centre", lang)
        zone = f"{zone}, {side}"
    return zone


def _where(region: StageRegion, materials: Materials) -> str:
    lang = materials.language
    w, h = materials.canvas_width_cm, materials.canvas_height_cm
    x0, y0, x1, y1 = region.bbox
    common = dict(zone=_zone(region, lang), y0=round(y0 * h), y1=round(y1 * h), pct=max(1, round(region.coverage * 100)))
    if x0 < 0.08 and x1 > 0.92:
        return tr("ss_where_full", lang, **common)
    return tr("ss_where_part", lang, x0=round(x0 * w), x1=round(x1 * w), **common)


def _substeps(region: StageRegion, captions: list[str], lang: str) -> list[SubStep]:
    """The step picture by picture. Without one caption per picture, each says where the change is."""
    if len(captions) != len(region.parts) or not all(c.strip() for c in captions):
        captions = [_zone(p, lang) for p in region.parts]
    return [SubStep(image=f"stages/{p.image.name}", text=c.strip()) for p, c in zip(region.parts, captions, strict=True)]


def _region_technique(key: str, pass_n: int, region: StageRegion) -> str:
    if pass_n == 1:
        if key in SMOOTH_LABELS:
            return "gradient_blending"
        return "blocking_in" if region.coverage > 0.2 else technique_for(key, "blocking_in")
    if region.coverage < 0.06:
        return "highlights" if region.lightness > 0.7 else "line_work"
    tech = technique_for(key, "scumbling")
    return {"gradient_blending": "soft_blending", "blocking_in": "scumbling"}.get(tech, tech)


def stage_steps(analysis: ArtworkAnalysis, materials: Materials, palette: dict[str, MixRecipe],
                regions: list[StageRegion]) -> list[CourseStep]:
    """One step per reconstructed picture, describing what that picture adds (area, colours,
    technique), after a composition step. May add colours to `palette` (in place) when a picture
    uses a colour the analysis did not list."""
    lang = materials.language
    regions = regions[: MAX_STEPS - 1]

    mid = min(palette, key=lambda k: abs(_lightness(palette[k]) - 0.6)) if palette else None
    sketch = _make_step(
        1, tr("s_sketch_title", lang), tr("s_sketch_obj", lang),
        tr("s_sketch_area", lang, composition=analysis.composition), "sketching", [mid] if mid else [],
        materials, palette, tr("s_sketch_expected", lang),
        [tr("s_sketch_thirds", lang, **_canvas_marks(materials)), tr("ss_sketch_picture", lang)],
    )
    sketch.stage_position = -1
    steps = [sketch]

    passes: dict[str, int] = {}
    for region in regions:
        raw = region.label or ""
        if raw:
            title_label, phrase = model_label(raw, lang)
            key = label_key(raw.split(",")[-1])  # the latest thing painted drives the technique
        else:
            title_label = _zone(region, lang)
            phrase = title_label[0].lower() + title_label[1:]
            key = ""
        group = raw.lower() or title_label
        passes[group] = passes.get(group, 0) + 1
        n = passes[group]
        pass_name = tr(f"pass_{n}", lang) if n <= 3 else tr("pass_n", lang, n=n)
        technique = _region_technique(key, n, region)
        # One recipe per colour name: two close shades both called "orange" would only confuse.
        by_name: dict[str, str] = {}
        for c in region.colors:
            k = _palette_key(c, palette, materials)
            by_name.setdefault(palette[k].target_name.lower(), k)
        keys = list(by_name.values())
        extra = [_where(region, materials), tr("ss_compare", lang)]
        if n > 1:
            extra.append(tr("ss_layer_tip", lang))
        step = _make_step(
            len(steps) + 1, tr("ss_title", lang, label=title_label, pass_name=pass_name),
            tr("ss_obj_first" if n == 1 else "ss_obj_more", lang, label_l=phrase),
            _where(region, materials), technique, keys, materials, palette,
            tr("ss_expected", lang, label=title_label), extra,
        )
        # The area is already the first extra line: keep it in "area" only.
        step.instructions = [i for i in step.instructions if i != step.area]
        step.stage_position = region.position
        step.substeps = _substeps(region, [], lang)
        steps.append(step)

    # Too few pictures (the model stopped early): finish with closing steps on the last picture,
    # keeping their natural order (refine -> shadows -> details -> final adjustments).
    last = regions[-1].position if regions else None
    by_light = sorted(palette, key=lambda k: _lightness(palette[k]))
    details_area = ", ".join(analysis.important_details) or tr("s_details_area", lang)
    closing = [
        ("s_shadow_title", "s_shadow_obj", analysis.shadows, "glazing", by_light[:2], "s_shadow_expected", []),
        ("s_details_title", "s_details_obj", details_area, "line_work", by_light[:1] + by_light[-1:], "s_details_expected", []),
        ("s_final_title", "s_final_obj", analysis.lighting, "highlights", by_light[-2:], "s_final_expected",
         [tr("s_final_step_back", lang)]),
    ]
    need = MIN_STEPS - len(steps)
    refine = ("s_refine_title", "s_refine_obj", analysis.middle_ground, "soft_blending", list(palette)[:3], "s_refine_expected", [])
    for t_key, o_key, area, tech, keys, e_key, extra in ([refine] * max(0, need - 3) + closing)[-need:] if need > 0 else []:
        step = _make_step(len(steps) + 1, tr(t_key, lang), tr(o_key, lang), area, tech, keys, materials, palette,
                          tr(e_key, lang), extra)
        step.stage_position = last
        steps.append(step)
    return steps


# --------------------------------------------------------------------------- know-how cards

MAX_CARDS = 6  # the elements that matter; more would drown the prompt


def landscape_cards(analysis: ArtworkAnalysis, regions: list[StageRegion] | None = None) -> list[dict]:
    """The cards of the elements found in this painting, most often mentioned first."""
    text = " ".join([analysis.subject, analysis.composition, analysis.foreground, analysis.middle_ground, analysis.background,
                     *analysis.main_elements, *analysis.painting_order, *analysis.important_details,
                     *(r.label or "" for r in regions or [])]).lower()
    found = []
    for card in knowledge.landscape()["cards"]:
        hits = sum(len(re.findall(rf"\b{re.escape(k.strip())}s?\b", text)) for k in card["keywords"])
        if hits:
            found.append((hits, card))
    return [card for _, card in sorted(found, key=lambda f: -f[0])[:MAX_CARDS]]


def _how_to(analysis: ArtworkAnalysis, materials: Materials, regions: list[StageRegion] | None) -> str:
    """The know-how section of the prompt, at the learner's level and for the difficulty of the painting."""
    base, level = knowledge.landscape(), materials.level.value
    score = analysis.difficulty_score.score if analysis.difficulty_score else 3
    if materials.level == PaintingLevel.beginner:
        fit = ("This painting is hard for a beginner: merge small shapes into simple masses, keep one gesture per instruction, "
               "and say what can be left out without harm." if score >= 4 else
               "Keep to the simplest gesture that gives the effect. Say how to hold the tool and how much paint and water to take.")
    else:
        fit = ("Name the gesture, then give what makes it richer here: edges, temperature, layers." if score >= 3 else
               "This painting is simple for this learner: use the freed time for edges, colour variations and glazes.")
    lines = [fit, "", "Household tools:"] + [f"- {i}: {t['use']}" for i, t in base["tools"].items()]
    lines += ["", "States of the paint:"] + [f"- {k}: {v}" for k, v in base["drying"].items()]
    for c in landscape_cards(analysis, regions):
        lines += ["", f"### {c['name']} (tools: {', '.join(c['tools']) or 'brushes only'}; then wait: {c['wait']})",
                  f"Water: {c['water']}", *(f"- {g}" for g in c[level]), f"If it goes wrong: {c['rescue']}"]
    return "\n".join(lines)


# --------------------------------------------------------------------------- LLM path


def _illustrations(materials: Materials, regions: list[StageRegion] | None, num_stages: int) -> tuple[str, str]:
    """(illustrations section, step count rule) of the course prompt."""
    if not regions:
        return (f"The app has {num_stages} reconstructed progression images, shown in order across your steps.",
                f"Write {MIN_STEPS}–{MAX_STEPS} steps.")
    en = materials.model_copy(update={"language": "en"})
    lines = ["Each step is shown next to ONE picture. Step 1 is the composition sketch. Each following "
             "step shows the canvas after this change (measured on the pictures):",
             "The attached sheet shows the REFERENCE, then the canvas after each step (STEP 4.1, 4.2: the pictures "
             "inside step 4). Look at each picture and the one before it, and write the step about what really appears "
             "or changes between them. The labels below come from a small model and are often wrong: trust the pictures. "
             "Never ask for an element that is not on the step's picture yet, nor present as new one that was already "
             "there. Late steps often only refine: say what gets sharper, lighter or richer, and where."]
    for i, r in enumerate(regions, start=2):
        label = f"the model labelled it \"{r.label}\"; " if r.label else ""
        lines.append(f"- Step {i}: {label}{_where(r, en)} Colours of the change: {', '.join(r.colors) or 'n/a'}.")
        for k, p in enumerate(r.parts, start=1):
            seen = f"labelled \"{p.label}\"; " if p.label else ""
            lines.append(f"    - picture {k} of {len(r.parts)}: {seen}{_where(p, en)} Colours: {', '.join(p.colors) or 'n/a'}.")
    return "\n".join(lines), (f"Write EXACTLY {len(regions) + 1} steps, in this order: step 1 = composition sketch, "
                              "then one step per picture above, describing ONLY the change that picture shows.")


def llm_steps(analysis: ArtworkAnalysis, materials: Materials, palette: dict[str, MixRecipe],
              num_stages: int, llm: LLMProvider, image: bytes | None = None,
              regions: list[StageRegion] | None = None) -> list[CourseStep]:
    brushes = knowledge.brushes()
    palette_txt = "\n".join(
        f"- {k}: {m.target_name} ({m.target_hex}) → {m.proportions}"
        + ("" if m.reproducible else " [only approximate with these paints]")
        for k, m in palette.items()
    )
    brushes_txt = "\n".join(f"- {b}: {brushes[b].name} — {brushes[b].purpose}" for b in materials.brush_ids)
    regions = regions[: MAX_STEPS - 1] if regions else None
    illustrations, count_rule = _illustrations(materials, regions, num_stages)
    prompt = (
        (get_settings().prompts_dir / "course_generation.md").read_text(encoding="utf-8")
        .replace("{{LEVEL}}", materials.level.value)
        .replace("{{CANVAS}}", f"{materials.canvas_width_cm:g} × {materials.canvas_height_cm:g} cm")
        .replace("{{ANALYSIS}}", analysis_to_prompt_json(analysis))
        .replace("{{PALETTE}}", palette_txt)
        .replace("{{BRUSHES}}", brushes_txt)
        .replace("{{ILLUSTRATIONS}}", illustrations)
        .replace("{{HOW_TO}}", _how_to(analysis, materials, regions))
        .replace("{{STEP_COUNT_RULE}}", count_rule)
        .replace("{{LANGUAGE}}", {"en": "English", "fr": "French"}[materials.language])
    )
    system = "You are an acrylic painting teacher. You reply with JSON only."
    last_err: Exception | None = None
    for _ in range(2):
        try:
            course = LLMCourse.model_validate(llm.complete_json(system, prompt, image=image))
            if regions:
                if len(course.steps) != len(regions) + 1:
                    raise LLMError(f"Expected exactly {len(regions) + 1} steps, got {len(course.steps)}.")
            elif not MIN_STEPS <= len(course.steps) <= MAX_STEPS:
                raise LLMError(f"Expected {MIN_STEPS}-{MAX_STEPS} steps, got {len(course.steps)}.")
            steps = [_enforce(n, s, materials, palette) for n, s in enumerate(course.steps, start=1)]
            steps[0].tools, steps[0].wait = ([], None) if regions else (steps[0].tools, steps[0].wait)  # a pencil drawing
            steps[-1].wait = None  # nothing comes after
            if regions:
                for step, position in zip(steps, [-1] + [r.position for r in regions]):
                    step.stage_position = position
                for step, reply, region in zip(steps[1:], course.steps[1:], regions, strict=True):
                    step.substeps = _substeps(region, [_named(x, palette) for x in reply.substeps], materials.language)
            return steps
        except (LLMError, ValidationError) as exc:
            last_err = exc
            log.warning("Course generation attempt failed: %s", exc)
            prompt += f"\n\nYour previous reply was invalid ({str(exc)[:300]}). Reply with valid JSON only."
    raise LLMError(f"Course generation failed: {last_err}")


_KEY = re.compile(r"\b(c\d{1,2})\b")
_NUMBERED = re.compile(r"^\s*(?:(?:step|étape)\s*)?\d+\s*[.):\-–—]\s*", re.I)


def _named(text: str, palette: dict[str, MixRecipe]) -> str:
    """Replace colour keys the model wrote in a sentence ("apply c7") by the colour's name."""
    return _KEY.sub(lambda m: palette[m.group(1)].target_name if m.group(1) in palette else m.group(1), text)


def _colours_named(texts: list[str], palette: dict[str, MixRecipe]) -> list[str]:
    """Keys of the colours a step names: each needs its recipe beside it."""
    text, keys = " ".join(texts).lower(), []
    for key, m in sorted(palette.items(), key=lambda i: -len(i[1].target_name)):  # "dark olive green" before "olive green"
        pattern = rf"\b{re.escape(m.target_name.lower())}\b"
        if re.search(pattern, text):
            keys.append(key)
            text = re.sub(pattern, " ", text)
    return sorted(keys, key=list(palette).index)


def _enforce(n: int, s: LLMStep, materials: Materials, palette: dict[str, MixRecipe]) -> CourseStep:
    """Guarantee business rules regardless of what the model wrote."""
    s = s.model_copy(update={
        "title": _NUMBERED.sub("", s.title).strip() or s.title,  # the app already shows the number
        **{f: _named(getattr(s, f), palette) for f in ("objective", "area", "technique", "expected_result", "drying_advice")},
        "instructions": [_named(x, palette) for x in s.instructions],
        "common_mistakes": [_named(x, palette) for x in s.common_mistakes],
    })
    brush_id = s.brush_id if s.brush_id in materials.brush_ids else pick_brush(technique_for(s.technique + " " + s.area), materials.brush_ids, s.area)
    return CourseStep(
        number=n, title=s.title, objective=s.objective, area=s.area,
        brush_id=brush_id, brush_name=knowledge.brush_text(brush_id, "name", materials.language),
        color_keys=list(dict.fromkeys([k for k in s.color_keys if k in palette] + _colours_named(s.instructions, palette))),
        tools=[x for x in dict.fromkeys(s.tools) if x in knowledge.landscape()["tools"]],
        wait=s.wait if s.wait in WAITS else "touch_dry",
        technique=s.technique, instructions=s.instructions, expected_result=s.expected_result,
        drying_advice=s.drying_advice, common_mistakes=s.common_mistakes,
    )


# --------------------------------------------------------------------------- entry points


def stage_index_for_step(step_idx: int, num_steps: int, num_stages: int) -> int:
    """Spread the reconstructed stages evenly across steps (first step → first stage, last → last)."""
    if num_stages <= 1 or num_steps <= 1:
        return num_stages - 1 if num_steps <= 1 else 0
    return round(step_idx * (num_stages - 1) / (num_steps - 1))


def generate_steps(analysis: ArtworkAnalysis, materials: Materials, palette: dict[str, MixRecipe],
                   num_stages: int, llm: LLMProvider | None, image: bytes | None = None,
                   regions: list[StageRegion] | None = None) -> tuple[list[CourseStep], str]:
    """Returns (steps, message). With `regions` (what each reconstructed picture changes), every
    step is written from its own picture; steps then carry `stage_position`. Falls back to the
    offline steps if the LLM fails."""
    def offline() -> list[CourseStep]:
        return stage_steps(analysis, materials, palette, regions) if regions else template_steps(analysis, materials, palette)

    if llm is None:
        return offline(), tr("st_offline", materials.language)
    try:
        return llm_steps(analysis, materials, palette, num_stages, llm, image, regions), ""
    except LLMError as exc:
        log.error("Falling back to offline course: %s", exc)
        return offline(), tr("st_llm_down", materials.language)
