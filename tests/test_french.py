"""French course content (offline mode) and the printable PDF export."""

import re

import pytest
from fastapi.testclient import TestClient

from backend.main import app
from backend.schemas.course import Course
from backend.schemas.materials import Materials
from backend.services import color_engine, course_generator, knowledge, storage, vision_analyzer
from backend.services.texts import of
from tests.conftest import make_landscape

client = TestClient(app, headers={"Authorization": "Bearer test-api-token"})

# Words that betray an untranslated English sentence.
ENGLISH = re.compile(r"\b(the|your|with|and|add|paint|colour|color|brush|step|layer|touch)\b", re.I)


def test_french_overlay_matches_knowledge_ids():
    over = knowledge._overlay("fr")
    assert set(over["pigments"]) == set(knowledge.pigments())
    assert set(over["brushes"]) == set(knowledge.brushes())
    assert set(over["techniques"]) == set(knowledge.methods()["techniques"])
    for fam, data in knowledge.recipes().items():
        assert len(over["families"][fam]["notes"]) == len(data["options"]), fam
        for i, opt in enumerate(data["options"]):
            # A French note exists wherever an English one does.
            assert bool(knowledge.option_note(fam, i, "fr")) == bool(opt["note"])
            if opt["note"]:
                assert knowledge.option_note(fam, i, "fr") != opt["note"]


def test_french_elision():
    assert of("Ocre jaune", "fr") == "d'Ocre jaune"
    assert of("Jaune primaire", "fr") == "de Jaune primaire"
    assert of("Yellow Ochre", "en") == "Yellow Ochre"


@pytest.mark.parametrize("hex_", ["#6B8E23", "#F28C28", "#87CEEB", "#E8DCC0", "#808080", "#5A2D82", "#C8A165"])
def test_french_mix_texts(hex_):
    owned = ["primary_yellow", "primary_red", "primary_blue", "titanium_white", "black", "yellow_ochre"]
    en, fr = color_engine.mix(hex_, owned, lang="en"), color_engine.mix(hex_, owned, lang="fr")
    # Same recipe whatever the language: only the words change.
    assert [(c.pigment_id, c.parts) for c in en.components] == [(c.pigment_id, c.parts) for c in fr.components]
    for text in [fr.target_name, fr.proportions, fr.how_to_lighten, fr.how_to_darken, fr.warm_cool,
                 fr.reduce_saturation, *fr.notes, *(c.name for c in fr.components)]:
        assert not ENGLISH.search(text), text
    assert "de Ocre" not in fr.proportions


def test_french_offline_course(painting):
    m = Materials(language="fr", brush_ids=["flat", "round", "detail", "filbert"])
    analysis = vision_analyzer.analyze(painting, m, llm=None)
    assert analysis.language == "fr" and "hors ligne" in analysis.subject
    palette = color_engine.build_palette([(c.hex, c.name) for c in analysis.dominant_colors], m.pigment_ids, "fr")
    steps = course_generator.template_steps(analysis, m, palette)
    assert course_generator.MIN_STEPS <= len(steps) <= course_generator.MAX_STEPS
    for s in steps:
        for text in [s.title, s.objective, s.area, s.brush_name, s.technique, s.expected_result,
                     s.drying_advice, *s.instructions, *s.common_mistakes]:
            assert not ENGLISH.search(text), text
    # The French region words still drive the colour choice of the first painting step.
    assert steps[1].color_keys


def test_pdf_export(tmp_path):
    with open(make_landscape(tmp_path / "l.png"), "rb") as f:
        art = client.post("/artworks", files={"file": ("l.png", f, "image/png")}).json()
    course = client.post("/courses", json={"artwork_id": art["id"], "materials": {"language": "fr"}}).json()
    r = client.get(f"/courses/{course['id']}/export.pdf")
    assert r.status_code == 200
    assert r.headers["content-type"] == "application/pdf"
    assert "cours-de-peinture" in r.headers["content-disposition"]
    assert r.content.startswith(b"%PDF")
    # Cover + mixes + at least one page of steps.
    assert len(re.findall(rb"/Type\s*/Page\b(?!s)", r.content)) >= 3


