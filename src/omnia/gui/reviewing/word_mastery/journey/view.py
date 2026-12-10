"""The journey preview's page: a bar of controls, the info bar, and the card as reviewing draws it.

Shown over the whole settings window in place of its page (``FrameHost.cover``)::

    [← Back]  resilient                                   [Flip] [Next →]
    Review 3 · day 2 · S = 2.3 d · R = 91 % · Form: cue (Fill blanks) · Front: … · Back: …
    S < 7 days → cue
    ┌ the card, in a webview set up as Anki's previewer's (anki_compat.card_webview) ┐

What happens on a press is :class:`~.preview.JourneyPreview`'s; this module only lays the page
out and hands the presses on. Esc goes back too. Only loaded inside Anki.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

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
from omnia.gui.shell.kit.widgets import hint_label

#: The space around the bars, in pixels.
_MARGIN = 10


class JourneyView(QWidget):  # type: ignore[misc]
    """The page the journey is shown on.

    Args:
        parent: The window it covers.
        on_back: Back was pressed (or Esc).
        on_flip: Flip was pressed.
        on_next: Next was pressed.
        card_of: The card shown now (its replay buttons play it).
        on_message: Every other message the card's page sends.
    """

    def __init__(
        self,
        parent: Any,
        *,
        on_back: Callable[[], None],
        on_flip: Callable[[], None],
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
        self._why = hint_label(self, "")
        self._flip = QPushButton(t("Flip", "Lật thẻ"))
        self._next = QPushButton()
        back = QPushButton("← " + t("Back", "Quay lại"))  # i18n: keep (an arrow)
        back.clicked.connect(lambda _checked=False: on_back())
        self._flip.clicked.connect(lambda _checked=False: on_flip())
        self._next.clicked.connect(lambda _checked=False: on_next())
        self._next.setDefault(True)
        # Named, so a script driving the window (the guide's screenshots) finds them.
        back.setObjectName("omnia-journey-back")
        self._flip.setObjectName("omnia-journey-flip")
        self._next.setObjectName("omnia-journey-next")

        bar = QHBoxLayout()
        bar.addWidget(back)
        bar.addSpacing(_MARGIN)
        bar.addWidget(self._title, 1)
        bar.addWidget(self._flip)
        bar.addWidget(self._next)
        top = QVBoxLayout()
        top.setContentsMargins(_MARGIN, _MARGIN, _MARGIN, _MARGIN // 2)
        top.addLayout(bar)
        top.addWidget(self._info)
        top.addWidget(self._why)

        self.web = anki_compat.card_webview(self, card_of, on_message)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        layout.addLayout(top)
        layout.addWidget(self.web, 1)

        escape = QShortcut(QKeySequence("Escape"), self)
        escape.setContext(Qt.ShortcutContext.WidgetWithChildrenShortcut)
        escape.activated.connect(on_back)

    def show_step(
        self, *, title: str, info: str, why: str, last: bool, replay: bool = False
    ) -> None:
        """The words of the review shown: the note's answer, the info bar, and its reason.

        ``last``: Next leads to another note, or with ``replay`` to this note's journey again
        (the template has no other card).
        """
        self._title.setText(title)
        self._info.setText(info)
        self._why.setText(why)
        if not last:
            label = t("Next →", "Tiếp →")
        elif replay:
            label = t("Restart ↺", "Bắt đầu lại ↺")
        else:
            label = t("Next note →", "Note khác →")
        self._next.setText(label)

    def cleanup(self) -> None:
        """Let go of the card's webview (once); the widget itself goes with its window."""
        web, self.web = self.web, None
        if web is not None:
            web.cleanup()
