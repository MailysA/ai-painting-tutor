import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent.parent / "frontend"))
import footer  # noqa: E402
from i18n import t  # noqa: E402


def say(key, **kwargs):
    return t(key, "fr", **kwargs)


def test_contact_shows_only_what_is_filled_in():
    assert footer.contact_html(say, "", "", "") == ""
    page = footer.contact_html(say, "bonjour@example.org", "Atelier <X>", "")
    assert 'href="mailto:bonjour@example.org"' in page and "Atelier &lt;X&gt;" in page and "Hébergeur" not in page


@pytest.mark.parametrize("bad", ['a@b.fr"><script>', "pas une adresse", "a@b"])
def test_a_wrong_address_is_never_a_link(bad):
    assert footer.contact_html(say, bad, "", "") == ""


@pytest.mark.parametrize("lang", ["fr", "en"])
def test_every_source_has_its_texts(lang):
    for url, key in footer.SOURCES:
        assert url.startswith("https://") and t(key, lang) and t(key + "_name", lang)
