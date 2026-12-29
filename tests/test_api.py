import pytest
from PIL import Image
from fastapi.testclient import TestClient

from backend.main import app
from tests.conftest import make_floral, make_landscape, make_sunset

API_HEADERS = {"Authorization": "Bearer test-api-token"}
client = TestClient(app, headers=API_HEADERS)


def _upload(path):
    with open(path, "rb") as f:
        r = client.post("/artworks", files={"file": (path.name, f, "image/png")})
    assert r.status_code == 201, r.text
    return r.json()


def test_knowledge_endpoints():
    pigs = client.get("/knowledge/pigments").json()
    assert [p["id"] for p in pigs[:5]] == ["primary_yellow", "primary_red", "primary_blue", "titanium_white", "black"]
    assert len(pigs) == 15
    assert len(client.get("/knowledge/brushes").json()) == 5


def test_full_journey(tmp_path):
    """Upload → analysis → course (background job) → navigate/save progress, for 3 kinds of painting."""
    for maker in (make_landscape, make_sunset, make_floral):
        art = _upload(maker(tmp_path / f"{maker.__name__}.png"))
        materials = {"level": "beginner", "pigment_ids": ["primary_yellow", "primary_red", "primary_blue", "titanium_white", "black", "burnt_sienna"],
                     "brush_ids": ["flat", "round", "detail"], "canvas_width_cm": 30, "canvas_height_cm": 40}

        analysis = client.post(f"/artworks/{art['id']}/analysis", json=materials)
        assert analysis.status_code == 200
        assert analysis.json()["dominant_colors"]

        r = client.post("/courses", json={"artwork_id": art["id"], "materials": materials})
        assert r.status_code == 202
        course = client.get(f"/courses/{r.json()['id']}").json()  # TestClient runs background tasks before returning
        assert course["status"] == "done", course["status_message"]
        assert course["phase"] == 0 and course["techniques_preview"]
        assert all(q["name"] and q["tip"] for q in course["techniques_preview"])
        assert 8 <= len(course["steps"]) <= 12
        for step in course["steps"]:
            assert step["brush_id"] in materials["brush_ids"]
            assert client.get(f"/courses/{course['id']}/files/{step['stage_image']}").status_code == 200
            for key in step["color_keys"]:
                mix = course["palette_mixes"][key]
                assert {c["pigment_id"] for c in mix["components"]} <= set(materials["pigment_ids"])

        p = client.put(f"/courses/{course['id']}/progress", json={"current_step": 3, "completed_steps": [1, 2, 2, 99]})
        assert p.status_code == 200
        assert client.get(f"/courses/{course['id']}/progress").json()["completed_steps"] == [1, 2]
        assert client.put(f"/courses/{course['id']}/progress", json={"current_step": 50}).status_code == 422

    assert len(client.get("/courses").json()) == 3


def test_rejects_bad_uploads():
    assert client.post("/artworks", files={"file": ("a.txt", b"hello", "text/plain")}).status_code == 415
    assert client.post("/artworks", files={"file": ("a.png", b"not an image", "image/png")}).status_code == 400


def test_backend_api_requires_bearer_token():
    unauthenticated = TestClient(app)
    assert unauthenticated.get("/knowledge/pigments").status_code == 401
    assert unauthenticated.get("/courses").status_code == 401
    assert unauthenticated.post("/artworks", files={"file": ("a.png", b"image", "image/png")}).status_code == 401


def test_rejects_uploads_over_byte_limit():
    from backend.api.artwork import MAX_UPLOAD_BYTES

    oversized = b"x" * (MAX_UPLOAD_BYTES + 1)
    response = client.post("/artworks", files={"file": ("large.png", oversized, "image/png")})
    assert response.status_code == 413


def test_rejects_uploads_over_pixel_limit():
    from io import BytesIO

    from PIL import Image

    image = BytesIO()
    Image.new("RGB", (6400, 6400), "white").save(image, format="PNG")
    response = client.post("/artworks", files={"file": ("huge.png", image.getvalue(), "image/png")})
    assert response.status_code == 413


def test_not_found_and_path_traversal(tmp_path):
    assert client.get("/artworks/doesnotexist").status_code == 404
    assert client.get("/courses/doesnotexist").status_code == 404
    assert client.post("/courses", json={"artwork_id": "nope", "materials": {}}).status_code == 404
    art = _upload(make_landscape(tmp_path / "x.png"))
    course = client.post("/courses", json={"artwork_id": art["id"], "materials": {}}).json()
    assert client.get(f"/courses/{course['id']}/files/../../artworks/{art['id']}/record.json").status_code == 404
    step = client.get(f"/courses/{course['id']}").json()["steps"][0]
    assert client.get(f"/courses/{course['id']}/files/{step['stage_image']}").status_code == 200


def test_runpod_unavailable_falls_back_to_previews(tmp_path, monkeypatch):
    from backend.config import get_settings

    monkeypatch.setenv("INVERSE_PAINTING_PROVIDER", "runpod")  # but no URL/key configured
    get_settings.cache_clear()
    art = _upload(make_landscape(tmp_path / "y.png"))
    course = client.post("/courses", json={"artwork_id": art["id"], "materials": {}}).json()
    course = client.get(f"/courses/{course['id']}").json()
    assert course["status"] == "done"
    assert "simplified previews" in course["status_message"]
    # Step 1 is the composition sketch drawn from the reference; the painted steps use the previews.
    assert course["steps"][0]["stage_source"] == "generated"
    assert {s["stage_source"] for s in course["steps"][1:]} == {"mock_reconstruction"}
    sketch = client.get(f"/courses/{course['id']}/files/{course['steps'][0]['stage_image']}")
    assert sketch.status_code == 200 and sketch.headers["content-type"] == "image/png"


@pytest.mark.parametrize("size,canvas", [((922, 1233), (30, 40)), ((1500, 1000), (40, 27)), ((800, 800), (40, 40))])
def test_canvas_follows_the_artwork(tmp_path, size, canvas):
    """The canvas size is not asked: it keeps the artwork's proportions, whatever the client sends."""
    path = tmp_path / "a.png"
    Image.new("RGB", size, (120, 140, 160)).save(path)
    art = _upload(path)
    course = client.post("/courses", json={"artwork_id": art["id"],
                                           "materials": {"canvas_width_cm": 100, "canvas_height_cm": 20}}).json()
    m = course["materials"]
    assert (m["canvas_width_cm"], m["canvas_height_cm"]) == canvas
    sketch = client.get(f"/courses/{course['id']}").json()["steps"][0]
    assert f"{canvas[0]} × {canvas[1]} cm" in " ".join(sketch["instructions"])
