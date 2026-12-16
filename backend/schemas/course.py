from datetime import datetime, timezone
from enum import Enum
from typing import Literal

from pydantic import BaseModel, Field

from backend.schemas.artwork import ArtworkAnalysis
from backend.schemas.materials import Materials


class MixComponent(BaseModel):
    pigment_id: str
    name: str
    parts: int = Field(ge=1)
    display_hex: str  # UI only


class MixRecipe(BaseModel):
    """A deterministic, approximate acrylic mixing recipe for one target colour."""

    target_hex: str
    target_name: str
    family: str
    components: list[MixComponent]
    proportions: str  # human readable, e.g. "3 parts Primary Yellow : 1 part Primary Blue"
    reproducible: bool
    confidence: Literal["high", "medium", "low"]
    how_to_lighten: str
    how_to_darken: str
    warm_cool: str
    reduce_saturation: str
    notes: list[str] = Field(default_factory=list)


class CourseStep(BaseModel):
    number: int
    title: str
    stage_image: str | None = Field(None, description="Relative path of the illustration under the course dir")
    stage_source: Literal["inverse_painting", "mock_reconstruction", "generated", "none"] = "none"
    stage_mask: str | None = Field(None, description="Relative path of the region mask painted at this stage")
    stage_prompt: str | None = Field(None, description="The reconstruction model's own label for the region")
    stage_position: int | None = Field(
        None, description="Index of the reconstructed stage this step was written from (-1: composition sketch)")
    objective: str
    area: str
    brush_id: str
    brush_name: str
    color_keys: list[str] = Field(default_factory=list, description="Keys into Course.palette_mixes")
    technique: str
    instructions: list[str]
    expected_result: str
    drying_advice: str
    common_mistakes: list[str]


class CourseStatus(str, Enum):
    pending = "pending"
    running = "running"
    done = "done"
    failed = "failed"


class Course(BaseModel):
    id: str
    artwork_id: str
    materials: Materials
    status: CourseStatus = CourseStatus.pending
    status_message: str = ""
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    analysis: ArtworkAnalysis | None = None
    palette_mixes: dict[str, MixRecipe] = Field(default_factory=dict)
    steps: list[CourseStep] = Field(default_factory=list)
    generated_by: dict[str, str] = Field(
        default_factory=dict,
        description="Which models wrote this course (llm, reconstruction, num_stages), to compare them")
    reconstruction_disclaimer: str = (
        "The intermediate images show a plausible way to build up this painting. "
        "They are a reconstruction, not the original artist's actual process."
    )


class CreateCourseRequest(BaseModel):
    artwork_id: str
    materials: Materials


class Progress(BaseModel):
    course_id: str
    current_step: int = 1
    completed_steps: list[int] = Field(default_factory=list)
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
