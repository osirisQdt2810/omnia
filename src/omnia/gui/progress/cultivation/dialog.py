"""Cultivation as a window of its own, for a caller that still opens it as one.

A thin :class:`~omnia.gui.shell.kit.web_dialog.WebDialog` shell around
:class:`~omnia.gui.progress.cultivation.page.CultivationPage`, which is what Cultivation's pane draws
inside the settings window. Only loaded inside Anki.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from omnia.gui.progress.cultivation.page import CultivationPage
from omnia.gui.shell.kit.embedded import FrameHost
from omnia.gui.shell.kit.web_dialog import WebDialog

if TYPE_CHECKING:
    from omnia.plugins.progress.cultivation import CultivationPlugin


class CultivationWindow(WebDialog):
    """Tools → Cultivation."""

    def __init__(self, plugin: CultivationPlugin, parent: Any = None) -> None:
        self._page = CultivationPage(
            plugin,
            FrameHost(
                eval_js=lambda js: self.eval_js(js),
                set_html=lambda html: self.set_html(html),
                parent_widget=lambda: self,
            ),
        )
        super().__init__(
            parent,
            title="Cultivation",
            html=self._page.html(),
            handlers=dict(self._page.ops()),
            width=900,
            height=720,
        )
        self.resize(980, 780)

    def done(self, result: int) -> None:
        self._page.close()
        super().done(result)

    def closeEvent(self, evt: Any) -> None:  # noqa: N802 (Qt override name)
        self._page.close()
        super().closeEvent(evt)
