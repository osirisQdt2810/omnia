"""The guide windows one window has opened: one per feature, raised when asked for again.

Shared by the settings page's Details buttons and the AI settings window's Per feature cards, so
both keep the same rules: a second press raises the window that is already open instead of
stacking another, a closed window is forgotten, and the opener is told when the reader switches
Omnia's language in it (its EN | VI), so it can redraw itself.

Qt is imported only when a window is actually opened, so an opener can build this up front.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import TYPE_CHECKING, Any, Optional, Union

from omnia.gui.guides.catalog import GuideCatalog

if TYPE_CHECKING:
    from omnia.core.config import ConfigRepository
    from omnia.core.plugin import FeaturePlugin


class GuideWindows:
    """The open guide window per feature, for one opener.

    Args:
        repo: The config repository the windows read and write Omnia's language through.
        catalog: The guides to read; the shipped ones when omitted (built on first use).
        on_language: Called after the reader switches the language inside a window — the
            opener's own redraw.
    """

    def __init__(
        self,
        repo: ConfigRepository,
        *,
        catalog: Optional[GuideCatalog] = None,
        on_language: Optional[Callable[[], None]] = None,
    ) -> None:
        self._repo = repo
        self._catalog = catalog
        self._on_language = on_language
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
        from omnia.gui.guides.dialog import open_plugin_guide

        window = open_plugin_guide(
            plugin,
            self._repo,
            parent,
            catalog=self.catalog,
            on_language=self._on_language,
        )
        if window is not None:
            self._open[plugin.id] = window
            window.finished.connect(
                lambda _result, pid=plugin.id: self._open.pop(pid, None)
            )
