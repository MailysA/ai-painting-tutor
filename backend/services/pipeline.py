"""Course creation pipeline: analysis → reconstruction → colour mixes → steps → save."""

from __future__ import annotations

import logging

from backend.config import get_settings
from backend.schemas.artwork import ArtworkAnalysis
from backend.schemas.course import Course, CourseStatus
from backend.schemas.materials import Materials
from backend.services import color_engine, course_generator, storage, vision_analyzer
from backend.services.inverse_painting import (
    InversePaintingError,
    MockInversePaintingProvider,
    ReconstructionResult,
    get_inverse_painting_provider,
)
from backend.services.llm import get_llm
from backend.services.texts import tr

log = logging.getLogger(__name__)


def get_or_create_analysis(artwork_id: str, materials: Materials) -> ArtworkAnalysis:
    rec = storage.get_artwork(artwork_id)
    # Offline analyses are cheap and deterministic: always rebuild them so they follow the current
    # wording (older ones were English-only even when French was requested).
    if rec.analysis is None or rec.analysis.language != materials.language or rec.analysis.source == "mock":
        rec.analysis = vision_analyzer.analyze(storage.artwork_image_path(artwork_id), materials)
        storage.update_artwork(rec)
    return rec.analysis


def _reconstruct(image_path, out_dir, num_stages, lang: str = "en") -> tuple[ReconstructionResult, str]:
    try:
        return get_inverse_painting_provider().reconstruct(image_path, out_dir, num_stages), ""
    except InversePaintingError as exc:
        log.error("Inverse Painting unavailable, using preview stages: %s", exc)
        msg = tr("st_recon_down", lang)
        return MockInversePaintingProvider().reconstruct(image_path, out_dir, num_stages), msg


def _set_status(course: Course, status: CourseStatus, message: str) -> None:
    course.status, course.status_message = status, message
    storage.save_course(course)


def run_course(course_id: str) -> Course:
    course = storage.get_course(course_id)
    lang = course.materials.language
    course.reconstruction_disclaimer = tr("disclaimer", lang)
    messages: list[str] = []
    try:
        _set_status(course, CourseStatus.running, tr("st_studying", lang))
        course.analysis = get_or_create_analysis(course.artwork_id, course.materials)

        _set_status(course, CourseStatus.running, tr("st_reconstructing", lang))
        image_path = storage.artwork_image_path(course.artwork_id)
        stages_dir = storage.course_dir(course_id) / "stages"
        recon, msg = _reconstruct(image_path, stages_dir, get_settings().inverse_painting_num_stages, lang)
        if msg:
            messages.append(msg)

        _set_status(course, CourseStatus.running, tr("st_mixing", lang))
        course.palette_mixes = color_engine.build_palette(
            [(c.hex, c.name) for c in course.analysis.dominant_colors], course.materials.pigment_ids, lang
        )

        _set_status(course, CourseStatus.running, tr("st_writing", lang))
        llm = get_llm()
        image = vision_analyzer.image_bytes(image_path) if llm else None
        steps, msg = course_generator.generate_steps(
            course.analysis, course.materials, course.palette_mixes, len(recon.stages), llm, image
        )
        if msg:
            messages.append(msg)
        for i, step in enumerate(steps):
            stage = recon.stages[course_generator.stage_index_for_step(i, len(steps), len(recon.stages))]
            base = storage.course_dir(course_id)
            step.stage_image = str(stage.image_path.relative_to(base))
            step.stage_mask = str(stage.mask_path.relative_to(base)) if stage.mask_path else None
            step.stage_prompt = stage.prompt
            step.stage_source = recon.source
        course.steps = steps
        _set_status(course, CourseStatus.done, " ".join(messages))
    except Exception as exc:  # surface any failure to the UI instead of leaving the job "running"
        log.exception("Course %s failed", course_id)
        _set_status(course, CourseStatus.failed, tr("st_failed", lang, error=exc))
    return course
