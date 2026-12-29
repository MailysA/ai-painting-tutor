"""Course creation pipeline: analysis → reconstruction → colour mixes → steps → save."""

from __future__ import annotations

import json
import logging
import shutil
from pathlib import Path

from PIL import Image, ImageChops

from backend.schemas.artwork import ArtworkAnalysis
from backend.schemas.course import Course, CourseStatus, TechniquePreview
from backend.schemas.materials import Materials
from backend.services import color_engine, course_generator, difficulty, knowledge, pictures, stage_plan, storage, vision_analyzer
from backend.services.inverse_painting import (
    InversePaintingError,
    MockInversePaintingProvider,
    ReconstructionResult,
    StageImage,
    get_inverse_painting_provider,
)
from backend.services.llm import get_llm
from backend.services.texts import tr

log = logging.getLogger(__name__)

CANVAS_LONG_SIDE_CM = 40
ALL_PICTURES = 50  # everything the model paints: asking for fewer costs the same GPU time
PARTS = "parts.json"  # its label of each picture between two steps
PARTS_PER_STEP = 3
PROMPTS = "prompts.json"  # the model's own label of each picture, beside the pictures


def fit_canvas(artwork_id: str, materials: Materials) -> Materials:
    """The canvas is not asked: its long side is fixed and the short side follows the artwork's
    proportions, so positions in cm match the pictures without any stretching."""
    with Image.open(storage.artwork_image_path(artwork_id)) as img:
        w, h = img.size
    short = max(10, round(CANVAS_LONG_SIDE_CM * min(w, h) / max(w, h)))
    cw, ch = (CANVAS_LONG_SIDE_CM, short) if w >= h else (short, CANVAS_LONG_SIDE_CM)
    return materials.model_copy(update={"canvas_width_cm": cw, "canvas_height_cm": ch})


def get_or_create_analysis(artwork_id: str, materials: Materials) -> ArtworkAnalysis:
    rec = storage.get_artwork(artwork_id)
    materials = fit_canvas(artwork_id, materials)
    # Offline analyses are cheap and deterministic: always rebuild them so they follow the current
    # wording (older ones were English-only even when French was requested).
    stale = rec.analysis is None or rec.analysis.language != materials.language or rec.analysis.source == "mock"
    if stale:
        rec.analysis = vision_analyzer.analyze(storage.artwork_image_path(artwork_id), materials)
        storage.update_artwork(rec)
    elif rec.analysis.difficulty_score is None:
        # Older AI analysis: add the 1-5 score without a new AI call, using its easy/medium/hard.
        a = rec.analysis
        diff = difficulty.estimate(storage.artwork_image_path(artwork_id), a.language, difficulty.LEGACY[a.difficulty])
        rec.analysis = a.model_copy(update={"difficulty_score": diff})
        storage.update_artwork(rec)
    return rec.analysis


def _reconstruct(image_path, out_dir, num_stages, lang: str = "en") -> tuple[ReconstructionResult, str]:
    try:
        provider = get_inverse_painting_provider()
        if isinstance(provider, MockInversePaintingProvider):
            return provider.reconstruct(image_path, out_dir, num_stages), ""
        return _keep_pictures(provider.reconstruct(image_path, out_dir / "all", ALL_PICTURES), out_dir, num_stages, image_path), ""
    except InversePaintingError as exc:
        log.error("Inverse Painting unavailable, using preview stages: %s", exc)
        msg = tr("st_recon_down", lang)
        return MockInversePaintingProvider().reconstruct(image_path, out_dir, num_stages), msg


