"""Memory Stages' settings as a window of its own, for a caller that still opens it as one.

A thin :class:`~omnia.gui.shell.kit.web_dialog.WebDialog` shell around
:class:`~omnia.gui.reviewing.memory_stage.page.MemoryStagesPage`, which is what Memory Stages' pane draws
inside the settings window. The page saves as it changes; closing the window first saves what
still waits, and it closes as accepted once anything was saved, so the caller re-applies the
feature. Only loaded inside Anki.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any, Optional

from omnia.core.language.i18n import t
from omnia.gui.reviewing.memory_stage.page import MemoryStagesPage
from omnia.gui.shell.kit.embedded import FrameHost
from omnia.gui.shell.kit.web_dialog import WebDialog

#: What closing the window runs first: the page saves what still waits, then asks to close.
_FLUSH_THEN_CLOSE = (
    "window.omniaFlush(function () { omniaSend('memory_stage', 'close', {}); });"
)


class MemoryStageDialog(WebDialog):
    """Memory Stages' settings: note types, card template roles, overlay and thresholds."""

    def __init__(
        self,
        repo: Any,
        parent: Any = None,
        *,
        answers_graded: bool = True,
        providers: Optional[Callable[[], Any]] = None,
    ) -> None:
        self._wrote = False
        self._page = MemoryStagesPage(
            repo,
            FrameHost(
                eval_js=lambda js: self.eval_js(js),
                set_html=lambda html: self.set_html(html),
                parent_widget=lambda: self,
                cover=lambda widget: self.cover(widget),
            ),
            on_saved=self._saved,
            answers_graded=lambda: answers_graded,
            providers=providers,
        )
        super().__init__(
            parent,
            title=t("Memory Stages — settings", "Memory Stages — cài đặt"),
            html=self._page.html(),
            handlers={**self._page.ops(), "close": self._on_close},
            width=980,
            height=860,
            save_before_close=_FLUSH_THEN_CLOSE,
        )

    def _saved(self) -> None:
        """A change was saved: the window stays open, and closes as accepted."""
        self._wrote = True

    def _on_close(self, _data: dict[str, Any]) -> None:
        """The page saved what it held: close, deferred off this bridge callback."""
        from aqt.qt import QTimer

        QTimer.singleShot(0, self.close_now)

    def done(self, result: int) -> None:  # Qt override name
        """Closed any way at all: accepted once anything was saved, so it is re-applied.

        The page lets go of what it holds first (its card preview).
        """
        self._page.close()
        super().done(1 if self._wrote else result)
