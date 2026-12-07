"""A natively drawn guide follows Omnia's one language and has no switch of its own (item 12)."""

from __future__ import annotations

from types import SimpleNamespace

from tests.gui.aqt_stubs import install_gui_stubs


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


def _view():
    install_gui_stubs()
    from omnia.gui.shell.guides.view import GuideView

    view = GuideView.__new__(GuideView)
    view._browser = _Browser()
    view._fallback_note = _Label()
    # Image fitting is covered in test_images.py.
    view._fit_images = lambda: None
    return view


class TestTheViewFollowsOmniasLanguage:
    def test_an_english_only_page_in_vietnamese_says_so(self):
        from omnia.core.language import i18n

        i18n.set_language("vi")
        view = _view()

        shown = view.show_texts({"en": "# Page"}, "vi")

        assert shown == "en"
        assert view._fallback_note.visible
        assert view._browser.markdown == "# Page"

    def test_a_page_in_omnias_language_shows_no_note(self):
        from omnia.core.language import i18n

        i18n.set_language("vi")
        view = _view()

        view.show_texts({"en": "# Page", "vi": "# Trang"}, "vi")

        assert view._browser.markdown == "# Trang"
        assert not view._fallback_note.visible

    def test_it_has_no_language_switch_of_its_own(self):
        import inspect

        install_gui_stubs()
        from omnia.gui.shell.guides.view import GuideView

        assert "on_language" not in inspect.signature(GuideView.__init__).parameters
        assert not hasattr(GuideView, "_pick")
