"""Note Maintenance's settings as a window of its own, for a caller that still opens it as one.

A thin :class:`~omnia.gui.shell.kit.web_dialog.WebDialog` shell around
:class:`~omnia.gui.editing.note_maintenance.page.NoteMaintenancePage`, which is what Note Maintenance's
pane draws inside the settings window. A save closes the window as accepted, so the caller
re-applies the feature as it did after the old dialog's Save. Only loaded inside Anki.
"""

from __future__ import annotations

from typing import Any

from omnia.core.language.i18n import t
from omnia.gui.editing.note_maintenance.page import NoteMaintenancePage
from omnia.gui.shell.kit.embedded import FrameHost
from omnia.gui.shell.kit.web_dialog import WebDialog


class NoteMaintenanceSettingsDialog(WebDialog):
    """Note Maintenance's settings: the note types a run covers, their tasks and options."""

    def __init__(self, repo: Any, parent: Any = None) -> None:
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
            handlers=dict(self._page.ops()),
            width=980,
            height=640,
        )

    def _saved(self) -> None:
        """Close as accepted — deferred: the save is answered from inside the page's callback."""
        from aqt.qt import QTimer

        QTimer.singleShot(0, self.accept)
