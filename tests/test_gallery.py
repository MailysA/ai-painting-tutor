import json
import sys
from pathlib import Path

import pytest
from PIL import Image

from backend.config import get_settings
from backend.services import accounts, gallery, inverse_painting, knowledge, pipeline, storage
from backend.services.store import store
from scripts import translations
from scripts.met_bank import crop_edges
from tests.conftest import make_landscape
from tests.test_accounts import ana, client, public, sign_in  # noqa: F401

sys.path.insert(0, str(Path(__file__).parent.parent / "frontend"))
from i18n import museum_date  # noqa: E402

CARD = {"title": "Le lac", "artist": "Moi", "rights_confirmed": True}


def finish(course_id):
    """As if the real painting model and the AI teacher had made it: the mock ones cannot be published."""
    course = storage.get_course(course_id)
    course.generated_by = {"llm": "openai:x", "reconstruction": "inverse_painting"}
    storage.save_course(course)


@pytest.fixture
def tutorial(ana):  # noqa: F811
    finish(ana["course"])
    return ana


def publish(who, **changes):
    return client.post(f"/courses/{who['course']}/publication", json=CARD | changes, headers=who["headers"])


def test_only_administrators_create(ana):  # noqa: F811
    _, ben = sign_in("ben")
    assert client.get("/bank", headers=ben).status_code == 403
    assert client.get("/courses/quota", headers=ben).status_code == 403
    assert client.post("/courses", json={"artwork_id": ana["artwork"], "materials": {}}, headers=ben).status_code == 403
    assert client.post("/artworks", files={"file": ("a.png", b"x", "image/png")}, headers=ben).status_code == 403


def test_an_unverified_address_does_not_make_an_administrator(public):  # noqa: F811
    for kwargs, expected in ((dict(verified=False), False), (dict(verified=True), True)):
        _, headers = sign_in("x", email="ANA@example.org", **kwargs)
        assert (client.get("/bank", headers=headers).status_code == 200) is expected


def test_no_administrator_by_default(public, monkeypatch):  # noqa: F811
    monkeypatch.setenv("ADMIN_EMAILS", "")
    get_settings.cache_clear()
    _, headers = sign_in("nobody", email="")
    assert client.get("/bank", headers=headers).status_code in (403, 422)


def test_a_draft_stays_hidden_until_published_then_withdrawn(tutorial):
    _, ben = sign_in("ben")
    url = f"/courses/{tutorial['course']}"
    assert client.get("/catalogue").json() == [] and client.get(url, headers=ben).status_code == 404
    assert client.get(f"/catalogue/{tutorial['course']}/image").status_code == 404
    assert publish(tutorial).status_code == 200
    assert [c["title"] for c in client.get("/catalogue").json()] == ["Le lac"]  # visitors who have not signed in too
    assert client.get(f"/catalogue/{tutorial['course']}/image").headers["content-type"] == "image/jpeg"
    for path in ("", "/original", "/original?small=true", "/export.pdf", "/progress"):
        assert client.get(url + path, headers=ben).status_code == 200, path
        assert client.get(url + path).status_code == 401, path
    assert client.delete(url + "/publication", headers=tutorial["headers"]).status_code == 200
    assert client.get("/catalogue").json() == [] and client.get(url, headers=ben).status_code == 404


def test_learners_cannot_change_a_tutorial_nor_see_who_made_it(tutorial):
    publish(tutorial)
    _, ben = sign_in("ben")
    url = f"/courses/{tutorial['course']}"
    seen = client.get(url, headers=ben).json()
    assert seen["owner"] is None and tutorial["id"] not in json.dumps(seen)
    assert client.get(f"{url}/files/{seen['steps'][0]['stage_image']}", headers=ben).status_code == 200
    for private in ("course.json", "progress.json", "stages/%2e%2e/course.json", "stages/prompts.json"):
        assert client.get(f"{url}/files/{private}", headers=ben).status_code == 404, private
    assert client.post(f"{url}/language", json={"language": "fr"}, headers=ben).status_code == 404
    assert client.delete(f"{url}/publication", headers=ben).status_code == 403
    assert client.get(f"/artworks/{tutorial['artwork']}", headers=ben).status_code == 404


def test_everybody_has_their_own_progress(tutorial):
    publish(tutorial)
    _, ben = sign_in("ben")
    _, eve = sign_in("eve")
    url = f"/courses/{tutorial['course']}/progress"
    assert client.get("/courses", headers=ben).json() == []
    client.put(url, json={"current_step": 3, "completed_steps": [1, 2]}, headers=ben)
    assert client.get(url, headers=ben).json()["current_step"] == 3
    assert client.get(url, headers=eve).json()["current_step"] == client.get(url, headers=tutorial["headers"]).json()["current_step"] == 1
    assert [c["id"] for c in client.get("/courses", headers=ben).json()] == [tutorial["course"]]
    client.delete("/account", headers=ben)
    _, ben = sign_in("ben")
    assert client.get(url, headers=ben).json()["current_step"] == 1
    assert storage.get_course(tutorial["course"]).published  # the tutorial is not theirs to delete


