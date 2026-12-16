"""Inverse Painting integration.

The real model runs ONLY on a remote RunPod GPU service. Locally we talk to it through
`RunPodInversePaintingClient` (async job API: submit -> poll -> fetch results).
`MockInversePaintingProvider` produces a fake, but visually plausible, progression with Pillow so
the rest of the app can be developed without any GPU.

Expected remote HTTP contract (to be implemented by the RunPod inference service):

    POST {base}/jobs                multipart: image=<file>, num_stages=<int>
         -> 202 {"job_id": "..."}
    GET  {base}/jobs/{job_id}
         -> 200 {"job_id": "...", "status": "queued|running|succeeded|failed",
                 "progress": 0.0-1.0, "error": null}
    GET  {base}/jobs/{job_id}/result
         -> 200 {"job_id": "...", "stages": [{"index": 0, "image_b64": "...", "mask_b64": null,
                                               "prompt": "sky"}]}

Every request carries `Authorization: Bearer <INVERSE_PAINTING_API_KEY>` (a secret chosen for this
service, not the RunPod account key). The server lives in runpod_service/.
"""

from __future__ import annotations

import base64
import logging
import time
from pathlib import Path
from typing import Literal, Protocol
from urllib.parse import urlparse

import httpx
from PIL import Image, ImageChops, ImageFilter
from pydantic import BaseModel, Field

from backend.config import Settings, get_settings

log = logging.getLogger(__name__)


# --------------------------------------------------------------------------- schemas


class JobSubmitResponse(BaseModel):
    job_id: str


class JobStatus(BaseModel):
    job_id: str
    status: Literal["queued", "running", "succeeded", "failed"]
    progress: float = Field(0.0, ge=0, le=1)
    error: str | None = None


class RemoteStage(BaseModel):
    index: int
    image_b64: str
    mask_b64: str | None = None
    prompt: str | None = None  # the model's own short instruction for this step, e.g. "sky"


class JobResult(BaseModel):
    job_id: str
    stages: list[RemoteStage]


class StageImage(BaseModel):
    index: int
    image_path: Path
    mask_path: Path | None = None
    prompt: str | None = None


class ReconstructionResult(BaseModel):
    source: Literal["inverse_painting", "mock_reconstruction"]
    stages: list[StageImage]


class InversePaintingError(RuntimeError):
    pass


class InversePaintingProvider(Protocol):
    def reconstruct(self, image_path: Path, out_dir: Path, num_stages: int) -> ReconstructionResult: ...


# --------------------------------------------------------------------------- RunPod client


class RunPodInversePaintingClient:
    def __init__(self, settings: Settings, http_client: httpx.Client | None = None, sleep=time.sleep):
        if not settings.inverse_painting_url or not settings.inverse_painting_api_key:
            raise InversePaintingError("INVERSE_PAINTING_URL and INVERSE_PAINTING_API_KEY must be set for the runpod provider.")
        parsed_url = urlparse(settings.inverse_painting_url)
        local_http_hosts = {"localhost", "127.0.0.1", "::1", "testserver"}
        if parsed_url.scheme != "https" and not (parsed_url.scheme == "http" and parsed_url.hostname in local_http_hosts):
            raise InversePaintingError("INVERSE_PAINTING_URL must use HTTPS except for local development hosts.")
        self.s = settings
        self.base = settings.inverse_painting_url.rstrip("/")
        self._sleep = sleep
        self.http = http_client or httpx.Client(
            timeout=settings.inverse_painting_request_timeout_s,
        )
        self.http.headers["Authorization"] = f"Bearer {settings.inverse_painting_api_key}"

    def _request(self, method: str, path: str, **kwargs) -> httpx.Response:
        """HTTP call with retries on network errors, 429 and 5xx (exponential backoff)."""
        last_exc: Exception | None = None
        for attempt in range(self.s.inverse_painting_max_retries + 1):
            try:
                resp = self.http.request(method, f"{self.base}{path}", **kwargs)
                if resp.status_code == 429 or resp.status_code >= 500:
                    raise httpx.HTTPStatusError(f"Server error {resp.status_code}", request=resp.request, response=resp)
                if resp.status_code in (401, 403):
                    raise InversePaintingError("Inverse Painting service rejected the API key.")
                resp.raise_for_status()
                return resp
            except (httpx.TransportError, httpx.HTTPStatusError) as exc:
                if isinstance(exc, httpx.HTTPStatusError) and exc.response.status_code < 500 and exc.response.status_code != 429:
                    raise InversePaintingError(f"Inverse Painting request failed: {exc.response.status_code} {exc.response.text[:200]}") from exc
                last_exc = exc
                if attempt < self.s.inverse_painting_max_retries:
                    delay = min(30.0, 2.0**attempt)
                    log.warning("Inverse Painting %s %s failed (%s), retry in %.0fs", method, path, exc, delay)
                    self._sleep(delay)
        raise InversePaintingError(f"Inverse Painting service unreachable: {last_exc}") from last_exc

    def submit(self, image_path: Path, num_stages: int) -> str:
        with image_path.open("rb") as f:
            resp = self._request(
                "POST", "/jobs",
                files={"image": (image_path.name, f.read(), "image/png")},
                data={"num_stages": str(num_stages)},
            )
        return JobSubmitResponse.model_validate(resp.json()).job_id

    def status(self, job_id: str) -> JobStatus:
        return JobStatus.model_validate(self._request("GET", f"/jobs/{job_id}").json())

    def result(self, job_id: str) -> JobResult:
        return JobResult.model_validate(self._request("GET", f"/jobs/{job_id}/result").json())

    def wait(self, job_id: str) -> JobStatus:
        deadline = time.monotonic() + self.s.inverse_painting_job_timeout_s
        while True:
            st = self.status(job_id)
            if st.status == "succeeded":
                return st
            if st.status == "failed":
                raise InversePaintingError(f"Inverse Painting job {job_id} failed: {st.error}")
            if time.monotonic() > deadline:
                raise InversePaintingError(f"Inverse Painting job {job_id} timed out.")
            self._sleep(self.s.inverse_painting_poll_interval_s)

    def reconstruct(self, image_path: Path, out_dir: Path, num_stages: int) -> ReconstructionResult:
        job_id = self.submit(image_path, num_stages)
        log.info("Inverse Painting job submitted: %s", job_id)
        self.wait(job_id)
        result = self.result(job_id)
        out_dir.mkdir(parents=True, exist_ok=True)
        stages = []
        for st in sorted(result.stages, key=lambda s: s.index):
            img_path = out_dir / f"stage_{st.index:02d}.png"
            img_path.write_bytes(base64.b64decode(st.image_b64))
            mask_path = None
            if st.mask_b64:
                mask_path = out_dir / f"mask_{st.index:02d}.png"
                mask_path.write_bytes(base64.b64decode(st.mask_b64))
            stages.append(StageImage(index=st.index, image_path=img_path, mask_path=mask_path, prompt=st.prompt))
        if not stages:
            raise InversePaintingError("Inverse Painting returned no stages.")
        return ReconstructionResult(source="inverse_painting", stages=stages)


