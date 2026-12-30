"""Exports the finished paintings of the drawn collections to the landing page (after scripts.mini_courses).

    python -m scripts.make_collections

Writes frontend/static/collections/: one picture per painting, and cards.json in the order of the page.
"""

import json
import shutil

from PIL import Image

from backend.config import PROJECT_ROOT
from scripts import mini_courses

OUT = PROJECT_ROOT / "frontend" / "static" / "collections"
# The last word of the French title is the slug: keep it in the tutorial, for the hearts already given to stay with it.
ANIMALS = {"Le westie": "The westie", "Le corgi": "The corgi", "Le lapin": "The rabbit", "Le chat": "The cat", "Le carlin": "The pug", "Le cocker": "The cocker spaniel"}


def main() -> None:
    paintings = []  # (collection, slug, French and English titles, picture)
    for t in mini_courses.tutorials():
        if t["collection"] == "classics":  # a single painting so far: in the gallery only
            continue
        fr, en = t["title"].split(" ¦ ")
        with Image.open(mini_courses.OUT / "artworks" / mini_courses.course_ids(t)[1] / "original.png") as img:
            paintings.append((t["collection"], t["slug"], fr, en, img.convert("RGB")))
    import animaux  # its folder is on the path once tutorials() has run

    for (fr, _), img in zip(animaux.SERIES.items(), mini_courses.photograph(list(animaux.SERIES.values())), strict=True):
        paintings.append(("animals", fr.split()[-1], fr, ANIMALS[fr], img))

    shutil.rmtree(OUT, ignore_errors=True)
    OUT.mkdir(parents=True)
    cards: dict[str, list[dict]] = {"dolce_vita": [], "countryside": [], "tropical": [], "animals": []}
    for collection, slug, fr, en, img in paintings:
        name = f"{collection}-{slug}.jpg"
        img.resize((600, 800), Image.Resampling.LANCZOS).save(OUT / name, quality=86, optimize=True, progressive=True)
        cards[collection].append({"id": mini_courses.course_ids({"collection": collection, "slug": slug})[0], "image": name, "title": {"fr": fr, "en": en}})
    (OUT / "cards.json").write_text(json.dumps(cards, ensure_ascii=False, indent=1) + "\n", "utf-8")
    print(f"{len(paintings)} paintings written to {OUT}")


if __name__ == "__main__":
    main()
