"""The guide windows one window has opened: one per feature, raised when asked for again.

Kept for the windows that are not panes of the settings window yet (the Sample Library, and the
AI settings window Smart Notes opens): a second press raises the window that is already open
instead of stacking another, and a closed window is forgotten. Everywhere else a guide is read
inside its pane (decision item 15).

Qt is imported only when a window is actually opened, so an opener can build this up front.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any, Optional, Union

from omnia.core.language.guides import GuideCatalog

if TYPE_CHECKING:
    from omnia.core.plugin import FeaturePlugin


class GuideWindows:
    """The open guide window per feature, for one opener.

    Args:
        catalog: The guides to read; the shipped ones when omitted (built on first use).
    """

    def __init__(self, *, catalog: Optional[GuideCatalog] = None) -> None:
        self._catalog = catalog
        self._open: dict[str, Any] = {}

    @property
    def catalog(self) -> GuideCatalog:
        """The guides these windows read (also what decides whether a Details button shows)."""
        if self._catalog is None:
            self._catalog = GuideCatalog(GuideCatalog.default_root())
        return self._catalog

    def show(
        self,
        plugin: Union[FeaturePlugin, type[FeaturePlugin]],
        parent: Any = None,
    ) -> None:
        """Raise ``plugin``'s open guide window, or open one (a child of ``parent``)."""
        shown = self._open.get(plugin.id)
        if shown is not None:
            shown.raise_()
            shown.activateWindow()
            return
        from omnia.gui.shell.guides.dialog import open_plugin_guide

        window = open_plugin_guide(plugin, parent, catalog=self.catalog)
        if window is not None:
            self._open[plugin.id] = window
            window.finished.connect(
                lambda _result, pid=plugin.id: self._open.pop(pid, None)
            )
