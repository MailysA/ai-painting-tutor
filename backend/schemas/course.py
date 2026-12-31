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


class StepColour(BaseModel):
    """A colour of a step: how much of it, and whether it comes back. Worked out on reading, never stored."""

    key: str = Field(description="Key into Course.palette_mixes")
    number: int = Field(description="The same in the whole tutorial, on the pictures and in the texts")
    first: bool = Field(description="False once it was prepared in an earlier step")
    amounts: list[str] = Field(description="One per paint of the mix, in the same order: 'a hazelnut of Titanium White'")
    volumes: list[float] = Field(description="The same in ml, to draw them")
    scope: str = Field(description="What the amounts are for: this step or the whole painting")
    reuse: str


class SubStep(BaseModel):
    """One picture between the previous step and this one; the last is the step's own picture."""

    image: str = Field(description="Relative path under the course dir")
    text: str


class CourseStep(BaseModel):
    number: int
    title: str
    stage_image: str | None = Field(None, description="Relative path of the illustration under the course dir")
    stage_source: Literal["inverse_painting", "mock_reconstruction", "generated", "drawn", "none"] = "none"
    stage_mask: str | None = Field(None, description="Relative path of the region mask painted at this stage")
    stage_prompt: str | None = Field(None, description="The reconstruction model's own label for the region")
    stage_position: int | None = Field(
        None, description="Index of the reconstructed stage this step was written from (-1: composition sketch)")
    substeps: list[SubStep] = Field(default_factory=list, description="The step, picture by picture (none or 2-3)")
    objective: str
    area: str
    brush_id: str
    brush_name: str
    tools: list[str] = Field(default_factory=list, description="Household tools of the step (sponge, paper towel...)")
    wait: Literal["wet", "touch_dry", "fully_dry"] | None = Field(
        None, description="State of the paint to reach before the next step")
    color_keys: list[str] = Field(default_factory=list, description="Keys into Course.palette_mixes")
    colours: list[StepColour] = Field(default_factory=list, description="The same colours with their amounts, filled on reading")
    technique: str
    instructions: list[str]
    numbered_instructions: list[list[tuple[str, int | None]]] = Field(
        default_factory=list, description="Filled on reading: each instruction cut after the colours it names, with their numbers")
    expected_result: str
    drying_advice: str
    common_mistakes: list[str]


class TechniquePreview(BaseModel):
    id: str
    name: str
    tip: str


class CourseStatus(str, Enum):
    pending = "pending"
    running = "running"
    done = "done"
    failed = "failed"


class Published(BaseModel):
    """Card of a tutorial in the gallery."""

    title: str = Field(min_length=1, max_length=120)
    artist: str = Field("", max_length=120)
    date: str = Field("", max_length=60)
    kind: str = ""
    credit: str = ""
    url: str = ""
    free: bool = True
    at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class PublishRequest(BaseModel):
    title: str = Field(min_length=1, max_length=120)
    free: bool = True
    artist: str = Field("", max_length=120, description="Ignored for a painting of the bank")
    rights_confirmed: bool = Field(False, description="Required for a picture that is not from the bank")


class Course(BaseModel):
    id: str
    owner: str | None = Field(None, description="Account id (public mode)")
    artwork_id: str
    materials: Materials
    status: CourseStatus = CourseStatus.pending
    status_message: str = ""
    phase: int = Field(0, ge=0, le=4, description="Running job: 1 study, 2 colour mixes, 3 pictures, 4 writing")
    techniques_preview: list[TechniquePreview] = Field(default_factory=list, description="Shown while waiting")
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    analysis: ArtworkAnalysis | None = None
    palette_mixes: dict[str, MixRecipe] = Field(default_factory=dict)
    steps: list[CourseStep] = Field(default_factory=list)
    generated_by: dict[str, str] = Field(
        default_factory=dict,
        description="Which models wrote this course (llm, reconstruction, num_stages), to compare them")
    collection: Literal["masters", "dolce_vita", "tropical", "countryside", "animals", "restroom", "classics"] = Field("masters", description="Section of the gallery")
    tracing: str | None = Field(None, description="Relative path of the line model to trace, at the size of the canvas")
    published: Published | None = Field(None, description="Set while the tutorial is in the gallery")
    translations: dict[str, dict[str, str]] = Field(
        default_factory=dict, description="Other languages: {'en': {text as written: English text}}; never sent to the pages")
    reuse_pictures: bool = Field(True, description="Take the steps' pictures of an earlier tutorial of the same artwork")
    reconstruction_disclaimer: str = (
        "The intermediate images show a plausible way to build up this painting. "
        "They are a reconstruction, not the original artist's actual process."
    )

    @property
    def drawn(self) -> bool:
        """An original model drawn for the site, step by step: nothing was reconstructed."""
        return self.generated_by.get("reconstruction") == "drawn"

    @property
    def title(self) -> str:
        return self.published.title if self.published else self.analysis.subject if self.analysis else ""


class CreateCourseRequest(BaseModel):
    artwork_id: str
    materials: Materials
    reuse_pictures: bool = True


class Progress(BaseModel):
    course_id: str
    current_step: int = 1
    completed_steps: list[int] = Field(default_factory=list)
    started: bool = Field(False, description="The painter chose to paint it. Looking at the steps does not count")
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
