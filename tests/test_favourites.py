from backend.services import favourites, gallery, storage
from tests.test_accounts import ana, client, public, sign_in  # noqa: F401
from tests.test_feedback import gallery_course  # noqa: F401


def test_everyone_has_their_own_and_the_administrator_sees_the_count(gallery_course):  # noqa: F811
    (_, leo), (_, mia) = sign_in("leo"), sign_in("mia")
    for h in (leo, mia, mia):  # twice: still one heart
        assert client.put("/favourites/met-10149", headers=h).status_code == 200
    client.put("/favourites/met-11227", headers=mia)
    assert client.get("/favourites", headers=leo).json() == ["met-10149"]
    assert client.get("/favourites/count", headers=leo).status_code == 403
    assert client.get("/favourites/count", headers=gallery_course["headers"]).json() == {"met-10149": 2, "met-11227": 1}
    assert client.delete("/favourites/met-10149", headers=mia).json() == ["met-11227"]
    assert client.delete("/account", headers=mia).status_code == 204
    assert client.get("/favourites/count", headers=gallery_course["headers"]).json() == {"met-10149": 1}


def test_only_paintings_can_be_added(gallery_course):  # noqa: F811
    _, leo = sign_in("leo")
    for bad in ("met-", "x" * 32, "met-1a", "..%2F..%2Fx"):
        assert client.put(f"/favourites/{bad}", headers=leo).status_code in (404, 422)
    assert client.put("/favourites/met-1").status_code == 401 and favourites.count() == {}


def test_a_heart_stays_when_the_tutorial_is_published(gallery_course):  # noqa: F811
    course = storage.get_course(gallery_course["course"])
    assert gallery.painting_key(course) == course.id  # drawn: the same id before and after
    course.published.url = "https://www.metmuseum.org/art/collection/search/10149"
    assert gallery.painting_key(course) == "met-10149"


def test_a_visitor_sees_the_steps_but_not_the_instructions(gallery_course):  # noqa: F811
    course = gallery_course["course"]
    found = client.get(f"/catalogue/{course}/preview").json()
    steps = storage.get_course(course).steps
    assert [s["title"] for s in found["steps"]] == [s.title for s in steps] and found["steps"][0]["picture"].startswith("data:image/jpeg;base64,")
    assert set(found["steps"][0]) == {"number", "title", "picture"}
    assert client.get(f"/courses/{course}").status_code == 401 and client.get("/catalogue/nope/preview").status_code == 404
