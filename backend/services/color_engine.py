"""Deterministic acrylic colour-mixing engine.

How it works:
1. The target colour (sampled from the reference artwork) is classified into a colour
   *family* (green, ochre, grey...) using its hue / lightness / saturation.
2. The family's documented paint associations (knowledge/mixing_recipes.json) that the user can
   make with their own tubes are compared.
3. For each one, mix_model.py estimates the parts that come closest to the target, if needed with
   one or two more paints (white, a complementary, a warmer or cooler paint, umber or black).
4. The best compromise between closeness and simplicity wins; the estimated difference that
   remains gives the confidence.

HEX values are never averaged as if they were paints. The model relies on typical looks of each
pigment, not on measurements of the user's tubes: every recipe stays approximate and the output
always recommends a test swatch.
"""

from __future__ import annotations

import colorsys
from functools import lru_cache, reduce
from math import gcd

from backend.schemas.course import MixComponent, MixRecipe
from backend.services import knowledge
from backend.services.mix_model import STEPS, best_parts, predict_hex
from backend.services.mix_model import difference as difference_to
from backend.services.texts import of, tr

WHITE = "titanium_white"
NEUTRAL_FAMILIES = {"neutral_light", "grey", "near_black"}
ALREADY_MUTED = {"olive", "ochre", "brown"}

# Which complement group (see acrylic_pigments.json "complements") darkens/dulls each family.
COMPLEMENT_GROUP = {
    "red": "red", "pink": "red",
    "orange": "orange", "brown": "orange", "ochre": "yellow",
    "yellow": "yellow",
    "yellow_green": "green", "green": "green", "olive": "green", "turquoise": "green",
    "blue": "blue", "violet_blue": "blue",
    "violet": "violet",
}

# Paints that warm / cool a given family without changing its hue too much.
WARM_COOL = {
    "red": (["orange", "primary_yellow"], ["pink", "violet", "ultramarine_blue"]),
    "pink": (["primary_red", "orange"], ["violet", "ultramarine_blue"]),
    "orange": (["primary_red"], ["primary_yellow"]),
    "yellow": (["orange", "yellow_ochre", "primary_red"], ["emerald_green", "titanium_white"]),
    "ochre": (["burnt_sienna", "primary_red"], ["titanium_white", "black"]),
    "brown": (["burnt_sienna", "primary_red", "orange"], ["burnt_umber", "ultramarine_blue", "primary_blue"]),
    "yellow_green": (["primary_yellow", "yellow_ochre"], ["primary_blue", "turquoise"]),
    "green": (["primary_yellow", "yellow_ochre"], ["primary_blue", "turquoise", "ultramarine_blue"]),
    "olive": (["yellow_ochre", "burnt_sienna", "primary_yellow"], ["primary_blue", "ultramarine_blue"]),
    "turquoise": (["primary_yellow", "emerald_green"], ["primary_blue", "ultramarine_blue"]),
    "blue": (["ultramarine_blue", "violet"], ["primary_blue", "turquoise", "green"]),
    "violet_blue": (["violet", "primary_red", "pink"], ["primary_blue"]),
    "violet": (["primary_red", "pink"], ["ultramarine_blue", "primary_blue"]),
    "grey": (["burnt_sienna", "yellow_ochre", "primary_red"], ["ultramarine_blue", "primary_blue"]),
    "near_black": (["burnt_sienna", "burnt_umber"], ["ultramarine_blue", "primary_blue"]),
    "neutral_light": (["yellow_ochre", "primary_yellow"], ["primary_blue", "ultramarine_blue"]),
}


def hex_to_hls(hex_color: str) -> tuple[float, float, float]:
    """Returns (hue in degrees, lightness 0-1, chroma 0-1).

    Chroma (max - min channel) is used instead of HLS saturation, which is misleadingly high for
    pale tints (a pale wheat colour would otherwise look 'very saturated')."""
    h = hex_color.lstrip("#")
    r, g, b = (int(h[i : i + 2], 16) / 255 for i in (0, 2, 4))
    hue, light, _ = colorsys.rgb_to_hls(r, g, b)
    return hue * 360, light, max(r, g, b) - min(r, g, b)


