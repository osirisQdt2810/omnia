"""The Cultivation page: the vocabulary status card, drawn in Cultivation's pane.

Python pushes the card as it is computed (``window.cultivation.update``); the page asks for work
through ``pycmd`` ops. The card is computed off the main thread by the plugin.

The *How it counts* tab sets what Cultivation declares in its settings model (the start day,
the suspended cards): each a control, saved to its own key as it changes, with the words the
model declares for it, baked into the page (``window.__CV``).

Drawn in the settings window, in Cultivation's own pane (``gui/embedded``), and by
:class:`~omnia.gui.cultivation.window.CultivationWindow` for a caller that still opens it as a
window. Only loaded inside Anki.
"""

from __future__ import annotations

import json
from collections.abc import Mapping
from datetime import date
from typing import TYPE_CHECKING, Any

from omnia.core.i18n import t, tr
from omnia.core.logging import get_logger
from omnia.gui.cultivation.html import build_cultivation_html
from omnia.gui.embedded import EmbeddedPage, FrameHost, PageOp
from omnia.gui.settings.form.config_panel import HelpText

if TYPE_CHECKING:
    from omnia.plugins.progress.cultivation import CultivationPlugin

logger = get_logger("cultivation")


class CultivationPage(EmbeddedPage):
    """The vocabulary card, redrawn whenever the plugin refreshes it.

    Args:
        plugin: The running Cultivation plugin: it computes the card and tells its listeners.
        host: Where the page is drawn: the card is pushed into it.
    """

    #: Switched off, Cultivation computes nothing: its page goes with it.
    follows_feature = True

    #: The control each setting Cultivation declares is set with on the *How it counts* tab,
    #: by key; each is saved by the op of the same name. A test keeps it in step with the model.
    CONTROLS: Mapping[str, str] = {"start_date": "date", "include_suspended": "switch"}

    def __init__(self, plugin: CultivationPlugin, host: FrameHost) -> None:
        self._plugin = plugin
        self._host = host
        plugin.add_listener(self._push)

    def html(self) -> str:
        """The page's shell, its settings baked in; the card arrives once it asks (``refresh``)."""
        from aqt.theme import theme_manager

        return build_cultivation_html(
            dark=theme_manager.night_mode, settings=self.settings_payload()
        )

    def ops(self) -> Mapping[str, PageOp]:
        """Recompute the card, start counting over, set the start day or the suspended cards."""
        return {
            "refresh": self._refresh,
            "start_over": self._start_over,
            "start_date": self._on_start_date,
            "include_suspended": self._on_include_suspended,
        }

    def settings_payload(self) -> dict[str, Any]:
        """The settings the *How it counts* tab sets, as stored now.

        One entry per setting the model declares that has a control here, in the model's
        order: its key, its control, its label and help (the model's ``Text``, in Omnia's
        language) and its value. ``today`` is the last day the start day may be.
        """
        stored = self._plugin.settings
        return {
            "today": date.today().isoformat(),
            "fields": [
                {
                    "key": field.key,
                    "control": self.CONTROLS[field.key],
                    "label": tr(field.label),
                    # The row's line, and the whole explanation behind its ⓘ when it says more.
                    **HelpText(tr(field.help)).payload(),
                    "value": getattr(stored, field.key),
                }
                for field in self._plugin.config_schema()
                if field.key in self.CONTROLS
            ],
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

    def _on_start_date(self, data: dict[str, Any]) -> dict[str, Any]:
        """Count from the day picked (``YYYY-MM-DD``, not after today), then redraw the card."""
        try:
            day = date.fromisoformat(str(data.get("value", "")).strip())
        except ValueError:
            return {
                "error": t(
                    "Pick a day in the calendar.", "Hãy chọn một ngày trong lịch."
                )
            }
        if day > date.today():
            return {
                "error": t(
                    "The start day cannot be after today.",
                    "Ngày bắt đầu không thể sau hôm nay.",
                )
            }
        self._plugin.count_from(day)
        self._plugin.refresh_anki()
        return {"saved": True, "value": day.isoformat()}

    def _on_include_suspended(self, data: dict[str, Any]) -> dict[str, Any]:
        """Count suspended and buried cards, or not, then redraw the card."""
        include = bool(data.get("value"))
        self._plugin.count_suspended(include)
        self._plugin.refresh_anki()
        return {"saved": True, "value": include}
