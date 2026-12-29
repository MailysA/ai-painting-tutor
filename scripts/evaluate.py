"""Compare course variants (LLM × reconstruction model) by the human corrections they need.

    python -m scripts.evaluate auto [COURSE_ID ...] --out eval/   # automatic checks + review sheets
    (fill in eval/grille_<id>.csv: 0-3 per criterion and per step)
    python -m scripts.evaluate bilan --out eval/                  # ranking of the variants

Reads courses from data/ without modifying them. See docs/evaluation.md."""

from __future__ import annotations

import argparse
import csv
import json
import sys
from collections import defaultdict
from dataclasses import asdict
from pathlib import Path

from backend.schemas.course import CourseStatus
from backend.services import evaluation, storage
from backend.services.evaluation import CRITERIA, CRITERIA_LABELS

SCALE = "0 = rien à corriger · 1 = retouche mineure · 2 = partie à réécrire · 3 = étape fausse ou inutilisable"


def _courses(ids: list[str]):
    if ids:
        return [storage.get_course(i) for i in ids]
    return [c for c in storage.list_courses() if c.status == CourseStatus.done]


def auto(ids: list[str], out: Path) -> None:
    out.mkdir(parents=True, exist_ok=True)
    lines = ["# Contrôles automatiques", ""]
    for course in _courses(ids):
        rep = evaluation.evaluate(course, storage.open_course_dir(course.id), storage.artwork_image_path(course.artwork_id))
        (out / f"auto_{course.id}.json").write_text(json.dumps(asdict(rep), ensure_ascii=False, indent=1), "utf-8")
        lines += [f"## Cours {course.id[:8]} — {rep.variant}", ""]
        lines += [f"- **{CRITERIA_LABELS[c]}** : " + (f"{rep.score(c):.0%} des contrôles réussis" if rep.score(c) is not None else "—")
                  for c in CRITERIA]
        failed = [ch for ch in rep.checks if not ch.passed]
        if failed:
            lines += ["", "À vérifier :"] + [f"- [{ch.criterion}] {ch.name}" + (f" — {ch.detail}" if ch.detail else "") for ch in failed]
        lines.append("")

        sheet = out / f"grille_{course.id}.csv"
        if sheet.exists():  # never overwrite a sheet someone may have filled in
            continue
        with sheet.open("w", newline="", encoding="utf-8-sig") as f:
            w = csv.writer(f, delimiter=";")
            w.writerow(["cours", "variante", "etape", "titre", *CRITERIA, "commentaire"])
            for s in course.steps:
                w.writerow([course.id, rep.variant, s.number, s.title, *[""] * len(CRITERIA), ""])
    (out / "rapport_auto.md").write_text("\n".join(lines), "utf-8")
    print(f"Rapport : {out / 'rapport_auto.md'}\nGrilles à remplir ({SCALE}) : {out}/grille_*.csv")


def bilan(out: Path) -> str:
    per_variant: dict[str, dict] = defaultdict(lambda: {"cours": set(), "etapes": 0, "corrections": 0,
                                                        "sans_correction": 0, "crit": defaultdict(list),
                                                        "auto": defaultdict(list)})
    for sheet in sorted(out.glob("grille_*.csv")):
        with sheet.open(encoding="utf-8-sig") as f:
            for row in csv.DictReader(f, delimiter=";"):
                marks = [row.get(c, "").strip() for c in CRITERIA]
                if not all(marks):
                    continue  # step not (fully) reviewed yet
                values = [min(3, max(0, int(v))) for v in marks]
                v = per_variant[row["variante"]]
                v["cours"].add(row["cours"])
                v["etapes"] += 1
                v["corrections"] += sum(values)
                v["sans_correction"] += sum(values) == 0
                for c, val in zip(CRITERIA, values):
                    v["crit"][c].append(val)
    for auto_file in out.glob("auto_*.json"):
        rep = json.loads(auto_file.read_text("utf-8"))
        if rep["variant"] in per_variant:
            for c in CRITERIA:
                cs = [ch["passed"] for ch in rep["checks"] if ch["criterion"] == c]
                if cs:
                    per_variant[rep["variant"]]["auto"][c].append(sum(cs) / len(cs))
    if not per_variant:
        return "Aucune grille remplie pour l'instant."

    ranked = sorted(per_variant.items(), key=lambda kv: (kv[1]["corrections"] / kv[1]["etapes"],
                                                         -kv[1]["sans_correction"] / kv[1]["etapes"]))
    head = "| Rang | Variante | Cours | Étapes notées | Corrections / étape | Étapes sans correction | " + \
           " | ".join(CRITERIA_LABELS[c] for c in CRITERIA) + " |"
    lines = ["# Bilan : la variante qui demande le moins de corrections", "", SCALE, "", head,
             "|" + "---|" * (6 + len(CRITERIA))]
    for rank, (name, v) in enumerate(ranked, start=1):
        crit = []
        for c in CRITERIA:
            human = sum(v["crit"][c]) / len(v["crit"][c])
            auto_s = v["auto"][c]
            crit.append(f"{human:.2f}" + (f" (auto {sum(auto_s) / len(auto_s):.0%})" if auto_s else ""))
        lines.append(f"| {rank} | {name} | {len(v['cours'])} | {v['etapes']} | "
                     f"{v['corrections'] / v['etapes']:.2f} | {v['sans_correction'] / v['etapes']:.0%} | "
                     + " | ".join(crit) + " |")
    lines += ["", "Critères : moyenne des corrections (0-3, plus bas = mieux) et, entre parenthèses, "
                  "la part des contrôles automatiques réussis."]
    text = "\n".join(lines)
    (out / "bilan.md").write_text(text, "utf-8")
    return text


def main(argv: list[str] | None = None) -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("command", choices=["auto", "bilan"])
    p.add_argument("course_ids", nargs="*")
    p.add_argument("--out", type=Path, default=Path("eval"))
    a = p.parse_args(argv)
    if a.command == "auto":
        auto(a.course_ids, a.out)
    else:
        print(bilan(a.out))


if __name__ == "__main__":
    sys.exit(main())
