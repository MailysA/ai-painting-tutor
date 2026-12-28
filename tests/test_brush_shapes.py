"""Every brush of the knowledge base has its own drawing and a shape text in each language."""

import sys
from pathlib import Path
from xml.etree import ElementTree

sys.path.insert(0, str(Path(__file__).parent.parent / "frontend"))

from brush_shapes import brush_svg  # noqa: E402
from i18n import LANGS, brush_shape  # noqa: E402

from backend.services import knowledge  # noqa: E402


def test_every_brush_has_a_distinct_drawing_and_text():
    ids = list(knowledge.brushes())
    drawings = {brush_svg(b) for b in ids}
    assert len(drawings) == len(ids)
    for svg in drawings:
        ElementTree.fromstring(svg)
    assert all(brush_shape(b, lang) for b in ids for lang in LANGS)


def test_unknown_brush_has_no_drawing():
    assert brush_svg("nope") == ""
