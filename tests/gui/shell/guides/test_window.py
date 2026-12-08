"""The guide window follows Omnia's one language (``core/language/i18n``) and has no switch of its own.

Built through ``__new__`` with the fields Qt would set: there is no Qt here to build widgets
with, and what is under test — which language is shown, what is written, who is told — never
touches one.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from omnia.core.language import i18n
from omnia.core.language.i18n import Text


class _Repo:
    def __init__(self, *, fail: bool = False) -> None:
        self.sections: dict = {}
        self.fail = fail

    def raw_section(self, section: str) -> dict:
        return dict(self.sections.get(section, {}))

    def update_section(self, section: str, values: dict) -> None:
        if self.fail:
            raise OSError("read-only")
        self.sections.setdefault(section, {}).update(values)


class _View:
    def __init__(self) -> None:
        self.shown: list[str] = []
        self.relanguaged = 0
        self.scroll = 0

    def show_texts(self, texts, language, *, base_dir=None, suffix="") -> str:
        self.shown.append(texts.get(language, texts["en"]))
        self.scrolled_to = ""
        return language

    def scroll_to_heading(self, words: str) -> bool:
        self.scrolled_to = words
        return True

    def scroll_position(self) -> int:
        return self.scroll

    def set_scroll_position(self, value: int) -> None:
        self.scroll = value

    def relanguage(self) -> None:
        self.relanguaged += 1


class _Label:
    def __init__(self) -> None:
        self.text = ""
        self.visible = True

    def setText(self, text: str) -> None:
        self.text = text

    def setVisible(self, visible: bool) -> None:
        self.visible = visible


class _ButtonBox:
    """A Close-only button box: Qt's standard buttons, by the names ``localize_buttons`` asks."""

    StandardButton = type(
        "StandardButton",
        (),
        {n: n for n in ("Ok", "Save", "Cancel", "Close", "Apply", "RestoreDefaults")},
    )

    def __init__(self) -> None:
        self.close = _Label()

    def button(self, which: str):
        return self.close if which == "Close" else None


@pytest.fixture
def window(monkeypatch):
    from tests.gui.aqt_stubs import install_gui_stubs

    install_gui_stubs()
    import sys

    monkeypatch.setattr(
        sys.modules["aqt.qt"], "QDialogButtonBox", _ButtonBox, raising=False
    )
    from omnia.core.language.guides import GuideDocument
    from omnia.gui.shell.guides.dialog import GuideDialog

    def build(repo: _Repo, told: list[str]) -> GuideDialog:
        dialog = GuideDialog.__new__(GuideDialog)
        dialog._document = GuideDocument(
            "x/README.md", Path("."), {"en": "# Guide", "vi": "# Hướng dẫn"}
        )
        dialog._title = "Typing Accuracy"
        dialog._usage = Text("Type the answer.", "Gõ câu trả lời.")
        dialog._view = _View()
        dialog._usage_label = _Label()
        dialog._heading = _Label()
        dialog._back = _Label()
        dialog._origin = dialog._document.path
        dialog._trail = []
        dialog._buttons = _ButtonBox()
        dialog.titles = []
        dialog.setWindowTitle = dialog.titles.append
        return dialog

    return build


class TestTheGuideWindowMirrorsOmniasLanguage:
    def test_it_opens_in_omnias_language(self, window):
        i18n.set_language("vi")
        dialog = window(_Repo(), [])

        dialog.relanguage()

        assert dialog._view.shown == ["# Hướng dẫn"]
        assert dialog.titles == ["Omnia · Hướng dẫn Typing Accuracy"]
        assert dialog._usage_label.text == "Cách dùng · Gõ câu trả lời."
        # Qt would label it in Anki's language; Omnia relabels its own Close.
        assert dialog._buttons.close.text == "Đóng"

    def test_it_has_no_language_switch_of_its_own(self, window):
        dialog = window(_Repo(), [])

        assert not hasattr(dialog, "_on_language")


class TestALinkToATerm:
    """The Sample Library's guide window opens a glossary term at the term, in its language."""

    @pytest.mark.parametrize(
        "language,href,heading",
        [
            ("en", "../glossary/README.md#typing-box", "Typing box"),
            ("vi", "../glossary/README.vi.md#ô-gõ", "Ô gõ"),
        ],
    )
    def test_the_page_opens_scrolled_to_the_term(
        self, window, tmp_path, language, href, heading
    ):
        from omnia.core.language.guides import GuideCatalog

        (tmp_path / "glossary").mkdir()
        (tmp_path / "glossary" / "README.md").write_text(
            "# Terms\n\n## Anki · Notes and cards\n\n### Typing box\n\nA box.\n",
            encoding="utf-8",
        )
        (tmp_path / "glossary" / "README.vi.md").write_text(
            "# Thuật ngữ\n\n## Anki · Note và thẻ\n\n### Ô gõ\n\nMột ô.\n",
            encoding="utf-8",
        )
        (tmp_path / "x").mkdir()
        (tmp_path / "x" / "README.md").write_text("# Guide\n", encoding="utf-8")
        i18n.set_language(language)
        dialog = window(_Repo(), [])
        dialog._catalog = GuideCatalog(tmp_path)

        dialog._on_link(href)

        assert dialog._document.path == "glossary/README.md"
        assert dialog._view.scrolled_to == heading


