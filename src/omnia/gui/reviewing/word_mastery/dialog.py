"""Memory Stages' settings as a window of its own, for a caller that still opens it as one.

A thin :class:`~omnia.gui.shell.kit.web_dialog.WebDialog` shell around
:class:`~omnia.gui.reviewing.word_mastery.page.MemoryStagesPage`, which is what Memory Stages' pane draws
inside the settings window. A save closes the window as accepted, so the caller re-applies the
feature as it did after the old dialog's Save. Only loaded inside Anki.
"""

from __future__ import annotations

from typing import Any

from omnia.core.language.i18n import t
from omnia.gui.reviewing.word_mastery.page import MemoryStagesPage
from omnia.gui.shell.kit.embedded import FrameHost
from omnia.gui.shell.kit.web_dialog import WebDialog


class WordMasteryDialog(WebDialog):
    """Memory Stages' settings: note types, card template roles, overlay and thresholds."""

    def __init__(self, repo: Any, parent: Any = None) -> None:
        self._page = MemoryStagesPage(
            repo,
            FrameHost(
                eval_js=lambda js: self.eval_js(js),
                set_html=lambda html: self.set_html(html),
                parent_widget=lambda: self,
            ),
            on_saved=self._saved,
        )
        super().__init__(
            parent,
            title=t("Memory Stages — settings", "Memory Stages — cài đặt"),
            html=self._page.html(),
            handlers=dict(self._page.ops()),
            width=980,
            height=860,
        )

    def _saved(self) -> None:
        """Close as accepted — deferred: the save is answered from inside the page's callback."""
        from aqt.qt import QTimer

        QTimer.singleShot(0, self.accept)
