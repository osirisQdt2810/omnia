"""The Cultivation page: the vocabulary status card, drawn in Cultivation's pane.

Python pushes the card as it is computed (``window.cultivation.update``); the page asks for work
through ``pycmd`` ops. The card is computed off the main thread by the plugin.

The *How it counts* tab sets what Cultivation declares in its settings model (the start day,
the suspended cards): each a control, saved to its own key as it changes, with the words the
model declares for it, baked into the page (``window.__CV``).

Drawn in the settings window, in Cultivation's own pane (``gui/shell/kit/embedded``), and by
:class:`~omnia.gui.progress.cultivation.dialog.CultivationWindow` for a caller that still opens it as a
window. Only loaded inside Anki.

Switched off, the pane still draws it, as every other feature's pane draws its settings while
off ("You can still set it up"): the *How it counts* tab reads and writes Cultivation's settings
in its config (:class:`_StoredSettings`), and the card says the level comes once it is on.
Nothing is counted until then, so there is no history to start over.

The page's markup (:func:`build_cultivation_html`) is a shell the script fills from the status
card: the page draws itself from JSON (``window.cultivation.update(domain, card)``) rather than
being re-rendered from Python, because the card arrives from a background read, and a whole-page
reload would throw away whatever tab and scroll position the user is on.
"""

from __future__ import annotations

import json
from collections.abc import Mapping
from datetime import date
from typing import TYPE_CHECKING, Any, Optional

from omnia.core.components.logs import get_logger
from omnia.core.language.i18n import t, tr
from omnia.gui.shell.kit.assets import (
    info_marker,
    read_asset,
    script_safe,
    with_i18n,
    with_sender,
    with_tokens,
)
from omnia.gui.shell.kit.embedded import EmbeddedPage, FrameHost, PageOp
from omnia.gui.shell.settings.categories import feature_style
from omnia.gui.shell.settings.form import HelpText

if TYPE_CHECKING:
    from omnia.plugins.progress.cultivation import CultivationPlugin

logger = get_logger("cultivation")

#: Its config section (its plugin id).
_SECTION = "cultivation"


def build_cultivation_html(*, dark: bool, settings: Mapping[str, Any]) -> str:
    """Build the complete Cultivation page, on Omnia's tokens and in Cultivation's own hue.

    ``settings`` is what its *How it counts* tab sets (``CultivationPage.settings_payload``),
    baked in as ``window.__CV``. The ⓘ a setting's name carries (``gui/shell/kit/web/info-marker.*``)
    comes before the page's own sheet and script.
    """
    info_css, info_js = info_marker()
    return read_asset(__file__, "web", "page.html").format(
        theme_class="omnia-dark" if dark else "omnia-light",
        hue=feature_style("cultivation", "Progress").hue,
        css=with_tokens(info_css + "\n" + read_asset(__file__, "web", "page.css")),
        payload=script_safe(json.dumps(settings)),
        js=with_i18n(
            with_sender(info_js + "\n" + read_asset(__file__, "web", "page.js"))
        ),
    )


class _StoredSettings:
    """Cultivation's settings while it is off: read from and written to its config section.

    The plugin writes through its context, which it has only while it runs; switched off, the
    page writes here instead, and the plugin reads the result the next time it starts.
    """

    def __init__(self, repo: Any) -> None:
        self._repo = repo

    @property
    def settings(self) -> Any:
        from omnia.plugins.progress.cultivation.config import CultivationSettings

        stored = self._repo.feature_settings(_SECTION)
        return (
            stored if isinstance(stored, CultivationSettings) else CultivationSettings()
        )

    def count_from(self, day: date) -> None:
        self._repo.update_section(_SECTION, {"start_date": day.isoformat()})

    def count_suspended(self, include: bool) -> None:
        self._repo.update_section(_SECTION, {"include_suspended": include})


class CultivationPage(EmbeddedPage):
    """The vocabulary card, redrawn whenever the plugin refreshes it.

    Args:
        plugin: The Cultivation plugin: running, it computes the card and tells its listeners.
        host: Where the page is drawn: the card is pushed into it.
        repo: The config, where the settings are written while the plugin is off.
        running: Whether the plugin runs; off, nothing is counted and the settings go to
            ``repo``.
    """

    #: Switched off, Cultivation computes nothing: its page goes with it.
    follows_feature = True

    #: The control each setting Cultivation declares is set with on the *How it counts* tab,
    #: by key; each is saved by the op of the same name. A test keeps it in step with the model.
    CONTROLS: Mapping[str, str] = {"start_date": "date", "include_suspended": "switch"}

    def __init__(
        self,
        plugin: CultivationPlugin,
        host: FrameHost,
        *,
        repo: Optional[Any] = None,
        running: bool = True,
    ) -> None:
        self._plugin = plugin
        self._host = host
        self._running = running or repo is None
        # Where the settings are read and written: the plugin while it runs, else its config.
        self._setup: Any = plugin if self._running else _StoredSettings(repo)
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
        stored = self._setup.settings
        return {
            "today": date.today().isoformat(),
            # Off, nothing is counted: no card, no history to start over.
            "running": self._running,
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
        if not self._running:
            self._push("anki", {"domain": "anki", "off": True})
            return True
        self._plugin.refresh_anki()
        return True

    def _start_over(self, _data: dict[str, Any]) -> bool:
        """Forget the history and count from today, then redraw the card (only while on)."""
        if not self._running:
            return False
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
        self._setup.count_from(day)
        self._refresh({})
        return {"saved": True, "value": day.isoformat()}

    def _on_include_suspended(self, data: dict[str, Any]) -> dict[str, Any]:
        """Count suspended and buried cards, or not, then redraw the card."""
        include = bool(data.get("value"))
        self._setup.count_suspended(include)
        self._refresh({})
        return {"saved": True, "value": include}
