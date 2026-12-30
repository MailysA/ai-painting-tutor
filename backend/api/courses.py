from typing import Literal

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException
from fastapi.responses import FileResponse, Response
from pydantic import BaseModel

from backend.api.gallery import Language, preview
from backend.schemas.account import Account
from backend.schemas.course import Course, CourseStatus, CreateCourseRequest, Progress, Published, PublishRequest
from backend.services import gallery, markers, pdf_export, pictures, pipeline, progress_manager, quota, storage
from backend.security import current_account, owned_artwork, owned_course, readable_course, require_admin, require_api_token

router = APIRouter(prefix="/courses", tags=["courses"], dependencies=[Depends(require_api_token)])


def own_course(course_id: str, account: Account | None = Depends(current_account)) -> Course:
    """Path dependency: the course of the URL, only if it belongs to the caller."""
    return owned_course(course_id, account)


def open_course(course_id: str, account: Account | None = Depends(current_account)) -> Course:
    """Path dependency: the course of the URL, if it is the caller's or in the gallery."""
    return readable_course(course_id, account)


@router.post("", response_model=Course, status_code=202)
def create_course(req: CreateCourseRequest, background: BackgroundTasks,
                  account: Account | None = Depends(require_admin)) -> Course:
    """Starts course generation as a background job; poll GET /courses/{id} for status."""
    owned_artwork(req.artwork_id, account)
    course = Course(id=storage.new_course_id(), owner=account.id if account else None, artwork_id=req.artwork_id,
                    materials=pipeline.fit_canvas(req.artwork_id, req.materials),
                    reuse_pictures=req.reuse_pictures)
    try:
        quota.save_new_course(course, account)
    except quota.QuotaExceededError:
        raise HTTPException(429, "Too many tutorials were started today. Come back tomorrow.")
    background.add_task(pipeline.run_course, course.id)
    return course


@router.get("", response_model=list[Course])
def list_courses(lang: Language | None = None, account: Account | None = Depends(current_account)) -> list[Course]:
    """The caller's own courses, then the gallery tutorials they have started."""
    if account is None:
        return [gallery.in_language(c, lang) for c in storage.list_courses()]
    courses = storage.list_courses(owner=account.id)
    for course_id in progress_manager.started(account.id):
        try:
            courses.append(readable_course(course_id, account))
        except HTTPException:
            continue  # withdrawn from the gallery, or no longer in their plan
    return [gallery.in_language(c, lang) for c in courses]


@router.get("/quota", response_model=quota.Quota)
def get_quota(account: Account | None = Depends(require_admin)) -> quota.Quota:
    """Tutorials the administrators can still start today (null = no limit, local mode)."""
    return quota.status(account)


@router.get("/{course_id}", response_model=Course)
def get_course(lang: Language | None = None, course: Course = Depends(open_course)) -> Course:
    """lang: the reader's language, for the tutorials that were translated."""
    return gallery.in_language(course, lang)


@router.get("/{course_id}/markers", response_model=list[markers.Marker])
def get_markers(step: int, course: Course = Depends(open_course)) -> list[markers.Marker]:
    """Where to print the numbers of the colours on the picture of a step."""
    return markers.of_step(gallery.in_language(course, None), step)


class LanguageUpdate(BaseModel):
    language: Language


@router.post("/{course_id}/language", response_model=Course)
def set_language(update: LanguageUpdate, course: Course = Depends(own_course)) -> Course:
    """Rewrites an offline course in another language (illustrations and progress are kept)."""
    try:
        return gallery.in_language(pipeline.relocalize_course(course.id, update.language), update.language)
    except pipeline.NotRelocalizableError as exc:
        raise HTTPException(409, str(exc))