def test_pdf_export_errors():
    assert client.get("/courses/does-not-exist/export.pdf").status_code == 404
    pending = Course(id=storage.new_course_id(), artwork_id="a", materials=Materials())
    storage.save_course(pending)
    assert client.get(f"/courses/{pending.id}/export.pdf").status_code == 409
    r = client.get("/courses/x/export.pdf", headers={"Authorization": "Bearer wrong"})
    assert r.status_code == 401


def test_saved_course_follows_language(tmp_path):
    with open(make_landscape(tmp_path / "l.png"), "rb") as f:
        art = client.post("/artworks", files={"file": ("l.png", f, "image/png")}).json()
    en = client.post("/courses", json={"artwork_id": art["id"], "materials": {"language": "en"}}).json()
    en = client.get(f"/courses/{en['id']}").json()
    client.put(f"/courses/{en['id']}/progress", json={"current_step": 3, "completed_steps": [1, 2]})

    r = client.post(f"/courses/{en['id']}/language", json={"language": "fr"})
    assert r.status_code == 200, r.text
    fr = r.json()
    assert fr["materials"]["language"] == "fr"
    assert len(fr["steps"]) == len(en["steps"])
    # Same illustrations, same recipes, French words.
    assert [s["stage_image"] for s in fr["steps"]] == [s["stage_image"] for s in en["steps"]]
    # Picture-driven course: each step stays bound to the same picture.
    assert en["steps"][0]["stage_position"] == -1
    assert [s["stage_position"] for s in fr["steps"]] == [s["stage_position"] for s in en["steps"]]
    assert [[(c["pigment_id"], c["parts"]) for c in m["components"]] for m in fr["palette_mixes"].values()] == \
           [[(c["pigment_id"], c["parts"]) for c in m["components"]] for m in en["palette_mixes"].values()]
    for s in fr["steps"]:
        for text in [s["title"], *s["instructions"], s["drying_advice"]]:
            assert not ENGLISH.search(text), text
    for m in fr["palette_mixes"].values():
        for text in [m["how_to_lighten"], m["how_to_darken"], m["warm_cool"], *m["notes"]]:
            assert not ENGLISH.search(text), text
    # Progress is untouched, and the course is saved in French.
    assert client.get(f"/courses/{en['id']}/progress").json()["completed_steps"] == [1, 2]
    assert client.get(f"/courses/{en['id']}").json()["materials"]["language"] == "fr"


def test_ai_written_course_is_not_rewritten(tmp_path):
    with open(make_landscape(tmp_path / "l.png"), "rb") as f:
        art = client.post("/artworks", files={"file": ("l.png", f, "image/png")}).json()
    c = client.post("/courses", json={"artwork_id": art["id"], "materials": {"language": "en"}}).json()
    course = storage.get_course(c["id"])
    course.analysis = course.analysis.model_copy(update={"source": "claude"})
    storage.save_course(course)
    assert client.post(f"/courses/{c['id']}/language", json={"language": "fr"}).status_code == 409
    assert client.post("/courses/nope/language", json={"language": "fr"}).status_code == 404


def test_stale_french_course_is_rewritten(tmp_path):
    """Courses made before the offline mode was translated: tagged 'fr' but written in English."""
    with open(make_landscape(tmp_path / "l.png"), "rb") as f:
        art = client.post("/artworks", files={"file": ("l.png", f, "image/png")}).json()
    c = client.post("/courses", json={"artwork_id": art["id"], "materials": {"language": "en"}}).json()
    course = storage.get_course(c["id"])
    course.materials = course.materials.model_copy(update={"language": "fr"})
    storage.save_course(course)
    fr = client.post(f"/courses/{c['id']}/language", json={"language": "fr"}).json()
    assert "hors ligne" in fr["analysis"]["subject"]
    assert not ENGLISH.search(fr["steps"][1]["instructions"][-1])


def test_every_technique_has_a_waiting_tip():
    from backend.services.texts import tr
    for tid in knowledge.methods()["techniques"]:
        assert tr(f"wait_{tid}", "fr") and tr(f"wait_{tid}", "en")