# The search weighs closeness (see mix_model: 2 = just visible side by side) against simplicity.
EXTRA_PAINT_COST = 1.0
NEUTRAL_EXTRA_COST = 0.4  # greys and darks: the slight warm or cool cast is what makes them right
VIVID = 0.7  # chroma above which a yellow or an orange must stay free of white, which makes it chalky
CAST = 0.03  # chroma above which a grey, a dark or an off-white has a visible warm or cool cast
BLACK_COST = 1.5  # black deadens colours: a complementary paint is preferred when nearly as close
ORDER_COST = 0.3  # documented options are listed best first
MAX_EXTRA_PAINTS = 2
MAX_PAINTS = 4
# Remaining difference under which the mix is announced as close / to be adjusted.
CLOSE = 5.0
ADJUSTABLE = 12.0


def classify(hex_color: str) -> str:
    hue, light, chroma = hex_to_hls(hex_color)
    if light >= 0.85 and chroma < 0.12:
        return "neutral_light"
    if light <= 0.08 or (light < 0.2 and chroma < 0.12):
        return "near_black"
    if chroma < 0.08:
        return "grey"
    is_warm_red_orange = hue < 50 or hue >= 345
    if is_warm_red_orange and light < 0.38:
        return "brown"
    # Muted warm colours (beige, taupe, rosy brown) are a brown lightened with white,
    # not an orange or a red.
    if (hue < 25 or hue >= 345) and chroma < 0.3 and light < 0.85:
        return "brown"
    if 25 <= hue < 62 and chroma < 0.45 and 0.3 <= light <= 0.92:
        return "ochre"
    if 62 <= hue < 165 and chroma < 0.3:
        return "olive"
    if hue < 15 or hue >= 345:
        return "pink" if light > 0.7 else "red"
    if hue < 42:
        return "orange"
    if hue < 65:
        return "yellow"
    if hue < 95:
        return "yellow_green"
    if hue < 165:
        return "green"
    if hue < 190:
        return "turquoise"
    if hue < 228:
        return "blue"
    if hue < 262:
        return "violet_blue"
    if hue < 315:
        return "violet"
    return "pink"


def _pname(pid: str, lang: str) -> str:
    return knowledge.pigment_name(pid, lang)


def _names(ids: list[str], lang: str = "en", partitive: bool = False) -> str:
    """'Orange or Primary Yellow' / FR partitive 'd'Orange ou de Jaune primaire'."""
    names = [_pname(i, lang) for i in ids]
    return tr("or", lang).join(of(n, lang) if partitive else n for n in names)


def _pick_darkener(family: str, available: set[str]) -> str | None:
    """A complementary paint first (keeps colours alive), then umber, then black."""
    group = COMPLEMENT_GROUP.get(family)
    for candidate in knowledge.complements().get(group, []):
        if "+" not in candidate and candidate in available:
            return candidate
    for fallback in ("burnt_umber", "black"):
        if fallback in available:
            return fallback
    return None


def _pick_dulling(family: str, available: set[str]) -> str | None:
    group = COMPLEMENT_GROUP.get(family)
    for candidate in knowledge.complements().get(group, []):
        if "+" not in candidate and candidate in available:
            return candidate
    if "burnt_umber" in available:
        return "burnt_umber"
    return None


