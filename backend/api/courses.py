from typing import Literal

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException
from fastapi.responses import FileResponse, Response
from pydantic import BaseModel

from backend.schemas.course import Course, CourseStatus, CreateCourseRequest, Progress
from backend.services import pdf_export, pipeline, progress_manager, storage
from backend.security import require_api_token

router = APIRouter(prefix="/courses", tags=["courses"], dependencies=[Depends(require_api_token)])


@router.post("", response_model=Course, status_code=202)
def create_course(req: CreateCourseRequest, background: BackgroundTasks) -> Course:
    """Starts course generation as a background job; poll GET /courses/{id} for status."""
    try:
        storage.get_artwork(req.artwork_id)
    except storage.NotFoundError:
        raise HTTPException(404, "Artwork not found.")
    course = Course(id=storage.new_course_id(), artwork_id=req.artwork_id, materials=pipeline.fit_canvas(req.artwork_id, req.materials))
    storage.save_course(course)
    background.add_task(pipeline.run_course, course.id)
    return course


@router.get("", response_model=list[Course])
def list_courses() -> list[Course]:
    return storage.list_courses()


@router.get("/{course_id}", response_model=Course)
def get_course(course_id: str) -> Course:
    try:
        return storage.get_course(course_id)
    except storage.NotFoundError:
        raise HTTPException(404, "Course not found.")


class LanguageUpdate(BaseModel):
    language: Literal["en", "fr"]


@router.post("/{course_id}/language", response_model=Course)
def set_language(course_id: str, update: LanguageUpdate) -> Course:
    """Rewrites an offline course in another language (illustrations and progress are kept)."""
    try:
        return pipeline.relocalize_course(course_id, update.language)
    except storage.NotFoundError:
        raise HTTPException(404, "Course not found.")
    except pipeline.NotRelocalizableError as exc:
        raise HTTPException(409, str(exc))


@router.get("/{course_id}/export.pdf")
def export_pdf(course_id: str) -> Response:
    """Printable PDF: cover, one line per colour mix, one line per step."""
    try:
        course = storage.get_course(course_id)
    except storage.NotFoundError:
        raise HTTPException(404, "Course not found.")
    if course.status != CourseStatus.done:
        raise HTTPException(409, "The course is not ready yet.")
    name = "cours-de-peinture" if course.materials.language == "fr" else "painting-course"
    return Response(
        pdf_export.course_pdf(course),
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{name}-{course.id[:8]}.pdf"'},
    )


@router.get("/{course_id}/files/{path:path}")
def get_course_file(course_id: str, path: str) -> FileResponse:
    try:
        return FileResponse(storage.course_file(course_id, path))
    except storage.NotFoundError:
        raise HTTPException(404, "File not found.")


class ProgressUpdate(BaseModel):
    current_step: int
    completed_steps: list[int] = []


@router.get("/{course_id}/progress", response_model=Progress)
def get_progress(course_id: str) -> Progress:
    try:
        return progress_manager.get_progress(course_id)
    except storage.NotFoundError:
        raise HTTPException(404, "Course not found.")


@router.put("/{course_id}/progress", response_model=Progress)
def put_progress(course_id: str, update: ProgressUpdate) -> Progress:
    try:
        return progress_manager.update_progress(course_id, update.current_step, update.completed_steps)
    except storage.NotFoundError:
        raise HTTPException(404, "Course not found.")
    except ValueError as exc:
        raise HTTPException(422, str(exc))
