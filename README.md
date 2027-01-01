# AI Painting Tutor

Upload a painting, tell us your level, paints and brushes, and get an illustrated,
step-by-step **acrylic** lesson to reproduce it on a real canvas, with colour mixes based on the
paints you actually own.

See [CLAUDE.md](CLAUDE.md) for product scope and decisions.

## Links: reopen the project

| Service | Used for | Link |
|---|---|---|
| App on this computer | Learner and admin screens (once started, see below) | [localhost:8501](http://localhost:8501) · [landing page](http://localhost:8501/?vitrine=1) · [API docs](http://localhost:8000/docs) |
| GitHub | Code, tests, security checks | [Repository](https://github.com/MailysA/ai-painting-tutor) · [Pull requests](https://github.com/MailysA/ai-painting-tutor/pulls) · [Actions](https://github.com/MailysA/ai-painting-tutor/actions) · [Docker images](https://github.com/MailysA/ai-painting-tutor/pkgs/container/ai-painting-tutor) |
| Modal | Runs Inverse Painting on a GPU (in use) | [App](https://modal.com/apps/mailysa/main/deployed/inverse-painting) · [Usage and spending limit](https://modal.com/settings/mailysa/usage) |
| Supabase | Database (in use) and pictures (private bucket) | [Project](https://supabase.com/dashboard/project/mfnjzxftgzqwdowvqfiu) |
| Google Cloud | Google sign-in, and the site once online | [OAuth clients](https://console.cloud.google.com/auth/clients) · [Cloud Run](https://console.cloud.google.com/run) · [Billing](https://console.cloud.google.com/billing) |
| OpenAI | Writes the tutorials (`LLM_PROVIDER=openai`) | [Usage](https://platform.openai.com/usage) · [API keys](https://platform.openai.com/api-keys) |
| Claude | Alternative to OpenAI | [Console](https://platform.claude.com/) |

Start the app with the gallery and Google sign-in (already installed), in two terminals:

```bash
APP_MODE=public DATA_DIR=data/public .venv/bin/uvicorn backend.main:app --port 8000
.venv/bin/streamlit run frontend/app.py
```

Keys and passwords are never written here: they are in `.env` and `.streamlit/secrets.toml`, which Git ignores.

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
backend/api/                   artworks (upload, analysis) · courses (job, files, progress) · gallery and bank
backend/schemas/               Pydantic models (materials, artwork analysis, course)
backend/services/
  color_engine.py              deterministic acrylic mixing engine (core business logic)
  mix_model.py                 estimated colour of a paint mix, and best proportions
  vision_analyzer.py           measured colours + LLM analysis (or offline mock)
  inverse_painting.py          RunPod HTTP client + local mock provider
  course_generator.py          LLM or template course, with enforced business rules
  pipeline.py                  analysis → reconstruction → mixes → steps (background job)
  llm.py                       interchangeable Claude / OpenAI JSON layer
  storage.py, store.py         records in JSON files or PostgreSQL, pictures in data/
  pictures.py                  optional copy of the pictures in Supabase Storage
  progress_manager.py          progress of each learner
runpod_service/                inference service deployed on the RunPod GPU Pod
knowledge/                     pigments, mixing recipes, brushes, techniques (editable JSON)
prompts/                       analysis and course prompts
```

### Key decisions

- **Colours are measured, not guessed.** Dominant colours come from quantizing the image's pixels.
  The LLM only names and locates them; any HEX it invents is discarded.
- **The LLM never writes pigment recipes.** `color_engine` classifies each target colour into a
  family and compares the documented paint associations of `knowledge/mixing_recipes.json` that the
  user can make. `mix_model.py` estimates the parts closest to the target (Kubelka-Munk: each paint
  absorbs and scatters light), with at most two more paints; the simplest close mix wins.
- **Mix confidence is an estimate, not a measurement.** It comes from the difference left between the
  target and the modelled mix. The model rests on two typical looks per paint (`masstone_hex`, pure,
  and `tint_hex`, 1 part in 10 of white) in `knowledge/acrylic_pigments.json`: edit them after
  painting real swatches to tune the engine to your tubes. The slight cast of darks and greys is
  below the model's precision and is added by rule. Colours out of reach name the tube that would
  help, and every recipe recommends a test swatch.
- **Each step is written from its own picture.** `stage_plan` compares every reconstructed stage
  with the previous one (the first with the model's grey starting canvas) and measures what changed:
  where on the canvas, how much of it, and in which colours. The course then has a composition step
  (a light sketch traced from the reference) followed by one step per picture that visibly changes
  something, with its area given in centimetres on the user's canvas. New colours seen in a picture
  get a recipe from the colour engine. With an AI provider, the LLM gets these measurements and must
  write exactly one step per picture. Steps record the picture they describe (`stage_position`), so
  text and image always match, and the pictures never go backwards.
- **The number of steps follows the painting**, from 8 to 15 (`difficulty.step_count`): its details, its colours
  and the AI's judgement. The model paints up to 50 pictures or more; stray marks are cleaned, pictures that go
  backwards are left out, and `stage_plan.choose_pictures` joins those that change the canvas least. A step made of
  several pictures shows 2 or 3 of them ("Bit by bit"). The AI writes the text from a sheet of all these pictures.
  Every picture stays in `stages/all/`: writing the tutorial again needs no GPU.
- **The canvas size is not asked.** Its long side is fixed at 40 cm and the short side follows the
  painting's proportions (a 3:4 portrait gives 30 × 40 cm). The canvas always has the painting's shape,
  so positions in cm never stretch the drawing. The first step names the canvas to use and gives the
  thirds in cm.
- **Business rules are enforced after the LLM.** Recommended brushes are always ones the user
  owns, colour keys are validated, and the course must have 8–15 steps, or one step per picture
  when pictures are measured (one retry, then the offline course is used).
- **Acrylic only.** The analysis treats every reference as an acrylic painting and describes it in
  acrylic terms. It does not try to identify the original material.
- **Difficulty out of 5.** 1–2 beginner, 3 intermediate, 4–5 experienced (`services/difficulty.py`). It drives the
  number of steps and the wording; no level is shown to learners.
  Two measures from the pixels give a score that also works offline: how much of the image is edges
  (detail) and how many colour families cover it (mixes). With an AI provider, the model's own 1–5
  judgement (figures, perspective, reflections…) counts for 60 % and its reasons are shown.
- **Generation starts at upload** (local mode and administrators). The upload form shows the preselected materials (editable in one fold);
  adding an image creates the artwork and the course at once. Changing the paints later generates a new
  course; the analysis of the picture is reused.
- **The wait teaches something.** While the picture is studied, the learner's own painting builds up in
  thick 3D acrylic (`frontend/paint_loader.html`). Mixes are computed next, before the slower pictures,
  so the wait then shows each future colour splashing and being stirred, plus a few techniques
  (`frontend/paint_mixes.html`). Plain WebGL, no library, still images with reduced motion. The backend
  reports its progress in `Course.phase`.
- **Little text on screen.** The audience is self-taught: details (analysis, drying, mistakes, colour
  adjustments) are folded, and prompts ask for short sentences.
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
  A painting takes about 2 min, at 18 model steps and about 23 GB of VRAM. The reference is resized so its
  shortest side is 512 px (the model's native size), with both sides multiples of 16. Earlier versions set the
  height to 512, which on portrait paintings made the model's own resize crop the picture a little more at
  every step (a zoom that looked like the painting was going backwards). The service now checks the size
  before running.
- **Merged stages.** When the app asks for fewer stages than the model produces, each returned stage
  carries the labels and masks of every model step since the previous one (for example "Water, Grass"),
  so nothing painted in between is lost.

To switch the app to the real model: set `INVERSE_PAINTING_PROVIDER=runpod`,
`INVERSE_PAINTING_URL` and `INVERSE_PAINTING_API_KEY` in `.env`. The key is a secret you generate
yourself, not your RunPod account key.

The backend API requires `API_ACCESS_TOKEN`; the Streamlit frontend reads it from the environment
or local `.env` file and sends it as a bearer token. Use HTTPS for a remotely hosted backend.

## Going online (Google Cloud Run)

[docs/mise-en-ligne.md](docs/mise-en-ligne.md) (in French) is the step-by-step guide. `deploy/cloud_run.py` shows the plan, and deploys with
`--go`. One container runs both parts: only the Streamlit site is reachable, the API stays inside (`deploy/start.sh`). On Cloud Run the app
refuses to start unless `APP_MODE=public`, `ALLOWED_EMAILS` (the invited addresses, or `*` for everyone), the database and the picture
storage are set. The site has no administrator and no AI key: tutorials are made on your computer and appear once published.

**Guard**: online, `streamlit run frontend/server.py` starts `app.py` behind a small guard: security headers, files accepted only from people who
are signed in, a limit of tabs per address, a pause for pages left open (`pause.js`), and closing until the 1st past `MONTHLY_HOURS_LIMIT` hours in the month
(`backend/services/opening.py`). It reads internal names of Streamlit; `tests/test_server.py` fails if an update renames them.

**Backup**: `python -m scripts.backup` copies the database and the new pictures to `data/backup/`. Restoring is explained in the script.

## Accounts, gallery and administrators

- `APP_MODE=local` (default): no account, no limit. Everything stays on your computer. To preview the
  public landing page, open `http://localhost:8501/?vitrine=1`.
- `APP_MODE=public`: **set it before opening the app to visitors.** They sign in with Google and choose a
  tutorial in the gallery. They cannot upload or generate anything.

**Administrators** are the Google addresses listed in `ADMIN_EMAILS`. Only they create tutorials (from the
bank of paintings or their own picture), check them and publish them. A draft is visible only to the person
who made it (the API answers 404 to others). A tutorial made with preview pictures cannot be published.
Writing the same painting for another level reuses its pictures: no GPU time.

**Bank of paintings**: `python -m scripts.met_bank` downloads the public-domain landscapes listed in
`knowledge/landscape_bank.json` from the Metropolitan Museum of Art into `data/bank/` (free, no key).

**Learners** have their own progress (`data/progress/<account>/`) and their own tubes: the mixes of every
tutorial are recomputed for them by the colour engine, without AI.

**Sign-in.** Streamlit handles it (`st.login`, OpenID Connect): the app never sees a password, and the
session is a signed cookie that lasts 30 days. Copy `.streamlit/secrets.toml.example` to
`.streamlit/secrets.toml` and fill it in. The API trusts the frontend (`API_ACCESS_TOKEN` plus the
`X-Account-Id` header), so its port must stay private.

**Plans** are in `knowledge/plans.json`: price, and whether they open the whole gallery or only the tutorials
published as free. Payment is not implemented: plans with `"available": false` are not shown on the site. To give
someone a plan by hand, change `plan` in `data/accounts/<id>.json`.

**Database (Supabase, optional).** Without `DATABASE_URL`, records are JSON files in `DATA_DIR`. With it, accounts,
tutorials, progress and the daily count go to PostgreSQL, in a private schema that Supabase's web API does not
serve; the table is created at the first start. In Supabase, click *Connect*,
copy the *Session pooler* address into `.env` and put your database password in it. Then copy the existing records:
`APP_MODE=public DATA_DIR=data/public python -m scripts.to_database` (preview), then again with `--write`.
Run the tests on a throwaway PostgreSQL with `TEST_DATABASE_URL=… pytest` (its table is emptied).

With `DATABASE_URL` set, local mode reads the database too: put `DATABASE_URL=` before the command to see the files again.

**Pictures (Supabase Storage, optional).** With `SUPABASE_URL` and `SUPABASE_SECRET_KEY` (Project Settings > API Keys),
pictures are also copied to a private bucket, and downloaded again when the disk does not have them. Visitors never reach
the bucket: the API checks who asks. Send the existing pictures with
`APP_MODE=public DATA_DIR=data/public python -m scripts.to_storage` (preview), then again with `--write`.

**Limit**: `GLOBAL_DAILY_COURSE_LIMIT` (20) caps the tutorials all administrators start per day; failed ones are
given back. Without a database, run a single API process: the count uses a local lock.

**Deleting an account** erases its progress and, for an administrator, their drafts and pictures. Published
tutorials must be withdrawn first.

**Reading a step.** `backend/services/doses.py` turns proportions into amounts a painter can judge (a pea, a hazelnut), says whether
a colour comes back in later steps, and gives each colour a stable number. The number appears on the picture, on the mix and in the
text. Its place is found automatically on drawn tutorials (`backend/services/markers.py`) and set by hand in
`knowledge/colour_places.json` for museum paintings: add an entry when you publish a new one. All this is computed on reading, never stored.

**Looking is not starting.** “Voir les étapes” opens a preview (`GET /catalogue/{id}/preview`: pictures and titles, no instructions), also for
visitors. A painting counts as started only after “Commencer ce tableau” or a ticked step. A visitor who signs in from a preview finds it again
(a 30-minute cookie).

**Favourites.** A heart on every painting, published or coming; administrators see the count on “Tableaux préférés”. A painting keeps its key when
its tutorial is published (`gallery.painting_key`): do not change the slug of a drawn painting.

**Remarks, reviews and photos.** Learners write a remark from a step, and rate the tutorial once every step is ticked, with a photo of their
painting if they wish (“Mes œuvres”). Everything stays in their account and is erased with it. Administrators read it on “Remarques et avis”. A
review, and separately its photo, reaches the landing page only if its author agreed and an administrator chose it; only the first name is shown.
For an email at each new message, fill in `SMTP_USER` and `SMTP_PASSWORD` in `.env` (Gmail: an “app password”, not the usual one), then deploy
again: the site keeps the password in Secret Manager. Without them, messages are still saved.

**Photos sent by learners** (`backend/services/photos.py`): JPEG, PNG or WebP, 12 MB at most, 10 per painting. The file received is never kept: a
new JPEG is made from its pixels, without the hidden data (place, date, phone), under a random name in the folder of the account, in the private bucket.

**Printing.** `GET /courses/{id}/print.pdf?size=13x18|a4|30x40` gives the finished picture alone, never cropped.

**Landing page tutorials**: the page plays two real tutorials, step by step: an easy painting and an old master. Export one with
`python -m scripts.make_showcase easy|master <course id> --title "…" --credit "…"`; it writes `frontend/static/showcase/`, which is
public: only use a painting you have the right to publish. The English texts come from the tutorial's translation;
add them by hand in `demo.json` when it has none.

**The Great Wave** (`designs/mini-tableaux/vague.py`, `vague_tutoriel.py`): a simplified drawing after Hokusai's print (public
domain, Met 45434), on a landscape 20 × 15 cm canvas. It has its own section, “Little classics”. The print itself is not in the bank: the painting model gave no usable steps for it.
Three more follow it (`estampes.py`, `estampes_tutoriels.py`): a bird and a cherry tree, and cranes, both freely drawn after
Hokusai, and a bunch of poppies, which is an original composition and does not carry the painter's name.

**Landing page collections**: `python -m scripts.mini_courses`, then `python -m scripts.make_collections`, write the 36
pictures of `frontend/static/collections/`. A collection is marked “Coming soon” until its tutorials are in the gallery.

**Publishing the drawn tutorials**: `python -m scripts.publish_drawn` shows what would be sent, `--write` sends it to the real
gallery. Put the site online first when a new version is needed to read them.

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

## Evaluating courses

[docs/evaluation.md](docs/evaluation.md) explains how to compare variants (LLM × reconstruction model) by the
number of human corrections their courses need. It uses five criteria: colours, shapes and composition,
techniques, step decomposition and pedagogy. `python -m scripts.evaluate auto` runs automatic checks and writes
review sheets to `eval/`; `python -m scripts.evaluate bilan` ranks the variants. Each course records the variant
that produced it in `generated_by`.

## Known limitations

- Mixing recipes are approximate. Brands differ, so always test on a scrap first.
- Mock mode produces generic lessons (it does not know what the painting depicts).
- Offline courses follow the language switch (`POST /courses/{id}/language` rewrites the text and keeps
  illustrations and progress). A tutorial written by an AI provider is written once, in one language. Its translation
  is stored with it and shown when the reader changes language: `python -m scripts.translations export FOLDER` lists the
  texts of the published tutorials, `import FOLDER en` checks the translated files, `--write` stores them (no AI cost).
- The analysis is cached per artwork. Changing the level later reuses it.
- Step illustrations come from reconstructed stages (plus the traced sketch). No image generation is used yet.
- Courses generated before the picture-driven steps keep their old, generic steps; create them again.
- Without Supabase Storage, pictures are only on the local disk (`data/`). The bank of paintings always is.

## Citation

The pictures of the steps are made with [Inverse Painting](https://inversepainting.github.io/)
([code](https://github.com/ArmastusChen/inverse_painting)). Its authors ask to be cited this way:

```bibtex
@inproceedings{chen2024inverse,
  title={Inverse Painting: Reconstructing The Painting Process},
  author={Chen, Bowei and Wang, Yifan and Curless, Brian and Kemelmacher-Shlizerman, Ira and Seitz, Steven M},
  booktitle={SIGGRAPH Asia 2024 Conference Papers},
  year={2024}
}
```
