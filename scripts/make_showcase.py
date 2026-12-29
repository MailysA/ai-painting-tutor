"""Exports a finished tutorial to the landing page, exactly as the app produced it.

    python -m scripts.make_showcase <course id> --title "Champ de blé avec cyprès" --credit "Vincent van Gogh, 1889"

Writes frontend/static/showcase/ (pictures and demo.json). Those files are public: only use a painting you
have the right to publish. English texts can then be added by hand next to "fr" in demo.json.
"""

import argparse
import json
from pathlib import Path

from PIL import Image

from backend.services import storage

OUT = Path(__file__).resolve().parent.parent / "frontend" / "static" / "showcase"


def _picture(src: Path, name: str, out: Path) -> str:
    img = Image.open(src).convert("RGB")
    img.thumbnail((1100, 1100))
    img.save(out / name, quality=84, optimize=True, progressive=True)
    return name


def export(course_id: str, title: str, credit: str, out: Path = OUT) -> dict:
    course = storage.get_course(course_id)
    if any(s.stage_source not in ("inverse_painting", "generated") or not s.stage_image for s in course.steps):
        raise SystemExit("This tutorial has simplified preview pictures: generate it with the real model first.")
    out.mkdir(parents=True, exist_ok=True)
    for old in out.glob("*.jpg"):
        old.unlink()
    lang = course.materials.language
    steps = []
    for s in course.steps:
        mixes = [course.palette_mixes[k] for k in s.color_keys if course.palette_mixes[k].components]
        # The page shows one mix: the one the instruction speaks of.
        mixes = sorted(mixes, key=lambda m: m.target_name.lower() not in s.instructions[0].lower())[:1]
        steps.append({
            "image": _picture(storage.course_file(course.id, s.stage_image), f"{s.number:02d}.jpg", out),
            "title": {lang: s.title}, "text": {lang: s.instructions[0]}, "brush": "pencil" if s.stage_position == -1 else s.brush_id,
            "mixes": [{"name": {lang: m.target_name}, "hex": m.target_hex,
                       "parts": [[c.pigment_id, c.display_hex, c.parts] for c in m.components]} for m in mixes]})
    width, height = Image.open(out / steps[0]["image"]).size
    demo = {"title": {lang: title}, "credit": credit, "ratio": round(width / height, 3),
            "original": _picture(storage.artwork_image_path(course.artwork_id), "00.jpg", out), "steps": steps}
    (out / "demo.json").write_text(json.dumps(demo, ensure_ascii=False, indent=1), "utf-8")
    return demo


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("course_id")
    p.add_argument("--title", required=True)
    p.add_argument("--credit", required=True)
    a = p.parse_args()
    print(f"{len(export(a.course_id, a.title, a.credit)['steps'])} steps written to {OUT}")
