"""Smart Notes as a window of its own, for a caller that still opens it as one.

A thin :class:`~omnia.gui.shell.kit.web_dialog.WebDialog` shell around
:class:`~omnia.gui.intelligence.smart_notes.page.SmartNotesPage`, which is what Smart Notes' pane
draws inside the settings window: the per-note-type table (base field, decks, and for every other
field whether to generate it, its prompt, its tool chain, its provider and model or voice), the
⚙ Options modal, and the link to the AI settings. Cancel closes the window. Only loaded inside
Anki.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from omnia.gui.intelligence.smart_notes.page import SmartNotesPage
from omnia.gui.shell.kit.embedded import FrameHost
from omnia.gui.shell.kit.web_dialog import WebDialog

if TYPE_CHECKING:
    from omnia.core.components.config import ConfigRepository


class SmartNotesDialog(WebDialog):
    """Per-note-type Smart Notes table, in a window of its own."""

    def __init__(self, repo: ConfigRepository, parent: Any = None) -> None:
        # Built BEFORE super().__init__ because the handlers are the page's ops; eval_js /
        # parent_widget resolve at call time, once the webview exists.
        self._page = SmartNotesPage(
            repo,
            FrameHost(
                eval_js=lambda js: self.eval_js(js),
                set_html=lambda html: self.set_html(html),
                parent_widget=lambda: self,
            ),
            on_cancel=lambda _note_type: self.reject(),
        )
        super().__init__(
            parent,
            title="Smart Notes ✨",
            html=self._page.html(),
            handlers=dict(self._page.ops()),
            width=1040,
            height=640,
        )

    def closeEvent(self, evt: Any) -> None:  # noqa: N802 (Qt override name)
        """Drop anything the session staged, then let the base tear the webview down."""
        self._page.close()
        super().closeEvent(evt)
