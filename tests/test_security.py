"""Security exceptions accepted in the CI, and the facts that make them safe."""

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def test_imagemath_is_never_used():
    # CVE-2026-137940 (Pillow, no fixed release yet) needs ImageMath: the CI ignores it only for this reason.
    files = [f for d in ("backend", "frontend", "scripts", "runpod_service") for f in (ROOT / d).rglob("*.py")]
    assert files
    assert [str(f) for f in files if re.search(r"ImageMath", f.read_text(encoding="utf-8"))] == []
