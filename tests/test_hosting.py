import json
import tomllib
from datetime import datetime

import pytest

from backend.config import Settings, get_settings, refuse_unsafe_hosting
from backend.services.store import FileStore, store
from deploy import cloud_run
from scripts import backup
from tests.test_accounts import ana, client, public, sign_in  # noqa: F401

SAFE = {"app_mode": "public", "allowed_emails": "a@example.org", "database_url": "postgresql://x", "supabase_url": "https://x", "supabase_secret_key": "k"}
ENV = {"DATABASE_URL": "postgresql://postgres.x:pw@aws-1-eu-west-1.pooler.supabase.com:5432/postgres", "SUPABASE_URL": "https://x.supabase.co",
       "SUPABASE_SECRET_KEY": "sb_secret_x", "ALLOWED_EMAILS": "Ben@example.org, eve@example.org", "ADMIN_EMAILS": "ana@example.org",
       "OPENAI_API_KEY": "sk-private", "INVERSE_PAINTING_API_KEY": "modal-private"}
AUTH = {"client_id": "id", "client_secret": 'se"cret', "server_metadata_url": "https://accounts.google.com/x", "redirect_uri": "http://localhost"}


def test_online_the_app_refuses_a_forgotten_setting():
    refuse_unsafe_hosting(Settings(**SAFE))
    for forgotten in ({"app_mode": "local"}, {"allowed_emails": " "}, {"database_url": ""}, {"supabase_secret_key": None}):
        with pytest.raises(RuntimeError):
            refuse_unsafe_hosting(Settings(**SAFE | forgotten))


def _invite(monkeypatch, emails):
    monkeypatch.setenv("ALLOWED_EMAILS", emails)
    get_settings.cache_clear()


def test_only_invited_people_come_in(ana, monkeypatch):  # noqa: F811
    _, ben = sign_in("ben")
    _invite(monkeypatch, "Ben@example.org")
    sign_in("ben")
    sign_in("ana")  # an administrator is always invited
    known = len(store().all("accounts"))
    for subject, verified in (("eve", True), ("ben", False)):
        who = {"issuer": "https://accounts.example", "subject": subject, "email": f"{subject}@example.org", "email_verified": verified, "name": ""}
        assert client.post("/account", json=who).status_code == 403
    assert len(store().all("accounts")) == known  # nothing is kept about them
    _invite(monkeypatch, "someone@example.org")
    assert client.get("/courses", headers=ben).status_code == 403  # removed from the list: closed at once
    _invite(monkeypatch, "*")
    assert client.get("/courses", headers=ben).status_code == 200


def test_the_site_gets_no_administrator_and_no_paid_key():
    assert cloud_run.problems(ENV, AUTH) == []
    command = " ".join(cloud_run.deploy_command(ENV, "runner"))
    assert "ALLOWED_EMAILS=ben@example.org,eve@example.org,ana@example.org|ADMIN_EMAILS=|" in command and "APP_MODE=public" in command
    assert not any(secret in command for secret in ("private", "pw@", "sb_secret_x"))


def test_open_to_everyone_is_the_star_alone():
    everyone = ENV | {"ALLOWED_EMAILS": " * "}
    assert cloud_run.guests(everyone) == ["*"] and cloud_run.problems(everyone, AUTH) == []
    assert "|ALLOWED_EMAILS=*|ADMIN_EMAILS=|" in " ".join(cloud_run.deploy_command(everyone, "runner"))


def test_the_site_can_have_its_own_domain():
    assert cloud_run.site_url("12", {}) == "https://painting-tutor-12.europe-west1.run.app"
    assert cloud_run.site_url("12", {"SITE_URL": "https://www.example.org/"}) == "https://www.example.org"
    assert cloud_run.problems(ENV | {"SITE_URL": "www.example.org"}, AUTH) and not cloud_run.problems(ENV | {"SITE_URL": "https://www.example.org"}, AUTH)


def test_what_stops_a_deployment():
    direct = ENV | {"DATABASE_URL": "postgresql://postgres:pw@db.abc.supabase.co:5432/postgres"}
    assert any("pooler" in p for p in cloud_run.problems(direct, AUTH))
    assert any("ALLOWED_EMAILS" in p for p in cloud_run.problems(ENV | {"ALLOWED_EMAILS": ""}, AUTH))
    assert len(cloud_run.problems({}, {})) == 7


def test_the_sign_in_file_points_to_the_site():
    auth = tomllib.loads(cloud_run.login_file(AUTH, "https://site", "cookie"))["auth"]
    assert auth == {**AUTH, "redirect_uri": "https://site/oauth2callback", "cookie_secret": "cookie"}


def test_a_backup_can_be_put_back(tmp_path):
    root = tmp_path / "backup"
    with pytest.raises(RuntimeError):
        backup.backup(root, datetime(2026, 1, 1))
    store().put("courses", "a", {"owner": "ana", "title": "Été"}, "ana")
    store().put("progress", "ben/a", {"current_step": 3}, "ben")
    (root / "notes").mkdir(parents=True)
    for day in range(1, 12):
        counts, new = backup.backup(root, datetime(2026, 1, day))
    assert counts["courses"] == counts["progress"] == 1 and new == 0
    assert len(list(root.glob("2026-*"))) == backup.KEEP and (root / "notes").exists()  # only its own old copies are removed
    last = root / "2026-01-11_0000"
    assert json.loads((last / FileStore.PATTERNS["progress"].format("ben/a")).read_text()) == {"current_step": 3}
