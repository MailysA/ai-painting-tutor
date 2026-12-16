import itertools

import pytest

from backend.schemas.materials import DEFAULT_PIGMENT_IDS
from backend.services import knowledge
from backend.services.color_engine import build_palette, classify, mix

SAMPLE_COLORS = ["#87CEEB", "#F28C28", "#2E5E2E", "#7A8450", "#5B3A29", "#808080", "#C8A2C8", "#6A0DAD",
                 "#F5DEB3", "#1A1A2E", "#FFC0CB", "#E8E4DA", "#3B7DD8", "#B22222", "#40E0D0", "#FFFFFF",
                 "#000000", "#F4D21F", "#9ACD32", "#228B22"]
ALL_IDS = list(knowledge.pigments())


@pytest.mark.parametrize("hex_,family", [
    ("#F28C28", "orange"), ("#808080", "grey"), ("#FFFFFF", "neutral_light"), ("#000000", "near_black"),
    ("#5B3A29", "brown"), ("#87CEEB", "blue"), ("#F5DEB3", "ochre"), ("#228B22", "green"),
    ("#E8E4DA", "neutral_light"), ("#6A0DAD", "violet"),
])
def test_classify(hex_, family):
    assert classify(hex_) == family


def test_orange_from_primaries_when_no_orange_tube():
    r = mix("#F28C28", DEFAULT_PIGMENT_IDS)
    assert {c.pigment_id for c in r.components} == {"primary_yellow", "primary_red"}
    parts = {c.pigment_id: c.parts for c in r.components}
    assert parts["primary_yellow"] > parts["primary_red"]
    assert r.reproducible


def test_uses_owned_tube_when_available():
    r = mix("#F28C28", DEFAULT_PIGMENT_IDS + ["orange"])
    assert [c.pigment_id for c in r.components] == ["orange"]


@pytest.mark.parametrize("palette", [
    DEFAULT_PIGMENT_IDS,
    DEFAULT_PIGMENT_IDS + ["ultramarine_blue", "burnt_sienna"],
    ALL_IDS,
    ["titanium_white", "primary_blue", "burnt_umber"],
])
def test_never_recommends_unowned_paints(palette):
    for hex_ in SAMPLE_COLORS:
        r = mix(hex_, palette)
        assert {c.pigment_id for c in r.components} <= set(palette), hex_
        assert all(c.parts >= 1 for c in r.components)
        if r.components:
            assert any("test" in n.lower() for n in r.notes)


def test_unreproducible_when_required_paints_missing():
    r = mix("#228B22", ["titanium_white", "black"])
    assert not r.reproducible
    assert r.components == []
    assert "Adding" in r.notes[0]


def test_violet_flagged_with_default_palette_but_clean_with_violet_tube():
    low = mix("#6A0DAD", DEFAULT_PIGMENT_IDS)
    assert low.confidence == "low" and not low.reproducible
    high = mix("#6A0DAD", DEFAULT_PIGMENT_IDS + ["violet"])
    assert high.reproducible and [c.pigment_id for c in high.components] == ["violet"]


def test_light_colour_gets_white_and_pale_tint_wording():
    r = mix("#87CEEB", DEFAULT_PIGMENT_IDS)
    parts = {c.pigment_id: c.parts for c in r.components}
    assert parts["titanium_white"] > parts["primary_blue"]
    assert "Titanium White" in r.proportions


def test_darker_colour_gets_a_darkener():
    light = mix("#3B7DD8", DEFAULT_PIGMENT_IDS)
    dark = mix("#0F2A55", DEFAULT_PIGMENT_IDS)
    assert len(dark.components) > len(light.components) or "Black" in dark.proportions


def test_every_combination_of_default_paints_is_handled():
    for k in range(1, len(DEFAULT_PIGMENT_IDS) + 1):
        for palette in itertools.combinations(DEFAULT_PIGMENT_IDS, k):
            for hex_ in SAMPLE_COLORS:
                mix(hex_, list(palette))  # must never raise


def test_build_palette_keys():
    p = build_palette([("#F28C28", "sunset orange"), ("#808080", "grey")], DEFAULT_PIGMENT_IDS)
    assert list(p) == ["c1", "c2"]
    assert p["c1"].target_name == "sunset orange"


def test_deterministic():
    assert mix("#7A8450", DEFAULT_PIGMENT_IDS) == mix("#7A8450", DEFAULT_PIGMENT_IDS)