def test_looking_at_a_tutorial_does_not_start_it(tutorial):
    publish(tutorial)
    _, ben = sign_in("ben")
    url = f"/courses/{tutorial['course']}"
    for path in ("", "/original", "/progress", "/markers?step=2", "/export.pdf"):
        assert client.get(url + path, headers=ben).status_code == 200, path
    assert client.get(url + "/progress", headers=ben).json()["started"] is False
    assert client.get("/courses", headers=ben).json() == [] and client.get("/catalogue", headers=ben).json()[0]["started"] is False
    client.put(url + "/progress", json={"current_step": 1, "completed_steps": []}, headers=ben)
    assert len(client.get("/courses", headers=ben).json()) == 1 and client.get("/catalogue", headers=ben).json()[0]["started"] is True
    assert client.delete(url + "/progress", headers=ben).status_code == 204  # changed their mind
    assert client.get("/courses", headers=ben).json() == []


def test_tutorials_only_opened_before_do_not_count_as_started(tutorial):
    publish(tutorial)
    account, ben = sign_in("ben")
    for step, done, started in ((1, [], False), (3, [], True), (1, [1], True)):
        old = {"course_id": tutorial["course"], "current_step": step, "completed_steps": done, "updated_at": "2026-12-01T10:00:00Z"}
        store().put("progress", f"{account['id']}/{tutorial['course']}", old, account["id"])
        assert bool(client.get("/courses", headers=ben).json()) is started


def test_mixes_follow_the_learners_tubes(tutorial):
    publish(tutorial)
    _, ben = sign_in("ben")
    url = f"/courses/{tutorial['course']}"
    before = client.get(url, headers=ben).json()["palette_mixes"]
    tubes = ["primary_blue", "titanium_white"]
    assert client.put("/account/paints", json={"pigment_ids": tubes}, headers=ben).json()["pigment_ids"] == tubes
    after = client.get(url, headers=ben).json()["palette_mixes"]
    assert {k: (m["target_hex"], m["target_name"]) for k, m in after.items()} == {k: (m["target_hex"], m["target_name"]) for k, m in before.items()}
    assert {c["pigment_id"] for m in after.values() for c in m["components"]} <= set(tubes)
    assert client.get(url, headers=tutorial["headers"]).json()["palette_mixes"] == before  # nobody else is affected
    assert client.put("/account/paints", json={"pigment_ids": []}, headers=ben).status_code == 422
    assert client.put("/account/paints", json={"pigment_ids": ["gold"]}, headers=ben).status_code == 422


def test_subscribers_tutorials_are_shown_but_closed(tutorial):
    publish(tutorial, free=False)
    ben_account, ben = sign_in("ben")
    url = f"/courses/{tutorial['course']}"
    assert client.get("/catalogue", headers=ben).json()[0]["locked"] is True
    for path in ("", "/original", "/export.pdf", "/progress"):
        assert client.get(url + path, headers=ben).status_code == 403, path
    account = accounts.get(ben_account["id"]).model_copy(update={"plan": "studio"})
    accounts.save(account)
    assert client.get("/catalogue", headers=ben).json()[0]["locked"] is False
    assert client.get(url, headers=ben).status_code == 200


def test_what_cannot_be_published(ana):  # noqa: F811
    assert publish(ana).status_code == 409  # preview pictures
    finish(ana["course"])
    assert publish(ana, rights_confirmed=False).status_code == 422
    assert publish(ana, title="").status_code == 422


def test_an_account_with_published_tutorials_is_not_deleted(tutorial):
    publish(tutorial)
    assert client.delete("/account", headers=tutorial["headers"]).status_code == 409
    client.delete(f"/courses/{tutorial['course']}/publication", headers=tutorial["headers"])
    assert client.delete("/account", headers=tutorial["headers"]).status_code == 204


@pytest.fixture
def bank(tmp_path):
    folder = get_settings().bank_dir
    folder.mkdir()
    item = knowledge.landscape_bank()[0]
    Image.open(make_landscape(tmp_path / "b.png")).save(folder / f"{item['id']}.jpg")
    card = {"bank_id": item["id"], "title_fr": item["title_fr"], "title_en": "Lake", "artist": "A. Painter", "artist_died": 1902,
            "date": "1889", "kind": item["kind"], "credit": "The Met", "url": "https://example.org"}
    (folder / f"{item['id']}.json").write_text(json.dumps(card), encoding="utf-8")
    return item["id"]