@router.post("/{course_id}/publication", response_model=Course)
def publish(req: PublishRequest, admin: Account | None = Depends(require_admin), course: Course = Depends(own_course)) -> Course:
    """Puts a finished tutorial in the gallery, or changes its card."""
    if course.status != CourseStatus.done:
        raise HTTPException(409, "The course is not ready yet.")
    if not course.drawn and (course.generated_by.get("reconstruction") != "inverse_painting" or course.generated_by.get("llm") == "offline"):
        raise HTTPException(409, "This tutorial was made without the painting model or the AI teacher. Generate it again before publishing.")
    if not course.drawn and pipeline.is_unfinished(course):
        raise HTTPException(409, "The pictures stop before the painting is finished: a part of the canvas stays bare.")
    try:  # learners must still see the pictures if this disk is lost
        pictures.save(f"artworks/{course.artwork_id}")
        pictures.save(f"courses/{course.id}/stages")
    except pictures.PictureStorageError:
        raise HTTPException(502, "The pictures could not be saved online. Try again in a moment.")
    source = storage.get_artwork(course.artwork_id).source
    if source is None and not req.rights_confirmed:
        raise HTTPException(422, "Confirm that you may publish this picture.")
    card = {"title": req.title.strip() or course.title, "free": req.free, "artist": req.artist.strip()}
    if source:
        card |= {"artist": source.artist, "date": source.date, "kind": source.kind, "credit": source.credit, "url": source.url}
    if course.published:
        card["at"] = course.published.at
    course.published = Published(**card)
    storage.save_course(course)
    return course


@router.delete("/{course_id}/publication", response_model=Course)
def withdraw(admin: Account | None = Depends(require_admin), course: Course = Depends(own_course)) -> Course:
    """Takes the tutorial out of the gallery. Learners' progress is kept, in case it comes back."""
    course.published = None
    storage.save_course(course)
    return course


@router.get("/{course_id}/original")
def get_original(small: bool = False, course: Course = Depends(open_course)) -> Response:
    """The painting to reproduce (small: a light copy for thumbnails)."""
    if small:
        return preview(storage.artwork_image_path(course.artwork_id))
    return FileResponse(storage.artwork_image_path(course.artwork_id), media_type="image/png")


@router.get("/{course_id}/export.pdf")
def export_pdf(lang: Language | None = None, course: Course = Depends(open_course)) -> Response:
    """Printable PDF: cover, one line per colour mix, one line per step."""
    if course.status != CourseStatus.done:
        raise HTTPException(409, "The course is not ready yet.")
    course = gallery.in_language(course, lang)
    name = "cours-de-peinture" if course.materials.language == "fr" else "painting-course"
    return Response(
        pdf_export.course_pdf(course),
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{name}-{course.id[:8]}.pdf"'},
    )


@router.get("/{course_id}/print.pdf")
def print_pdf(size: Literal["13x18", "a4", "30x40"], course: Course = Depends(open_course)) -> Response:
    """The finished painting alone, ready to print and frame."""
    return Response(pdf_export.print_pdf(storage.artwork_image_path(course.artwork_id), size), media_type="application/pdf")


@router.get("/{course_id}/tracing.pdf")
def tracing_pdf(lang: Language | None = None, course: Course = Depends(open_course)) -> Response:
    """The model to trace, on one sheet, at the real size of the canvas."""
    if not course.tracing:
        raise HTTPException(404, "This tutorial has no model to trace.")
    return Response(pdf_export.tracing_pdf(gallery.in_language(course, lang)), media_type="application/pdf")


@router.get("/{course_id}/files/{path:path}")
def get_course_file(path: str, course: Course = Depends(open_course),
                    account: Account | None = Depends(current_account)) -> FileResponse:
    try:
        file = storage.course_file(course.id, path)
    except storage.NotFoundError:
        raise HTTPException(404, "File not found.")
    if account is not None and course.owner != account.id and file.suffix != ".png":
        raise HTTPException(404, "File not found.")  # learners get the pictures, not the owner's records
    return FileResponse(file)


class ProgressUpdate(BaseModel):
    current_step: int
    completed_steps: list[int] = []


@router.get("/{course_id}/progress", response_model=Progress)
def get_progress(course: Course = Depends(open_course), account: Account | None = Depends(current_account)) -> Progress:
    return progress_manager.get_progress(course.id, account)


@router.put("/{course_id}/progress", response_model=Progress)
def put_progress(update: ProgressUpdate, course: Course = Depends(open_course),
                 account: Account | None = Depends(current_account)) -> Progress:
    try:
        return progress_manager.update_progress(course.id, update.current_step, update.completed_steps, account)
    except ValueError as exc:
        raise HTTPException(422, str(exc))


@router.delete("/{course_id}/progress", status_code=204)
def delete_progress(course: Course = Depends(open_course), account: Account | None = Depends(current_account)) -> None:
    """Takes the tutorial out of the painter's own list. The tutorial itself is untouched."""
    progress_manager.stop(course.id, account)
