"""Downloads the public-domain landscapes of knowledge/landscape_bank.json from the Metropolitan Museum of Art.

    python -m scripts.met_bank            # what is missing
    python -m scripts.met_bank --all      # everything again

Free, no key needed (Open Access, CC0). Each painting is checked: the museum must declare it public domain and
its painter must have died more than 70 years ago. The dark edges of the museum's photographs are cropped,
because the painting model would take them for a part of the picture.
"""

import io
import json
import sys
import time
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import date

from PIL import Image

from backend.config import get_settings
from backend.schemas.artwork import ArtworkSource
from backend.services import knowledge

API = "https://collectionapi.metmuseum.org/public/collection/v1/objects/{}"
LONG_SIDE = 2000
MAX_TRIM = 0.08  # of each side: a dark painting must not be eaten


def fetch(url: str) -> bytes:
    for attempt in range(4):
        try:
            request = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(request, timeout=90) as r:
                return r.read()
        except OSError:
            if attempt == 3:
                raise
            time.sleep(2 * (attempt + 1))
    raise AssertionError


def crop_edges(img: Image.Image) -> Image.Image:
    """Removes the black or bare border around the canvas, then a thin strip (the photographs are never quite straight)."""
    small = img.convert("L").resize((400, 400))
    px = small.load()

    def black(line: list[int]) -> bool:
        return sorted(line)[int(len(line) * 0.7)] < 22

    def depth(lines) -> int:
        limit = int(400 * MAX_TRIM)
        return next((i for i, line in enumerate(lines) if i >= limit or not black(line)), 0)

    rows = [[px[x, y] for x in range(400)] for y in range(400)]
    cols = [[px[x, y] for y in range(400)] for x in range(400)]
    left, top, right, bottom = depth(cols), depth(rows), depth(cols[::-1]), depth(rows[::-1])
    strip = 5
    w, h = img.size
    return img.crop((round((left + strip) * w / 400), round((top + strip) * h / 400),
                     round(w - (right + strip) * w / 400), round(h - (bottom + strip) * h / 400)))


def download(item: dict) -> str:
    folder = get_settings().bank_dir
    d = json.loads(fetch(API.format(item["id"])))
    died = int(d["artistEndDate"] or 0)
    if not d["isPublicDomain"] or not d["primaryImage"] or not 0 < died < date.today().year - 70:
        return f"{item['id']}: refused, not certainly public domain"
    img = Image.open(io.BytesIO(fetch(urllib.parse.quote(d["primaryImage"], safe=":/%")))).convert("RGB")
    img = crop_edges(img)
    img.thumbnail((LONG_SIDE, LONG_SIDE), Image.Resampling.LANCZOS)
    source = ArtworkSource(bank_id=item["id"], kind=item["kind"], title_fr=item["title_fr"], title_en=d["title"],
                           artist=d["artistDisplayName"].split(" (")[0], artist_died=died, date=d["objectDate"],
                           credit=f"The Metropolitan Museum of Art, {d['creditLine']}", url=d["objectURL"])
    folder.mkdir(parents=True, exist_ok=True)
    img.save(folder / f"{item['id']}.jpg", quality=93)
    (folder / f"{item['id']}.json").write_text(source.model_dump_json(indent=2), encoding="utf-8")
    return f"{item['id']}: {source.title_fr} ({source.artist}, {source.date}) {img.width}x{img.height}"


if __name__ == "__main__":
    wanted = [i for i in knowledge.landscape_bank()
              if "--all" in sys.argv or not (get_settings().bank_dir / f"{i['id']}.json").exists()]
    with ThreadPoolExecutor(4) as pool:
        for line in pool.map(download, wanted):
            print(line)
