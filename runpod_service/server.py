"""HTTP job API around Inverse Painting, run on the RunPod GPU Pod.

Contract (consumed by backend/services/inverse_painting.py):

    GET  /health                          -> {"status", "engine", "ready", "queued"}      (no auth)
    POST /jobs   multipart image, num_stages -> 202 {"job_id"}
    GET  /jobs/{id}                       -> {"job_id", "status", "progress", "error"}
    GET  /jobs/{id}/result                -> {"job_id", "stages": [{"index", "image_b64", "mask_b64", "prompt"}]}

Auth: `Authorization: Bearer $INVERSE_PAINTING_API_KEY` (a secret YOU choose; not the RunPod key).

Environment:
    INVERSE_PAINTING_API_KEY   required
    INVERSE_PAINTING_REPO      path to the official repo (default /workspace/inverse_painting)
    JOBS_DIR                   where job files go (default /workspace/jobs)
    MAX_PAINT_STEPS            upper bound of model iterations per image (default 50, as demo.py)
    ENGINE                     "real" (default) or "fake" (no GPU, for local tests)

Python 3.10 compatible on purpose (the model's environment pins fastapi 0.110 / pydantic 2.6).
"""

from __future__ import annotations

import base64
import hmac
import logging
import os
import queue
import shutil
import threading
import time
import uuid
from pathlib import Path
from typing import Dict, List, Optional

from fastapi import Depends, FastAPI, File, Form, Header, HTTPException, UploadFile
from PIL import Image, ImageChops
from pydantic import BaseModel

try:  # works both as `runpod_service.server` (tests) and as a top-level script on the Pod
    from runpod_service.engine import FakeEngine, InversePaintingEngine, StepOutput, prepare_reference
except ImportError:  # pragma: no cover
    from engine import FakeEngine, InversePaintingEngine, StepOutput, prepare_reference

log = logging.getLogger("inverse_painting_service")
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")

MAX_UPLOAD_BYTES = 20 * 1024 * 1024
MAX_QUEUED_JOBS = 8


class RequestBodyTooLarge(Exception):
    pass


class RequestBodyLimitMiddleware:
    def __init__(self, app, max_bytes: int):
        self.app = app
        self.max_bytes = max_bytes

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        content_length = next((v for k, v in scope.get("headers", []) if k.lower() == b"content-length"), None)
        if content_length:
            try:
                if int(content_length) > self.max_bytes:
                    await self._reject(send)
                    return
            except ValueError:
                pass
        received = 0

        async def limited_receive():
            nonlocal received
            message = await receive()
            if message["type"] == "http.request":
                received += len(message.get("body", b""))
                if received > self.max_bytes:
                    raise RequestBodyTooLarge
            return message

        started = False

        async def track_send(message):
            nonlocal started
            started = started or message["type"] == "http.response.start"
            await send(message)

        try:
            await self.app(scope, limited_receive, track_send)
        except RequestBodyTooLarge:
            if not started:
                await self._reject(send)

    async def _reject(self, send):
        body = b'{"detail":"Request body too large."}'
        await send({"type": "http.response.start", "status": 413, "headers": [(b"content-type", b"application/json"), (b"content-length", str(len(body)).encode())]})
        await send({"type": "http.response.body", "body": body})
JOB_TTL_S = 24 * 3600


class JobState(BaseModel):
    job_id: str
    status: str = "queued"  # queued | running | succeeded | failed
    progress: float = 0.0
    error: Optional[str] = None
    num_stages: int = 10
    created_at: float = 0.0


class StageOut(BaseModel):
    index: int
    image_b64: str
    mask_b64: Optional[str] = None
    prompt: Optional[str] = None


class ResultOut(BaseModel):
    job_id: str
    stages: List[StageOut]


def select_stages(steps: List[StepOutput], num_stages: int) -> List[StepOutput]:
    """Evenly subsample the model's steps, always keeping the first and the final one."""
    if num_stages >= len(steps):
        return steps
    if num_stages <= 1:
        return steps[-1:]
    picks = sorted({round(i * (len(steps) - 1) / (num_stages - 1)) for i in range(num_stages)})
    return [steps[i] for i in picks]


