"""The AI settings as a window of its own, for the callers that still open it as one.

A thin :class:`~omnia.gui.shell.kit.web_dialog.WebDialog` shell around
:class:`~omnia.gui.intelligence.settings.page.AiSettingsPage`, which is also what the AI category's
settings pane draws inside the settings window. Not a FeaturePlugin: it is reached from Smart
Notes' links to a subtab, and it works whichever AI features are switched on. Only loaded inside
Anki.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from omnia.core.language.i18n import t
from omnia.gui.intelligence.settings.page import AiSettingsPage
from omnia.gui.shell.kit.embedded import FrameHost
from omnia.gui.shell.kit.web_dialog import WebDialog

if TYPE_CHECKING:
    from omnia.core.components.config import ConfigRepository


class AiSettingsDialog(WebDialog):
    """The shared AI settings window, opened on one of its subtabs."""

    def __init__(
        self, repo: ConfigRepository, parent: Any = None, *, tab: str = ""
    ) -> None:
        # Built BEFORE super().__init__ because the handler map is the page's ops; eval_js /
        # parent_widget resolve at call time, once the webview exists.
        self._page = AiSettingsPage(
            repo,
            FrameHost(
                eval_js=lambda js: self.eval_js(js),
                set_html=lambda html: self.set_html(html),
                parent_widget=lambda: self,
            ),
            tab=tab,
        )
        super().__init__(
            parent,
            title=_window_title(),
            html=self._page.html(),
            handlers=dict(self._page.ops()),
            width=820,
            height=640,
        )

    def closeEvent(self, evt: Any) -> None:  # noqa: N802 (Qt override name)
        """Let the page go before the window: the playground's recording stops, its take goes.

        The settings window's panes call the page's ``close`` themselves; this window is the
        other way the page is shown (Smart Notes' links), so it must do the same.
        """
        self._page.close()
        super().closeEvent(evt)

    def reject(self) -> None:
        """Esc closes the window without a close event: let the page go here too."""
        self._page.close()
        super().reject()

    def relanguage(self) -> None:
        """Redraw the window in Omnia's current language (the settings window's EN | VI).

        A fresh render rather than a patch: every word on the page is baked when it is built.
        """
        self.setWindowTitle(_window_title())
        self.set_html(self._page.html())


def _window_title() -> str:
    return t("Omnia — Settings", "Omnia — Cài đặt")


def open_ai_settings(
    repo: ConfigRepository, parent: Any = None, *, tab: str = ""
) -> None:
    """Open the window modally on ``tab``; returns once it is closed.

    Modal, like the Sync panel, so a caller can refresh what the window may have changed (an
    endpoint added, a default picked) the moment it returns. A caller inside a webview bridge
    callback must defer this call with a 0ms timer: a webview dialog opened synchronously from
    there loads but never composites, which reads as a blank window.
    """
    AiSettingsDialog(repo, parent, tab=tab).exec()
