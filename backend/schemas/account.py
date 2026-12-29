from datetime import datetime, timezone

from pydantic import BaseModel, Field


class Plan(BaseModel):
    """One offer, from knowledge/plans.json. Names and selling points are UI texts (frontend/i18n.py)."""

    id: str
    price_eur_month: int = Field(ge=0)
    full_gallery: bool = Field(description="False: only the tutorials published as free")
    available: bool = Field(description="False: shown on the pricing section, cannot be chosen yet")


class SignIn(BaseModel):
    """Identity already verified by the provider (Google) and read from the signed session cookie."""

    issuer: str = Field(min_length=1, max_length=300)
    subject: str = Field(min_length=1, max_length=300)
    email: str = Field(default="", max_length=320)
    email_verified: bool = Field(default=False, description="The provider confirms the address belongs to this person")
    name: str = Field(default="", max_length=200)


class Account(BaseModel):
    id: str
    email: str = ""
    name: str = ""
    email_verified: bool = False
    plan: str = "free"
    pigment_ids: list[str] | None = Field(None, description="The learner's own tubes; None: as the tutorial was written")
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class SignedInAccount(Account):
    is_admin: bool = False
