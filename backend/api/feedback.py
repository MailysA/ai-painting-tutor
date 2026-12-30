from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from backend.api.courses import open_course
from backend.api.gallery import Language
from backend.schemas.account import Account
from backend.schemas.course import Course
from backend.security import current_account, require_admin, require_api_token
from backend.services import feedback, storage

router = APIRouter(tags=["feedback"], dependencies=[Depends(require_api_token)])


class Handled(BaseModel):
    handled: bool


@router.post("/courses/{course_id}/feedback", status_code=204)
def leave_remark(new: feedback.NewRemark, course: Course = Depends(open_course), account: Account | None = Depends(current_account)) -> None:
    """A learner's remark on a step of a landscape they can open."""
    try:
        feedback.add(new, course, account)
    except feedback.NotOpenToRemarksError:
        raise HTTPException(409, "This collection does not take remarks.")
    except feedback.TooManyRemarksError:
        raise HTTPException(429, "Too many remarks are waiting for an answer.")
    except ValueError as exc:
        raise HTTPException(422, str(exc))


@router.get("/feedback", response_model=list[feedback.ShownRemark])
def list_remarks(lang: Language = "fr", admin: Account | None = Depends(require_admin)) -> list[feedback.ShownRemark]:
    return feedback.everything(lang)


@router.put("/feedback/{remark_id}", response_model=feedback.Remark)
def handle_remark(remark_id: str, change: Handled, admin: Account | None = Depends(require_admin)) -> feedback.Remark:
    try:
        return feedback.set_handled(remark_id, change.handled)
    except storage.NotFoundError:
        raise HTTPException(404, "Remark not found")


@router.delete("/feedback/{remark_id}", status_code=204)
def delete_remark(remark_id: str, admin: Account | None = Depends(require_admin)) -> None:
    try:
        feedback.delete(remark_id)
    except storage.NotFoundError:
        raise HTTPException(404, "Remark not found")
