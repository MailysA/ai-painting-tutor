"""Makes the drawn tutorials (designs/mini-tableaux/*_tutoriels.py) in a separate folder, to try them.

    python -m scripts.mini_courses

Writes in data/apercu/ only, with a copy of the published tutorials: the real database and the online pictures are
read, never changed. The command to open this trial version is printed at the end. No AI, no GPU: the pictures are
layers of a drawing, photographed by Chrome.
"""

import os
import re
import shutil
import sys
import tempfile
import uuid
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
from PIL import Image

from backend.config import PROJECT_ROOT, get_settings
from backend.schemas.artwork import ArtworkAnalysis, ArtworkRecord, DifficultyEstimate, DominantColor
from backend.schemas.course import Course, CourseStatus, CourseStep, Published, SubStep
from backend.schemas.materials import Materials
from backend.services import color_engine, gallery, knowledge, storage
from backend.services.texts import tr

DESIGNS = PROJECT_ROOT / "designs" / "mini-tableaux"
OUT = PROJECT_ROOT / "data" / "apercu"
SEPARATE = {"DATA_DIR": str(OUT), "DATABASE_URL": "", "SUPABASE_URL": "", "SUPABASE_SECRET_KEY": ""}
COLUMNS, W, H = 4, 600, 800  # pictures photographed together, at twice this size


def large(drawing: str, size: tuple[int, int] = (W, H)) -> Image.Image:
    """The finished painting at four times its size (2400 x 3200), sharp enough for a 30 x 40 cm print."""
    from commun import photograph as shoot

    w, h = size
    with tempfile.TemporaryDirectory() as tmp:
        page = Path(tmp) / "large.html"
        page.write_text(f"<!doctype html><meta charset='utf-8'><style>body{{margin:0}}svg{{display:block;isolation:isolate}}</style>"
                        f'<svg viewBox="0 0 {w} {h}" width="{2 * w}" height="{2 * h}">{drawing}</svg>', encoding="utf-8")
        shoot(page, 2 * w, 2 * h)
        with Image.open(page.with_suffix(".png")) as img:
            return img.convert("RGB")


