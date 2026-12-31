"""The drawn tutorials: complete in both languages, separate from the real gallery, with a model at the right size."""

from pathlib import Path

import pytest
from PIL import Image

from backend.config import PROJECT_ROOT
from backend.schemas.course import Course
from backend.services import gallery, knowledge, pdf_export, storage
from scripts import mini_courses

TUTORIELS = mini_courses.tutorials()
import commun  # noqa: E402  (tutorials() makes the folder of the drawings importable)


def blank(page: Path, width: int, height: int) -> None:
    """In place of Chrome, which GitHub's machine does not have: an empty picture of the same size."""
    Image.new("RGB", (2 * width, 2 * height), "white").save(page.with_suffix(".png"))


@pytest.fixture(params=TUTORIELS, ids=[t["slug"] for t in TUTORIELS])
def course(request, monkeypatch) -> Course:
    monkeypatch.setattr(mini_courses, "photograph", lambda drawings, size: [Image.new("RGB", (120, 160), "white") for _ in drawings])
    monkeypatch.setattr(commun, "photograph", blank)
    made = mini_courses.make(request.param)
    storage.save_course(made)
    return made


def test_a_drawn_tutorial_is_complete(course):
    assert 8 <= len(course.steps) <= 15
    folder = storage.course_dir(course.id)
    for step in course.steps:
        assert step.instructions and step.common_mistakes and step.expected_result
        assert step.brush_id in course.materials.brush_ids
        assert set(step.color_keys) <= set(course.palette_mixes)
        assert all((folder / p).exists() for p in [step.stage_image, *(s.image for s in step.substeps)])
        assert all(knowledge.tool_name(x, lang) for x in step.tools for lang in ("en", "fr"))
    assert all(m.confidence != "low" for m in course.palette_mixes.values())  # the five basic tubes are enough


def test_every_text_is_translated(course):
    missing = [t for t in gallery.texts(course) if t not in course.translations["en"]]
    assert missing == []
    english = gallery.in_language(course, "en")
    assert "drawn" in english.reconstruction_disclaimer and english.steps[0].title != course.steps[0].title


def test_the_model_is_printed_at_the_size_of_the_canvas(course, monkeypatch):
    sizes = []
    real = pdf_export.CoursePDF.image
    monkeypatch.setattr(pdf_export.CoursePDF, "image", lambda self, img, x, y, w, h: sizes.append((w, h)) or real(self, img, x, y, w, h))
    assert pdf_export.tracing_pdf(course).startswith(b"%PDF")
    assert sizes == [(course.materials.canvas_width_cm * 10, course.materials.canvas_height_cm * 10)]


def test_little_classics_are_landscape_canvases_that_name_hokusai_only_when_due(course):
    if course.collection != "classics":
        assert (course.materials.canvas_width_cm, course.materials.canvas_height_cm) == (15, 20) and not course.published.artist
        return
    assert (course.materials.canvas_width_cm, course.materials.canvas_height_cm) == (20, 15)
    assert gallery.painting_key(course) == course.id
    with Image.open(storage.artwork_dir(course.artwork_id) / "original.png") as img:
        assert img.size == (3200, 2400)
    original = course.published.title == "Le bouquet de coquelicots"  # our own composition: it must not claim to be a Hokusai
    for lang in ("fr", "en"):
        assert ("Hokusai" in gallery.in_language(course, lang).reconstruction_disclaimer) != original


def test_pieces_painted_as_one_have_a_single_outline():
    neck = '<path d="M0,0 L9,9" fill="none" stroke="#F2A3AE" stroke-width="76"/>'
    drawn = mini_courses.lines(f'<circle cx="1" fill="#112233"/><!--one-->{neck}<circle cx="2" fill="#F2A3AE"/><!--/one-->', "#333333", "#ffffff", 2)
    assert drawn == ('<circle cx="1" fill="#ffffff" stroke="#333333" stroke-width="2"/>'
                     '<path d="M0,0 L9,9" fill="none" stroke="#333333" stroke-width="80.0"/><circle cx="2" fill="#333333" stroke="#333333" stroke-width="4"/>'
                     '<path d="M0,0 L9,9" fill="none" stroke="#ffffff" stroke-width="76.0"/><circle cx="2" fill="#ffffff"/>')


def test_the_trial_folder_is_not_the_real_one():
    assert mini_courses.OUT == PROJECT_ROOT / "data" / "apercu"
    assert mini_courses.SEPARATE["DATABASE_URL"] == mini_courses.SEPARATE["SUPABASE_URL"] == ""


@pytest.mark.skipif(not Path(commun.CHROME).exists(), reason="needs Google Chrome")
def test_the_print_is_photographed_at_four_times_its_size():
    picture = mini_courses.large('<rect width="800" height="600" fill="#BF4630"/>', (800, 600))
    assert picture.size == (3200, 2400) and picture.getpixel((1600, 1200)) != (255, 255, 255)
