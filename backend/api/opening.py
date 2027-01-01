from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field

from backend.security import require_api_token
from backend.services import opening

router = APIRouter(tags=["opening"], dependencies=[Depends(require_api_token)])


class Spent(BaseModel):
    seconds: float = Field(ge=0, le=86400)


@router.post("/opening", response_model=opening.Opening)
def count_time(spent: Spent) -> opening.Opening:
    """Called by the site itself (frontend/server.py), never by a visitor."""
    return opening.add(spent.seconds)
