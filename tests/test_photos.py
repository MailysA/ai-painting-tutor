"""The photo of a finished painting comes from a stranger: what is refused, what is erased, who can see it."""

import io

import pytest
from PIL import Image
from PIL.PngImagePlugin import PngInfo

from backend.config import get_settings
from backend.services import photos, pictures, reviews
from tests.test_accounts import ana, client, public, sign_in  # noqa: F401
from tests.test_feedback import gallery_course  # noqa: F401
from tests.test_pictures import cloud  # noqa: F401
from tests.test_reviews import finish_painting, review


def photo(size=(900, 600), format="JPEG", **options) -> bytes:
    buf = io.BytesIO()
    Image.effect_noise(size, 60).convert("RGB").save(buf, format=format, **options)
    return buf.getvalue()


def send(course, headers, data, name="photo.jpg", kind="image/jpeg"):
    return client.put(f"/courses/{course}/review/photo", files={"file": (name, data, kind)}, headers=headers).status_code


def files():
    return sorted((get_settings().data_dir / "photos").rglob("*.*"))


@pytest.fixture
def leo(gallery_course):  # noqa: F811
    """A learner who has finished the painting and left a review."""
    account, headers = sign_in("leo")
    finish_painting(gallery_course["course"], headers)
    assert review(gallery_course["course"], headers) == 200
    return account, headers


def test_nothing_hidden_in_the_file_is_kept():
    exif = Image.Exif()
    exif[0x0112], exif[0x010F] = 6, "SecretPhone"  # turned a quarter; maker
    exif.get_ifd(0x8825)[1] = "N"
    kept = photos.clean(photo((3000, 2000), exif=exif, comment=b"SecretComment") + b"<?php secret ?>")
    with Image.open(io.BytesIO(kept)) as img:
        assert (img.format, img.size, dict(img.getexif())) == ("JPEG", (1067, 1600), {})  # upright, smaller
    assert b"ecret" not in kept
    note = PngInfo()
    note.add_text("note", "secret")
    assert b"secret" not in photos.clean(photo(format="PNG", pnginfo=note))


@pytest.mark.parametrize("data", [
    b"", b"not a picture", b"<svg xmlns='http://www.w3.org/2000/svg'><script>alert(1)</script></svg>", photo()[:2000],
    photo((900, 100)), photo((6000, 300)), photo(format="GIF"), photo(format="BMP"), photo(format="TIFF")], ids=str)
def test_what_is_not_a_plain_photo_is_refused(data):
    with pytest.raises(photos.BadPhotoError):
        photos.clean(data)


def test_a_huge_picture_is_refused_before_it_is_decoded(monkeypatch):
    buf = io.BytesIO()
    Image.new("1", (12000, 12000)).save(buf, format="PNG")  # a few kB that would fill the memory
    monkeypatch.setattr("PIL.ImageFile.ImageFile.load", lambda *a: pytest.fail("decoded"))
    assert len(buf.getvalue()) < 100_000
    with pytest.raises(photos.BadPhotoError):
        photos.clean(buf.getvalue())


def test_an_animation_is_refused():
    buf = io.BytesIO()
    a, b = Image.new("RGB", (300, 300), "red"), Image.new("RGB", (300, 300), "blue")
    a.save(buf, format="WEBP", save_all=True, append_images=[b])
    with pytest.raises(photos.BadPhotoError):
        photos.clean(buf.getvalue())


def test_a_photo_needs_a_finished_painting_and_a_review(gallery_course):  # noqa: F811
    _, mia = sign_in("mia")
    course = gallery_course["course"]
    assert send(course, mia, photo()) == 409 and files() == []
    assert client.put(f"/courses/{course}/review/photo", files={"file": ("a.jpg", photo())}).status_code == 401


def test_the_photo_is_private_and_goes_with_its_account(gallery_course, leo):  # noqa: F811
    course, (account, h) = gallery_course["course"], leo
    assert send(course, h, photo(), name="../../../evil.php", kind="text/html") == 200
    assert [f.parent.name for f in files()] == [account["id"]] and files()[0].suffix == ".jpg"
    answer = client.get(f"/courses/{course}/review/photo", headers=h)
    assert (answer.status_code, answer.headers["content-type"], answer.headers["x-content-type-options"]) == (200, "image/jpeg", "nosniff")
    _, mia = sign_in("mia")
    assert client.get(f"/courses/{course}/review/photo", headers=mia).status_code == 404
    review_id = client.get("/reviews", headers=gallery_course["headers"]).json()[0]["id"]
    assert client.get(f"/reviews/{review_id}/photo", headers=mia).status_code == 403
    assert client.get(f"/reviews/public/{review_id}/photo").status_code == 404
    assert client.get(f"/reviews/{review_id}/photo", headers=gallery_course["headers"]).status_code == 200
    assert client.get("/account/works", headers=h).json()[0]["photo"] and client.get("/account/works", headers=mia).json() == []
    assert client.delete("/account", headers=h).status_code == 204 and files() == []


