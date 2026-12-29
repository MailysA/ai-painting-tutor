"""Tests for the RunPod-side service (with the GPU-free FakeEngine) and the client↔server contract."""

import base64
import io
import threading
import time

import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient
from PIL import Image

from backend.config import Settings
from backend.services.inverse_painting import InversePaintingError, RunPodInversePaintingClient
from runpod_service.engine import FakeEngine, StepOutput, prepare_reference
from runpod_service.server import MAX_QUEUED_JOBS, Service, create_app, merge_stages, select_stages
from tests.conftest import make_landscape

KEY = "test-secret"


@pytest.fixture
def server(tmp_path):
    app = create_app(engine=FakeEngine(), jobs_dir=tmp_path / "jobs", api_key=KEY, max_steps=20)
    client = TestClient(app)
    deadline = time.time() + 5
    while not client.get("/health").json()["ready"] and time.time() < deadline:
        time.sleep(0.01)
    return client


def _auth():
    return {"Authorization": f"Bearer {KEY}"}


def _wait(server, job_id):
    for _ in range(500):
        st = server.get(f"/jobs/{job_id}", headers=_auth()).json()
        if st["status"] in ("succeeded", "failed"):
            return st
        time.sleep(0.01)
    raise AssertionError("job did not finish")


def test_select_stages_keeps_first_and_last():
    steps = [StepOutput(i, None, None, None) for i in range(1, 31)]
    picked = select_stages(steps, 10)
    assert len(picked) == 10
    assert picked[0].index == 1 and picked[-1].index == 30
    assert select_stages(steps[:4], 10) == steps[:4]
    assert select_stages(steps, 1) == steps[-1:]


def _official_pad_to_16_size(w, h):
    """Size produced by the official utils.inference_helpers.pad_to_16 (shortest side -> 512,
    then padding to multiples of 16), re-implemented without cv2."""
    if h < w:
        w, h = int(512 * w / h), 512
    else:
        w, h = 512, int(512 * h / w)
    return w + (-w) % 16, h + (-h) % 16


@pytest.mark.parametrize("size", [(2000, 1500), (922, 1233), (1000, 1000), (4000, 900), (900, 4000), (764, 512)])
def test_prepare_reference_is_left_unchanged_by_the_model(tmp_path, size):
    """Regression: portraits used to be enlarged then cropped by the model at every step."""
    src = tmp_path / "in.png"
    Image.new("RGB", size, "red").save(src)
    out = Image.open(prepare_reference(src, tmp_path / "ref.png"))
    assert min(out.size) == 512
    assert out.size[0] % 16 == 0 and out.size[1] % 16 == 0
    assert _official_pad_to_16_size(*out.size) == out.size
    assert max(out.size) <= 512 * 3
    # Orientation and (except for long panoramas) aspect ratio are kept.
    assert (out.size[0] >= out.size[1]) == (size[0] >= size[1])
    if max(size) / min(size) <= 3:
        assert abs(out.size[0] / out.size[1] - size[0] / size[1]) < 0.05


def test_health_is_public(server):
    body = server.get("/health").json()
    assert body["status"] == "ok" and body["engine"] == "fake" and body["ready"]


def test_auth_required(server, tmp_path):
    img = make_landscape(tmp_path / "a.png").read_bytes()
    assert server.post("/jobs", files={"image": ("a.png", img, "image/png")}).status_code == 401
    assert server.post("/jobs", files={"image": ("a.png", img, "image/png")},
                       headers={"Authorization": "Bearer wrong"}).status_code == 401
    assert server.get("/jobs/x", headers=_auth()).status_code == 404


def test_job_lifecycle(server, tmp_path):
    img = make_landscape(tmp_path / "a.png").read_bytes()
    r = server.post("/jobs", files={"image": ("a.png", img, "image/png")}, data={"num_stages": "4"}, headers=_auth())
    assert r.status_code == 202
    job_id = r.json()["job_id"]
    assert _wait(server, job_id)["status"] == "succeeded"
    res = server.get(f"/jobs/{job_id}/result", headers=_auth()).json()
    assert [s["index"] for s in res["stages"]] == [0, 1, 2, 3]
    assert all(s["prompt"] and s["mask_b64"] for s in res["stages"])
    Image.open(io.BytesIO(base64.b64decode(res["stages"][-1]["image_b64"]))).verify()


def test_rejects_bad_input(server):
    assert server.post("/jobs", files={"image": ("a.png", b"nope", "image/png")}, headers=_auth()).status_code == 400
    assert server.post("/jobs", files={"image": ("a.png", b"x", "image/png")}, data={"num_stages": "0"},
                       headers=_auth()).status_code == 422


def test_full_inference_queue_rejects_submission_and_cleans_files(tmp_path):
    service = Service(FakeEngine(), tmp_path / "jobs", KEY, max_steps=20)
    for i in range(MAX_QUEUED_JOBS):
        service.queue.put_nowait(f"queued-{i}")
    image = make_landscape(tmp_path / "queue.png").read_bytes()

    with pytest.raises(HTTPException) as exc:
        service.submit(image, num_stages=3)

    assert exc.value.status_code == 503
    assert not service.jobs
    assert list((tmp_path / "jobs").iterdir()) == []


