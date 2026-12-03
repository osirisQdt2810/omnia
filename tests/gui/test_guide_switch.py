"""The guide window's EN | VI shows Omnia's language and never flips it by a re-click (ADR-032)."""

from __future__ import annotations

import sys
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parent))

from aqt_stubs import install_gui_stubs


class _Button:
    def __init__(self) -> None:
        self.checked = False
        self.enabled = None
        self.visible = None

    def setChecked(self, on: bool) -> None:
        self.checked = on

    def setEnabled(self, on: bool) -> None:
        self.enabled = on

    def setVisible(self, on: bool) -> None:
        self.visible = on


class _Label(_Button):
    def __init__(self) -> None:
        super().__init__()
        self.text = ""

    def setText(self, text: str) -> None:
        self.text = text


class _Browser:
    def __init__(self) -> None:
        self.markdown = ""

    def setSearchPaths(self, paths) -> None:
        pass

    def setMarkdown(self, text: str) -> None:
        self.markdown = text

    def document(self) -> SimpleNamespace:
        return SimpleNamespace(setUndoRedoEnabled=lambda _on: None)


def _view(picked: list):
    install_gui_stubs()
    from omnia.gui.guides.view import GuideView

    view = GuideView.__new__(GuideView)
    view._buttons = {"en": _Button(), "vi": _Button()}
    view._browser = _Browser()
    view._fallback_note = _Label()
    view._on_language = picked.append
    # Image fitting is covered in test_guide_images.py.
    view._fit_images = lambda: None
    return view


class TestTheSwitchShowsOmniasLanguage:
    def test_an_english_only_page_in_vietnamese_keeps_vi_selected_and_says_so(self):
        from omnia.core import i18n

        i18n.set_language("vi")
        view = _view([])

        shown = view.show_texts({"en": "# Page"}, "vi")

        assert shown == "en"
        assert view._buttons["vi"].checked and not view._buttons["en"].checked
        assert view._buttons["en"].enabled and view._buttons["vi"].enabled
        assert view._fallback_note.visible
        assert view._browser.markdown == "# Page"

    def test_a_page_in_omnias_language_shows_no_note(self):
        from omnia.core import i18n

        i18n.set_language("vi")
        view = _view([])

        view.show_texts({"en": "# Page", "vi": "# Trang"}, "vi")

        assert view._browser.markdown == "# Trang"
        assert not view._fallback_note.visible

    def test_re_pressing_the_language_in_use_changes_nothing(self):
        from omnia.core import i18n

        i18n.set_language("vi")
        picked: list = []
        view = _view(picked)

        view._pick("vi")
        view._pick("en")

        assert picked == ["en"]
