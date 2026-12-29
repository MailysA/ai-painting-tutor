from PIL import Image
import pytest

from backend.schemas.artwork import ArtworkAnalysis
from backend.schemas.materials import Materials
from backend.services import vision_analyzer
from backend.services.llm import LLMError, parse_json

from tests.test_course_generator import FakeLLM


def test_measure_colors(painting):
    colors = vision_analyzer.measure_colors(painting)
    assert colors
    main = [c for c in colors if c.coverage >= 0.03]  # then the small accents, counted apart
    assert sum(c.coverage for c in main) <= 1.0001
    assert colors[:len(main)] == sorted(main, key=lambda c: -c.coverage)


def test_small_subject_gets_its_colour(tmp_path):
    """Swimmers in the sea: 1 % of the canvas, but the painter needs their skin tone."""
    img = Image.new("RGB", (400, 400))
    img.putdata([(0, 110 + y // 8, 130 + y // 8) for y in range(400) for _ in range(400)])
    img.paste((138, 79, 37), (180, 150, 220, 190))
    img.save(tmp_path / "sea.png")
    accents = [c for c in vision_analyzer.measure_colors(tmp_path / "sea.png") if c.coverage < 0.03]
    assert [vision_analyzer.color_engine.classify(c.hex) for c in accents] == ["brown"]
    assert accents[0].coverage == pytest.approx(0.01, abs=0.003)


def test_a_tiny_vivid_colour_is_kept(tmp_path):
    """The sun in an orange sky, the red roofs of a green coast: far less than 1 % of the canvas."""
    sky = [tuple(int(a + (b - a) * y / 399) for a, b in zip((109, 64, 14), (148, 59, 4))) for y in range(400) for _ in range(400)]
    img = Image.new("RGB", (400, 400))
    img.putdata(sky)
    assert not [c for c in _measured(img, tmp_path) if c.coverage < 0.03]  # nothing small to find yet
    img.paste((200, 50, 10), (190, 190, 214, 214))
    accents = [c for c in _measured(img, tmp_path) if c.coverage < 0.03]
    assert len(accents) == 1 and accents[0].hex.startswith("#C")


def _measured(img, tmp_path):
    img.save(tmp_path / "v.png")
    return vision_analyzer.measure_colors(tmp_path / "v.png")


def test_sunset_regions(tmp_path):
    from tests.conftest import make_sunset

    colors = vision_analyzer.measure_colors(make_sunset(tmp_path / "s.png"))
    wheres = {c.where for c in colors}
    assert "upper part" in wheres and "lower part" in wheres


def _llm_reply(measured, extra_hex="#123456"):
    return {
        "subject": "Hills", "composition": "c", "main_elements": ["hills"], "foreground": "f",
        "middle_ground": "m", "background": "b",
        "dominant_colors": [{"hex": measured[0].hex.lower(), "name": "sky", "where": "top", "coverage": 0.9},
                            {"hex": extra_hex, "name": "invented", "where": "x", "coverage": 0.1}],
        "lighting": "l", "shadows": "s", "color_relationships": "r", "difficulty": "easy",
        "techniques": ["blocking in"], "painting_order": ["sky"], "important_details": [],
        "observations": [{"text": "a", "certainty": "observed"}],
    }


def test_llm_analysis_keeps_only_measured_colours(painting):
    measured = vision_analyzer.measure_colors(painting)
    llm = FakeLLM([_llm_reply(measured)])
    a = vision_analyzer.analyze(painting, Materials(), llm=llm)
    assert a.source == "fake"
    assert [c.hex for c in a.dominant_colors] == [measured[0].hex]
    assert a.dominant_colors[0].coverage == measured[0].coverage


def test_llm_analysis_retries_invalid_json(painting):
    measured = vision_analyzer.measure_colors(painting)
    llm = FakeLLM([{"subject": "missing fields"}, _llm_reply(measured)])
    assert vision_analyzer.analyze(painting, Materials(), llm=llm).subject == "Hills"
    assert llm.calls == 2


def test_llm_analysis_gives_up(painting):
    with pytest.raises(LLMError):
        vision_analyzer.analyze(painting, Materials(), llm=FakeLLM([LLMError("x"), LLMError("y")]))


def test_parse_json_tolerates_fences():
    assert parse_json('Here:\n```json\n{"a": 1}\n```') == {"a": 1}
    assert parse_json('blah {"a": {"b": 2}} blah') == {"a": {"b": 2}}
    with pytest.raises(LLMError):
        parse_json("no json here")


def test_ai_coverage_is_ignored(painting):
    """A model may write coverage as a percentage (15 instead of 0.15): it is replaced by the measured value."""
    from backend.schemas.materials import Materials
    from backend.services import vision_analyzer as va
    from tests.test_course_generator import FakeLLM

    measured = va.measure_colors(painting)
    reply = {
        "subject": "s", "composition": "c", "main_elements": ["e"], "foreground": "f", "middle_ground": "m",
        "background": "b", "lighting": "l", "shadows": "sh", "color_relationships": "r", "difficulty": "easy",
        "techniques": ["t"], "painting_order": ["o"], "important_details": ["d"], "observations": [],
        "dominant_colors": [{"hex": c.hex, "name": "n", "where": "Présent dans les ondulations", "coverage": 15.0}
                            for c in measured],
    }
    a = va.analyze(painting, Materials(), llm=FakeLLM([reply]))
    assert [c.coverage for c in a.dominant_colors] == [c.coverage for c in measured]
    assert a.dominant_colors[0].where == "Présent dans les ondulations"


def test_analysis_is_acrylic_only():
    prompt = vision_analyzer._load_prompt("artwork_analysis.md")
    assert "acrylic painting" in prompt and '"medium": {' not in prompt
    assert "medium" not in ArtworkAnalysis.model_fields


def test_older_saved_analysis_with_a_medium_still_loads(painting):
    saved = vision_analyzer.mock_analysis(vision_analyzer.measure_colors(painting)).model_dump()
    saved["medium"] = {"medium": "oil", "confidence": 0.5, "clues": [], "acrylic_note": ""}
    assert "medium" not in ArtworkAnalysis.model_validate(saved).model_dump()


def test_ai_difficulty_score_is_sanitised():
    from backend.services.vision_analyzer import _clean_score
    assert _clean_score("4") == 4 and _clean_score(3.4) == 3
    assert _clean_score(9) is None and _clean_score("hard") is None and _clean_score(None) is None
