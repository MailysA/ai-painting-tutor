from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from backend.api.gallery import Language
from backend.config import get_settings
from backend.schemas.account import Account, Plan, SignedInAccount, SignIn
from backend.security import current_account, require_api_token
from backend.services import accounts, feedback, knowledge
from backend.services import reviews as reviews_

router = APIRouter(tags=["accounts"], dependencies=[Depends(require_api_token)])


@router.get("/plans", response_model=list[Plan])
def list_plans() -> list[Plan]:
    return list(knowledge.plans().values())


def _signed_in(account: Account) -> SignedInAccount:
    return SignedInAccount(**account.model_dump(), is_admin=accounts.is_admin(account))


@router.post("/account", response_model=SignedInAccount)
def sign_in(who: SignIn) -> SignedInAccount:
    """Called by the frontend once the provider has confirmed who the visitor is."""
    if get_settings().app_mode == "local":
        raise HTTPException(409, "There are no accounts in local mode.")
    if not accounts.is_invited(who):  # nothing is recorded about them
        raise HTTPException(403, "This address is not invited.")
    return _signed_in(accounts.sign_in(who))


class Paints(BaseModel):
    pigment_ids: list[str]


@router.put("/account/paints", response_model=SignedInAccount)
def set_paints(paints: Paints, account: Account | None = Depends(current_account)) -> SignedInAccount:
    """The learner's own tubes: every mix of the gallery is then recomputed for them."""
    if account is None:
        raise HTTPException(409, "There are no accounts in local mode.")
    ids = list(dict.fromkeys(paints.pigment_ids))
    if not ids or set(ids) - set(knowledge.pigments()):
        raise HTTPException(422, "Choose at least one known paint.")
    return _signed_in(accounts.set_paints(account, ids))


class Written(BaseModel):
    remarks: list[feedback.MyRemark] = []
    reviews: list[reviews_.MyReview] = []


@router.get("/account/feedback", response_model=Written)
def my_feedback(lang: Language = "fr", account: Account | None = Depends(current_account)) -> Written:
    """The remarks and reviews this account has sent."""
    if account is None:
        return Written()
    return Written(remarks=feedback.of_account(account.id, lang), reviews=reviews_.of_account(account.id, lang))


@router.get("/account/works", response_model=list[reviews_.Work])
def my_works(lang: Language = "fr", account: Account | None = Depends(current_account)) -> list[reviews_.Work]:
    """The paintings this account has finished, with their photo."""
    return reviews_.works(account, lang)


@router.delete("/account", status_code=204)
def delete_account(account: Account | None = Depends(current_account)) -> None:
    """Erases the account, its tutorials and its pictures."""
    if account is None:
        raise HTTPException(409, "There are no accounts in local mode.")
    try:
        accounts.delete(account.id)
    except accounts.CourseRunningError:
        raise HTTPException(409, "A tutorial is being prepared. Try again when it is ready.")
    except accounts.TutorialsPublishedError:
        raise HTTPException(409, "Withdraw your tutorials from the gallery first.")