def merge_stages(steps: List[StepOutput], num_stages: int, out_dir: Path) -> List[StepOutput]:
    """Subsample like select_stages, but keep what the skipped steps did: each returned stage
    carries the labels of every model step since the previous returned stage ("Water, Grass") and
    the union of their region masks. Otherwise a stage labelled "Water" could show grass that was
    painted by an intermediate, dropped step."""
    picked = select_stages(steps, num_stages)
    position = {id(s): i for i, s in enumerate(steps)}
    merged: List[StepOutput] = []
    start = 0
    for stage in picked:
        end = position[id(stage)]
        group = steps[start : end + 1]
        start = end + 1
        labels = list(dict.fromkeys(s.prompt.strip() for s in group if s.prompt and s.prompt.strip()))
        masks = [s.mask_path for s in group if s.mask_path is not None and s.mask_path.exists()]
        mask_path = stage.mask_path
        if len(masks) > 1:
            union = Image.open(masks[0]).convert("L")
            for m in masks[1:]:
                union = ImageChops.lighter(union, Image.open(m).convert("L").resize(union.size))
            mask_path = out_dir / f"merged_mask_{stage.index}.png"
            union.save(mask_path)
        merged.append(StepOutput(stage.index, stage.image_path, mask_path, ", ".join(labels) or stage.prompt))
    return merged


def _b64(path: Optional[Path]) -> Optional[str]:
    if path is None or not path.exists():
        return None
    return base64.b64encode(path.read_bytes()).decode()


class Service:
    def __init__(self, engine, jobs_dir: Path, api_key: str, max_steps: int):
        self.engine = engine
        self.jobs_dir = jobs_dir
        self.api_key = api_key
        self.max_steps = max_steps
        self.jobs: Dict[str, JobState] = {}
        self.results: Dict[str, List[StepOutput]] = {}
        self.queue: "queue.Queue[str]" = queue.Queue(maxsize=MAX_QUEUED_JOBS)
        self.ready = threading.Event()
        self.load_error: Optional[str] = None
        self.lock = threading.Lock()

    def start(self) -> None:
        threading.Thread(target=self._worker, daemon=True, name="gpu-worker").start()

    def _worker(self) -> None:
        try:
            t0 = time.time()
            self.engine.load()
            log.info("Engine %s loaded in %.0fs", self.engine.name, time.time() - t0)
            self.ready.set()
        except Exception as exc:  # keep serving /health so the failure is visible
            log.exception("Engine failed to load")
            self.load_error = f"{type(exc).__name__}: {exc}"
            # Jobs accepted while loading must fail now: the app would otherwise keep polling, which
            # keeps a GPU billed for nothing. submit() refuses new ones once load_error is set.
            while not self.queue.empty():
                job = self.jobs[self.queue.get()]
                job.status, job.error = "failed", f"Model failed to load: {self.load_error}"
            return
        while True:
            job_id = self.queue.get()
            self._run(job_id)

    def _run(self, job_id: str) -> None:
        job = self.jobs[job_id]
        job.status = "running"
        job_dir = self.jobs_dir / job_id
        t0 = time.time()

        def progress(done: int, total: int) -> None:
            job.progress = min(0.99, done / max(1, total))

        try:
            steps = self.engine.paint(job_dir / "reference.png", job_dir / "steps", self.max_steps, seed=1, progress=progress)
            if not steps:
                raise RuntimeError("The model produced no steps.")
            self.results[job_id] = merge_stages(steps, job.num_stages, job_dir / "steps")
            job.progress, job.status = 1.0, "succeeded"
            log.info("Job %s: %d model steps in %.0fs", job_id, len(steps), time.time() - t0)
        except Exception as exc:
            log.exception("Job %s failed", job_id)
            job.status, job.error = "failed", f"{type(exc).__name__}: {exc}"

    def submit(self, data: bytes, num_stages: int) -> str:
        self._cleanup()
        job_id = uuid.uuid4().hex
        job_dir = self.jobs_dir / job_id
        job_dir.mkdir(parents=True, exist_ok=True)
        raw = job_dir / "upload"
        raw.write_bytes(data)
        try:
            prepare_reference(raw, job_dir / "reference.png")
        except Exception:
            shutil.rmtree(job_dir, ignore_errors=True)
            raise HTTPException(400, "Not a valid image.")
        self.jobs[job_id] = JobState(job_id=job_id, num_stages=num_stages, created_at=time.time())
        try:
            self.queue.put_nowait(job_id)
        except queue.Full:
            self.jobs.pop(job_id, None)
            shutil.rmtree(job_dir, ignore_errors=True)
            raise HTTPException(503, "Inference queue is full. Try again later.")
        return job_id

    def _cleanup(self) -> None:
        now = time.time()
        with self.lock:
            for job_id, job in list(self.jobs.items()):
                if job.status in ("succeeded", "failed") and now - job.created_at > JOB_TTL_S:
                    self.jobs.pop(job_id, None)
                    self.results.pop(job_id, None)
                    shutil.rmtree(self.jobs_dir / job_id, ignore_errors=True)


