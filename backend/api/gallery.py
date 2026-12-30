"""The gallery every visitor sees, and the bank of paintings administrators work from."""

import io
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import Response
from PIL import Image, ImageOps

from backend.schemas.account import Account
from backend.schemas.artwork import ArtworkRecord, ArtworkSource
from backend.security import optional_account, require_admin, require_api_token
from backend.services import bank, gallery, storage

router = APIRouter(dependencies=[Depends(require_api_token)])

Language = Literal["en", "fr"]  # of the reader


def preview(path) -> Response:
    """A light picture for the cards."""
    with Image.open(path) as img:
        small = ImageOps.contain(img.convert("RGB"), (900, 900))
    buf = io.BytesIO()
    small.save(buf, format="JPEG", quality=84)
    return Response(buf.getvalue(), media_type="image/jpeg")


@router.get("/catalogue", response_model=list[gallery.CatalogueEntry], tags=["gallery"])
def list_catalogue(lang: Language | None = None, account: Account | None = Depends(optional_account)) -> list[gallery.CatalogueEntry]:
    """Published tutorials. Open to visitors who have not signed in: these are the cards of the landing page."""
    return gallery.catalogue(account, lang)


@router.get("/catalogue/{course_id}/image", tags=["gallery"])
def catalogue_image(course_id: str) -> Response:
    for course in gallery.published():
        if course.id == course_id:
            return preview(storage.artwork_image_path(course.artwork_id))
    raise HTTPException(404, "Tutorial not found.")


@router.get("/catalogue/{course_id}/preview", response_model=gallery.Preview, tags=["gallery"])
def catalogue_preview(course_id: str, lang: Language | None = None) -> gallery.Preview:
    """The steps at a glance, before choosing. Open to visitors, like the catalogue."""
    for course in gallery.published():
        if course.id == course_id:
            return gallery.preview(course, lang)
    raise HTTPException(404, "Tutorial not found.")


@router.get("/bank", response_model=list[ArtworkSource], tags=["bank"])
def list_bank(admin: Account | None = Depends(require_admin)) -> list[ArtworkSource]:
    return bank.paintings()


@router.get("/bank/{bank_id}/image", tags=["bank"])
def bank_image(bank_id: int, admin: Account | None = Depends(require_admin)) -> Response:
    try:
        return preview(bank.image_path(bank_id))
    except storage.NotFoundError:
        raise HTTPException(404, "Painting not found.")


@router.post("/bank/{bank_id}/artwork", response_model=ArtworkRecord, tags=["bank"])
def use_painting(bank_id: int, admin: Account | None = Depends(require_admin)) -> ArtworkRecord:
    try:
        return bank.to_artwork(bank_id, admin.id if admin else None)
    except storage.NotFoundError:
        raise HTTPException(404, "Painting not found.")
