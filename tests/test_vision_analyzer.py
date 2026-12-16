import pytest

from backend.schemas.materials import Materials
from backend.services import vision_analyzer
from backend.services.llm import LLMError, parse_json

from tests.test_course_generator import FakeLLM


def test_measure_colors(painting):
    colors = vision_analyzer.measure_colors(painting)
    assert colors
    assert sum(c.coverage for c in colors) <= 1.0001
    assert colors == sorted(colors, key=lambda c: -c.coverage)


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
