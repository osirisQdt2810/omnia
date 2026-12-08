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

    def show_texts(self, texts, language, *, base_dir=None, suffix="") -> str:
        self.shown.append(texts.get(language, texts["en"]))
        self.scrolled_to = ""
        return language

    def scroll_to_heading(self, words: str) -> bool:
        self.scrolled_to = words
        return True

    def relanguage(self) -> None:
        self.relanguaged += 1


class _Label:
    def __init__(self) -> None:
        self.text = ""

    def setText(self, text: str) -> None:
        self.text = text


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