def _keep_pictures(recon: ReconstructionResult, out_dir: Path, count: int, reference: Path) -> ReconstructionResult:
    """Removes the stray marks (they would pass for changes), then keeps the pictures worth a step, each with the labels and areas of those skipped before it. All of them stay
    in all/ as light JPEG files, so that another choice needs no GPU."""
    stage_plan.repair_late_pictures([s.image_path for s in recon.stages], reference)
    useful = [recon.stages[i] for i in stage_plan.forward_pictures([s.image_path for s in recon.stages], reference)]
    ends = stage_plan.choose_pictures([s.image_path for s in useful], [s.prompt for s in useful], count,
                                      same_element=PARTS_PER_STEP)
    kept, start, part_labels = [], 0, {}
    for i, end in enumerate(ends):
        group, start = useful[start:end + 1], end + 1
        picture, mask = out_dir / f"stage_{i:02d}.png", None
        shutil.copyfile(group[-1].image_path, picture)
        inside = stage_plan.choose_pictures([s.image_path for s in group], [s.prompt for s in group], PARTS_PER_STEP,
                                            before=kept[-1].image_path if kept else None)
        for k, (first, last) in enumerate(zip([0, *(j + 1 for j in inside)], inside, strict=False)):
            name = picture.name if last == len(group) - 1 else f"part_{i:02d}_{k}.png"
            part_labels[name] = ", ".join(dict.fromkeys(s.prompt.strip() for s in group[first:last + 1] if s.prompt))
            if name != picture.name:
                shutil.copyfile(group[last].image_path, out_dir / name)
        if masks := [s.mask_path for s in group if s.mask_path]:
            with Image.open(masks[0]) as img:
                area = img.convert("L")
            for m in masks[1:]:
                with Image.open(m) as img:
                    area = ImageChops.lighter(area, img.convert("L"))
            mask = out_dir / f"mask_{i:02d}.png"
            area.save(mask)
        labels = dict.fromkeys(s.prompt.strip() for s in group if s.prompt and s.prompt.strip())
        kept.append(StageImage(index=i, image_path=picture, mask_path=mask, prompt=", ".join(labels) or None))
    for i, s in enumerate(recon.stages):
        raw = s.image_path.with_name(f"raw_{s.image_path.name}")
        with Image.open(raw if raw.exists() else s.image_path) as img:
            img.convert("RGB").save(s.image_path.with_name(f"{i:02d}.jpg"), quality=90)
        for f in (raw, s.image_path, s.mask_path):
            if f:
                f.unlink(missing_ok=True)
    storage.write_atomic(out_dir / PARTS, json.dumps(part_labels))
    storage.write_atomic(out_dir / "all" / PROMPTS, json.dumps([s.prompt for s in recon.stages]))
    return ReconstructionResult(source=recon.source, stages=kept)


def _earlier_pictures(course: Course, out_dir: Path, count: int, reference: Path) -> ReconstructionResult | None:
    """The pictures already reconstructed for the same artwork: writing the same painting for another level,
    or with other paints, then costs no GPU time."""
    earlier = [c for c in storage.list_courses(owner=course.owner)
               if c.id != course.id and c.artwork_id == course.artwork_id and c.owner == course.owner
               and c.status == CourseStatus.done and c.generated_by.get("reconstruction") == "inverse_painting"]
    for old in sorted(earlier, key=lambda c: not (storage.open_course_dir(c.id) / "stages" / "all").exists()):
        if is_unfinished(old):
            continue
        source = storage.course_dir(old.id) / "stages"
        if everything := sorted((source / "all").glob("*.jpg")):
            labels, stages = json.loads((source / "all" / PROMPTS).read_text(encoding="utf-8")), []
            (out_dir / "all").mkdir(parents=True, exist_ok=True)
            for i, f in enumerate(everything):
                with Image.open(f) as img:
                    img.save(picture := out_dir / "all" / f"stage_{i:02d}.png")
                stages.append(StageImage(index=i, image_path=picture, prompt=labels[i]))
            return _keep_pictures(ReconstructionResult(source="inverse_painting", stages=stages), out_dir, count, reference)
        if not (files := [f for name in ("stage_*.png", "mask_*.png", "part_*.png", PARTS) for f in source.glob(name)]):
            continue
        out_dir.mkdir(parents=True, exist_ok=True)
        for f in files:
            shutil.copyfile(f, out_dir / f.name)
        prompts = {s.stage_position: s.stage_prompt for s in old.steps}
        if (source / PROMPTS).exists():
            prompts = {int(k): v for k, v in json.loads((source / PROMPTS).read_text(encoding="utf-8")).items()}
        stage_plan.repair_late_pictures(sorted(out_dir.glob("stage_*.png")), reference)
        return ReconstructionResult(source="inverse_painting", stages=_stages_on_disk(out_dir, prompts))
    return None


def is_unfinished(course: Course) -> bool:
    """The last reconstructed picture leaves a part of the canvas bare."""
    stages = sorted((storage.open_course_dir(course.id) / "stages").glob("stage_*.png"))
    return bool(stages) and stage_plan.bare_share(stages[-1], storage.artwork_image_path(course.artwork_id)) > 0.01


