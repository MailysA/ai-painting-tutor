import logging
import os

from fastapi import Depends, FastAPI

from backend.api import accounts, artwork, courses, favourites, feedback, gallery, opening, reviews, supplies
from backend.config import get_settings, refuse_unsafe_hosting
from backend.schemas.materials import DEFAULT_PIGMENT_IDS, Brush, Pigment
from backend.services import knowledge
from backend.security import RequestBodyLimitMiddleware, require_api_token

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")

if os.environ.get("K_SERVICE"):  # set by Google Cloud Run
    refuse_unsafe_hosting(get_settings())

app = FastAPI(title="AI Painting Tutor", version="0.1.0")
app.add_middleware(RequestBodyLimitMiddleware, max_bytes=22 * 1024 * 1024)
app.include_router(artwork.router)
app.include_router(courses.router)
app.include_router(accounts.router)
app.include_router(gallery.router)
app.include_router(supplies.router)
app.include_router(feedback.router)
app.include_router(reviews.router)
app.include_router(favourites.router)
app.include_router(opening.router)


@app.get("/health")
def health() -> dict:
    s = get_settings()
    return {"status": "ok", "app_mode": s.app_mode, "llm_provider": s.llm_provider, "inverse_painting_provider": s.inverse_painting_provider}


@app.get("/knowledge/pigments", response_model=list[Pigment], tags=["knowledge"], dependencies=[Depends(require_api_token)])
def list_pigments() -> list[Pigment]:
    pig = knowledge.pigments()
    # Default palette first, in the documented order, then optional paints.
    return [pig[i] for i in DEFAULT_PIGMENT_IDS] + [p for p in pig.values() if not p.default]


@app.get("/knowledge/brushes", response_model=list[Brush], tags=["knowledge"], dependencies=[Depends(require_api_token)])
def list_brushes() -> list[Brush]:
    return sorted(knowledge.brushes().values(), key=lambda b: b.priority_order)