# --------------------------------------------------------------------------- mock provider


class MockInversePaintingProvider:
    """Fake progression for development (NOT the real model): background first, then soft colour
    masses that get progressively sharper. Uses blur + reduced palettes (no pixel blocks)."""

    CANVAS = (244, 238, 225)
    MAX_SIDE = 1600

    def reconstruct(self, image_path: Path, out_dir: Path, num_stages: int) -> ReconstructionResult:
        out_dir.mkdir(parents=True, exist_ok=True)
        src = Image.open(image_path).convert("RGB")
        src.thumbnail((self.MAX_SIDE, self.MAX_SIDE), Image.Resampling.LANCZOS)
        w, h = src.size
        blank = Image.new("RGB", (w, h), self.CANVAS)
        max_blur = max(w, h) / 30
        stages: list[StageImage] = []
        prev = blank
        for i in range(num_stages):
            t = (i + 1) / num_stages
            if i == num_stages - 1:
                frame = src.copy()
            elif t <= 0.3:
                # Large soft colour masses revealed from the top (background) downward.
                masses = self._paint(src, blur=max_blur, colors=6)
                reveal = int(h * min(1.0, t / 0.3))
                mask = Image.new("L", (w, h), 0)
                mask.paste(255, (0, 0, w, reveal))
                mask = mask.filter(ImageFilter.GaussianBlur(max(1, h // 25)))
                frame = Image.composite(masses, blank, mask)
            else:
                detail = (t - 0.3) / 0.7  # 0..1
                frame = self._paint(src, blur=max_blur * (1 - detail) ** 1.6, colors=int(6 + detail * 42))
            img_path = out_dir / f"stage_{i:02d}.png"
            frame.save(img_path)
            mask_path = out_dir / f"mask_{i:02d}.png"
            diff = ImageChops.difference(frame, prev).convert("L").point(lambda v: 255 if v > 18 else 0)
            diff.save(mask_path)
            stages.append(StageImage(index=i, image_path=img_path, mask_path=mask_path))
            prev = frame
        return ReconstructionResult(source="mock_reconstruction", stages=stages)

    @staticmethod
    def _paint(img: Image.Image, blur: float, colors: int) -> Image.Image:
        """Soft, painterly simplification: blur, then a reduced palette, then soften the edges."""
        soft = img.filter(ImageFilter.GaussianBlur(blur)) if blur >= 0.5 else img
        flat = soft.quantize(colors=min(256, colors), method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE).convert("RGB")
        return flat.filter(ImageFilter.GaussianBlur(max(0.6, blur / 6)))


def get_inverse_painting_provider(settings: Settings | None = None) -> InversePaintingProvider:
    s = settings or get_settings()
    if s.inverse_painting_provider == "runpod":
        return RunPodInversePaintingClient(s)
    return MockInversePaintingProvider()
