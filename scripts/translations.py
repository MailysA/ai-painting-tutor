"""Translations of the published tutorials, written by hand or by an assistant, stored with each tutorial.

    python -m scripts.translations export FOLDER         one numbered list of texts per tutorial: <id>.fr.txt
    python -m scripts.translations import FOLDER en      reads <id>.en.txt (same lines, same order) and checks them
    python -m scripts.translations import FOLDER en --write      stores them

A text already listed for an earlier tutorial is not repeated. The tutorial itself is never changed: a text whose
translation is missing is shown as it was written. Uses the database of the configuration, like the application.
"""

import argparse
from pathlib import Path

from backend.services import gallery, storage


def read_words(folder: Path, lang: str) -> dict[str, str]:
    words: dict[str, str] = {}
    for translated in sorted(folder.glob(f"*.{lang}.txt")):
        source = next(p for p in folder.glob(f"{translated.name.split('.')[0]}.*.txt") if p != translated)
        a, b = (p.read_text("utf-8").splitlines() for p in (source, translated))
        if len(a) != len(b):
            raise SystemExit(f"{translated.name}: {len(b)} lines instead of {len(a)}")
        words |= dict(zip(a, b, strict=True))
    return words


def export(folder: Path) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    seen: set[str] = set()
    for course in gallery.published():
        new = [text for text in gallery.texts(course) if text not in seen]
        seen |= set(new)
        path = folder / f"{course.id[:8]}.{course.materials.language}.txt"
        path.write_text("".join(text.replace("\n", " ") + "\n" for text in new), encoding="utf-8")
        print(f"{path.name}: {len(new)} texts, {course.title}")


def load(folder: Path, lang: str, write: bool) -> None:
    words = read_words(folder, lang)
    for course in gallery.published():
        if course.materials.language == lang:
            continue
        texts = gallery.texts(course)
        missing = [text for text in texts if text not in words]
        print(f"{course.id[:8]} {course.title}: {len(texts) - len(missing)}/{len(texts)}")
        for text in missing:
            print("   missing:", text)
        if write and not missing:
            course.translations[lang] = {text: words[text] for text in texts}
            storage.save_course(course)
            print("   stored")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("action", choices=["export", "import"])
    parser.add_argument("folder", type=Path)
    parser.add_argument("lang", nargs="?", choices=["en", "fr"], default="en")
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    export(args.folder) if args.action == "export" else load(args.folder, args.lang, args.write)


if __name__ == "__main__":
    main()
