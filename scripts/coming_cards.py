"""Small pictures and titles of the whole bank, delivered with the site (frontend/static/coming/).

The gallery shows those that have no tutorial yet, greyed. Run again after changing the bank:
    python -m scripts.coming_cards
"""

import json

from PIL import Image, ImageOps

from backend.config import PROJECT_ROOT
from backend.services import bank

OUT = PROJECT_ROOT / "frontend" / "static" / "coming"


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    cards = []
    for p in bank.paintings():
        with Image.open(bank.image_path(p.bank_id)) as img:
            ImageOps.fit(img.convert("RGB"), (480, 360)).save(OUT / f"{p.bank_id}.jpg", quality=80, optimize=True)
        cards.append(p.model_dump(include={"bank_id", "title_fr", "title_en", "artist", "date", "url"}))
    (OUT / "cards.json").write_text(json.dumps(cards, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"{len(cards)} paintings in {OUT}")


if __name__ == "__main__":
    main()
