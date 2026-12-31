import hashlib
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent.parent / "frontend"))
import landing  # noqa: E402
from i18n import t  # noqa: E402

from backend.services import color_engine, doses, knowledge  # noqa: E402


def say(key, **kwargs):
    return t(key, "fr", **kwargs)


DEMO = {
    "title": {"fr": "Les <foins>"}, "credit": "Anonyme, 1880", "ratio": 1.25, "original": "00.jpg",
    "steps": [{"image": f"{i:02d}.jpg", "title": {"fr": f"Geste {i}"}, "text": {"fr": "Pose le ciel."}, "brush": "flat",
               "mixes": [{"name": {"fr": "bleu pâle"}, "hex": "#AABBCC", "parts": [["primary_blue", "#1144AA", {"fr": "un petit pois", "en": "a pea"}], ["titanium_white", "#FAFAF7", {"fr": "une noisette", "en": "a hazelnut"}]]}]}
              for i in range(1, 12)]}


def play(d, lang="fr"):
    return landing.demo_html(d, "easy", True, lambda k, **kw: t(k, lang, **kw), lang, lambda h, label: f"[{h} {label}]", str, str)


def test_every_step_of_the_tutorial_is_shown():
    page = play(DEMO)
    assert page.count('class="l-step') == 12 and page.count('<button type="button"><img') == 12  # the painting, then 11 steps
    assert "Étape 11 sur 11" in page and "Geste 11" in page and "[#1144AA primary_blue : un petit pois]" in page
    assert "Les &lt;foins&gt;" in page and "<foins>" not in page


def test_two_examples_have_a_button_each_and_one_is_shown():
    page = landing.demos_html({"easy": DEMO, "master": DEMO}, say, "fr", lambda h, label: "", str, str)
    assert page.count('class="l-demo"') == 1 and page.count('class="l-demo off"') == 1 and "Un tableau facile" in page and "Un grand maître" in page
    assert "l-choose" not in landing.demos_html({"easy": DEMO}, say, "fr", lambda h, label: "", str, str)


def test_a_missing_translation_falls_back_to_the_other_language():
    assert "Geste 3" in play(DEMO, "en")


def test_nothing_is_shown_without_an_exported_tutorial(tmp_path, monkeypatch):
    monkeypatch.setattr(landing, "SHOWCASE", tmp_path)
    assert landing.demos() == {}


@pytest.mark.parametrize("example", landing.EXAMPLES)
def test_the_published_tutorials_are_complete(example):
    d = landing.demos()[example]
    assert 8 <= len(d["steps"]) <= 15
    for name in [d["original"], *(s["image"] for s in d["steps"])]:
        assert (landing.SHOWCASE / example / name).is_file()
        assert hashlib.sha256((landing.SHOWCASE / example / name).read_bytes()).hexdigest()[:8] in name  # else visitors keep seeing the previous example
    for s in d["steps"]:
        assert set(s["title"]) == set(s["text"]) == {"fr", "en"}


@pytest.mark.parametrize("lang", ["fr", "en"])
def test_every_collection_has_its_pictures_and_texts(lang):
    sets = landing.collections()
    assert list(sets) == ["dolce_vita", "countryside", "tropical", "animals", "restroom", "classics"]
    assert all((landing.COLLECTIONS.parent / f).is_file() and alt[lang] for f, alt in landing.HERO)
    for name, cards in sets.items():
        assert len(cards) == {"restroom": 8, "classics": 4}.get(name, 6) and all((landing.COLLECTIONS / c["image"]).is_file() for c in cards)
        page = landing.collection_html(name, cards, len(cards), lambda k, **kw: t(k, lang, **kw), lang)
        assert page.count("<img") == 3 and t("land_count", lang, n=len(cards)) in page  # a taste, not the whole collection
        assert t("coming", lang) in landing.collection_html(name, cards, 0, lambda k, **kw: t(k, lang, **kw), lang)


def test_example_mix_is_what_the_colour_engine_answers():
    hex_, parts = landing.EXAMPLE_MIX
    mix = color_engine.mix(hex_, [p.id for p in knowledge.pigments().values() if p.default])
    sizes = doses.blobs(tuple(c.parts for c in mix.components), 1.2)
    assert [(c.pigment_id, c.display_hex, {k: doses.amount(s, k) for k in ("fr", "en")}) for c, s in zip(mix.components, sizes)] == parts


def test_reviews_are_shown_as_written_and_never_invented():
    assert landing.reviews_html([], say) == ""
    page = landing.reviews_html([{"rating": 4, "text": "Bien <b>", "lang": "fr", "first_name": "", "course_title": "Lac"}], say)
    assert "Bien &lt;b&gt;" in page and "Un peintre" in page and 'aria-label="Content"' in page


@pytest.mark.parametrize("lang", ["fr", "en"])
def test_every_plan_has_its_texts(lang):
    for plan in knowledge.plans().values():
        card = landing.plan_card(plan.model_dump(), lambda k, **kw: t(k, lang, **kw), "#000000")
        assert t("plan_gallery_all" if plan.full_gallery else "plan_gallery_free", lang) in card
