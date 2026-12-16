# AI Painting Tutor

Upload a painting, tell us your level, paints, brushes and canvas size, and get an illustrated,
step-by-step **acrylic** lesson to reproduce it on a real canvas, with colour mixes based on the
paints you actually own.

See [CLAUDE.md](CLAUDE.md) for product scope and decisions.

## Quick start (no paid API key, no GPU)

```bash
python3.13 -m venv .venv
.venv/bin/pip install --require-hashes -r requirements-dev.lock
cp .env.example .env              # defaults: mock LLM + mock Inverse Painting
python3 -c 'import secrets; print("API_ACCESS_TOKEN=" + secrets.token_urlsafe(32))' >> .env

.venv/bin/uvicorn backend.main:app --reload --port 8000     # terminal 1
.venv/bin/streamlit run frontend/app.py                     # terminal 2 → http://localhost:8501
.venv/bin/python -m pytest -q                               # tests
```

In mock mode the whole journey works offline: colours are measured from the image, the course is
built from templates and the illustrations are simplified Pillow previews. To get real descriptions
and lessons written for the actual artwork, set `LLM_PROVIDER=claude` (or `openai`) and the matching
API key in `.env`. This calls a paid API.

## Architecture (modular monolith)

```
frontend/app.py                Streamlit UI (talks to the API only)
backend/main.py                FastAPI app + /knowledge endpoints
backend/api/                   artworks (upload, analysis) · courses (job, files, progress)
backend/schemas/               Pydantic models (materials, artwork analysis, course)
backend/services/
  color_engine.py              deterministic acrylic mixing engine (core business logic)
  vision_analyzer.py           measured colours + LLM analysis (or offline mock)
  inverse_painting.py          RunPod HTTP client + local mock provider
  course_generator.py          LLM or template course, with enforced business rules
  pipeline.py                  analysis → reconstruction → mixes → steps (background job)
  llm.py                       interchangeable Claude / OpenAI JSON layer
  storage.py, progress_manager.py   local JSON/PNG persistence in data/
runpod_service/                inference service deployed on the RunPod GPU Pod
knowledge/                     pigments, mixing recipes, brushes, techniques (editable JSON)
prompts/                       analysis and course prompts
```

### Key decisions

- **Colours are measured, not guessed.** Dominant colours come from quantizing the image's pixels.
  The LLM only names and locates them; any HEX it invents is discarded.
- **The LLM never writes pigment recipes.** `color_engine` classifies each target colour into a
  family and picks the first documented recipe in `knowledge/mixing_recipes.json` whose paints the
  user owns. It then adds white, a complementary paint, umber or black by explicit rules. HEX is used
  only to choose and adjust a recipe, never mixed numerically. Recipes carry a confidence level.
  Colours the palette cannot match are flagged with a suggested tube to add, and every recipe
  recommends a test swatch.
- **Business rules are enforced after the LLM.** Recommended brushes are always ones the user
  owns, colour keys are validated, and the course must have 8–12 steps (one retry, then the
  template course is used).
- **Courses are generated as background jobs.** `POST /courses` returns immediately, and the UI
  polls `GET /courses/{id}`.
- **Graceful degradation.** If the RunPod service is unreachable or not configured, the course
  still completes with preview illustrations and a visible message.
- **Reconstructions are never presented as the artist's real process.** A disclaimer is shown on
  every step.
- **French and English everywhere.** With an AI provider, the LLM writes in the chosen language.
  Offline, every text is assembled from localised sources: `knowledge/fr.json` holds French display
  texts (paints, brushes, techniques, recipe notes) keyed by the same stable ids, and
  `backend/services/texts.py` holds the sentences the colour engine and the template course build.
  The recipes themselves do not depend on the language.
- **Printable PDF.** `GET /courses/{id}/export.pdf` (button « Télécharger le PDF à imprimer » on the
  course page) produces an A4 landscape PDF in the course's language: a cover with the original painting
  and materials, one line per colour mix, then one line per step with its illustration, area,
  brush, mixes, instructions and a box to tick. It uses a Unicode system font (DejaVu in Docker,
  Arial Unicode on macOS) and falls back to a core PDF font otherwise.

## Inverse Painting on RunPod (Priority 2, validated on GPU)

- **Local client** (`RunPodInversePaintingClient`): auth, timeouts, retries with backoff, polling
  and result download. It also carries the model's per-stage **region masks** and **region labels**
  through to each course step (`stage_mask`, `stage_prompt`).
- **Service for the Pod** ([runpod_service/](runpod_service/README.md)): wraps the official
  `demo.py` loop in a job API, with setup and start scripts. It is tested locally with a fake
  engine, including a client↔server contract test.
- **Validated on 2026-12-16** on an NVIDIA A40 48 GB (image `runpod/pytorch:2.1.0-py3.10-cuda11.8.0-devel-ubuntu22.04`):
  setup takes about 22 min, including the 33 GB checkpoint download. After a restart, loading the models takes about 3 min.
  A painting takes about 2 min, at 18 model steps and about 23 GB of VRAM. Stages are 512 px high, the model's native resolution.

To switch the app to the real model: set `INVERSE_PAINTING_PROVIDER=runpod`,
`INVERSE_PAINTING_URL` and `INVERSE_PAINTING_API_KEY` in `.env`. The key is a secret you generate
yourself, not your RunPod account key.

The backend API requires `API_ACCESS_TOKEN`; the Streamlit frontend reads it from the environment
or local `.env` file and sends it as a bearer token. Use HTTPS for a remotely hosted backend.

## Dependency and image security

`requirements.lock` and `requirements-dev.lock` pin all Python packages and their artifact hashes.
The Docker image uses a pinned Python base image digest, applies current Debian security updates, and
runs as a non-root user. GitHub Actions runs tests and `pip-audit`, reports container CVEs, blocks
publishing images with fixable high or critical CVEs, and publishes only the scanned `main` image to
GHCR. Dependabot checks Python packages, the base image, and GitHub Actions weekly.

To refresh the Python locks after changing requirements, install `pip-tools` and run:

```bash
pip-compile --allow-unsafe --strip-extras --generate-hashes -o requirements.lock requirements.txt
pip-compile --allow-unsafe --strip-extras --generate-hashes -o requirements-dev.lock requirements-dev.txt
```

## Known limitations

- Mixing recipes are approximate. Brands differ, so always test on a scrap first.
- Mock mode produces generic lessons (it does not know what the painting depicts).
- Offline courses follow the language switch (`POST /courses/{id}/language` rewrites the text and keeps
  illustrations and progress). Courses written by an AI provider keep their language; create them again.
- The analysis is cached per artwork. Changing level or canvas later reuses it.
- Step illustrations are spread across reconstructed stages. No image generation is used yet.
- Persistence is local only (`data/`). Supabase is not integrated.