class TestTheWayBack:
    """A page a link led to is headed with its own title; the way back returns where it was."""

    @pytest.fixture
    def opened(self, window, tmp_path):
        from omnia.core.language.guides import GuideCatalog

        (tmp_path / "glossary").mkdir()
        (tmp_path / "glossary" / "README.md").write_text(
            "# Terms\n\n## Anki\n\n### Typing box\n\nA box.\n", encoding="utf-8"
        )
        (tmp_path / "glossary" / "README.vi.md").write_text(
            "# Thuật ngữ\n\n## Anki\n\n### Ô gõ\n\nMột ô.\n", encoding="utf-8"
        )
        (tmp_path / "x").mkdir()
        (tmp_path / "x" / "README.md").write_text("# Guide\n", encoding="utf-8")
        dialog = window(_Repo(), [])
        dialog._catalog = GuideCatalog(tmp_path)
        return dialog

    @pytest.mark.parametrize("language,title", [("en", "Terms"), ("vi", "Thuật ngữ")])
    def test_a_linked_page_is_headed_with_its_own_title(self, opened, language, title):
        i18n.set_language(language)

        opened._on_link("../glossary/README.md#typing-box")

        assert opened._heading.text == title
        assert opened._back.visible is True
        assert opened._back.text == "← Typing Accuracy"

    def test_back_returns_to_the_page_at_its_scroll(self, opened):
        i18n.set_language("en")
        opened._view.scroll = 230
        opened._on_link("../glossary/README.md#typing-box")
        opened._view.scroll = 0

        opened._go_back()

        assert opened._document.path == "x/README.md"
        assert opened._heading.text == "Typing Accuracy"
        assert opened._view.scroll == 230
        assert opened._back.visible is False

    def test_two_links_go_back_one_page_at_a_time(self, opened):
        i18n.set_language("en")
        opened._view.scroll = 10
        opened._on_link("../glossary/README.md#typing-box")
        opened._view.scroll = 40
        opened._on_link("README.md#typing-box")
        labels = [opened._back.text]

        opened._go_back()
        labels.append(opened._back.text)
        first = (opened._document.path, opened._view.scroll, opened._heading.text)
        opened._go_back()

        assert labels == ["← Terms", "← Typing Accuracy"]
        assert first == ("glossary/README.md", 40, "Terms")
        assert (opened._document.path, opened._view.scroll) == ("x/README.md", 10)

    def test_with_nothing_to_go_back_to_there_is_no_way_back(self, opened):
        opened.relanguage()
        opened._go_back()

        assert opened._back.visible is False
        assert opened._document.path == "x/README.md"


class TestALinkFromAPageThatIsAWindow:
    """Memory Stages' settings opened as a window: a term opens the glossary in a guide window."""

    @pytest.fixture
    def opener(self, monkeypatch, tmp_path: Path):
        from tests.gui.aqt_stubs import install_gui_stubs

        install_gui_stubs()
        from omnia.core.language.guides import GuideCatalog
        from omnia.gui.shell.guides import dialog as module

        opened: list = []
        browsed: list = []

        class _Window:
            def __init__(self, catalog, document, *, title, parent=None) -> None:
                self.document, self.title, self.parent = document, title, parent
                self.place = None
                self.shown = False
                opened.append(self)

            def show_place(self, section: int, heading: int) -> None:
                self.place = (section, heading)

            def show(self) -> None:
                self.shown = True

        monkeypatch.setattr(module, "GuideDialog", _Window)
        monkeypatch.setattr(module.anki_compat, "open_external_url", browsed.append)
        (tmp_path / "glossary").mkdir()
        (tmp_path / "glossary" / "README.md").write_text(
            "# Terms\n\n## Anki\n\n### Note\n\nN.\n\n## Omnia · Memory Stages\n\n"
            "### Role\n\nR.\n\n### Stage\n\nS.\n",
            encoding="utf-8",
        )
        (tmp_path / "memory-stages").mkdir()
        (tmp_path / "memory-stages" / "README.md").write_text(
            "# Memory Stages\n", encoding="utf-8"
        )
        catalog = GuideCatalog(tmp_path)

        def open_link(href: str):
            return module.open_guide_link(
                "memory-stages/README.md", href, "the window", catalog=catalog
            )

        return open_link, opened, browsed

    def test_a_term_opens_the_glossary_on_its_tab_at_the_term(self, opener):
        open_link, opened, _browsed = opener
        i18n.set_language("en")

        window = open_link("../glossary/README.md#stage")

        assert opened == [window]
        assert window.document.path == "glossary/README.md"
        assert window.title == "Terms" and window.parent == "the window"
        assert window.place == (1, 1) and window.shown is True

    def test_a_web_link_opens_the_browser_instead(self, opener):
        open_link, opened, browsed = opener

        assert open_link("https://example.com") is None
        assert opened == [] and browsed == ["https://example.com"]

    @pytest.mark.parametrize("href", ["../../secret.md", "javascript:x", "nope.md"])
    def test_a_link_that_goes_nowhere_opens_nothing(self, opener, href):
        open_link, opened, browsed = opener

        assert open_link(href) is None
        assert opened == [] and browsed == []
