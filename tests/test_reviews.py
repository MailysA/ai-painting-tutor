import smtplib

import pytest

from backend.config import get_settings
from backend.services import storage
from tests.test_accounts import ana, client, public, sign_in  # noqa: F401
from tests.test_feedback import gallery_course, leave  # noqa: F401

REVIEW = {"rating": 5, "text": " Je suis fier ! ", "public": True}


def finish_painting(course, headers):
    n = len(storage.get_course(course).steps)
    client.put(f"/courses/{course}/progress", json={"current_step": n, "completed_steps": list(range(1, n + 1))}, headers=headers)


def review(course, headers, **changes):
    return client.put(f"/courses/{course}/review", json=REVIEW | changes, headers=headers).status_code


def test_a_review_is_asked_only_once_the_painting_is_finished(gallery_course):  # noqa: F811
    _, leo = sign_in("leo")
    course = gallery_course["course"]
    assert review(course, leo) == 409
    finish_painting(course, leo)
    assert [review(course, leo, **c) for c in ({"rating": 0}, {"rating": 6}, {"text": "x" * 601})] == [422] * 3
    assert client.get(f"/courses/{course}/review", headers=leo).json() is None
    assert review(course, leo) == 200
    assert client.get(f"/courses/{course}/review", headers=leo).json()["text"] == "Je suis fier !"
    assert review(course, leo, rating=3) == 200 and len(client.get("/reviews", headers=gallery_course["headers"]).json()) == 1  # changed, not added


def test_the_public_page_shows_only_what_was_agreed_and_chosen(gallery_course):  # noqa: F811
    course, admin = gallery_course["course"], gallery_course["headers"]
    for name, agrees in (("leo", True), ("mia", False)):
        _, h = sign_in(name, name=f"{name.title()} Martin")
        finish_painting(course, h)
        review(course, h, public=agrees)
    assert client.get("/reviews/public").json() == []
    found = {r["name"]: r for r in client.get("/reviews", headers=admin).json()}
    assert client.put(f"/reviews/{found['Mia Martin']['id']}", json={"shown": True}, headers=admin).status_code == 409
    assert client.put(f"/reviews/{found['Leo Martin']['id']}", json={"shown": True}, headers=admin).status_code == 200
    assert client.get("/reviews/public").json() == [{"rating": 5, "text": "Je suis fier !", "lang": "fr", "first_name": "Leo", "photo": "", "course_title": "Lac"}]
    _, leo = sign_in("leo", name="Leo Martin")
    review(course, leo, text="Autre chose")  # has to be chosen again
    assert client.get("/reviews/public").json() == []


def test_learners_cannot_read_or_choose_reviews(gallery_course):  # noqa: F811
    _, leo = sign_in("leo")
    finish_painting(gallery_course["course"], leo)
    review(gallery_course["course"], leo)
    id_ = client.get("/reviews", headers=gallery_course["headers"]).json()[0]["id"]
    assert client.get("/reviews", headers=leo).status_code == client.put(f"/reviews/{id_}", json={"shown": True}, headers=leo).status_code == 403
    assert client.delete(f"/reviews/{id_}", headers=leo).status_code == 403
    assert client.put("/reviews/unknown", json={"shown": True}, headers=gallery_course["headers"]).status_code == 404


def test_each_account_keeps_what_it_wrote_and_can_erase_it(gallery_course):  # noqa: F811
    _, leo = sign_in("leo")
    _, mia = sign_in("mia")
    course = gallery_course["course"]
    leave(course, leo)
    finish_painting(course, leo)
    review(course, leo)
    mine = client.get("/account/feedback", headers=leo).json()
    assert (mine["remarks"][0]["text"], mine["remarks"][0]["course_title"], mine["reviews"][0]["rating"]) == ("Où commence la montagne ?", "Lac", 5)
    assert client.get("/account/feedback", headers=mia).json() == {"remarks": [], "reviews": []}
    client.delete("/account", headers=leo)
    assert client.get("/reviews", headers=gallery_course["headers"]).json() == []


class Mailbox:
    sent: list = []

    def __init__(self, *args, **kwargs):
        pass

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def login(self, user, password):
        assert (user, password) == ("boss@example.org", "abcdefgh")

    def send_message(self, mail):
        self.sent.append(mail)


@pytest.fixture
def mailbox(gallery_course, monkeypatch):  # noqa: F811
    monkeypatch.setenv("SMTP_USER", "boss@example.org")
    monkeypatch.setenv("SMTP_PASSWORD", "abcd efgh")
    get_settings.cache_clear()
    monkeypatch.setattr(smtplib, "SMTP_SSL", Mailbox)
    Mailbox.sent = []
    yield gallery_course
    get_settings.cache_clear()


def test_the_administrator_gets_an_email(mailbox):
    _, leo = sign_in("leo", name="Leo\nBcc: evil@example.org")
    assert leave(mailbox["course"], leo) == 204
    finish_painting(mailbox["course"], leo)
    assert review(mailbox["course"], leo) == 200
    remark, opinion = Mailbox.sent
    assert remark["Subject"] == "Nouvelle remarque : Lac, étape 2" and remark["To"] == "boss@example.org" and remark["Bcc"] is None
    assert "Où commence la montagne ?" in remark.get_content() and "leo@example.org" in remark.get_content()
    assert opinion["Subject"] == "Nouvel avis : 5/5, Lac"


def test_a_mail_that_fails_loses_nothing(mailbox, monkeypatch):
    def refused(*args, **kwargs):
        raise smtplib.SMTPAuthenticationError(535, b"no")
    monkeypatch.setattr(smtplib, "SMTP_SSL", refused)
    assert leave(mailbox["course"], sign_in("leo")[1]) == 204
    assert len(client.get("/feedback", headers=mailbox["headers"]).json()) == 1
