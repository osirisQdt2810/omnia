"""The Cultivation page: both domains' status cards, drawn in Cultivation's pane.

Python pushes each card as it is computed (``window.cultivation.update``); the page asks for
work through ``pycmd`` ops. The Anki card is computed off the main thread by the plugin, the DSA
card on the main thread (a small JSON file and a replay), and the page polls for a changed feed so
a ``/commit-progress`` run in dsa-journey shows up without touching the page.

Drawn in the settings window, in Cultivation's own pane (``gui/embedded``), and by
:class:`~omnia.gui.cultivation.window.CultivationWindow` for a caller that still opens it as a
window. Only loaded inside Anki.
"""

from __future__ import annotations

import json
from collections.abc import Mapping
from pathlib import Path
from typing import TYPE_CHECKING, Any, Optional

from omnia.core.logging import get_logger
from omnia.gui.cultivation.html import build_cultivation_html
from omnia.gui.embedded import EmbeddedPage, FrameHost, PageOp

if TYPE_CHECKING:
    from omnia.plugins.cultivation import CultivationPlugin

logger = get_logger("cultivation")


class CultivationPage(EmbeddedPage):
    """Both domains' cards, redrawn whenever the plugin refreshes one.

    Args:
        plugin: The running Cultivation plugin: it computes the cards and tells its listeners.
        host: Where the page is drawn: each card is pushed into it.
    """

    def __init__(self, plugin: CultivationPlugin, host: FrameHost) -> None:
        self._plugin = plugin
        self._host = host
        self._feed_mtime: Optional[float] = None
        plugin.add_listener(self._push)

    def html(self) -> str:
        """The page's shell; the cards arrive once it asks (``refresh``)."""
        from aqt.theme import theme_manager

        return build_cultivation_html(dark=theme_manager.night_mode)

    def ops(self) -> Mapping[str, PageOp]:
        """Recompute both cards, poll the DSA feed, start counting over."""
        return {
            "refresh": self._refresh,
            "poll": self._poll,
            "start_over": self._start_over,
        }

    def close(self) -> None:
        """The page is gone: the plugin stops telling it about refreshes."""
        self._plugin.remove_listener(self._push)

    # -- pushing cards to the page --------------------------------------------------------

    def _push(self, domain: str, card: dict[str, Any]) -> None:
        self._host.eval_js(
            "window.cultivation && window.cultivation.update("
            f"{json.dumps(domain)}, {json.dumps(card, default=str)})"
        )

    # -- ops ------------------------------------------------------------------------------

    def _feed_path(self) -> Path:
        return self._plugin.settings.feed_path()

    def _current_mtime(self) -> Optional[float]:
        try:
            return self._feed_path().stat().st_mtime
        except OSError:
            return None

    def _refresh(self, _data: dict[str, Any]) -> bool:
        self._plugin.refresh_anki()
        self._feed_mtime = self._current_mtime()
        self._plugin.refresh_dsa()
        return True

    def _poll(self, _data: dict[str, Any]) -> bool:
        """Recompute DSA only when the feed file changed since the last look."""
        mtime = self._current_mtime()
        if mtime != self._feed_mtime:
            self._feed_mtime = mtime
            self._plugin.refresh_dsa()
            return True
        return False

    def _start_over(self, _data: dict[str, Any]) -> bool:
        """Forget the history and count from today, then redraw both cards."""
        self._plugin.start_over()
        self._plugin.refresh_anki()
        self._plugin.refresh_dsa()
        return True
