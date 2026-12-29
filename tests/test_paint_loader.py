"""The loading scene embeds a re-encoded picture and nothing else from the upload."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "frontend"))

from paint_loader import drips_scene, mixes_scene, paint_scene, touch_script  # noqa: E402


def test_scene_embeds_the_painting_and_uses_no_network(painting):
    page = paint_scene(painting.read_bytes())
    assert "data:image/jpeg;base64," in page and "__IMAGE__" not in page
    assert "http://" not in page and "https://" not in page


def test_mix_names_cannot_leave_the_script_tag():
    evil = "</script><img src=x onerror=alert(1)>"
    page = mixes_scene([{"name": evil, "hex": "#112233", "parts": []}], [{"id": "edges", "name": evil, "tip": evil}], "C", "T")
    assert evil not in page and "__DATA__" not in page
    assert "http://" not in page and "https://" not in page


def test_drips_use_the_colours_of_the_painting_and_reject_anything_else():
    page = drips_scene(["#027A8A", "red;</script>"])
    assert '["#027A8A"]' in page and "red;" not in page
    assert "http://" not in page and "https://" not in page
    assert "#2236B0" in drips_scene([])  # no colour yet: the studio's own


def test_touch_script_only_receives_checked_colours():
    script = touch_script(["#027A8A", "</script><b>"])
    assert 'window.paintColours = ["#027A8A"];' in script
    assert script.count("</script>") == 1 and script.endswith("</script>")


def test_no_splash_while_following_a_tutorial():
    assert "window.paintSplash = true;" in touch_script([])
    assert "window.paintSplash = false;" in touch_script([], splash=False)
