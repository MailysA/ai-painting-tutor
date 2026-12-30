import json

import pytest

from backend.schemas.course import Course, CourseStep
from backend.schemas.materials import Materials
from backend.services import color_engine, doses, knowledge, markers
from backend.services.texts import tr

DEFAULT = [p.id for p in knowledge.pigments().values() if p.default]


def course(uses: list[list[str]], instructions=("Peignez.",)) -> Course:
    names = {"a": ("#8FB3C8", "bleu pâle"), "b": ("#571428", "bordeaux"), "w": ("#FFFFFF", "blanc")}
    steps = [CourseStep(number=n, title="t", objective="o", area="z", brush_id="flat", brush_name="Plat", color_keys=keys, technique="t",
                        instructions=list(instructions), expected_result="r", drying_advice="", common_mistakes=[]) for n, keys in enumerate(uses, 1)]
    mixes = {k: color_engine.mix(h, DEFAULT, name, "fr") for k, (h, name) in names.items()}
    return Course(id="x", artwork_id="y", materials=Materials(language="fr", canvas_width_cm=40, canvas_height_cm=30), steps=steps, palette_mixes=mixes)


@pytest.mark.parametrize("parts", [(80, 7, 4, 1), (20, 2, 1), (12, 3, 1), (3, 2), (120, 1), (1,), (30, 15, 9, 4)])
@pytest.mark.parametrize("ml", [0.1, 1, 3, 9])
def test_sizes_respect_the_proportions(parts, ml):
    volumes = [s[0] for s in doses.blobs(parts, ml)]
    ratios = [v / p for v, p in zip(volumes, parts)]
    assert max(ratios) / min(ratios) < 1.75  # sizes are rounded, but never to another colour
    assert sum(volumes) >= 0.7 * min(ml, 15)  # and there is enough


def test_each_colour_says_when_it_comes_back():
    c = doses.with_colours(course([["a"], ["b", "a"], ["a"]]), "fr")
    first, again, last = c.steps[0].colours[0], c.steps[1].colours[1], c.steps[2].colours[0]
    assert first.first and "tout le tableau (3 étapes)" in first.scope and "aux étapes 2 et 3" in first.reuse and "pot" in first.reuse
    assert not again.first and "à l'étape 1" in again.reuse and "à l'étape 3" in again.reuse
    assert "dernière fois" in last.reuse
    once = c.steps[1].colours[0]
    assert once.scope == "Quantité pour l'étape 2" and "seulement" in once.reuse
    assert sum(last.volumes) < sum(first.volumes)  # remade at the end, it only has one step to cover
    assert (first.number, once.number) == (1, 2) == (last.number, 2)


def test_the_stored_tutorial_is_left_alone():
    c = course([["a"]])
    doses.with_colours(c, "fr")
    assert c.steps[0].colours == [] and c.steps[0].numbered_instructions == []


def test_numbers_follow_the_names_of_the_colours():
    names = {"bleu": 1, "bleu pâle": 2}
    assert doses.numbered("Posez le Bleu pâle, puis le bleu.", names) == [("Posez le Bleu pâle", 2), (", puis le bleu", 1), (".", None)]
    assert doses.numbered("Restez bleuté.", names) == [("Restez bleuté.", None)]
    assert doses.numbered("Séchez.", {}) == [("Séchez.", None)]


def test_a_second_count_of_steps_is_not_shown():
    assert doses.numbered("Étape 2 : posez le brun.", {}) == [("Posez le brun.", None)]


def test_english_and_french_say_the_same():
    en, fr = (doses.with_colours(course([["a"], ["a"]]), lang).steps[0].colours[0] for lang in ("en", "fr"))
    assert en.volumes == fr.volumes and en.reuse != fr.reuse and "step 2" in en.reuse


def test_every_size_has_its_text():
    for size in doses.SIZES:
        assert doses.amount(size, "fr") != doses.amount(size, "en")
    assert tr("size_nuts", "fr", n=3) == "3 noisettes"


def test_hand_set_places_are_inside_the_pictures():
    for steps in json.loads(markers.PLACES.read_text("utf-8")).values():
        for step, colours in steps.items():
            points = [p for places in colours.values() for p in places]
            assert int(step) >= 1 and all(0.03 < x < 0.97 and 0.03 < y < 0.97 for x, y in points)
            assert all(abs(a[0] - b[0]) + abs(a[1] - b[1]) > 0.06 for i, a in enumerate(points) for b in points[:i])  # readable


def test_numbers_of_a_drawn_step_land_on_their_colour(tmp_path):
    from PIL import Image, ImageDraw
    before = Image.new("RGB", (300, 400), "#FFFFFF")
    before.save(tmp_path / "1.png")
    now = before.copy()
    ImageDraw.Draw(now).rectangle((0, 0, 150, 400), fill="#571428")
    ImageDraw.Draw(now).ellipse((200, 50, 240, 90), fill="#8FB3C8")
    now.save(tmp_path / "2.png")
    found = markers._find(str(tmp_path / "2.png"), str(tmp_path / "1.png"), ("#8FB3C8", "#571428", "#00FF00"), 0.0)
    assert {i for i, _, _ in found} == {0, 1}  # nothing is said about a colour that is not there
    for i, x, y in found:
        assert "#%02X%02X%02X" % now.getpixel((int(x * 300), int(y * 400))) == ("#8FB3C8", "#571428")[i]
