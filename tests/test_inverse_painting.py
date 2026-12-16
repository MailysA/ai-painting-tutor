import base64
import io

import httpx
import pytest
from PIL import Image

from backend.config import Settings
from backend.services.inverse_painting import (
    InversePaintingError,
    MockInversePaintingProvider,
    RunPodInversePaintingClient,
)

from tests.conftest import make_landscape


def _png_b64(color=(10, 20, 30)) -> str:
    buf = io.BytesIO()
    Image.new("RGB", (8, 8), color).save(buf, format="PNG")
    return base64.b64encode(buf.getvalue()).decode()


def _settings(**kw) -> Settings:
    base = dict(inverse_painting_provider="runpod", inverse_painting_url="https://pod.example/api",
                inverse_painting_api_key="secret", inverse_painting_poll_interval_s=0, inverse_painting_max_retries=2)
    base.update(kw)
    return Settings(**base)


def _client(handler, **kw) -> RunPodInversePaintingClient:
    http = httpx.Client(transport=httpx.MockTransport(handler))
    return RunPodInversePaintingClient(_settings(**kw), http_client=http, sleep=lambda s: None)


def test_mock_provider_produces_progression(painting, tmp_path):
    res = MockInversePaintingProvider().reconstruct(painting, tmp_path / "stages", 6)
    assert res.source == "mock_reconstruction"
    assert len(res.stages) == 6
    assert all(s.image_path.exists() and s.mask_path.exists() for s in res.stages)
    first, last = (Image.open(res.stages[i].image_path) for i in (0, -1))
    assert first.size == last.size == Image.open(painting).size
    # first stage is much further from the original than the last one
    orig = Image.open(painting).convert("RGB")
    def diff(img):
        from PIL import ImageChops, ImageStat
        return sum(ImageStat.Stat(ImageChops.difference(img.convert("RGB"), orig)).mean)
    assert diff(first) > diff(last)


def test_runpod_happy_path(tmp_path):
    img = make_landscape(tmp_path / "a.png")
    calls = {"status": 0}

    def handler(req: httpx.Request) -> httpx.Response:
        assert req.headers["Authorization"] == "Bearer secret"
        if req.method == "POST" and req.url.path == "/api/jobs":
            return httpx.Response(202, json={"job_id": "j1"})
        if req.url.path == "/api/jobs/j1":
            calls["status"] += 1
            status = "running" if calls["status"] < 3 else "succeeded"
            return httpx.Response(200, json={"job_id": "j1", "status": status, "progress": 0.5})
        if req.url.path == "/api/jobs/j1/result":
            return httpx.Response(200, json={"job_id": "j1", "stages": [
                {"index": 1, "image_b64": _png_b64((200, 0, 0)), "mask_b64": _png_b64()},
                {"index": 0, "image_b64": _png_b64((0, 0, 200))},
            ]})
        return httpx.Response(404)

    res = _client(handler).reconstruct(img, tmp_path / "out", 2)
    assert res.source == "inverse_painting"
    assert [s.index for s in res.stages] == [0, 1]
    assert res.stages[0].mask_path is None and res.stages[1].mask_path.exists()
    assert calls["status"] == 3


def test_runpod_retries_on_server_error(tmp_path):
    img = make_landscape(tmp_path / "a.png")
    attempts = {"n": 0}

    def handler(req):
        attempts["n"] += 1
        if attempts["n"] < 3:
            return httpx.Response(503)
        return httpx.Response(202, json={"job_id": "j2"})

    assert _client(handler).submit(img, 4) == "j2"
    assert attempts["n"] == 3


def test_runpod_gives_up_after_retries(tmp_path):
    img = make_landscape(tmp_path / "a.png")
    with pytest.raises(InversePaintingError, match="unreachable"):
        _client(lambda req: httpx.Response(500)).submit(img, 4)


def test_runpod_auth_error_not_retried(tmp_path):
    img = make_landscape(tmp_path / "a.png")
    attempts = {"n": 0}

    def handler(req):
        attempts["n"] += 1
        return httpx.Response(401)

    with pytest.raises(InversePaintingError, match="API key"):
        _client(handler).submit(img, 4)
    assert attempts["n"] == 1


def test_runpod_failed_job(tmp_path):
    def handler(req):
        return httpx.Response(200, json={"job_id": "j", "status": "failed", "error": "CUDA OOM"})

    with pytest.raises(InversePaintingError, match="CUDA OOM"):
        _client(handler).wait("j")


def test_runpod_job_timeout():
    def handler(req):
        return httpx.Response(200, json={"job_id": "j", "status": "running"})

    with pytest.raises(InversePaintingError, match="timed out"):
        _client(handler, inverse_painting_job_timeout_s=0).wait("j")


def test_runpod_requires_configuration():
    with pytest.raises(InversePaintingError):
        RunPodInversePaintingClient(Settings(inverse_painting_url=None, inverse_painting_api_key=None))
