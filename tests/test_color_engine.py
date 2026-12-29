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
    # The tube is redder than this target: it is used, lightened with yellow, without red or white.
    assert {c.pigment_id for c in r.components} == {"orange", "primary_yellow"}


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
    assert any("tube" in n for n in low.notes)  # names the tube that would help
    # A tube violet is dark: it does reach a mid violet once lightened with white.
    tube = mix("#7A5BB0", DEFAULT_PIGMENT_IDS + ["violet"])
    assert tube.reproducible and {"violet", "titanium_white"} <= {c.pigment_id for c in tube.components}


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


# Real colours from GPT palettes where the engine used to give a poor recipe.
def _parts(r):
    return {c.pigment_id: c.parts for c in r.components}


@pytest.mark.parametrize("hex_,cast", [("#161D2A", "primary_blue"), ("#0F1217", "primary_blue"),
                                       ("#706663", "primary_red"), ("#534A48", "primary_red")])
def test_tinted_darks_and_greys_keep_their_cast(hex_, cast):
    parts = _parts(mix(hex_, DEFAULT_PIGMENT_IDS))
    assert "black" in parts and cast in parts and parts[cast] < parts["black"]


def test_true_neutral_dark_has_no_cast():
    assert _parts(mix("#222023", DEFAULT_PIGMENT_IDS)) == {"black": 1}


@pytest.mark.parametrize("hex_", ["#AA9688", "#B0876D"])
def test_light_muted_warm_is_a_brown_with_white(hex_):
    r = mix(hex_, DEFAULT_PIGMENT_IDS)
    assert r.family == "brown"
    assert _parts(r)["titanium_white"] > sum(v for k, v in _parts(r).items() if k != "titanium_white")


def test_mid_brown_needs_far_less_white_than_a_light_one():
    white_share = lambda h: (lambda p: p.get("titanium_white", 0) / sum(p.values()))(_parts(mix(h, DEFAULT_PIGMENT_IDS)))  # noqa: E731
    assert white_share("#80623D") < 0.6 < white_share("#B0876D")


def test_coral_gets_yellow_and_lightness_changes_the_white():
    a, b = _parts(mix("#DD836B", DEFAULT_PIGMENT_IDS)), _parts(mix("#F3846F", DEFAULT_PIGMENT_IDS))
    assert "primary_yellow" in a and "primary_yellow" in b
    white_share = lambda p: p["titanium_white"] / sum(p.values())  # noqa: E731
    assert white_share(b) > white_share(a)
