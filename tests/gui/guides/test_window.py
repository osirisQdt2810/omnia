"""The guide window's EN / VI is a mirror of Omnia's one language (``core/i18n``).

Built through ``__new__`` with the fields Qt would set: there is no Qt here to build widgets
with, and what is under test — which language is shown, what is written, who is told — never
touches one.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from omnia.core import i18n
from omnia.core.i18n import Text, UiLanguage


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
        return language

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
    from omnia.gui.guides.catalog import GuideDocument
    from omnia.gui.guides.dialog import GuideDialog

    def build(repo: _Repo, told: list[str]) -> GuideDialog:
        dialog = GuideDialog.__new__(GuideDialog)
        dialog._document = GuideDocument(
            "x/README.md", Path("."), {"en": "# Guide", "vi": "# Hướng dẫn"}
        )
        dialog._language = UiLanguage(repo)
        dialog._title = "Typing Accuracy"
        dialog._usage = Text("Type the answer.", "Gõ câu trả lời.")
        dialog._on_language_changed = lambda: told.append(i18n.language())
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

    def test_pressing_vi_switches_omnia_writes_ui_language_and_tells_the_opener(
        self, window
    ):
        repo, told = _Repo(), []
        dialog = window(repo, told)

        dialog._on_language("vi")

        assert i18n.language() == "vi"
        assert repo.sections == {"ui": {"language": "vi"}}
        assert told == ["vi"]
        assert dialog._view.shown[-1] == "# Hướng dẫn"
        assert dialog._view.relanguaged == 1

    def test_a_failed_write_still_shows_the_language_pressed(self, window):
        dialog = window(_Repo(fail=True), [])

        dialog._on_language("vi")

        assert i18n.language() == "vi"
        assert dialog._view.shown[-1] == "# Hướng dẫn"
