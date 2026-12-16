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
    source: str = Field("", description="Which analyzer produced this (claude/openai/mock)")
    language: str = Field("en", description="Language of the texts")


class ArtworkRecord(BaseModel):
    id: str
    filename: str
    width: int
    height: int
    analysis: ArtworkAnalysis | None = None
