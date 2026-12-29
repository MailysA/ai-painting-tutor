from enum import Enum
from typing import Literal

from pydantic import BaseModel, Field, field_validator

DEFAULT_PIGMENT_IDS = ["primary_yellow", "primary_red", "primary_blue", "titanium_white", "black"]
BRUSH_IDS = ["flat", "round", "detail", "filbert", "fan"]


class PaintingLevel(str, Enum):
    beginner = "beginner"
    intermediate = "intermediate"


class Materials(BaseModel):
    level: PaintingLevel = PaintingLevel.beginner
    language: Literal["en", "fr"] = "en"  # language of AI-written texts
    pigment_ids: list[str] = Field(default_factory=lambda: list(DEFAULT_PIGMENT_IDS), min_length=1)
    brush_ids: list[str] = Field(default_factory=lambda: ["flat", "round", "detail"], min_length=1)
    # Not asked: set from the artwork's proportions (pipeline.fit_canvas), so nothing is distorted.
    canvas_width_cm: float = Field(30, gt=5, le=300)
    canvas_height_cm: float = Field(40, gt=5, le=300)

    @field_validator("brush_ids")
    @classmethod
    def _known_brushes(cls, v: list[str]) -> list[str]:
        unknown = set(v) - set(BRUSH_IDS)
        if unknown:
            raise ValueError(f"Unknown brush ids: {sorted(unknown)}")
        return list(dict.fromkeys(v))

    @field_validator("pigment_ids")
    @classmethod
    def _dedupe(cls, v: list[str]) -> list[str]:
        return list(dict.fromkeys(v))


class Pigment(BaseModel):
    id: str
    name: str
    family: str
    typical_pigments: list[str]
    display_hex: str  # UI only — never a mixing formula
    masstone_hex: str = Field(pattern=r"^#[0-9A-F]{6}$", description="Typical look, pure from the tube")
    tint_hex: str = Field(pattern=r"^#[0-9A-F]{6}$", description="Typical look, 1 part in 10 parts of titanium white")
    opacity: str
    temperature: str
    tinting_strength: str
    default: bool
    mixing_notes: str


class Brush(BaseModel):
    id: str
    name: str
    shape: str
    purpose: str
    techniques: list[str]
    suitable_areas: list[str]
    beginner_tip: str
    priority_order: int
