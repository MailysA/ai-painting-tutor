"""Shopping links for the material, prepared by the administrator. Learners do not see them yet: nothing but the
administrator's page reads them.
"""

from __future__ import annotations

from typing import Literal
from urllib.parse import quote_plus, urlsplit

from pydantic import BaseModel, field_validator

from backend.services import knowledge
from backend.services.store import store

RECORD = "supplies"
# Bought once for every tutorial. The search words are French: the links are for Amazon.fr.
BASICS = {
    "paint_set": ("Acrylic starter set (5 tubes)", "Lot de 5 tubes de base", "peinture acrylique 5 couleurs primaires noir blanc"),
    "canvas_15x20": ("Canvas 15 × 20 cm", "Toile 15 × 20 cm", "toile châssis 15x20 cm lot"),
    "canvas_large": ("Large canvas", "Grande toile", "toile châssis peinture acrylique 40x50"),
    "tracing": ("Transfer paper", "Papier carbone de transfert", "papier transfert graphite toile"),
    "palette": ("Palette", "Palette", "palette peinture acrylique"),
    "varnish": ("Acrylic varnish", "Vernis acrylique", "vernis acrylique tableau"),
}


class Supply(BaseModel):
    id: str
    kind: Literal["basics", "brushes", "paints"]
    name: str
    url: str = ""
    search_url: str


class Links(BaseModel):
    """Supply id -> address. An empty address removes the link."""
    links: dict[str, str]

    @field_validator("links")
    @classmethod
    def checked(cls, links: dict[str, str]) -> dict[str, str]:
        known, clean = {s[0] for s in _items("fr")}, {}
        for id_, url in links.items():
            url = url.strip()
            if id_ not in known:
                raise ValueError(f"Unknown supply: {id_}")
            if url and not _is_web_address(url):
                raise ValueError(f"Not a complete https address: {id_}")
            if url:
                clean[id_] = url
        return clean


def _is_web_address(url: str) -> bool:
    try:
        parts = urlsplit(url)
        return parts.scheme == "https" and "." in (parts.hostname or "") and len(url) <= 2000 and not any(c.isspace() for c in url)
    except ValueError:
        return False


def _items(lang: str) -> list[tuple[str, str, str, str]]:
    """(id, kind, name, search words)"""
    basics = [(id_, "basics", en if lang == "en" else fr, words) for id_, (en, fr, words) in BASICS.items()]
    basics.append(("masking_tape", "basics", knowledge.tool_name("masking_tape", lang), "ruban de masquage peinture toile"))
    brushes = [(b.id, "brushes", knowledge.brush_text(b.id, "name", lang), f"{knowledge.brush_text(b.id, 'name', 'fr')} acrylique")
               for b in sorted(knowledge.brushes().values(), key=lambda b: b.priority_order)]
    paints = [(id_, "paints", knowledge.pigment_name(id_, lang), f"peinture acrylique {knowledge.pigment_name(id_, 'fr')}") for id_ in knowledge.pigments()]
    return basics + brushes + paints


def supplies(lang: str = "fr") -> list[Supply]:
    links = (store().get("settings", RECORD) or {}).get("links", {})
    return [Supply(id=id_, kind=kind, name=name, url=links.get(id_, ""), search_url=f"https://www.amazon.fr/s?k={quote_plus(words)}")
            for id_, kind, name, words in _items(lang)]


def save(links: Links) -> None:
    store().put("settings", RECORD, links.model_dump())