def test_a_photo_is_public_only_if_both_agree_and_a_new_one_is_checked_again(gallery_course, leo):  # noqa: F811
    course, admin, (_, h) = gallery_course["course"], gallery_course["headers"], leo
    assert send(course, h, photo()) == 200
    review_id = client.get("/reviews", headers=admin).json()[0]["id"]
    address = f"/reviews/public/{review_id}/photo"
    client.put(f"/reviews/{review_id}", json={"shown": True}, headers=admin)
    assert client.get("/reviews/public").json()[0]["photo"] == "" and client.get(address).status_code == 404  # the review only
    review(course, h, photo_public=True)
    assert client.get("/reviews/public").json() == []  # changed: to be chosen again, and the photo is still there
    client.put(f"/reviews/{review_id}", json={"shown": True}, headers=admin)
    assert client.get("/reviews/public/" + client.get("/reviews/public").json()[0]["photo"]).status_code == 200
    first = files()
    assert send(course, h, photo()) == 200 and len(files()) == 1 and files() != first
    assert client.get("/reviews/public").json() == [] and client.get(address).status_code == 404
    assert client.delete(f"/courses/{course}/review/photo", headers=h).status_code == 204 and files() == []


def test_the_number_and_the_weight_of_photos_are_limited(gallery_course, leo, monkeypatch):  # noqa: F811
    course, (_, h) = gallery_course["course"], leo
    monkeypatch.setattr(reviews, "MOST_PHOTOS", 3)
    monkeypatch.setattr(photos, "MAX_BYTES", 400_000)
    assert send(course, h, b"x" * 400_001) == 413
    assert [send(course, h, d) for d in (b"no", photo(), photo((400, 300)), photo())] == [422, 200, 200, 429]
    assert review(course, h) == 200 and send(course, h, photo()) == 429  # a new review does not reset the count


def test_photos_are_also_limited_per_account_and_per_day(gallery_course, leo, monkeypatch):  # noqa: F811
    course, (_, h) = gallery_course["course"], leo
    monkeypatch.setattr(reviews, "MOST_PHOTOS_DAY", 1)
    assert [send(course, h, photo()) for _ in range(2)] == [200, 429]
    monkeypatch.setattr(reviews, "MOST_PHOTOS_DAY", 100)
    monkeypatch.setattr(reviews, "MOST_PHOTOS_ACCOUNT", 2)
    assert [send(course, h, photo()) for _ in range(2)] == [200, 429]


def test_the_photo_goes_to_the_private_bucket_and_leaves_it(gallery_course, leo, cloud):  # noqa: F811
    course, (account, h) = gallery_course["course"], leo
    assert send(course, h, photo()) == 200
    assert [n.split("/")[:2] for n in cloud.files if n.startswith("photos/")] == [["photos", account["id"]]]
    files()[0].unlink()  # another server
    assert client.get(f"/courses/{course}/review/photo", headers=h).status_code == 200
    cloud.down = True
    assert send(course, h, photo()) == 502 and len(files()) == 1  # the earlier one is kept
    cloud.down = False
    assert client.delete("/account", headers=h).status_code == 204
    assert not [n for n in cloud.files if n.startswith("photos/")]


def test_the_finished_picture_prints_in_three_sizes(gallery_course):  # noqa: F811
    course, h = gallery_course["course"], gallery_course["headers"]
    for size, box in (("13x18", (510.24, 368.5)), ("a4", (841.89, 595.28)), ("30x40", (1133.86, 850.39))):
        pdf = client.get(f"/courses/{course}/print.pdf?size={size}", headers=h).content
        assert pdf.startswith(b"%PDF") and f"/MediaBox [0 0 {box[0]:g} {box[1]:g}]".encode() in pdf
    assert client.get(f"/courses/{course}/print.pdf?size=a0", headers=h).status_code == 422