def test_remote_runpod_url_requires_https():
    settings = Settings(inverse_painting_provider="runpod", inverse_painting_url="http://gpu.example.com",
                        inverse_painting_api_key=KEY)
    with pytest.raises(InversePaintingError, match="must use HTTPS"):
        RunPodInversePaintingClient(settings)


def test_result_before_done_is_conflict(tmp_path):
    app = create_app(engine=FakeEngine(delay_s=0.2), jobs_dir=tmp_path / "jobs", api_key=KEY)
    client = TestClient(app)
    img = make_landscape(tmp_path / "a.png").read_bytes()
    job_id = client.post("/jobs", files={"image": ("a.png", img, "image/png")}, headers=_auth()).json()["job_id"]
    assert client.get(f"/jobs/{job_id}/result", headers=_auth()).status_code == 409


def test_engine_failure_reported(tmp_path):
    class Broken(FakeEngine):
        def paint(self, *a, **k):
            raise RuntimeError("CUDA out of memory")

    client = TestClient(create_app(engine=Broken(), jobs_dir=tmp_path / "jobs", api_key=KEY))
    img = make_landscape(tmp_path / "a.png").read_bytes()
    job_id = client.post("/jobs", files={"image": ("a.png", img, "image/png")}, headers=_auth()).json()["job_id"]
    st = _wait(client, job_id)
    assert st["status"] == "failed" and "out of memory" in st["error"]


def test_load_failure_visible_in_health(tmp_path):
    class NoGPU(FakeEngine):
        def load(self):
            raise RuntimeError("CUDA not available")

    client = TestClient(create_app(engine=NoGPU(), jobs_dir=tmp_path / "jobs", api_key=KEY))
    time.sleep(0.05)
    assert client.get("/health").json()["status"] == "error"
    img = make_landscape(tmp_path / "a.png").read_bytes()
    assert client.post("/jobs", files={"image": ("a.png", img, "image/png")}, headers=_auth()).status_code == 503


def test_contract_with_local_client(server, tmp_path):
    """The app's real RunPod client talks to the real service app end to end."""
    settings = Settings(inverse_painting_provider="runpod", inverse_painting_url="http://testserver",
                        inverse_painting_api_key=KEY, inverse_painting_poll_interval_s=0.01)
    client = RunPodInversePaintingClient(settings, http_client=server)
    res = client.reconstruct(make_landscape(tmp_path / "a.png"), tmp_path / "stages", 5)
    assert res.source == "inverse_painting"
    assert len(res.stages) == 5
    assert all(s.image_path.exists() and s.mask_path.exists() and s.prompt for s in res.stages)


def test_merge_stages_keeps_labels_and_masks_of_skipped_steps(tmp_path):
    steps = []
    for i, label in enumerate(["Sky", "Sky", "Water", "Grass", "Grass", "Tree"], start=1):
        mask = Image.new("L", (40, 20), 0)
        mask.paste(255, ((i - 1) * 6, 0, (i - 1) * 6 + 6, 20))
        mask.save(tmp_path / f"mask_{i}.png")
        Image.new("RGB", (40, 20)).save(tmp_path / f"sample_{i}.png")
        steps.append(StepOutput(i, tmp_path / f"sample_{i}.png", tmp_path / f"mask_{i}.png", label))
    merged = merge_stages(steps, 3, tmp_path)
    assert [s.index for s in merged] == [1, 3, 6]  # first, middle, last
    assert [s.prompt for s in merged] == ["Sky", "Sky, Water", "Grass, Tree"]
    union = Image.open(merged[1].mask_path)
    assert union.getpixel((7, 5)) == 255 and union.getpixel((13, 5)) == 255  # steps 2 and 3
    assert union.getpixel((1, 5)) == 0  # step 1 belongs to the first stage


def test_jobs_accepted_while_loading_fail_if_the_model_cannot_load(tmp_path):
    """Otherwise the app keeps polling a job that will never start, and the GPU stays billed."""
    engine = FakeEngine()
    release = threading.Event()

    def broken_load():
        release.wait(5)
        raise RuntimeError("no CUDA")

    engine.load = broken_load
    with TestClient(create_app(engine=engine, jobs_dir=tmp_path / "jobs", api_key=KEY)) as client:
        job_id = client.post("/jobs", files={"image": ("a.png", make_png(), "image/png")}, headers=_auth()).json()["job_id"]
        release.set()
        for _ in range(100):
            job = client.get(f"/jobs/{job_id}", headers=_auth()).json()
            if job["status"] == "failed":
                break
            time.sleep(0.02)
        assert job["status"] == "failed" and "no CUDA" in job["error"]


def make_png() -> bytes:
    buf = io.BytesIO()
    Image.new("RGB", (64, 64), "red").save(buf, format="PNG")
    return buf.getvalue()