def _simplify(parts: dict[str, int]) -> dict[str, int]:
    g = reduce(gcd, parts.values())
    return {k: v // g for k, v in parts.items()}


def _modifiers(family: str, available: frozenset[str]) -> list[str]:
    """Owned paints that may adjust a documented recipe of this family: white, the complementary
    paints, the ones that warm or cool it, and umber or black to darken."""
    complements = knowledge.complements().get(COMPLEMENT_GROUP.get(family, ""), [])
    warm, cool = WARM_COOL[family]
    ids = [*([] if family == "near_black" else [WHITE]), *(c for c in complements if "+" not in c), *warm, *cool, "burnt_umber", "black"]
    return [p for p in dict.fromkeys(ids) if p in available]


def _cost(parts: dict[str, int], family: str, difference: float) -> float:
    """Remaining difference, plus what makes a mix harder to follow or duller in practice."""
    extra = NEUTRAL_EXTRA_COST if family in NEUTRAL_FAMILIES else EXTRA_PAINT_COST
    cost = difference + extra * (len(parts) - 1)
    if "black" in parts and family not in NEUTRAL_FAMILIES:
        cost += BLACK_COST
    return cost


@lru_cache(maxsize=2000)
def _best_recipe(target_hex: str, family: str, available: frozenset[str]) -> tuple[int, dict[str, int], float] | None:
    """(option index, parts, remaining difference) of the best documented association the user
    can make, adjusted with at most two more paints; None when no association is possible."""
    best = None
    hue, _, chroma = hex_to_hls(target_hex)
    neutral = family in NEUTRAL_FAMILIES
    modifiers = [] if neutral and chroma < CAST else _modifiers(family, available)
    if family in {"yellow", "orange"} and chroma > VIVID:
        modifiers = [m for m in modifiers if m != WHITE]
    for index, option in enumerate(knowledge.recipes()[family]["options"]):
        base = tuple(pid for pid, _ in option["components"])
        if not set(base) <= available:
            continue

        def evaluate(ids: tuple[str, ...]):
            amounts, difference = best_parts(ids, target_hex)
            parts = dict(zip(ids, amounts))
            return _cost(parts, family, difference) + ORDER_COST * index, parts, difference

        current = evaluate(base)
        for _ in range(min(MAX_EXTRA_PAINTS, MAX_PAINTS - len(base))):
            tries = [evaluate((*current[1], m)) for m in modifiers if m not in current[1]]
            top = min(tries, key=lambda t: t[0], default=current)
            if top[0] >= current[0]:
                break
            current = top
        if best is None or current[0] < best[0]:
            best = (current[0], index, current[1], current[2])
    if best is None:
        return None
    _, index, parts, difference = best
    if neutral and chroma >= CAST and set(parts) <= {WHITE, "black"}:
        parts = _with_cast(parts, hue, chroma, available)
    elif _confidence(difference) == "low" and classify(predict_hex(parts)) != family:
        # Out of reach: the nearest mix may be another hue altogether (blue for a bright violet).
        # The documented recipe at least stays in the right family.
        parts = dict(knowledge.recipes()[family]["options"][index]["components"])
        if WHITE in available and WHITE not in parts:
            whiter = [{**parts, WHITE: n} for n in STEPS]
            parts = min([parts, *whiter], key=lambda p: difference_to(p, target_hex))
    return index, parts, difference


# Hue band -> paints that give a neutral its colour cast, best first.
CAST_PAINTS = [
    ((180, 270), ["ultramarine_blue", "primary_blue"]),
    ((270, 330), ["violet", "ultramarine_blue"]),
    ((80, 180), ["emerald_green", "green", "primary_blue"]),
    ((50, 80), ["yellow_ochre", "primary_yellow"]),
    ((0, 50), ["burnt_umber", "burnt_sienna", "yellow_ochre", "primary_red"]),
    ((330, 360), ["burnt_sienna", "primary_red"]),
]


def _with_cast(parts: dict[str, int], hue: float, chroma: float, available: frozenset[str]) -> dict[str, int]:
    """The model is not precise enough to see the slight cast of a dark or a grey: a little of a
    paint of that hue is added by rule, more when the cast is stronger."""
    ids = next(ids for (lo, hi), ids in CAST_PAINTS if lo <= hue < hi)
    if "black" not in parts:  # off-white: a pale yellow or blue, not a brown or a red
        ids = ["yellow_ochre", "primary_yellow"] if hue < 70 or hue >= 330 else ["ultramarine_blue", "primary_blue"]
    cast = next((p for p in ids if p in available), None)
    if cast is None:
        return parts
    very_strong = knowledge.pigments()[cast].tinting_strength == "very high"
    if "black" not in parts:
        return {WHITE: 60 if very_strong else 30, cast: 1}
    share = max(0.2, min(0.5, chroma * 6) / (2 if very_strong else 1))
    black = parts["black"]
    if parts.get(WHITE, 0) >= 40 * black:
        share = 0.5  # pale grey: keeps the number of parts of white readable
    scale = max(1, round(1 / (share * black)))
    return {**{p: n * scale for p, n in parts.items()}, cast: max(1, round(black * scale * share))}


def _confidence(difference: float) -> str:
    return "high" if difference <= CLOSE else "medium" if difference <= ADJUSTABLE else "low"


def _helpful_tube(target_hex: str, family: str, available: frozenset[str], difference: float) -> str | None:
    """The one missing tube that would clearly bring the mix closer, if any."""
    options = knowledge.recipes()[family]["options"]
    missing = dict.fromkeys(pid for o in options for pid, _ in o["components"] if pid not in available)
    gains = []
    for pid in missing:
        found = _best_recipe(target_hex, family, available | {pid})
        if found and found[2] <= difference - 3:
            gains.append((found[2], pid))
    return min(gains)[1] if gains else None


def _ratio_text(parts: dict[str, int], lang: str = "en") -> str:
    ordered = sorted(parts.items(), key=lambda kv: -kv[1])
    return " : ".join(tr("parts" if n > 1 else "part", lang, n=n, name=of(_pname(pid, lang), lang)) for pid, n in ordered)


def _proportions_text(parts: dict[str, int], lang: str = "en") -> str:
    """Pale tints (lots of white) are easier to follow as 'premix, then add to white'."""
    white = parts.get(WHITE, 0)
    others = {k: v for k, v in parts.items() if k != WHITE}
    rest = sum(others.values())
    if others and white >= 4 * rest and len(others) > 1:
        per = max(1, round(white / rest))
        return tr("premix", lang, ratio=_ratio_text(_simplify(others), lang), per=per)
    if others and white >= 4 * rest:
        (pid, _), = others.items()
        per = max(1, round(white / rest))
        return tr("tint_white", lang, per=per, name=of(_pname(pid, lang), lang))
    return _ratio_text(parts, lang)


def _value_word(light: float, base: float) -> str:
    """Key of the value adjective (see texts.py), or '' when the colour is close to the recipe."""
    if light - base > 0.25:
        return "very_light"
    if light - base > 0.1:
        return "light"
    if base - light > 0.2:
        return "deep"
    if base - light > 0.1:
        return "dark"
    return ""


def colour_name(label: str, word_key: str, lang: str) -> str:
    """'light green' / 'vert clair' (French puts the adjective after the noun)."""
    if not word_key:
        return label
    word = tr(word_key, lang)
    return f"{label} {word}" if lang == "fr" else f"{word} {label}"


def mix(target_hex: str, available_ids: list[str] | set[str], target_name: str | None = None,
        lang: str = "en") -> MixRecipe:
    available = set(available_ids)
    pig = knowledge.pigments()
    family = classify(target_hex)
    fam = knowledge.recipes()[family]
    hue, light, _ = hex_to_hls(target_hex)
    base_l = fam["base_lightness"]
    notes: list[str] = []

    found = _best_recipe(target_hex, family, frozenset(available))
    option_index = found[0] if found else None
    option = fam["options"][option_index] if option_index is not None else None
    name = target_name or colour_name(knowledge.family_label(family, lang), _value_word(light, base_l), lang)

    if option is None:
        missing = sorted({pid for pid, _ in fam["options"][0]["components"]} - available)
        return MixRecipe(
            target_hex=target_hex,
            target_name=name,
            family=family,
            components=[],
            proportions=tr("not_reproducible", lang),
            reproducible=False,
            confidence="low",
            how_to_lighten="",
            how_to_darken="",
            warm_cool="",
            reduce_saturation="",
            notes=[tr("would_make_possible", lang, names=_names(missing, lang))],
        )

    assert found is not None and option_index is not None
    _, parts, difference = found
    confidence = _confidence(difference)
    documented = {pid for pid, _ in option["components"]}
    added = [p for p in parts if p not in documented and p != WHITE]
    cast = next((p for p in added if p != "black"), None)
    note = knowledge.option_note(family, option_index, lang)
    # "Flat neutral" or "tint the white" no longer applies once a coloured paint has been added.
    if note and not (family in NEUTRAL_FAMILIES and cast):
        notes.append(note)
    if family in NEUTRAL_FAMILIES and cast:
        warm = hue < 80 or hue >= 330
        key = "tint_cast" if family == "neutral_light" else "cast"
        notes.append(tr(f"{key}_warm" if warm else f"{key}_cool", lang, name=of(_pname(cast, lang), lang)))
    elif "black" in added and family in {"yellow", "yellow_green", "orange"}:
        notes.append(tr("black_olive", lang))
    dulled = _pick_dulling(family, available) in added
    if dulled:
        notes.append(tr("dulled_by", lang, name=of(_pname(_pick_dulling(family, available), lang), lang)))
    if WHITE not in available and light - base_l > 0.1:
        notes.append(tr("no_white", lang))

    parts = _simplify(parts)
    components = [
        MixComponent(pigment_id=pid, name=_pname(pid, lang), parts=n, display_hex=pig[pid].display_hex)
        for pid, n in sorted(parts.items(), key=lambda kv: -kv[1])
    ]

    # --- advice texts ---------------------------------------------------------------
    if family in {"yellow", "orange", "yellow_green"} and "primary_yellow" in available:
        lighten = tr("lighten_yellow", lang)
    elif WHITE in available:
        lighten = tr("lighten_white", lang)
    else:
        lighten = tr("lighten_none", lang)

    darkener = _pick_darkener(family, available)
    if family in NEUTRAL_FAMILIES:
        darken = tr("darken_neutral", lang)
    elif darkener:
        darken = tr("darken_with", lang, name=of(_pname(darkener, lang), lang))
    else:
        darken = tr("darken_none", lang)

    warm_ids, cool_ids = WARM_COOL.get(family, ([], []))
    warm = [p for p in warm_ids if p in available and p not in parts][:2]
    cool = [p for p in cool_ids if p in available and p not in parts][:2]
    warm_cool_parts = []
    if warm:
        warm_cool_parts.append(tr("warm_it", lang, names=_names(warm, lang, partitive=True)))
    if cool:
        warm_cool_parts.append(tr("cool_it", lang, names=_names(cool, lang, partitive=True)))
    warm_cool = " ".join(warm_cool_parts) or tr("keep_temp", lang)

    dulling = _pick_dulling(family, available)
    if family in NEUTRAL_FAMILIES:
        desat = tr("already_neutral", lang)
    elif dulled or dulling:
        desat = tr("desat_with", lang, name=of(_pname(dulling, lang), lang))
    else:
        desat = tr("desat_grey", lang)

    reproducible = confidence != "low"
    if not reproducible:
        notes.append(tr("approx_only", lang))
        helpful = _helpful_tube(target_hex, family, frozenset(available), difference)
        if helpful:
            notes.append(tr("would_help", lang, name=of(_pname(helpful, lang), lang)))
    notes.append(tr("test_swatch", lang))

    return MixRecipe(
        target_hex=target_hex.upper(),
        target_name=name,
        family=family,
        components=components,
        proportions=_proportions_text(parts, lang),
        reproducible=reproducible,
        confidence=confidence,
        how_to_lighten=lighten,
        how_to_darken=darken,
        warm_cool=warm_cool,
        reduce_saturation=desat,
        notes=notes,
    )


def build_palette(colors: list[tuple[str, str]], available_ids: list[str], lang: str = "en") -> dict[str, MixRecipe]:
    """Mixes a list of (hex, name) colours; returns them under stable keys c1, c2..."""
    return {f"c{i}": mix(hex_, available_ids, name, lang) for i, (hex_, name) in enumerate(colors, start=1)}
