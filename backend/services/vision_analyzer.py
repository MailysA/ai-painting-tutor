"""Artwork analysis: measured colours (deterministic) + multimodal LLM description."""

from __future__ import annotations

import io
import json
import logging
from math import hypot
from pathlib import Path

from PIL import Image
from pydantic import ValidationError

from backend.config import get_settings
from backend.schemas.artwork import ArtworkAnalysis, DominantColor, Observation
from backend.schemas.materials import Materials
from backend.services import color_engine, difficulty, mix_model
from backend.services.llm import LLMError, LLMProvider, get_llm
from backend.services.texts import tr

log = logging.getLogger(__name__)

REGIONS = ["upper part", "middle", "lower part"]  # stable keys (DominantColor.where); translated for display
LANGUAGE_NAMES = {"en": "English", "fr": "French"}


def measure_colors(image_path: Path, k: int = 8, min_coverage: float = 0.03, lang: str = "en") -> list[DominantColor]:
    """Quantize the image and return its dominant colours with coverage and vertical location."""
    img = Image.open(image_path).convert("RGB")
    img.thumbnail((240, 240))
    w, h = img.size
    q = img.quantize(colors=k, method=Image.Quantize.MEDIANCUT)
    palette = q.getpalette() or []
    idx = q.tobytes()  # one palette index per pixel (mode "P")
    total = len(idx)
    counts = [0] * k
    region_counts = [[0, 0, 0] for _ in range(k)]
    for i, c in enumerate(idx):
        if c >= k:
            continue
        counts[c] += 1
        region_counts[c][min(2, (i // w) * 3 // h)] += 1

    colors: list[DominantColor] = []
    for c in sorted(range(k), key=lambda c: -counts[c]):
        coverage = counts[c] / total
        if coverage < min_coverage:
            continue
        r, g, b = palette[c * 3 : c * 3 + 3]
        hex_ = f"#{r:02X}{g:02X}{b:02X}"
        shares = [n / counts[c] for n in region_counts[c]]
        top = max(range(3), key=lambda j: shares[j])
        where = REGIONS[top] if shares[top] > 0.6 else "throughout"
        colors.append(DominantColor(hex=hex_, name=plain_name(hex_, lang), where=where, coverage=round(coverage, 3)))
    return colors + _accent_colors(image_path, colors, lang)


ACCENT_DISTANCE = 14.0  # how different (see mix_model.lab_distance) from every dominant colour a pixel must be
VIVID_DISTANCE = 9.0  # enough for a pixel more colourful than every dominant colour: a red roof, the sun
ACCENT_MIN_COVERAGE = 0.001


def _accent_colors(image_path: Path, dominant: list[DominantColor], lang: str, limit: int = 3) -> list[DominantColor]:
    """Small areas whose colour is far from every dominant one: the skin of two swimmers in a blue
    sea covers 1 % of the canvas, yet the painter needs its mix. The more a colour differs, the less it has to cover."""
    img = Image.open(image_path).convert("RGB")
    img.thumbnail((480, 480))
    w, h = img.size
    raw = img.tobytes()
    known = [mix_model.hex_to_oklab(c.hex) for c in dominant]
    # Group pixels by rounded colour (16 levels per channel): a few hundred groups at most.
    groups: dict[tuple[int, int, int], list[int]] = {}
    for i in range(w * h):
        groups.setdefault((raw[3 * i] >> 4, raw[3 * i + 1] >> 4, raw[3 * i + 2] >> 4), []).append(i)
    labs = {g: mix_model.hex_to_oklab("#{:02X}{:02X}{:02X}".format(*(v * 16 + 8 for v in g))) for g in groups}
    distance = mix_model.lab_distance
    most_vivid = max((hypot(a, b) for _, a, b in known), default=0.0)
    needed = {g: VIVID_DISTANCE if hypot(*lab[1:]) > most_vivid else ACCENT_DISTANCE for g, lab in labs.items()}

    accents: list[DominantColor] = []
    while known and len(accents) < limit:
        gap = {g: min(distance(labs[g], k) for k in known) for g in groups}
        far = [g for g in groups if gap[g] > needed[g]]
        if not far:
            break
        weight = {g: len(groups[g]) * gap[g] ** 3 for g in far}
        near = {g: [o for o in far if distance(labs[g], labs[o]) <= VIVID_DISTANCE] for g in far}
        best = max(far, key=lambda g: (sum(weight[o] for o in near[g]), g))
        pixels = [i for o in near[best] for i in groups[o]]
        coverage = len(pixels) / (w * h)
        if coverage < ACCENT_MIN_COVERAGE:
            break
        # Weighted too: the edges of a small shape are blurred with what surrounds it.
        total = sum(weight[o] for o in near[best])
        hex_ = "#{:02X}{:02X}{:02X}".format(*(
            round(sum(weight[o] * sum(raw[3 * i + c] for i in groups[o]) / len(groups[o]) for o in near[best]) / total) for c in range(3)))
        shares = [sum(1 for i in pixels if min(2, i // w * 3 // h) == j) / len(pixels) for j in range(3)]
        top = max(range(3), key=lambda j: shares[j])
        accents.append(DominantColor(hex=hex_, name=plain_name(hex_, lang), coverage=round(coverage, 3),
                                     where=REGIONS[top] if shares[top] > 0.6 else "throughout"))
        known += [labs[best], mix_model.hex_to_oklab(hex_)]
    return accents


def plain_name(hex_: str, lang: str = "en") -> str:
    family = color_engine.classify(hex_)
    _, light, _ = color_engine.hex_to_hls(hex_)
    label = color_engine.knowledge.family_label(family, lang)
    if family in color_engine.NEUTRAL_FAMILIES:
        return label
    word = "light" if light > 0.65 else "dark" if light < 0.3 else ""
    return color_engine.colour_name(label, word, lang)


def _load_prompt(name: str) -> str:
    return (get_settings().prompts_dir / name).read_text(encoding="utf-8")


def _canvas(m: Materials) -> str:
    return f"{m.canvas_width_cm:g} × {m.canvas_height_cm:g} cm"


def image_bytes(image_path: Path, max_side: int = 1568) -> bytes:
    img = Image.open(image_path).convert("RGB")
    img.thumbnail((max_side, max_side))
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def analyze(image_path: Path, materials: Materials, llm: LLMProvider | None = None) -> ArtworkAnalysis:
    lang = materials.language
    measured = measure_colors(image_path, lang=lang)
    llm = llm if llm is not None else get_llm()
    if llm is None:
        a = mock_analysis(measured, lang)
        diff = difficulty.estimate(image_path, lang)
        return a.model_copy(update={"difficulty_score": diff, "difficulty": difficulty.legacy_label(diff.score)})

    measured_txt = "\n".join(f"- {c.hex}  coverage {c.coverage:.1%}  mostly in the {c.where}" for c in measured)
    prompt = (
        _load_prompt("artwork_analysis.md")
        .replace("{{LEVEL}}", materials.level.value)
        .replace("{{CANVAS}}", _canvas(materials))
        .replace("{{MEASURED_COLORS}}", measured_txt)
        .replace("{{LANGUAGE}}", LANGUAGE_NAMES[materials.language])
    )
    system = "You analyse acrylic paintings for an acrylic painting teaching app. You reply with JSON only."
    img = image_bytes(image_path)
    last_err: Exception | None = None
    for _ in range(2):
        try:
            data = llm.complete_json(system, prompt, image=img)
            data["source"] = llm.name
            data["language"] = materials.language
            # Coverage is measured, never taken from the model (which may also write it as a percentage).
            for c in data.get("dominant_colors") or []:
                if isinstance(c, dict):
                    c.pop("coverage", None)
            ai_score, reasons = _clean_score(data.pop("difficulty_score", None)), data.pop("difficulty_reasons", None)
            diff = difficulty.estimate(image_path, lang, ai_score,
                                       [str(r) for r in reasons] if isinstance(reasons, list) else None)
            data["difficulty_score"] = diff.model_dump()
            data["difficulty"] = difficulty.legacy_label(diff.score)
            analysis = ArtworkAnalysis.model_validate(data)
            return _ground_colors(analysis, measured)
        except (LLMError, ValidationError) as exc:
            last_err = exc
            log.warning("Artwork analysis attempt failed: %s", exc)
            prompt += f"\n\nYour previous reply was invalid ({str(exc)[:300]}). Reply with valid JSON only."
    raise LLMError(f"Artwork analysis failed: {last_err}")


def _clean_score(raw) -> int | None:
    try:
        score = round(float(raw))
    except (TypeError, ValueError):
        return None
    return score if 1 <= score <= 5 else None


def _ground_colors(analysis: ArtworkAnalysis, measured: list[DominantColor]) -> ArtworkAnalysis:
    """Keep only measured hex values (the model may not invent colours)."""
    measured_hex = {c.hex.upper(): c for c in measured}
    kept = [c.model_copy(update={"hex": c.hex.upper(), "coverage": measured_hex[c.hex.upper()].coverage})
            for c in analysis.dominant_colors if c.hex.upper() in measured_hex]
    return analysis.model_copy(update={"dominant_colors": kept or measured})


def mock_analysis(measured: list[DominantColor], lang: str = "en") -> ArtworkAnalysis:
    """Offline analysis built only from measured colours. Clearly flagged as limited."""
    by_region = {r: [c for c in measured if c.where == r] for r in REGIONS}

    def names(region: str) -> str:
        cs = by_region[region]
        return ", ".join(c.name for c in cs[:2]) if cs else tr("mixed_colours", lang)

    darkest = min(measured, key=lambda c: color_engine.hex_to_hls(c.hex)[1])
    lightest = max(measured, key=lambda c: color_engine.hex_to_hls(c.hex)[1])
    return ArtworkAnalysis(
        subject=tr("mock_subject", lang),
        composition=tr("mock_composition", lang),
        main_elements=[f"{tr(r, lang)} ({names(r)})" for r in REGIONS],
        foreground=tr("mock_foreground", lang, names=names("lower part")),
        middle_ground=tr("mock_middle", lang, names=names("middle")),
        background=tr("mock_background", lang, names=names("upper part")),
        dominant_colors=measured,
        lighting=tr("mock_lighting", lang, name=lightest.name),
        shadows=tr("mock_shadows", lang, name=darkest.name),
        color_relationships=tr("mock_relationships", lang),
        difficulty="medium",
        techniques=tr("mock_techniques", lang).split("|"),
        painting_order=[
            tr("order_upper", lang, names=names("upper part")),
            tr("order_middle", lang, names=names("middle")),
            tr("order_lower", lang, names=names("lower part")),
            tr("order_shapes", lang),
            tr("order_shadows", lang, name=darkest.name),
        ],
        important_details=[tr("detail_lightest", lang), tr("detail_darkest", lang)],
        observations=[
            Observation(text=tr("obs_measured", lang), certainty="observed"),
            Observation(text=tr("obs_offline", lang), certainty="interpreted"),
        ],
        source="mock",
        language=lang,
    )


def analysis_to_prompt_json(analysis: ArtworkAnalysis) -> str:
    return json.dumps(analysis.model_dump(exclude={"source"}), ensure_ascii=False, indent=1)
