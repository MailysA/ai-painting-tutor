from pathlib import Path

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from fastapi.responses import FileResponse
from pydantic import BaseModel

from backend.api.courses import open_course
from backend.api.gallery import Language
from backend.schemas.account import Account
from backend.schemas.course import Course
from backend.security import current_account, require_admin, require_api_token
from backend.services import photos, pictures, reviews, storage

router = APIRouter(tags=["reviews"], dependencies=[Depends(require_api_token)])


class Choice(BaseModel):
    shown: bool


@router.get("/courses/{course_id}/review", response_model=reviews.Review | None)
def my_review(course: Course = Depends(open_course), account: Account | None = Depends(current_account)) -> reviews.Review | None:
    return reviews.mine(course.id, account)


@router.put("/courses/{course_id}/review", response_model=reviews.Review)
def leave_review(new: reviews.NewReview, course: Course = Depends(open_course), account: Account | None = Depends(current_account)) -> reviews.Review:
    try:
        return reviews.leave(new, course, account)
    except reviews.NotFinishedError:
        raise HTTPException(409, "Finish every step of the painting first.")


def _send(photo: Path | None) -> FileResponse:
    if photo is None:
        raise HTTPException(404, "No photo.")
    return FileResponse(photo, media_type="image/jpeg", headers={"X-Content-Type-Options": "nosniff", "Cache-Control": "private, no-store"})


@router.get("/courses/{course_id}/review/photo")
def my_photo(course: Course = Depends(open_course), account: Account | None = Depends(current_account)) -> FileResponse:
    return _send(reviews.photo_of(reviews.mine(course.id, account)))


@router.put("/courses/{course_id}/review/photo", response_model=reviews.Review)
def send_photo(file: UploadFile = File(...), course: Course = Depends(open_course), account: Account | None = Depends(current_account)) -> reviews.Review:
    """The painter's own painting. See services/photos.py for what is done with the file."""
    data = file.file.read(photos.MAX_BYTES + 1)
    if len(data) > photos.MAX_BYTES:
        raise HTTPException(413, "This photo is too large (12 MB at most).")
    try:
        return reviews.add_photo(data, course, account)
    except reviews.NoReviewError:
        raise HTTPException(409, "Leave your review first.")
    except reviews.TooManyPhotosError:
        raise HTTPException(429, "Too many photos were sent for this painting.")
    except photos.BadPhotoError:
        raise HTTPException(422, "This file is not a photo we can read (JPEG, PNG or WebP).")
    except pictures.PictureStorageError:
        raise HTTPException(502, "The photo could not be saved. Try again in a moment.")


@router.delete("/courses/{course_id}/review/photo", status_code=204)
def delete_photo(course: Course = Depends(open_course), account: Account | None = Depends(current_account)) -> None:
    reviews.remove_photo(course, account)


@router.get("/reviews/public/{review_id}/photo")
def public_photo(review_id: str) -> FileResponse:
    """Open to visitors, only while its author and the administrator both agree."""
    try:
        review = reviews.get(review_id)
    except storage.NotFoundError:
        raise HTTPException(404, "No photo.")
    return _send(reviews.photo_of(review) if review.photo_public and reviews.on_public_page(review) else None)


@router.get("/reviews/{review_id}/photo")
def photo_to_check(review_id: str, admin: Account | None = Depends(require_admin)) -> FileResponse:
    try:
        return _send(reviews.photo_of(reviews.get(review_id)))
    except storage.NotFoundError:
        raise HTTPException(404, "No photo.")


@router.get("/reviews/public", response_model=list[reviews.PublicReview])
def public_reviews(lang: Language | None = None) -> list[reviews.PublicReview]:
    """For the landing page: open to visitors who have not signed in."""
    return reviews.public(lang)


@router.get("/reviews", response_model=list[reviews.ShownReview])
def list_reviews(lang: Language = "fr", admin: Account | None = Depends(require_admin)) -> list[reviews.ShownReview]:
    return reviews.everything(lang)


@router.put("/reviews/{review_id}", response_model=reviews.Review)
def choose_review(review_id: str, choice: Choice, admin: Account | None = Depends(require_admin)) -> reviews.Review:
    try:
        return reviews.choose(review_id, choice.shown)
    except reviews.NotAllowedError:
        raise HTTPException(409, "Its author did not agree to have it on the public page.")
    except storage.NotFoundError:
        raise HTTPException(404, "Review not found")


@router.delete("/reviews/{review_id}", status_code=204)
def delete_review(review_id: str, admin: Account | None = Depends(require_admin)) -> None:
    try:
        reviews.delete(review_id)
    except storage.NotFoundError:
        raise HTTPException(404, "Review not found")
