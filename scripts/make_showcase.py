"""Exports a finished tutorial to the landing page, exactly as the app produced it.

    python -m scripts.make_showcase master <course id> --title "Coucher de soleil rouge" --credit "Arkhyp Kuindzhi, 1905–8"
    python -m scripts.make_showcase easy <course id> --title "Le corgi"

The page has two examples: "easy", a drawn painting, and "master", an old master. Writes frontend/static/showcase/<example>/ (pictures and demo.json). Those files are public: only use a painting you
have the right to publish. When the tutorial has no English translation, add it by hand next to "fr" in demo.json.
"""

import argparse
import hashlib
import io
import json
from pathlib import Path

from PIL import Image

from backend.services import gallery, storage
from backend.services.texts import tr

OUT = Path(__file__).resolve().parent.parent / "frontend" / "static" / "showcase"


def _picture(src: Path, name: str, out: Path) -> str:
    img = Image.open(src).convert("RGB")
    img.thumbnail((1100, 1100))
    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=84, optimize=True, progressive=True)
    name = f"{name}-{hashlib.sha256(buf.getvalue()).hexdigest()[:8]}.jpg"  # browsers keep pictures: a new one needs a new name
    (out / name).write_bytes(buf.getvalue())
    return name


def export(example: str, course_id: str, title: str, credit: str) -> dict:
    out = OUT / example
    stored = storage.get_course(course_id)
    course = gallery.in_language(stored, stored.materials.language)
    others = {lang: gallery.in_language(stored, lang) for lang in stored.translations}
    if any(s.stage_source not in ("inverse_painting", "generated", "drawn") or not s.stage_image for s in course.steps):
        raise SystemExit("This tutorial has simplified preview pictures: generate it with the real model first.")
    out.mkdir(parents=True, exist_ok=True)
    for old in out.glob("*.jpg"):
        old.unlink()
    lang = course.materials.language

    def say(text: str) -> dict[str, str]:
        """The text in the language of the tutorial, and in the others when they exist."""
        return {lang: text, **{other: words[text] for other, words in stored.translations.items() if text in words}}

    def amounts(number: int, mix, i: int) -> dict[str, str]:
        """How much of the i-th paint, in each language."""
        found = {}
        for code, version in {lang: course, **others}.items():
            step = version.steps[number - 1]
            colour = next(c for c in step.colours if version.palette_mixes[c.key].target_hex == mix.target_hex)
            found[code] = colour.amounts[i].split(tr("colon", code))[-1]
        return found

    steps = []
    for s in course.steps:
        mixes = [course.palette_mixes[k] for k in s.color_keys if course.palette_mixes[k].components]
        # The page shows one mix: the one the instruction speaks of.
        mixes = sorted(mixes, key=lambda m: m.target_name.lower() not in s.instructions[0].lower())[:1]
        steps.append({
            "image": _picture(storage.course_file(course.id, s.stage_image), f"{s.number:02d}", out),
            "title": say(s.title), "text": say(s.instructions[0]), "brush": "pencil" if s.stage_position == -1 else s.brush_id,
            "mixes": [{"name": say(m.target_name), "hex": m.target_hex,
                       "parts": [[c.pigment_id, c.display_hex, amounts(s.number, m, i)] for i, c in enumerate(m.components)]} for m in mixes]})
    width, height = Image.open(out / steps[0]["image"]).size
    demo = {"title": say(title), "credit": credit, "ratio": round(width / height, 3),
            "original": _picture(storage.artwork_image_path(course.artwork_id), "00", out), "steps": steps}
    (out / "demo.json").write_text(json.dumps(demo, ensure_ascii=False, indent=1), "utf-8")
    return demo


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("example", choices=("easy", "master"))
    p.add_argument("course_id")
    p.add_argument("--title", required=True)
    p.add_argument("--credit", default="", help="painter and date; nothing for a drawn tutorial")
    a = p.parse_args()
    print(f"{len(export(a.example, a.course_id, a.title, a.credit)['steps'])} steps written to {OUT / a.example}")