def _regions(stages: list[StageImage]) -> list[stage_plan.StageRegion]:
    try:
        regions = stage_plan.stage_regions([s.image_path for s in stages], [s.mask_path for s in stages],
                                           [s.prompt for s in stages])
        for r in regions:
            shown, record = stage_plan.parts_of(r.image), r.image.with_name(PARTS)
            labels = json.loads(record.read_text(encoding="utf-8")) if record.exists() else {}
            parts = stage_plan.stage_regions(shown, labels=[labels.get(p.name) for p in shown],
                                             before=stages[r.position - 1].image_path if r.position else None)
            r.parts = parts if len(parts) > 1 else []
        return regions
    except OSError:
        log.exception("Could not analyse the reconstructed pictures; using the generic plan")
        return []


def _attach_pictures(steps: list, stages: list[StageImage], base: Path, source: str, sketch: Path | None) -> None:
    """Each step shows the picture it was written from (stage_position), or, for generic steps,
    pictures spread evenly across the progression."""
    for i, step in enumerate(steps):
        if step.stage_position == -1 and sketch is not None:
            step.stage_image, step.stage_mask, step.stage_prompt = str(sketch.relative_to(base)), None, None
            step.stage_source = "generated"
            continue
        if step.stage_position is not None and 0 <= step.stage_position < len(stages):
            stage = stages[step.stage_position]
        else:
            stage = stages[course_generator.stage_index_for_step(i, len(steps), len(stages))]
        step.stage_image = str(stage.image_path.relative_to(base))
        step.stage_mask = str(stage.mask_path.relative_to(base)) if stage.mask_path else None
        step.stage_prompt = stage.prompt
        step.stage_source = source


def _set_status(course: Course, status: CourseStatus, message: str, phase: int = 0) -> None:
    course.status, course.status_message, course.phase = status, message, phase
    storage.save_course(course)


def _techniques_preview(analysis: ArtworkAnalysis, lang: str, limit: int = 4) -> list[TechniquePreview]:
    """A few techniques of the coming tutorial, with a one-line tip, to show while it is generated."""
    ids = list(dict.fromkeys(course_generator.technique_for(t) for t in analysis.techniques))[:limit]
    return [TechniquePreview(id=i, name=knowledge.technique(i, lang)["name"], tip=tr(f"wait_{i}", lang)) for i in ids]


def run_course(course_id: str) -> Course:
    course = storage.get_course(course_id)
    lang = course.materials.language
    course.reconstruction_disclaimer = tr("disclaimer", lang)
    messages: list[str] = []
    try:
        _set_status(course, CourseStatus.running, tr("st_studying", lang), 1)
        course.analysis = get_or_create_analysis(course.artwork_id, course.materials)

        _set_status(course, CourseStatus.running, tr("st_mixing", lang), 2)
        course.palette_mixes = color_engine.build_palette(
            [(c.hex, c.name) for c in course.analysis.dominant_colors], course.materials.pigment_ids, lang
        )
        course.techniques_preview = _techniques_preview(course.analysis, lang)

        _set_status(course, CourseStatus.running, tr("st_reconstructing", lang), 3)
        image_path = storage.artwork_image_path(course.artwork_id)
        stages_dir = storage.course_dir(course_id) / "stages"
        score = course.analysis.difficulty_score
        count = difficulty.step_count(image_path, score.ai_score if score else None) - 1  # step 1 is the sketch
        recon, msg = (_earlier_pictures(course, stages_dir, count, image_path) if course.reuse_pictures else None), ""
        if recon is None:
            recon, msg = _reconstruct(image_path, stages_dir, count, lang)
        storage.write_atomic(stages_dir / PROMPTS, json.dumps({s.index: s.prompt for s in recon.stages}))
        if msg:
            messages.append(msg)

        _set_status(course, CourseStatus.running, tr("st_writing", lang), 4)
        llm = get_llm()
        regions = _regions(recon.stages)
        image = None
        if llm:
            image = stage_plan.step_sheet(image_path, regions) if regions else vision_analyzer.image_bytes(image_path)
        steps, msg = course_generator.generate_steps(
            course.analysis, course.materials, course.palette_mixes, len(recon.stages), llm, image, regions
        )
        if msg:
            messages.append(msg)
        course.generated_by = {
            "llm": f"{llm.name}:{llm.model}" if llm and not msg else "offline",
            "reconstruction": recon.source,
            "num_stages": str(len(recon.stages)),
        }
        if is_unfinished(course):
            course.generated_by["unfinished"] = "yes"
        sketch = None
        if any(s.stage_position == -1 for s in steps):
            size = Image.open(recon.stages[0].image_path).size
            sketch = stage_plan.sketch_image(image_path, size, stages_dir / "sketch.png")
        _attach_pictures(steps, recon.stages, storage.course_dir(course_id), recon.source, sketch)
        course.steps = steps
        pictures.try_save(f"courses/{course_id}/stages")
        _set_status(course, CourseStatus.done, " ".join(messages))
    except Exception as exc:  # surface any failure to the UI instead of leaving the job "running"
        log.exception("Course %s failed", course_id)
        _set_status(course, CourseStatus.failed, tr("st_failed", lang, error=exc))
    return course


