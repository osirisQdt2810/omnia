"""The notebook's look: the cards' own fonts, in English alone."""

from __future__ import annotations

import pytest

from tests.conftest import REPO_ROOT, SRC_ROOT
from tests.gui import aqt_stubs  # noqa: F401  (installs the stubs)

from omnia.core.language.i18n import set_language  # isort: skip
from omnia.gui.samples.sample.dictation_notebook.add_tapes.look import (  # isort: skip
    notebook,
)

_FONTS = REPO_ROOT / "docs/samples/shared/notebook/fonts"
_WEB = SRC_ROOT / "omnia/gui/samples/sample/dictation_notebook/add_tapes/web"


class TestTheFonts:
    @pytest.mark.parametrize("name", ["baloo-2.woff2", "patrick-hand.woff2"])
    def test_they_are_the_cards(self, name):
        assert (_WEB / name).read_bytes() == (_FONTS / name).read_bytes()

    def test_their_licence_goes_with_them(self):
        # As text: a checkout on Windows gives one of the two other line ends.
        ours, theirs = _WEB / "OFL.txt", _FONTS / "OFL.txt"
        assert ours.read_text("utf-8") == theirs.read_text("utf-8")

    def test_vietnamese_is_written_in_the_computers_own(self):
        assert '--print: "Tapes Print"' in notebook().css
        set_language("vi")
        try:
            assert "--print: var(--round)" in notebook().css
        finally:
            set_language("en")
