from typing import Literal

from fastapi import APIRouter, Depends

from backend.schemas.account import Account
from backend.security import require_admin, require_api_token
from backend.services import supplies

router = APIRouter(tags=["supplies"], dependencies=[Depends(require_api_token)])


@router.get("/supplies", response_model=list[supplies.Supply])
def list_supplies(lang: Literal["en", "fr"] = "fr", admin: Account | None = Depends(require_admin)) -> list[supplies.Supply]:
    """The material and its shopping links. Administrators only, until the links are shown to learners."""
    return supplies.supplies(lang)


@router.put("/supplies", response_model=list[supplies.Supply])
def save_supplies(links: supplies.Links, lang: Literal["en", "fr"] = "fr", admin: Account | None = Depends(require_admin)) -> list[supplies.Supply]:
    supplies.save(links)
    return supplies.supplies(lang)