class NotRelocalizableError(ValueError):
    """The course text was written by an AI provider: it cannot be rebuilt offline in another language."""


def relocalize_course(course_id: str, lang: str) -> Course:
    """Rewrites an offline (template) course in another language.

    Offline courses are deterministic: the analysis, colour mixes and steps are rebuilt from the same
    image and materials, so only the wording changes. Illustrations, step count and progress are kept.
    """
    course = storage.get_course(course_id)
    if course.status != CourseStatus.done:
        raise NotRelocalizableError("The course is not ready yet.")
    if course.analysis is None or course.analysis.source != "mock":
        if course.materials.language == lang:
            return course
        raise NotRelocalizableError("This course was written by the AI teacher; create it again in the other language.")
    # Courses made before the offline mode was translated are tagged "fr" but written in English:
    # the fixed offline subject line tells whether the text really is in the requested language.
    if course.materials.language == lang and course.analysis.subject == tr("mock_subject", lang):
        return course

    materials = course.materials.model_copy(update={"language": lang})
    image_path = storage.artwork_image_path(course.artwork_id)
    analysis = vision_analyzer.mock_analysis(vision_analyzer.measure_colors(image_path, lang=lang), lang)
    palette = color_engine.build_palette([(c.hex, c.name) for c in analysis.dominant_colors], materials.pigment_ids, lang)
    if any(s.stage_position is not None for s in course.steps):
        # Written from the pictures: rebuild the same steps from the same pictures.
        base = storage.open_course_dir(course_id)
        stages = _stages_on_disk(base / "stages", {s.stage_position: s.stage_prompt for s in course.steps})
        source = next((s.stage_source for s in course.steps if s.stage_position not in (None, -1)), "none")
        steps = course_generator.stage_steps(analysis, materials, palette, _regions(stages))
        sketch = base / "stages" / "sketch.png"
        _attach_pictures(steps, stages, base, source, sketch if sketch.exists() else None)
        course.materials, course.analysis, course.palette_mixes, course.steps = materials, analysis, palette, steps
        course.reconstruction_disclaimer = tr("disclaimer", lang)
        course.status_message = tr("st_offline", lang)
        storage.save_course(course)
        return course
    steps = course_generator.template_steps(analysis, materials, palette)

    # Keep the illustrations: same position when the step count is unchanged, else spread them again.
    old = course.steps
    stages = list(dict.fromkeys((s.stage_image, s.stage_mask, s.stage_prompt, s.stage_source) for s in old))
    for i, step in enumerate(steps):
        if len(old) == len(steps):
            src = old[i]
            stage = (src.stage_image, src.stage_mask, src.stage_prompt, src.stage_source)
        elif stages:
            stage = stages[course_generator.stage_index_for_step(i, len(steps), len(stages))]
        else:
            continue
        step.stage_image, step.stage_mask, step.stage_prompt, step.stage_source = stage

    course.materials, course.analysis, course.palette_mixes, course.steps = materials, analysis, palette, steps
    course.reconstruction_disclaimer = tr("disclaimer", lang)
    course.status_message = tr("st_offline", lang)
    storage.save_course(course)
    return course


def _stages_on_disk(stages_dir: Path, prompts: dict) -> list[StageImage]:
    """The reconstructed pictures saved for a course, in order (stage_00.png, stage_01.png...)."""
    stages = []
    for i, img in enumerate(sorted(stages_dir.glob("stage_*.png"))):
        mask = stages_dir / img.name.replace("stage_", "mask_")
        stages.append(StageImage(index=i, image_path=img, mask_path=mask if mask.exists() else None, prompt=prompts.get(i)))
    return stages
