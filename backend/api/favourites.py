from fastapi import APIRouter, Depends, HTTPException

from backend.schemas.account import Account
from backend.security import current_account, require_admin, require_api_token
from backend.services import favourites

router = APIRouter(prefix="/favourites", tags=["favourites"], dependencies=[Depends(require_api_token)])


@router.get("", response_model=list[str])
def my_favourites(account: Account | None = Depends(current_account)) -> list[str]:
    return favourites.of(account)


@router.get("/count", response_model=dict[str, int])
def count_favourites(admin: Account | None = Depends(require_admin)) -> dict[str, int]:
    """How many accounts like each painting."""
    return favourites.count()


def _mark(painting: str, liked: bool, account: Account | None) -> list[str]:
    try:
        return favourites.mark(painting, liked, account)
    except favourites.UnknownPaintingError:
        raise HTTPException(422, "This painting cannot be added.")


@router.put("/{painting}", response_model=list[str])
def add_favourite(painting: str, account: Account | None = Depends(current_account)) -> list[str]:
    return _mark(painting, True, account)


@router.delete("/{painting}", response_model=list[str])
def remove_favourite(painting: str, account: Account | None = Depends(current_account)) -> list[str]:
    return _mark(painting, False, account)
