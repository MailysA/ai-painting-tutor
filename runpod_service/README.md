# Inverse Painting service (runs on a RunPod GPU Pod)

A small HTTP job API around the official
[inverse_painting](https://github.com/ArmastusChen/inverse_painting) model. The local app talks to
it through `backend/services/inverse_painting.py`.

- `engine.py`: loads every model once, then runs the same loop as the official `demo.py`
  (same hyper-parameters and stopping rules). It also saves each step's **region mask** and the
  model's **text label** for that region (e.g. "sky"). `demo.py` only draws these onto a
  preview image. `FakeEngine` is a GPU-free stand-in for tests.
- `server.py`: a FastAPI app with one GPU worker thread and a FIFO queue. It loads the models in
  the background at startup and returns `num_stages` evenly spaced steps, always including the
  last one.
- `setup.sh`: one-time setup that can be safely re-run. It installs into the network volume
  (`/workspace`): the repo, a Python 3.10 venv with torch 2.1.2 + CUDA 11.8, LLaVA, xformers
  and about 35 GB of checkpoints from Hugging Face (`boweiche/inverse_painting`). The
  training-only annotator is skipped.
- `start.sh`: starts the server on port 8000.

## API

| Method | Path | Notes |
|---|---|---|
| GET | `/health` | public: `status`, `engine`, `ready` (models loaded), `error`, `queued` |
| POST | `/jobs` | multipart `image`, `num_stages` (1–50) → `202 {"job_id"}` |
| GET | `/jobs/{id}` | `status` queued/running/succeeded/failed, `progress`, `error` |
| GET | `/jobs/{id}/result` | `stages: [{index, image_b64, mask_b64, prompt}]` (409 until done) |

Every call except `/health` needs `Authorization: Bearer $INVERSE_PAINTING_API_KEY`. This is a
secret you generate yourself. It is **not** your RunPod account key, which must never leave your
machine. Generate one with:

```bash
python3 -c "import secrets; print(secrets.token_urlsafe(32))"
```

Inputs are resized so their shortest side is 512 px with both sides multiples of 16, which the official `pad_to_16` leaves unchanged (otherwise its crop zooms in at every step). Jobs are deleted 24 h after they
finish.

## Deployment plan (each billable step needs an explicit go)

1. Create a 60 GB network volume in the data center of the chosen GPU.
2. Create a Pod: RTX A6000 48 GB (the authors used an A40 48 GB), image with CUDA 11.8 / Python
   3.10, volume at `/workspace`, port 8000 exposed over HTTP, `INVERSE_PAINTING_API_KEY` set as an
   env var. Avoid Blackwell GPUs: CUDA 11.8 builds don't support them.
3. Copy this folder to `/workspace/service`, then run
   `bash /workspace/service/setup.sh > /workspace/setup.log 2>&1 &`.
   Expect roughly 30–60 min, mostly the 35 GB download.
4. `nohup bash /workspace/service/start.sh > /workspace/service.log 2>&1 &`, then wait for
   `/health` to report `ready: true`.
5. Locally, in `.env`: `INVERSE_PAINTING_PROVIDER=runpod`,
   `INVERSE_PAINTING_URL=https://<pod-id>-8000.proxy.runpod.net`, and the same
   `INVERSE_PAINTING_API_KEY`.
6. **Stop the Pod when you're not using it.** The volume keeps everything, and only its storage
   is billed while the Pod is stopped.

## Modal instead of a Pod

`modal_app.py` serves the same API on [Modal](https://modal.com), with an A100 40 GB billed per second and stopped
when idle. The commands are at the top of the file. Locally, in `.env`: `INVERSE_PAINTING_PROVIDER=runpod` (same
HTTP contract), `INVERSE_PAINTING_URL=<URL printed by modal deploy>`, `INVERSE_PAINTING_REQUEST_TIMEOUT_S=140`.
Set a spending limit in the Modal workspace settings first. Checked on a real A100 on 2026-12-28: the model loads in about 85 s; a full tutorial (landscape, 11 steps) took 187 s, start included.

## Local test (no GPU)

```bash
.venv/bin/python -m pytest tests/test_runpod_service.py -q
```

## Open questions to check on the first real run

- Speed: each model step runs LLaVA plus 25 diffusion steps, and there are up to 50 steps per
  image. A painting probably takes several minutes. If so, raise
  `INVERSE_PAINTING_JOB_TIMEOUT_S` locally (default 900 s), or lower `MAX_PAINT_STEPS` on the Pod.
- Peak VRAM on a 48 GB card.
- LLaVA may download its CLIP vision tower from Hugging Face on first load. `HF_HOME` is on the
  volume, so this happens only once.