def test_a_painting_of_the_bank_keeps_its_card(ana, bank):  # noqa: F811
    first = client.post(f"/bank/{bank}/artwork", headers=ana["headers"]).json()
    assert client.post(f"/bank/{bank}/artwork", headers=ana["headers"]).json()["id"] == first["id"]  # created once
    course = client.post("/courses", json={"artwork_id": first["id"], "materials": {}}, headers=ana["headers"]).json()["id"]
    finish(course)
    r = client.post(f"/courses/{course}/publication", json={"title": "Le lac", "artist": "Someone else"}, headers=ana["headers"])
    assert (r.json()["published"]["artist"], r.json()["published"]["credit"]) == ("A. Painter", "The Met")
    assert client.post("/bank/1/artwork", headers=ana["headers"]).status_code == 404


def test_a_second_level_reuses_the_pictures(bank, monkeypatch):
    art = client.post(f"/bank/{bank}/artwork").json()["id"]
    first = client.post("/courses", json={"artwork_id": art, "materials": {}}).json()["id"]
    finish(first)
    calls = []
    real = inverse_painting.MockInversePaintingProvider.reconstruct
    monkeypatch.setattr(inverse_painting.MockInversePaintingProvider, "reconstruct", lambda *a, **k: calls.append(1) or real(*a, **k))
    body = {"artwork_id": art, "materials": {"level": "intermediate"}}
    second = client.get(f"/courses/{client.post('/courses', json=body).json()['id']}").json()
    assert not calls and second["status"] == "done" and second["generated_by"]["reconstruction"] == "inverse_painting"
    original = storage.get_course(first)
    assert (storage.course_dir(second["id"]) / second["steps"][-1]["stage_image"]).read_bytes() == \
        (storage.course_dir(first) / original.steps[-1].stage_image).read_bytes()
    client.post("/courses", json=body | {"reuse_pictures": False})
    assert calls == [1]
    assert pipeline.PROMPTS in {p.name for p in (storage.course_dir(first) / "stages").iterdir()}


def test_every_painting_of_the_bank_is_listed_once():
    items = knowledge.landscape_bank()
    assert len({i["id"] for i in items}) == len(items) >= 20 and all(i["title_fr"] for i in items)


def test_dark_edges_are_cropped_but_not_a_dark_painting():
    framed = Image.new("RGB", (400, 300), (5, 5, 5))
    framed.paste((120, 150, 90), (16, 12, 384, 288))
    assert min(p for p in crop_edges(framed).convert("L").tobytes()) > 60
    night = Image.new("RGB", (400, 300), (8, 8, 8))
    assert crop_edges(night).width > 400 * 0.8


def test_dates_are_written_in_french():
    assert [museum_date(d, "fr") for d in ("ca. 1878", "after 1875", "1882–85", "")] == ["vers 1878", "après 1875", "1882–85", ""]
    assert museum_date("ca. 1878", "en") == "ca. 1878"