def create_app(engine=None, jobs_dir: Optional[Path] = None, api_key: Optional[str] = None,
               max_steps: Optional[int] = None) -> FastAPI:
    api_key = api_key or os.environ.get("INVERSE_PAINTING_API_KEY")
    if not api_key:
        raise RuntimeError("INVERSE_PAINTING_API_KEY must be set.")
    if engine is None:
        if os.environ.get("ENGINE", "real") == "fake":
            engine = FakeEngine()
        else:
            engine = InversePaintingEngine(Path(os.environ.get("INVERSE_PAINTING_REPO", "/workspace/inverse_painting")))
    svc = Service(
        engine,
        jobs_dir or Path(os.environ.get("JOBS_DIR", "/workspace/jobs")),
        api_key,
        max_steps or int(os.environ.get("MAX_PAINT_STEPS", "50")),
    )
    svc.start()
    app = FastAPI(title="Inverse Painting service")
    app.add_middleware(RequestBodyLimitMiddleware, max_bytes=22 * 1024 * 1024)
    app.state.service = svc

    def auth(authorization: str = Header(default="")) -> None:
        token = authorization[7:] if authorization.startswith("Bearer ") else ""
        if not hmac.compare_digest(token, svc.api_key):
            raise HTTPException(401, "Invalid or missing API key.")

    def get_job(job_id: str) -> JobState:
        job = svc.jobs.get(job_id)
        if job is None:
            raise HTTPException(404, "Unknown job.")
        return job

    @app.get("/health")
    def health() -> dict:
        return {
            "status": "error" if svc.load_error else "ok",
            "engine": svc.engine.name,
            "ready": svc.ready.is_set(),
            "queued": svc.queue.qsize(),
        }

    @app.post("/jobs", status_code=202, dependencies=[Depends(auth)])
    async def submit(image: UploadFile = File(...), num_stages: int = Form(10)) -> dict:
        if svc.load_error:
            raise HTTPException(503, f"Model failed to load: {svc.load_error}")
        if not 1 <= num_stages <= 50:
            raise HTTPException(422, "num_stages must be between 1 and 50.")
        chunks = bytearray()
        while chunk := await image.read(min(64 * 1024, MAX_UPLOAD_BYTES + 1 - len(chunks))):
            chunks.extend(chunk)
            if len(chunks) > MAX_UPLOAD_BYTES:
                raise HTTPException(413, "Image too large (max 20 MB).")
        data = bytes(chunks)
        return {"job_id": svc.submit(data, num_stages)}

    @app.get("/jobs/{job_id}", dependencies=[Depends(auth)])
    def status(job_id: str) -> dict:
        job = get_job(job_id)
        return {"job_id": job.job_id, "status": job.status, "progress": round(job.progress, 3), "error": job.error}

    @app.get("/jobs/{job_id}/result", response_model=ResultOut, dependencies=[Depends(auth)])
    def result(job_id: str) -> ResultOut:
        job = get_job(job_id)
        if job.status != "succeeded":
            raise HTTPException(409, f"Job is {job.status}.")
        stages = [
            StageOut(index=i, image_b64=_b64(s.image_path), mask_b64=_b64(s.mask_path), prompt=s.prompt)
            for i, s in enumerate(svc.results[job_id])
        ]
        return ResultOut(job_id=job_id, stages=stages)

    return app


if __name__ == "__main__":  # pragma: no cover
    import uvicorn

    uvicorn.run(create_app(), host="0.0.0.0", port=int(os.environ.get("PORT", "8000")))
