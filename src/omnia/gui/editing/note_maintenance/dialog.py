"""Note Maintenance's settings as a window of its own, for a caller that still opens it as one.

A thin :class:`~omnia.gui.shell.kit.web_dialog.WebDialog` shell around
:class:`~omnia.gui.editing.note_maintenance.page.NoteMaintenancePage`, which is what Note Maintenance's
pane draws inside the settings window. The page saves as it changes; closing the window first
saves what still waits, and it closes as accepted once anything was saved, so the caller
re-applies the feature. Only loaded inside Anki.
"""

from __future__ import annotations

from typing import Any

from omnia.core.language.i18n import t
from omnia.gui.editing.note_maintenance.page import NoteMaintenancePage
from omnia.gui.shell.kit.embedded import FrameHost
from omnia.gui.shell.kit.web_dialog import WebDialog

#: What closing the window runs first: the page saves what still waits, then asks to close.
_FLUSH_THEN_CLOSE = (
    "window.omniaFlush(function () { omniaSend('note_maintenance', 'close', {}); });"
)


class NoteMaintenanceSettingsDialog(WebDialog):
    """Note Maintenance's settings: the note types a run covers, their tasks and options."""

    def __init__(self, repo: Any, parent: Any = None) -> None:
        self._wrote = False
        self._page = NoteMaintenancePage(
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
            title=t("Note Maintenance — settings", "Note Maintenance — cài đặt"),
            html=self._page.html(),
            handlers={**self._page.ops(), "close": self._on_close},
            width=980,
            height=640,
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
        """Closed any way at all: accepted once anything was saved, so it is re-applied."""
        super().done(1 if self._wrote else result)
