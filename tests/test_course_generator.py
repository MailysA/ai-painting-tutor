import pytest

from backend.schemas.materials import Materials
from backend.services import color_engine, course_generator, vision_analyzer
from backend.services.llm import LLMError


class FakeLLM:
    name = "fake"

    def __init__(self, replies):
        self.replies = list(replies)
        self.calls = 0

    def complete_json(self, system, prompt, image=None, media_type="image/png"):
        self.calls += 1
        r = self.replies.pop(0)
        if isinstance(r, Exception):
            raise r
        return r


def _setup(painting, **materials):
    m = Materials(**materials)
    analysis = vision_analyzer.analyze(painting, m, llm=None)
    palette = color_engine.build_palette([(c.hex, c.name) for c in analysis.dominant_colors], m.pigment_ids)
    return analysis, m, palette


@pytest.mark.parametrize("level", ["beginner", "intermediate"])
def test_template_course_rules(painting, level):
    analysis, m, palette = _setup(painting, level=level, brush_ids=["flat", "detail"])
    steps = course_generator.template_steps(analysis, m, palette)
    assert course_generator.MIN_STEPS <= len(steps) <= course_generator.MAX_STEPS
    assert [s.number for s in steps] == list(range(1, len(steps) + 1))
    for s in steps:
        assert s.brush_id in m.brush_ids
        assert set(s.color_keys) <= set(palette)
        assert s.instructions and s.drying_advice and s.expected_result
    assert steps[0].title.lower().startswith("prepare")


def test_beginner_gets_brush_tips(painting):
    analysis, m, palette = _setup(painting, level="beginner")
    beginner = course_generator.template_steps(analysis, m, palette)
    analysis, m2, palette = _setup(painting, level="intermediate")
    inter = course_generator.template_steps(analysis, m2, palette)
    assert sum(len(s.instructions) for s in beginner) > sum(len(s.instructions) for s in inter)


def _llm_step(**kw):
    base = dict(title="Sky", objective="o", area="sky", brush_id="flat", color_keys=["c1"], technique="wet-in-wet",
                instructions=["do it"], expected_result="e", drying_advice="d", common_mistakes=["m"])
    base.update(kw)
    return base


def test_llm_output_is_enforced(painting):
    analysis, m, palette = _setup(painting, brush_ids=["round", "detail"])
    steps = [_llm_step(brush_id="fan", color_keys=["c1", "c99"], area="foliage")] + [_llm_step() for _ in range(8)]
    llm = FakeLLM([{"steps": steps}])
    out, msg = course_generator.generate_steps(analysis, m, palette, 6, llm)
    assert msg == ""
    assert len(out) == 9
    assert all(s.brush_id in {"round", "detail"} for s in out)
    assert out[0].color_keys == ["c1"]


def test_llm_retry_then_fallback(painting):
    analysis, m, palette = _setup(painting)
    llm = FakeLLM([{"steps": [_llm_step()]}, LLMError("boom")])  # too few steps, then failure
    out, msg = course_generator.generate_steps(analysis, m, palette, 6, llm)
    assert llm.calls == 2
    assert "simplified" in msg
    assert len(out) >= course_generator.MIN_STEPS


@pytest.mark.parametrize("n_steps,n_stages", [(8, 10), (12, 6), (10, 10), (9, 1)])
def test_stage_mapping(n_steps, n_stages):
    idx = [course_generator.stage_index_for_step(i, n_steps, n_stages) for i in range(n_steps)]
    assert idx[0] == 0 and idx[-1] == n_stages - 1
    assert idx == sorted(idx)
    assert all(0 <= i < n_stages for i in idx)


def test_pick_brush_respects_ownership():
    assert course_generator.pick_brush("texture_tapping", ["fan", "flat"]) == "fan"
    assert course_generator.pick_brush("texture_tapping", ["detail"]) == "detail"
    assert course_generator.pick_brush("highlights", ["flat", "detail"]) == "detail"


def test_llm_text_uses_colour_names_and_unnumbered_titles(painting):
    analysis, m, palette = _setup(painting, brush_ids=["flat"])
    key, name = next(iter(palette)), next(iter(palette.values())).target_name
    steps = [_llm_step(title=f"{i + 1}. Sky", instructions=[f"Apply {key} in long strokes.", "Keep c99 as is."])
             for i in range(9)]
    out, _ = course_generator.generate_steps(analysis, m, palette, 6, FakeLLM([{"steps": steps}]))
    assert out[0].title == "Sky"
    assert out[0].instructions[0] == f"Apply {name} in long strokes."
    assert out[0].instructions[1] == "Keep c99 as is."  # unknown keys are left untouched


def test_captions_follow_the_pictures_of_the_step(tmp_path):
    from pathlib import Path

    from backend.services.stage_plan import StageRegion

    def region(name, y0, y1, parts=()):
        return StageRegion(position=0, image=Path(name), mask=None, label=None, bbox=(0, y0, 1, y1), coverage=0.3, parts=list(parts))

    r = region("stage_00.png", 0, 0.9, [region("part_00_0.png", 0, 0.3), region("stage_00.png", 0.7, 1)])
    good = course_generator._substeps(r, ["Haut du ciel", "Le sol"], "fr")
    assert [(x.image, x.text) for x in good] == [("stages/part_00_0.png", "Haut du ciel"), ("stages/stage_00.png", "Le sol")]
    fallback = course_generator._substeps(r, ["one caption is missing"], "fr")
    assert len(fallback) == 2 and fallback[0].text != fallback[1].text and "missing" not in fallback[0].text
    assert course_generator._substeps(region("stage_00.png", 0, 1), ["unexpected"], "fr") == []


def test_a_colour_named_in_the_text_gets_its_recipe():
    palette = color_engine.build_palette([("#4A5A2A", "olive green"), ("#2A3018", "dark olive green"), ("#D8C8A0", "cream")], [
        "primary_yellow", "primary_red", "primary_blue", "titanium_white", "black"], "en")
    names = {m.target_name: k for k, m in palette.items()}
    found = course_generator._colours_named(["Tap Dark olive green on the left.", "Then add cream."], palette)
    assert found == [names["dark olive green"], names["cream"]]
