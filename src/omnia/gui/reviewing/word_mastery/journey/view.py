"""The journey preview's page: a bar of controls, the info bar, and the card as reviewing draws it.

Shown over the whole settings window in place of its page (``FrameHost.cover``)::

    [← Back]  resilient                          [↶ Undo] [Flip] [Next note →]
    Review 3 · day 2 · S = 2.3 d · R = 91 % · Form: cue (Fill blanks) · Front: … · Back: …
    Good → S = 2.3 d → up to cue
    S < 7 days → cue
    ┌ the card, in a webview set up as Anki's previewer's (anki_compat.card_webview) ┐
          [Again 1m]  [Hard 6m]  [Good 10m]  [Easy 3d]      (on the card's back only)

What happens on a press is :class:`~.preview.JourneyPreview`'s; this module only lays the page
out and hands the presses on. Esc goes back too, Ctrl+Z undoes, and 1-4 grade while the
grades show (never on the front, where they would reach the typing box). Only loaded inside
Anki.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from typing import Any, Optional

from aqt.qt import (
    QHBoxLayout,
    QKeySequence,
    QLabel,
    QPushButton,
    QShortcut,
    Qt,
    QVBoxLayout,
    QWidget,
)

from omnia.core.language.i18n import t
from omnia.core.system import anki_compat
from omnia.gui.reviewing.word_mastery.journey.caption import StepCaption
from omnia.gui.reviewing.word_mastery.journey.fsrs import Grade
from omnia.gui.shell.kit.widgets import hint_label

#: The space around the bars, in pixels.
_MARGIN = 10


class JourneyView(QWidget):  # type: ignore[misc]
    """The page the journey is shown on.

    Args:
        parent: The window it covers.
        on_back: Back was pressed (or Esc).
        on_flip: Flip was pressed.
        on_grade: A grade was pressed (or its key, 1-4).
        on_undo: Undo was pressed (or Ctrl+Z).
        on_next: Next note was pressed.
        card_of: The card shown now (its replay buttons play it).
        on_message: Every other message the card's page sends.
    """

    def __init__(
        self,
        parent: Any,
        *,
        on_back: Callable[[], None],
        on_flip: Callable[[], None],
        on_grade: Callable[[Grade], None],
        on_undo: Callable[[], None],
        on_next: Callable[[], None],
        card_of: Callable[[], Any],
        on_message: Callable[[str], Any],
    ) -> None:
        super().__init__(parent)
        self._title = QLabel()
        font = self._title.font()
        font.setBold(True)
        self._title.setFont(font)
        # A note's text, never markup: a literal "<b>" in it is shown as typed.
        self._title.setTextFormat(Qt.TextFormat.PlainText)
        self._title.setTextInteractionFlags(
            Qt.TextInteractionFlag.TextSelectableByMouse
        )
        self._info = QLabel()
        self._info.setWordWrap(True)
        self._info.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        self._happened = QLabel()
        self._happened.setWordWrap(True)
        self._why = hint_label(self, "")
        self._undo = QPushButton("↶ " + t("Undo", "Hoàn tác"))  # i18n: keep (an arrow)
        self._flip = QPushButton(t("Flip", "Lật thẻ"))
        self._next = QPushButton()
        back = QPushButton("← " + t("Back", "Quay lại"))  # i18n: keep (an arrow)
        back.clicked.connect(lambda _checked=False: on_back())
        self._undo.clicked.connect(lambda _checked=False: on_undo())
        self._flip.clicked.connect(lambda _checked=False: on_flip())
        self._next.clicked.connect(lambda _checked=False: on_next())
        # Named, so a script driving the window (the guide's screenshots) finds them.
        back.setObjectName("omnia-journey-back")
        self._undo.setObjectName("omnia-journey-undo")
        self._flip.setObjectName("omnia-journey-flip")
        self._next.setObjectName("omnia-journey-next")

        bar = QHBoxLayout()
        bar.addWidget(back)
        bar.addSpacing(_MARGIN)
        bar.addWidget(self._title, 1)
        bar.addWidget(self._undo)
        bar.addWidget(self._flip)
        bar.addWidget(self._next)
        top = QVBoxLayout()
        top.setContentsMargins(_MARGIN, _MARGIN, _MARGIN, _MARGIN // 2)
        top.addLayout(bar)
        top.addWidget(self._info)
        top.addWidget(self._happened)
        top.addWidget(self._why)

        self._grades: dict[Grade, Any] = {}
        self._grade_keys: list[Any] = []
        grades = QHBoxLayout()
        grades.setContentsMargins(_MARGIN, _MARGIN // 2, _MARGIN, _MARGIN)
        grades.addStretch(1)
        for grade in Grade:
            button = QPushButton()
            button.setObjectName(f"omnia-journey-{grade.name.lower()}")
            button.clicked.connect(lambda _checked=False, g=grade: on_grade(g))
            grades.addWidget(button)
            self._grades[grade] = button
            key = QShortcut(QKeySequence(str(int(grade))), self)
            key.setContext(Qt.ShortcutContext.WidgetWithChildrenShortcut)
            key.activated.connect(lambda g=grade: on_grade(g))
            self._grade_keys.append(key)
        grades.addStretch(1)

        self.web = anki_compat.card_webview(self, card_of, on_message)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        layout.addLayout(top)
        layout.addWidget(self.web, 1)
        layout.addLayout(grades)

        for sequence, handler in (("Escape", on_back), ("Ctrl+Z", on_undo)):
            shortcut = QShortcut(QKeySequence(sequence), self)
            shortcut.setContext(Qt.ShortcutContext.WidgetWithChildrenShortcut)
            shortcut.activated.connect(handler)
        self.show_grades(None)

    def show_step(
        self,
        *,
        title: str,
        info: str,
        happened: str,
        why: str,
        can_undo: bool,
        replay: bool = False,
    ) -> None:
        """The words of the review shown: the note's answer, the info bar, what the answer
        before did (hidden at the first review) and the reason.

        ``can_undo``: an answer can be taken back. ``replay``: Next note leads to this note's
        journey again (the template has no other card).
        """
        self._title.setText(title)
        self._info.setText(info)
        self._happened.setText(happened)
        self._happened.setVisible(bool(happened))
        self._why.setText(why)
        self._undo.setEnabled(can_undo)
        if replay:
            label = t("Restart ↺", "Bắt đầu lại ↺")
        else:
            label = t("Next note →", "Note khác →")
        self._next.setText(label)

    def show_grades(self, waits: Optional[Mapping[Grade, str]]) -> None:
        """The four grades, each with how long it makes the card wait; None hides them.

        Their keys (1-4) work only while they show.
        """
        for grade, button in self._grades.items():
            if waits is not None:
                button.setText(f"{StepCaption.grade(grade)}  {waits[grade]}")
            button.setVisible(waits is not None)
        for key in self._grade_keys:
            key.setEnabled(waits is not None)

    def cleanup(self) -> None:
        """Let go of the card's webview (once); the widget itself goes with its window."""
        web, self.web = self.web, None
        if web is not None:
            web.cleanup()
