import os
from pathlib import Path

import pytest
from PIL import Image, ImageDraw

from backend.config import get_settings


@pytest.fixture(autouse=True)
def isolated_settings(tmp_path, monkeypatch):
    """Every test uses mock providers and a temporary data dir."""
    monkeypatch.setenv("DATA_DIR", str(tmp_path / "data"))
    monkeypatch.setenv("APP_MODE", "local")
    monkeypatch.setenv("BANK_DIR", str(tmp_path / "bank"))
    monkeypatch.setenv("ADMIN_EMAILS", "Ana@example.org , other@example.org")
    monkeypatch.setenv("LLM_PROVIDER", "mock")
    monkeypatch.setenv("INVERSE_PAINTING_PROVIDER", "mock")
    # Never let a developer's .env (real Pod URL, real keys) leak into tests.
    for var in ("INVERSE_PAINTING_URL", "INVERSE_PAINTING_API_KEY", "ANTHROPIC_API_KEY", "OPENAI_API_KEY",
                "SUPABASE_URL", "SUPABASE_SECRET_KEY", "ALLOWED_EMAILS", "SMTP_USER", "SMTP_PASSWORD", "FEEDBACK_EMAIL"):
        monkeypatch.setenv(var, "")
    monkeypatch.setenv("API_ACCESS_TOKEN", "test-api-token")
    # TEST_DATABASE_URL: runs the same tests on a throwaway PostgreSQL, emptied before each one.
    test_db = os.environ.get("TEST_DATABASE_URL", "")
    monkeypatch.setenv("DATABASE_URL", test_db)
    get_settings.cache_clear()
    if test_db:
        from backend.services.store import store

        with store().pool.connection() as c:
            c.execute("truncate app.documents")
    yield
    get_settings.cache_clear()


def _gradient(draw, w, top, bottom, y0, y1):
    for y in range(y0, y1):
        t = (y - y0) / max(1, y1 - y0 - 1)
        draw.line([(0, y), (w, y)], fill=tuple(int(a + (b - a) * t) for a, b in zip(top, bottom)))


def make_landscape(path: Path) -> Path:
    w, h = 400, 300
    img = Image.new("RGB", (w, h))
    d = ImageDraw.Draw(img)
    _gradient(d, w, (110, 170, 230), (200, 225, 245), 0, 150)
    d.ellipse([-100, 110, 260, 330], fill=(70, 130, 60))
    d.ellipse([150, 130, 520, 360], fill=(45, 95, 45))
    d.rectangle([0, 250, w, h], fill=(120, 150, 70))
    img.save(path)
    return path


def make_sunset(path: Path) -> Path:
    w, h = 400, 300
    img = Image.new("RGB", (w, h))
    d = ImageDraw.Draw(img)
    _gradient(d, w, (250, 140, 60), (240, 110, 130), 0, 170)
    d.ellipse([170, 130, 230, 190], fill=(255, 220, 120))
    _gradient(d, w, (40, 50, 90), (15, 20, 40), 170, 300)
    img.save(path)
    return path


def make_floral(path: Path) -> Path:
    w, h = 300, 400
    img = Image.new("RGB", (w, h), (60, 110, 60))
    d = ImageDraw.Draw(img)
    for cx, cy in [(80, 100), (200, 150), (120, 250), (220, 300)]:
        for dx, dy in [(-20, 0), (20, 0), (0, -20), (0, 20)]:
            d.ellipse([cx + dx - 22, cy + dy - 22, cx + dx + 22, cy + dy + 22], fill=(235, 120, 160))
        d.ellipse([cx - 10, cy - 10, cx + 10, cy + 10], fill=(245, 210, 60))
    img.save(path)
    return path


@pytest.fixture(params=["landscape", "sunset", "floral"])
def painting(request, tmp_path) -> Path:
    maker = {"landscape": make_landscape, "sunset": make_sunset, "floral": make_floral}[request.param]
    return maker(tmp_path / f"{request.param}.png")
