from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from fastapi.responses import FileResponse
from PIL import Image, UnidentifiedImageError

from backend.schemas.account import Account
from backend.schemas.artwork import ArtworkAnalysis, ArtworkRecord
from backend.schemas.materials import Materials
from backend.services import pipeline, storage
from backend.services.llm import LLMError
from backend.security import current_account, owned_artwork, require_admin, require_api_token

router = APIRouter(prefix="/artworks", tags=["artworks"], dependencies=[Depends(require_api_token)])

MAX_UPLOAD_BYTES = 20 * 1024 * 1024
ALLOWED_TYPES = {"image/png", "image/jpeg", "image/webp"}


def own_artwork(artwork_id: str, account: Account | None = Depends(current_account)) -> ArtworkRecord:
    """Path dependency: the artwork of the URL, only if it belongs to the caller."""
    return owned_artwork(artwork_id, account)


@router.post("", response_model=ArtworkRecord, status_code=201)
async def upload_artwork(file: UploadFile = File(...), account: Account | None = Depends(require_admin)) -> ArtworkRecord:
    if file.content_type not in ALLOWED_TYPES:
        raise HTTPException(415, "Please upload a PNG, JPEG or WebP image.")
    chunks = bytearray()
    while chunk := await file.read(min(64 * 1024, MAX_UPLOAD_BYTES + 1 - len(chunks))):
        chunks.extend(chunk)
        if len(chunks) > MAX_UPLOAD_BYTES:
            raise HTTPException(413, "Image is too large (max 20 MB).")
    try:
        return storage.save_artwork(file.filename or "artwork", bytes(chunks), owner=account.id if account else None)
    except storage.ImageTooLargeError:
        raise HTTPException(413, "Image dimensions exceed the 40 megapixel limit.")
    except (UnidentifiedImageError, Image.DecompressionBombError, OSError):
        raise HTTPException(400, "This file does not look like a valid image.")


@router.get("/{artwork_id}", response_model=ArtworkRecord)
def get_artwork(artwork: ArtworkRecord = Depends(own_artwork)) -> ArtworkRecord:
    return artwork


@router.get("/{artwork_id}/image")
def get_artwork_image(artwork: ArtworkRecord = Depends(own_artwork)) -> FileResponse:
    try:
        return FileResponse(storage.artwork_image_path(artwork.id), media_type="image/png")
    except storage.NotFoundError:
        raise HTTPException(404, "Artwork not found.")


@router.post("/{artwork_id}/analysis", response_model=ArtworkAnalysis)
def analyze_artwork(materials: Materials | None = None, artwork: ArtworkRecord = Depends(own_artwork)) -> ArtworkAnalysis:
    """Analyse (or return the cached analysis of) an artwork."""
    try:
        return pipeline.get_or_create_analysis(artwork.id, materials or Materials())
    except storage.NotFoundError:
        raise HTTPException(404, "Artwork not found.")
    except LLMError as exc:
        raise HTTPException(502, f"The analysis service failed: {exc}")
