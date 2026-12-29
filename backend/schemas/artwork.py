from typing import Literal

from pydantic import BaseModel, Field


class DominantColor(BaseModel):
    hex: str = Field(pattern=r"^#[0-9A-Fa-f]{6}$")
    name: str
    where: str = ""
    coverage: float = Field(0.0, ge=0, le=1, description="Approximate share of the canvas")


class Observation(BaseModel):
    """A statement about the artwork, flagged as observed fact or interpretation."""

    text: str
    certainty: Literal["observed", "interpreted"] = "observed"


class DifficultyEstimate(BaseModel):
    """1-2 beginner, 3 intermediate, 4-5 experienced (see services/difficulty.py)."""
    score: int = Field(ge=1, le=5)
    level: Literal["beginner", "intermediate", "experienced"]
    detail: int = Field(ge=1, le=5, description="Measured amount of detail")
    colour: int = Field(ge=1, le=5, description="Measured number of colour families")
    ai_score: int | None = Field(None, ge=1, le=5, description="The AI's own judgement, when available")
    reasons: list[str] = Field(default_factory=list)


class ArtworkAnalysis(BaseModel):
    subject: str
    composition: str
    main_elements: list[str]
    foreground: str
    middle_ground: str
    background: str
    dominant_colors: list[DominantColor] = Field(min_length=1)
    lighting: str
    shadows: str
    color_relationships: str
    difficulty: Literal["easy", "medium", "hard"]
    techniques: list[str]
    painting_order: list[str] = Field(min_length=1)
    important_details: list[str]
    observations: list[Observation] = Field(default_factory=list)
    difficulty_score: DifficultyEstimate | None = None
    source: str = Field("", description="Which analyzer produced this (claude/openai/mock)")
    language: str = Field("en", description="Language of the texts")


class ArtworkSource(BaseModel):
    """Record card of a public-domain painting of the bank."""

    bank_id: int
    title_fr: str
    title_en: str
    artist: str
    artist_died: int
    date: str = Field(description="As the museum writes it, e.g. 'ca. 1878'")
    kind: Literal["mountain", "sea", "country", "trees", "sunset", "snow"]
    credit: str
    url: str


class ArtworkRecord(BaseModel):
    id: str
    owner: str | None = Field(None, description="Account id (public mode)")
    filename: str
    width: int
    height: int
    source: ArtworkSource | None = Field(None, description="Set when it comes from the bank")
    analysis: ArtworkAnalysis | None = None
