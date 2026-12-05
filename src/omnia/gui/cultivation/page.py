"""The Cultivation page: the vocabulary status card, drawn in Cultivation's pane.

Python pushes the card as it is computed (``window.cultivation.update``); the page asks for work
through ``pycmd`` ops. The card is computed off the main thread by the plugin.

Drawn in the settings window, in Cultivation's own pane (``gui/embedded``), and by
:class:`~omnia.gui.cultivation.window.CultivationWindow` for a caller that still opens it as a
window. Only loaded inside Anki.
"""

from __future__ import annotations

import json
from collections.abc import Mapping
from typing import TYPE_CHECKING, Any

from omnia.core.logging import get_logger
from omnia.gui.cultivation.html import build_cultivation_html
from omnia.gui.embedded import EmbeddedPage, FrameHost, PageOp

if TYPE_CHECKING:
    from omnia.plugins.cultivation import CultivationPlugin

logger = get_logger("cultivation")


class CultivationPage(EmbeddedPage):
    """The vocabulary card, redrawn whenever the plugin refreshes it.

    Args:
        plugin: The running Cultivation plugin: it computes the card and tells its listeners.
        host: Where the page is drawn: the card is pushed into it.
    """

    #: Switched off, Cultivation computes nothing: its page goes with it.
    follows_feature = True

    def __init__(self, plugin: CultivationPlugin, host: FrameHost) -> None:
        self._plugin = plugin
        self._host = host
        plugin.add_listener(self._push)

    def html(self) -> str:
        """The page's shell; the card arrives once it asks (``refresh``)."""
        from aqt.theme import theme_manager

        return build_cultivation_html(dark=theme_manager.night_mode)

    def ops(self) -> Mapping[str, PageOp]:
        """Recompute the card, start counting over."""
        return {
            "refresh": self._refresh,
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

    def _refresh(self, _data: dict[str, Any]) -> bool:
        self._plugin.refresh_anki()
        return True

    def _start_over(self, _data: dict[str, Any]) -> bool:
        """Forget the history and count from today, then redraw the card."""
        self._plugin.start_over()
        self._plugin.refresh_anki()
        return True
