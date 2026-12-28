"""Know-how cards: complete, chosen from the painting, and written for the learner's level."""

import pytest

from backend.schemas.materials import Materials
from backend.services import color_engine, course_generator, knowledge, vision_analyzer
from tests.test_course_generator import FakeLLM, _llm_step

CARDS = {c["id"]: c for c in knowledge.landscape()["cards"]}


def _analysis(painting, **kw):
    a = vision_analyzer.analyze(painting, Materials(), llm=None)
    blank = dict(subject="", composition="", foreground="", middle_ground="", background="", main_elements=[],
                 painting_order=["x"], important_details=[])
    return a.model_copy(update={**blank, **kw})


@pytest.mark.parametrize("card", CARDS.values(), ids=list(CARDS))
def test_each_card_is_complete(card):
    assert card["wait"] in course_generator.WAITS and set(card["tools"]) <= set(knowledge.landscape()["tools"])
    assert len(card["beginner"]) >= 3 and len(card["intermediate"]) >= 3 and card["water"] and card["rescue"] and card["keywords"]


def test_cards_follow_the_painting_in_both_languages(painting):
    fr = _analysis(painting, main_elements=["sapins", "lac"], background="Montagnes au coucher de soleil")
    en = _analysis(painting, main_elements=["pines", "lake"], background="mountains at sunset")
    for a in (fr, en):
        assert {c["id"] for c in course_generator.landscape_cards(a)} == {"conifers", "still_water", "mountains", "sky"}


def test_words_inside_other_words_do_not_count(painting):
    # "mer" is in "premier", "pré" in "présence", "eau" in "tableau"
    a = _analysis(painting, subject="Un tableau au premier plan sombre, avec la présence d'un personnage")
    assert course_generator.landscape_cards(a) == []


def test_gestures_change_with_the_level_and_the_difficulty(painting):
    a = _analysis(painting, main_elements=["sapins"])
    easy = a.model_copy(update={"difficulty_score": a.difficulty_score.model_copy(update={"score": 2})})
    hard = a.model_copy(update={"difficulty_score": a.difficulty_score.model_copy(update={"score": 5})})
    texts = {(lv, s): course_generator._how_to(x, Materials(level=lv), None)
             for lv in ("beginner", "intermediate") for s, x in (("easy", easy), ("hard", hard))}
    assert len(set(texts.values())) == 4
    assert CARDS["conifers"]["beginner"][0] in texts["beginner", "easy"] and CARDS["conifers"]["beginner"][0] not in texts["intermediate", "easy"]


def test_unknown_tools_and_states_are_dropped(painting):
    m = Materials()
    a = vision_analyzer.analyze(painting, m, llm=None)
    palette = color_engine.build_palette([(c.hex, c.name) for c in a.dominant_colors], m.pigment_ids)
    llm = FakeLLM([{"steps": [_llm_step(tools=["sponge", "airbrush", "sponge"], wait="tomorrow") for _ in range(9)]}])
    steps, _ = course_generator.generate_steps(a, m, palette, 6, llm)
    assert steps[0].tools == ["sponge"] and steps[0].wait == "touch_dry" and steps[-1].wait is None