def photograph(drawings: list[str], size: tuple[int, int] = (W, H)) -> list[Image.Image]:
    """Every drawing at twice its size: 1200 x 1600 for a portrait one."""
    from commun import photograph as shoot

    (w, h), found = size, []
    for start in range(0, len(drawings), 8):  # small sheets: Chrome refuses very large ones
        group = drawings[start:start + 8]
        # clip ids are repeated from one drawing to the next: each needs its own
        svgs = [re.sub(r'(clipPath id="|url\(#)', rf"\g<1>n{i}", d) for i, d in enumerate(group)]
        rows = -(-len(group) // COLUMNS)
        with tempfile.TemporaryDirectory() as tmp:
            page = Path(tmp) / "sheet.html"
            page.write_text("<!doctype html><meta charset='utf-8'><style>body{margin:0;display:grid;grid-template-columns:repeat(4," + f"{w}px" + ")}svg{display:block;isolation:isolate}</style>"
                            + "".join(f'<svg viewBox="0 0 {w} {h}" width="{w}" height="{h}">{s}</svg>' for s in svgs), encoding="utf-8")
            shoot(page, w * COLUMNS, h * rows)
            with Image.open(page.with_suffix(".png")) as sheet:
                sheet = sheet.convert("RGB")
        for i in range(len(group)):
            x, y = i % COLUMNS * w * 2, i // COLUMNS * h * 2
            found.append(sheet.crop((x, y, x + w * 2, y + h * 2)))
    return found


def lines(model: str, stroke: str, fill: str, width: float) -> str:
    """The model as line art; the fill hides the lines that pass behind."""
    def outlined(m: re.Match) -> str:
        """Pieces painted as one: thick outlines first, then every fill on top, so that no line shows inside."""
        def paint(colour: str, extra: float) -> str:
            shape = re.sub(r'stroke="#[^"]+" stroke-width="([^"]+)"', lambda w: f'stroke="{colour}" stroke-width="{float(w[1]) + extra}"', m[1])
            edge = f' stroke="{colour}" stroke-width="{extra}"' if extra else ""
            return re.sub(r'fill="#[^"]+"', f'fill="{colour}"{edge}', shape)
        kept.append(paint(stroke, 2 * width) + paint(fill, 0))
        return f"<!--{len(kept) - 1}-->"

    kept: list[str] = []
    model = re.sub(r"<!--one-->(.*?)<!--/one-->", outlined, model)
    model = re.sub(r'<g opacity=".3">.*?</g>', "", model)
    model = re.sub(r'fill="none" stroke="#[^"]+" stroke-width="[^"]+"', f'fill="none" stroke="{stroke}" stroke-width="{width}"', model)
    model = re.sub(r'fill="#[^"]+"', f'fill="{fill}" stroke="{stroke}" stroke-width="{width}"', model)
    return re.sub(r"<!--(\d+)-->", lambda m: kept[int(m[1])], model)


def course_ids(tuto: dict) -> tuple[str, str]:
    """Always the same for a tutorial: (course, artwork)."""
    course_id, artwork_id = (uuid.uuid5(uuid.NAMESPACE_URL, f"{tuto['collection'].replace('_', '-')}/{part}/{tuto['slug']}").hex for part in ("course", "artwork"))
    return course_id, artwork_id


def coverage(picture: Image.Image, colours: dict[str, str]) -> dict[str, float]:
    """Share of the finished canvas painted in each colour, to tell how much paint it takes."""
    pixels = np.asarray(picture.convert("RGB").resize((150, 200)), dtype=int)
    far = np.stack([np.abs(pixels - [int(c[i:i + 2], 16) for i in (1, 3, 5)]).max(axis=2) for c in colours.values()])
    nearest = far.argmin(axis=0)
    # At least 2%: a first coat may be hidden under the next colours.
    return {k: max(0.02, round(float((nearest == i).mean()), 3)) for i, k in enumerate(colours)}


def make(tuto: dict) -> Course:
    words: dict[str, str] = {}

    def say(text: str) -> str:
        fr, en = text.split(" ¦ ")
        words[fr] = en
        return fr

    C = tuto["C"]
    course_id, artwork_id = course_ids(tuto)
    x, y, zoom = tuto["frame"]
    size = w, h = tuto.get("size", (W, H))  # 40 units for a centimetre
    after = tuto.get("after", {})  # the painting it is drawn from: artist, date, kind, credit
    dark = bool({"wine", "tomato", "cobalt", "fir"} & set(tuto["steps"][0]["colours"]))  # the model is then traced in white

    def framed(drawing: str) -> str:
        return f'<g transform="scale({zoom}) translate({-x},{-y})">{drawing}</g>'

    white = f'<rect width="{w}" height="{h}" fill="#ffffff"/>'
    chalk = lines(tuto["model"], "#ffffff" if dark else "#333333", "#000000" if dark else "#ffffff", 2.5)
    traced = f'<g style="mix-blend-mode:{"screen" if dark else "multiply"}">{framed(chalk)}</g>'

    def still_to_paint(step: dict) -> str:
        """Drawn first on the white canvas: the shapes of the next steps stay white, with their pencil line."""
        return framed(lines(step["left"], "#6b6b6b", "#ffffff", 2)) if step.get("left") else ""

    drawings, names, layers, steps = [], [], "", []
    for n, s in enumerate(tuto["steps"], 1):
        shown = []
        for k, (text, added) in enumerate(s["images"], 1):
            if not s["sketch"]:
                layers += framed(added)
            name = f"stages/step_{n:02d}_{k}.png"
            drawings.append((layers or white) + (traced if s["sketch"] else still_to_paint(s)))
            names.append(name)
            shown.append(SubStep(image=name, text=say(text)))
        steps.append(CourseStep(
            number=n, title=say(s["title"]), stage_image=shown[-1].image, stage_source="drawn", stage_position=-1 if s["sketch"] else None,
            substeps=shown if len(shown) > 1 else [], objective=say(s["objective"]), area=say(s["area"]), brush_id=s["brush"],
            brush_name=knowledge.brush_text(s["brush"], "name", "fr"), tools=s["tools"], wait=s["wait"], color_keys=s["colours"], technique=say(s["technique"]),
            instructions=[say(i) for i in s["instructions"]], expected_result=say(s["expected"]), drying_advice=say(s["drying"]) if s["drying"] else "",
            common_mistakes=[say(m) for m in s["mistakes"]]))
    pictures = photograph([*drawings, white + framed(lines(tuto["model"], "#333333", "#ffffff", 2))], size)
    folder = storage.course_dir(course_id)
    shutil.rmtree(folder / "stages", ignore_errors=True)  # pictures of an earlier version
    (folder / "stages").mkdir(parents=True)
    for name, picture in zip([*names, "stages/tracing.png"], pictures, strict=True):
        picture.save(folder / name, optimize=True)
    final = large(drawings[-1], size)
    storage.artwork_dir(artwork_id).mkdir(parents=True, exist_ok=True)
    final.save(storage.artwork_dir(artwork_id) / "original.png", optimize=True)
    storage.update_artwork(ArtworkRecord(id=artwork_id, filename=f"{tuto['slug']}.png", width=final.width, height=final.height))

    shares = coverage(final, {k: C[k][0] for k in tuto["colours"]})
    t = tuto["texts"]
    analysis = ArtworkAnalysis(
        subject=say(tuto["subject"]), composition=say(t["composition"]), main_elements=[say(s["title"]) for s in tuto["steps"][3:]], foreground=say(t["foreground"]),
        middle_ground=say(t["middle"]), background=say(t["background"]), lighting=say(t["light"]), shadows=say(t["shadows"]), color_relationships=say(t["harmony"]),
        dominant_colors=[DominantColor(hex=C[k][0], name=say(C[k][1]), where=say(tuto["where"][k]), coverage=shares[k]) for k in tuto["colours"]],
        difficulty={1: "easy", 2: "easy", 3: "medium"}[tuto["difficulty"]], techniques=list(dict.fromkeys(say(s["technique"]) for s in tuto["steps"])),
        painting_order=[say(s["title"]) for s in tuto["steps"]], important_details=[say(t["details"])],
        difficulty_score=DifficultyEstimate(score=tuto["difficulty"], level={1: "beginner", 2: "beginner", 3: "intermediate"}[tuto["difficulty"]], detail=tuto["difficulty"], colour=3,
                                            reasons=[say(r) for r in tuto["reasons"]]),
        source="drawn", language="fr")
    materials = Materials(level=tuto["level"], language="fr", canvas_width_cm=w / 40, canvas_height_cm=h / 40)
    used = dict.fromkeys(k for s in tuto["steps"] for k in s["colours"])
    title = say(tuto["title"])
    return Course(
        id=course_id, artwork_id=artwork_id, materials=materials, status=CourseStatus.done, analysis=analysis, steps=steps, collection=tuto["collection"],
        palette_mixes={k: color_engine.mix(C[k][0], materials.pigment_ids, say(C[k][1]), "fr") for k in used}, tracing="stages/tracing.png",
        generated_by={"llm": "claude (by hand)", "reconstruction": "drawn", "num_stages": str(len(steps))}, translations={"en": words},
        published=Published(title=title, free=True, at=datetime.now(timezone.utc), **after), reconstruction_disclaimer=gallery.drawn_note(after.get("artist", ""), "fr"))


def published_now() -> list[tuple[Course, ArtworkRecord, Path, Path]]:
    """The tutorials of the real gallery, with the folders of their pictures. Nothing is written online."""
    return [(c, storage.get_artwork(c.artwork_id), storage.open_course_dir(c.id), storage.artwork_image_path(c.artwork_id)) for c in gallery.published()]


def tutorials() -> list[dict]:
    """Every collection, in the order of the gallery."""
    if str(DESIGNS) not in sys.path:
        sys.path.insert(0, str(DESIGNS))
    import animaux_tutoriels
    import campagne_tutoriels
    import dolce_vita_tutoriels
    import estampes_tutoriels
    import petit_coin_tutoriels
    import tropical_tutoriels
    import vague_tutoriel

    return dolce_vita_tutoriels.TUTORIELS + campagne_tutoriels.TUTORIELS + tropical_tutoriels.TUTORIELS + animaux_tutoriels.TUTORIELS + petit_coin_tutoriels.TUTORIELS + vague_tutoriel.TUTORIELS + estampes_tutoriels.TUTORIELS


def main() -> None:
    drawn = tutorials()

    masters = published_now() if get_settings().database_url else []
    os.environ.update(SEPARATE)
    get_settings.cache_clear()
    if get_settings().data_dir != OUT or get_settings().database_url:
        sys.exit("The trial folder is not separate from the real one: nothing was written.")
    wanted = {course_ids(t)[0] for t in drawn}
    for old in storage.list_courses():  # drawn tutorials since replaced by others
        if old.drawn and old.id not in wanted:
            shutil.rmtree(storage.course_dir(old.id))
            shutil.rmtree(storage.artwork_dir(old.artwork_id))
    for course, artwork, stages, picture in masters:
        shutil.copytree(stages, storage.course_dir(course.id), dirs_exist_ok=True)
        storage.artwork_dir(artwork.id).mkdir(parents=True, exist_ok=True)
        shutil.copy2(picture, storage.artwork_dir(artwork.id) / "original.png")
        storage.update_artwork(artwork.model_copy(update={"owner": None}))
        storage.save_course(course.model_copy(update={"owner": None}))
    for tuto in reversed(drawn):  # the gallery shows the latest first
        course = make(tuto)
        storage.save_course(course)
        weak = [m.target_name for m in course.palette_mixes.values() if m.confidence == "low"]
        print(f"{course.title}: {len(course.steps)} steps, {sum(len(s.substeps) or 1 for s in course.steps)} pictures" + (f", hard to mix: {', '.join(weak)}" if weak else ""))
    env = " ".join(f'{k}="{v}"' if k != "DATA_DIR" else "DATA_DIR=data/apercu" for k, v in SEPARATE.items())
    print(f"\n{len(masters)} tutorials copied from the gallery. To open the trial version:\n  {env} .venv/bin/uvicorn backend.main:app --port 8000\n  .venv/bin/streamlit run frontend/app.py")


if __name__ == "__main__":
    main()
