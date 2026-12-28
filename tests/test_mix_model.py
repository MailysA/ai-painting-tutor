"""The model must reproduce what painters know (qualitative facts from handbooks), not exact values."""

import pytest

from backend.schemas.materials import DEFAULT_PIGMENT_IDS
from backend.services import knowledge
from backend.services.color_engine import classify, hex_to_hls, mix
from backend.services.mix_model import best_parts, difference, predict_hex

Y, R, B, W, K = DEFAULT_PIGMENT_IDS


def light(parts):
    return hex_to_hls(predict_hex(parts))[1]


def test_pure_paints_and_tints_look_like_their_reference():
    for pid, p in knowledge.pigments().items():
        assert difference({pid: 1}, p.masstone_hex) < 3, pid
        if pid != W:
            assert difference({pid: 1, W: 10}, p.tint_hex) < 8, pid


@pytest.mark.parametrize("parts,families", [
    ({Y: 10, B: 1}, {"green", "olive", "yellow_green"}),
    ({W: 40, B: 1}, {"blue"}),
    ({W: 6, K: 1}, {"grey"}),
    ({W: 10, R: 1}, {"pink", "red"}),
    ({W: 20, R: 1, Y: 4}, {"orange", "ochre"}),          # peach, light skin
    ({"burnt_umber": 1, R: 1, Y: 12}, {"brown", "ochre", "orange"}),  # mustard, ochre: never green
    ({Y: 1, R: 1, B: 1}, {"near_black", "olive", "grey", "turquoise", "blue"}),  # three primaries: a dull dark
    ({"green": 2, "burnt_umber": 3}, {"near_black", "olive"}),  # forest green
])
def test_known_associations(parts, families):
    assert classify(predict_hex(parts)) in families


def test_strong_blue_needs_far_less_paint_than_yellow_for_a_green():
    amounts, _ = best_parts((Y, B), "#3F8A3A")
    assert amounts[0] >= 4 * amounts[1]


def test_white_lightens_and_black_darkens():
    assert light({R: 1, W: 5}) > light({R: 1}) > light({R: 1, K: 1})
    assert light({B: 1, W: 30}) > light({B: 1, W: 10}) > light({B: 1})


def test_touch_of_red_dulls_a_green():
    chroma = lambda p: hex_to_hls(predict_hex(p))[2]  # noqa: E731
    assert chroma({Y: 20, B: 2, R: 1}) < chroma({Y: 20, B: 2})


@pytest.mark.parametrize("pair,target", [((Y, R), "#E0701F"), ((W, B), "#87CEEB"), ((W, K), "#808080")])
def test_search_beats_equal_parts(pair, target):
    amounts, _ = best_parts(pair, target)
    assert difference(dict(zip(pair, amounts)), target) < difference(dict.fromkeys(pair, 1), target)


def test_beige_without_ochre_names_a_mix_without_blue():
    parts = {c.pigment_id for c in mix("#F5DEB3", DEFAULT_PIGMENT_IDS).components}
    assert parts == {W, Y, R}
