"""Deterministic acrylic colour-mixing engine.

How it works:
1. The target colour (sampled from the reference artwork) is classified into a colour
   *family* (green, ochre, grey...) using its hue / lightness / saturation.
2. The family's documented recipes (knowledge/mixing_recipes.json) are tried in order; the
   first one whose paints the user owns is chosen.
3. Value and saturation corrections are added with explicit rules: titanium white to lighten,
   a complementary paint (or burnt umber / black) to darken or dull.

HEX values are only used to *decide* which documented recipe applies and how much to adjust it;
they are never mixed numerically as if they were paints. Every recipe is approximate and the
output always recommends a test swatch.
"""

from __future__ import annotations

import colorsys
from functools import reduce
from math import gcd

from backend.schemas.course import MixComponent, MixRecipe
from backend.services import knowledge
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


# Extra white needed for strong pigments (a drop of phthalo blue tints a lot of white).
WHITE_FACTOR = {"low": 0.7, "medium": 1.0, "high": 2.0, "very high": 4.0}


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


def _owned(pigment_ids: str, available: set[str]) -> bool:
    return all(p in available for p in pigment_ids.split("+"))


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


def _add_ratio(parts: dict[str, int], pigment: str, amount: float) -> dict[str, int]:
    """Add `amount` parts (relative to the current total of 1 unit per part) of `pigment`,
    scaling the existing parts up when the amount is fractional so everything stays integer."""
    parts = dict(parts)
    if amount <= 0:
        return parts
    if amount < 1:
        scale = min(8, max(1, round(1 / amount)))
        parts = {k: v * scale for k, v in parts.items()}
        amount = amount * scale
    parts[pigment] = parts.get(pigment, 0) + max(1, round(amount))
    return parts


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
    hue, light, sat = hex_to_hls(target_hex)  # sat = chroma
    base_l, base_s = fam["base_lightness"], fam["base_saturation"]
    notes: list[str] = []

    option_index = next(
        (i for i, o in enumerate(fam["options"]) if all(pid in available for pid, _ in o["components"])),
        None,
    )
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

    parts: dict[str, int] = {pid: n for pid, n in option["components"]}
    confidence: str = option["reliability"]
    note = knowledge.option_note(family, option_index, lang)
    if note:
        notes.append(note)

    # --- value (lightness) correction -------------------------------------------------
    if family == "neutral_light" and sat >= 0.03:
        warm = hue < 70 or hue >= 330
        tint_options = ["yellow_ochre", "primary_yellow"] if warm else ["ultramarine_blue", "primary_blue"]
        tint = next((t for t in tint_options if t in available), None)
        if tint:
            parts = {WHITE: 30 if pig[tint].tinting_strength in ("high", "very high") else 15, tint: 1}
            notes.append(tr("tint_cast_warm" if warm else "tint_cast_cool", lang, name=of(_pname(tint, lang), lang)))
    elif family == "grey" and WHITE in parts:
        base_odds = base_l / (1 - base_l)
        target_odds = light / max(1e-3, 1 - light)
        new_white = round(parts[WHITE] * target_odds / base_odds)
        if new_white >= 1:
            parts[WHITE] = new_white
        else:
            parts.pop(WHITE)
    elif family not in NEUTRAL_FAMILIES:
        base_total = sum(v for k, v in parts.items() if k != WHITE)
        if light - base_l > 0.1:
            if WHITE in available:
                strongest = max((pig[p].tinting_strength for p in parts if p != WHITE), key=lambda t: WHITE_FACTOR[t])
                white_needed = base_total * (light - base_l) / max(0.05, 1 - light) * WHITE_FACTOR[strongest]
                white_needed = min(white_needed, base_total * 15)
                parts = _add_ratio(parts, WHITE, white_needed)
            else:
                notes.append(tr("no_white", lang))
                confidence = "low"
        elif base_l - light > 0.1:
            darkener = _pick_darkener(family, available)
            if darkener:
                strength = (base_l - light) / base_l  # 0..1
                ratio = 0.15 if strength < 0.3 else 0.3 if strength < 0.55 else 0.5
                if pig[darkener].tinting_strength == "very high":
                    ratio /= 2
                parts = _add_ratio(parts, darkener, sum(parts.values()) * ratio)
                if darkener == "black" and family in {"yellow", "yellow_green", "orange"}:
                    notes.append(tr("black_olive", lang))
                if confidence == "high":
                    confidence = "medium"

    # --- saturation correction ------------------------------------------------------
    # Adding white or a darkener already reduces chroma; only dull further if still too vivid.
    if light > base_l:
        expected_chroma = base_s * (1 - light) / (1 - base_l)
    else:
        expected_chroma = base_s * light / base_l
    dulled = False
    if family not in NEUTRAL_FAMILIES | ALREADY_MUTED and expected_chroma - sat > 0.2:
        dulling = _pick_dulling(family, available)
        if dulling:
            parts = _add_ratio(parts, dulling, sum(parts.values()) / 8)
            dulled = True
            notes.append(tr("dulled_by", lang, name=of(_pname(dulling, lang), lang)))
            if confidence == "high":
                confidence = "medium"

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
