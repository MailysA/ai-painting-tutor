"""Automatic evaluation checks and the variant ranking."""

import csv

from fastapi.testclient import TestClient
from PIL import Image

from backend.main import app
from backend.services import evaluation
from backend.services.evaluation import Report
from scripts import evaluate
from tests.conftest import make_landscape
from tests.test_stage_plan import _stages

client = TestClient(app, headers={"Authorization": "Bearer test-api-token"})


def _passed(report: Report, name: str) -> bool:
    return all(c.passed for c in report.checks if c.name.startswith(name))


def test_good_progression_passes(tmp_path):
    stages = _stages(tmp_path)
    rep = Report("x", "v")
    regions = evaluation.check_reconstruction(rep, stages, original=stages[-1])
    assert _passed(rep, "La dernière image correspond au tableau")
    assert _passed(rep, "La progression ne revient jamais en arrière")
    assert [r.position for r in regions] == [0, 1, 3]


def test_zoom_drift_is_caught(tmp_path):
    """The portrait bug: every stage cropped and zoomed a little more than the one before."""
    final = Image.open(_stages(tmp_path)[-1])
    w, h = final.size
    stages = []
    for i in range(5):
        k = 1 - 0.07 * i
        crop = final.crop((0, 0, round(w * k), round(h * k))).resize((w, h))
        stages.append(tmp_path / f"zoom_{i}.png")
        crop.save(stages[-1])
    rep = Report("x", "v")
    evaluation.check_reconstruction(rep, stages, original=tmp_path / "stage_3.png")
    assert not _passed(rep, "La dernière image correspond au tableau")


def test_delta_e():
    assert evaluation.delta_e("#808080", "#808080") == 0
    assert evaluation.delta_e("#FF0000", "#00FF00") > 80


def test_technique_names_in_both_languages():
    assert evaluation.technique_id("Glacis") == "glazing"
    assert evaluation.technique_id("Blocking in") == "blocking_in"
    assert evaluation.technique_id("Mise en place des masses") == "blocking_in"


def test_auto_then_ranking(tmp_path):
    with open(make_landscape(tmp_path / "l.png"), "rb") as f:
        art = client.post("/artworks", files={"file": ("l.png", f, "image/png")}).json()
    course = client.post("/courses", json={"artwork_id": art["id"], "materials": {"language": "fr"}}).json()
    out = tmp_path / "eval"
    evaluate.auto([course["id"]], out)

    rep = (out / "rapport_auto.md").read_text("utf-8")
    assert "offline | mock_reconstruction" in rep
    sheet = out / f"grille_{course['id']}.csv"
    with sheet.open(encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f, delimiter=";"))
    assert len(rows) == len(client.get(f"/courses/{course['id']}").json()["steps"])

    # A reviewer fills in the sheet: one minor fix on step 1, nothing else.
    for i, row in enumerate(rows):
        for c in evaluation.CRITERIA:
            row[c] = "1" if (i == 0 and c == "pedagogie") else "0"
    with sheet.open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), delimiter=";")
        w.writeheader()
        w.writerows(rows)
    # A second variant, reviewed as needing more work.
    other = out / "grille_other.csv"
    with other.open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f, delimiter=";")
        w.writerow(["cours", "variante", "etape", "titre", *evaluation.CRITERIA, "commentaire"])
        w.writerow(["o", "autre:modele | inverse_painting | 6", 1, "t", 2, 1, 0, 3, 1, ""])

    evaluate.auto([course["id"]], out)  # rerunning never overwrites a filled sheet
    assert "1" in sheet.read_text("utf-8-sig")
    text = evaluate.bilan(out)
    lines = [l for l in text.splitlines() if l.startswith("| 1 ") or l.startswith("| 2 ")]
    assert "offline | mock_reconstruction" in lines[0] and "autre:modele" in lines[1]
    assert f"{1 / len(rows):.2f}" in lines[0]
