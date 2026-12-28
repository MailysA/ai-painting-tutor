"""Drawings of the brush shapes (SVG), keyed by the stable brush ids of the knowledge base."""

from __future__ import annotations

# Bristles only, tip pointing up. They start from the metal ferrule at y=74, centred on x=80.
_BRISTLES = {
    "flat": '<path d="M62 74 L60 20 L100 20 L98 74 Z"/>',
    "filbert": '<path d="M64 74 C58 56 58 42 62 32 C66 21 73 16 80 16 C87 16 94 21 98 32 C102 42 102 56 96 74 Z"/>',
    "round": '<path d="M71 74 C61 54 66 36 80 12 C94 36 99 54 89 74 Z"/>',
    "detail": '<path d="M76 74 C73 62 76 52 80 42 C84 52 87 62 84 74 Z"/>',
    "fan": '<path d="M73 74 L34 34 C46 18 63 12 80 12 C97 12 114 18 126 34 L87 74 Z"/>',
}
_HAIRS = {
    "flat": "M70 70 L69 26 M80 70 L80 26 M90 70 L91 26",
    "filbert": "M72 70 C68 52 69 38 73 27 M80 70 L80 23 M88 70 C92 52 91 38 87 27",
    "round": "M76 70 C71 54 73 40 79 26 M84 70 C89 54 87 40 81 26",
    "detail": "M80 70 L80 52",
    "fan": "M75 70 L48 31 M78 70 L64 23 M80 70 L80 20 M82 70 L96 23 M85 70 L112 31",
}
# Half-width of the ferrule where it meets the bristles.
_FERRULE = {"flat": 18, "filbert": 16, "round": 9, "detail": 4, "fan": 8}


def brush_svg(brush_id: str) -> str:
    """A cream tile showing the brush head. Empty string for an unknown brush."""
    if brush_id not in _BRISTLES:
        return ""
    w = _FERRULE[brush_id]
    neck = min(w, 7)
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 160 130" width="160" height="130">'
        '<rect x="1" y="1" width="158" height="128" rx="12" fill="#FFFDF8" stroke="#D8CFBB"/>'
        f'<g fill="#8A5A34">{_BRISTLES[brush_id]}</g>'
        f'<path d="{_HAIRS[brush_id]}" fill="none" stroke="#5F3B20" stroke-width="1.2" stroke-linecap="round"/>'
        f'<path d="M{80 - w} 73 L{80 + w} 73 L{80 + neck} 104 L{80 - neck} 104 Z" fill="#C9C5BB" stroke="#8F8A7D"/>'
        f'<path d="M{80 - neck} 104 L{80 + neck} 104 L{80 + neck} 129 L{80 - neck} 129 Z" fill="#2236B0"/>'
        "</svg>"
    )
