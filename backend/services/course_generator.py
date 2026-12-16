"""Builds the step-by-step painting course.

Two paths share the same validation/enrichment:
- LLM path: the model writes the pedagogy but may only reference pre-computed colour keys and the
  user's own brushes (recipes always come from the deterministic colour engine).
- Template path (offline / fallback): deterministic steps derived from the artwork analysis.
"""

from __future__ import annotations

import logging

from pydantic import BaseModel, Field, ValidationError

from backend.config import get_settings
from backend.schemas.artwork import ArtworkAnalysis
from backend.schemas.course import CourseStep, MixRecipe
from backend.schemas.materials import Materials, PaintingLevel
from backend.services import knowledge
from backend.services.color_engine import hex_to_hls
from backend.services.llm import LLMError, LLMProvider
from backend.services.texts import tr
from backend.services.vision_analyzer import analysis_to_prompt_json

log = logging.getLogger(__name__)

MIN_STEPS, MAX_STEPS = 8, 12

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
    instructions: list[str] = Field(min_length=1)
    expected_result: str
    drying_advice: str
    common_mistakes: list[str] = Field(default_factory=list)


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
    w, h = f"{materials.canvas_width_cm:g}", f"{materials.canvas_height_cm:g}"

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
        extra=[tr("s_sketch_thirds", lang, w=w, h=h),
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


# --------------------------------------------------------------------------- LLM path


def llm_steps(analysis: ArtworkAnalysis, materials: Materials, palette: dict[str, MixRecipe],
              num_stages: int, llm: LLMProvider, image: bytes | None = None) -> list[CourseStep]:
    brushes = knowledge.brushes()
    palette_txt = "\n".join(
        f"- {k}: {m.target_name} ({m.target_hex}) → {m.proportions}"
        + ("" if m.reproducible else " [only approximate with these paints]")
        for k, m in palette.items()
    )
    brushes_txt = "\n".join(f"- {b}: {brushes[b].name} — {brushes[b].purpose}" for b in materials.brush_ids)
    prompt = (
        (get_settings().prompts_dir / "course_generation.md").read_text(encoding="utf-8")
        .replace("{{LEVEL}}", materials.level.value)
        .replace("{{CANVAS}}", f"{materials.canvas_width_cm:g} × {materials.canvas_height_cm:g} cm")
        .replace("{{ANALYSIS}}", analysis_to_prompt_json(analysis))
        .replace("{{PALETTE}}", palette_txt)
        .replace("{{BRUSHES}}", brushes_txt)
        .replace("{{NUM_STAGES}}", str(num_stages))
        .replace("{{MIN_STEPS}}", str(MIN_STEPS))
        .replace("{{MAX_STEPS}}", str(MAX_STEPS))
        .replace("{{LANGUAGE}}", {"en": "English", "fr": "French"}[materials.language])
    )
    system = "You are an acrylic painting teacher. You reply with JSON only."
    last_err: Exception | None = None
    for _ in range(2):
        try:
            course = LLMCourse.model_validate(llm.complete_json(system, prompt, image=image))
            if not MIN_STEPS <= len(course.steps) <= MAX_STEPS:
                raise LLMError(f"Expected {MIN_STEPS}-{MAX_STEPS} steps, got {len(course.steps)}.")
            return [_enforce(n, s, materials, palette) for n, s in enumerate(course.steps, start=1)]
        except (LLMError, ValidationError) as exc:
            last_err = exc
            log.warning("Course generation attempt failed: %s", exc)
            prompt += f"\n\nYour previous reply was invalid ({str(exc)[:300]}). Reply with valid JSON only."
    raise LLMError(f"Course generation failed: {last_err}")


def _enforce(n: int, s: LLMStep, materials: Materials, palette: dict[str, MixRecipe]) -> CourseStep:
    """Guarantee business rules regardless of what the model wrote."""
    brush_id = s.brush_id if s.brush_id in materials.brush_ids else pick_brush(technique_for(s.technique + " " + s.area), materials.brush_ids, s.area)
    return CourseStep(
        number=n, title=s.title, objective=s.objective, area=s.area,
        brush_id=brush_id, brush_name=knowledge.brush_text(brush_id, "name", materials.language),
        color_keys=[k for k in s.color_keys if k in palette],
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
                   num_stages: int, llm: LLMProvider | None, image: bytes | None = None) -> tuple[list[CourseStep], str]:
    """Returns (steps, message). Falls back to the template if the LLM fails."""
    if llm is None:
        return template_steps(analysis, materials, palette), tr("st_offline", materials.language)
    try:
        return llm_steps(analysis, materials, palette, num_stages, llm, image), ""
    except LLMError as exc:
        log.error("Falling back to template course: %s", exc)
        return template_steps(analysis, materials, palette), tr("st_llm_down", materials.language)