def test_an_unfinished_painting_is_not_published(tutorial):
    assert publish(tutorial).status_code == 200
    last = sorted((storage.course_dir(tutorial["course"]) / "stages").glob("stage_*.png"))[-1]
    with Image.open(last) as img:
        img = img.convert("RGB")
    img.paste((235, 235, 235), (0, img.height * 2 // 3, img.width, img.height))
    img.save(last)
    assert publish(tutorial).status_code == 409


def test_every_picture_is_asked_and_the_useful_ones_kept(bank, monkeypatch, tmp_path):
    """The model's 50 pictures: the tutorial keeps what it needs, the others stay beside as light files."""
    asked = []

    class Service:
        def reconstruct(self, image, out, n):
            asked.append(n)
            r = inverse_painting.MockInversePaintingProvider().reconstruct(image, out, 30)
            stages = [s.model_copy(update={"prompt": f"part {s.index // 6}"}) for s in r.stages]
            return inverse_painting.ReconstructionResult(source="inverse_painting", stages=stages)

    monkeypatch.setattr(pipeline, "get_inverse_painting_provider", Service)
    art = client.post(f"/bank/{bank}/artwork").json()["id"]
    course = storage.get_course(client.post("/courses", json={"artwork_id": art, "materials": {}}).json()["id"])
    stages = storage.course_dir(course.id) / "stages"
    kept = sorted(p.name for p in stages.glob("stage_*.png"))
    assert asked == [50] and course.status == "done" and course.generated_by["reconstruction"] == "inverse_painting"
    assert len(kept) < 15 and len(kept) == len(list(stages.glob("mask_*.png"))) and kept[-1] == f"stage_{len(kept) - 1:02d}.png"
    assert len(list((stages / "all").glob("*.jpg"))) == 30 and not list((stages / "all").glob("*.png"))
    assert "part 4" in course.steps[-1].stage_prompt or any("part 4" in (s.stage_prompt or "") for s in course.steps)
    parts = [s.substeps for s in course.steps if s.substeps]
    assert parts and all(2 <= len(p) <= 3 and all(x.text for x in p) for p in parts)
    for step in course.steps:
        for x in step.substeps:
            assert (storage.course_dir(course.id) / x.image).exists()
        assert not step.substeps or step.substeps[-1].image == step.stage_image
    # Another level of the same painting shows the same parts without the model.
    again = client.post("/courses", json={"artwork_id": art, "materials": {"level": "intermediate"}}).json()["id"]
    again = storage.get_course(again)
    assert asked == [50] and abs(len(again.steps) - len(course.steps)) <= 1 and any(s.substeps for s in again.steps)


def test_a_translated_tutorial_is_read_in_both_languages(tutorial, tmp_path):
    publish(tutorial)
    course = storage.get_course(tutorial["course"])
    written = course.materials.language
    other = "fr" if written == "en" else "en"
    texts = gallery.texts(course)
    assert course.title in texts and course.steps[0].stage_image not in texts and len(set(texts)) == len(texts)
    course.translations[other] = {text: f"[{text}]" for text in texts}
    storage.save_course(course)

    _, ben = sign_in("ben")
    url = f"/courses/{tutorial['course']}"
    for who in (ben, tutorial["headers"]):
        before = client.get(url, headers=who).json()
        assert client.get(url, params={"lang": written}, headers=who).json() == before
        seen = client.get(url, params={"lang": other}, headers=who).json()
        assert seen["materials"]["language"] == seen["analysis"]["language"] == other and seen["published"]["title"] == "[Le lac]"
        assert not before["translations"] and not seen["translations"]
        for a, b in zip(before["steps"], seen["steps"], strict=True):
            assert b["instructions"] == [f"[{x}]" for x in a["instructions"]] and b["title"] == f"[{a['title']}]"
            assert b["brush_name"] == knowledge.brush_text(a["brush_id"], "name", other)
            assert all(a[k] == b[k] for k in ("stage_image", "brush_id", "tools", "wait", "color_keys"))
        for key, m in before["palette_mixes"].items():
            mix = seen["palette_mixes"][key]
            assert mix["target_name"] == f"[{m['target_name']}]" and mix["proportions"] != m["proportions"] or not m["components"]
            assert [(c["pigment_id"], c["parts"]) for c in mix["components"]] == [(c["pigment_id"], c["parts"]) for c in m["components"]]
    assert client.get("/catalogue", params={"lang": other}).json()[0]["title"] == "[Le lac]"
    assert client.get("/catalogue").json()[0]["title"] == "Le lac"
    client.put(f"{url}/progress", json={"current_step": 1, "completed_steps": []}, headers=ben)
    listed = client.get("/courses", params={"lang": other}, headers=ben).json()[0]
    assert listed["published"]["title"] == "[Le lac]" and not listed["translations"]
    name = client.get(f"{url}/export.pdf", params={"lang": "fr"}, headers=ben).headers["content-disposition"]
    assert "cours-de-peinture" in name
    assert client.get(url, params={"lang": "de"}, headers=ben).status_code == 422
    assert storage.get_course(course.id) == course  # reading changes nothing


def test_an_incomplete_translation_is_not_stored(tutorial, tmp_path, capsys):
    publish(tutorial)
    course = storage.get_course(tutorial["course"])
    other = "fr" if course.materials.language == "en" else "en"
    translations.export(tmp_path)
    source, = tmp_path.glob("*.txt")
    lines = source.read_text("utf-8").splitlines()
    assert lines == [t.replace("\n", " ") for t in gallery.texts(course)]
    target = tmp_path / f"{course.id[:8]}.{other}.txt"
    target.write_text("\n".join(lines[1:]), encoding="utf-8")
    with pytest.raises(SystemExit):
        translations.load(tmp_path, other, True)
    source.write_text("\n".join(lines[1:]), encoding="utf-8")
    translations.load(tmp_path, other, True)
    assert "missing:" in capsys.readouterr().out and not storage.get_course(course.id).translations
    source.write_text("\n".join(lines), encoding="utf-8")
    target.write_text("\n".join(x.upper() for x in lines), encoding="utf-8")
    translations.load(tmp_path, other, True)
    assert gallery.in_language(storage.get_course(course.id), other).title == "LE LAC"
