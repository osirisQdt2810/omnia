"""A plugin's button in Anki's bottom bar (:class:`BarButton`) and its look on a card (:class:`ButtonLook`).

Pure: no ``aqt``/``anki`` import.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any

from omnia.core.reviewer.web_injector import MESSAGE_PREFIX

# A state is put on the button as a class (``omnia-bar__btn--<state>``), so it is one CSS word.
_STATE = re.compile(r"(?:[a-z][a-z0-9_-]*)?\Z")
# A plugin's further button is named, after its plugin id in its id (``voice_answer.pron``).
_NAME = re.compile(r"[a-z][a-z0-9_]*\Z")


def button_id(plugin_id: str, name: str = "") -> str:
    """The id a button goes by in the bar: its plugin's id, or ``<plugin id>.<name>``.

    A plugin's first button has no name, so its id is the plugin id, as it was before a plugin
    could have two. A click routes to the plugin either way.

    Raises:
        ValueError: ``name`` is not one lower-case word (letters, digits, ``_``).
    """
    if not name:
        return plugin_id
    if not _NAME.match(name):
        raise ValueError(f"a button name is one lower-case word, got {name!r}")
    return f"{plugin_id}.{name}"


@dataclass(frozen=True)
class ButtonLook:
    """How a bar button looks on the card on screen, every word already in Omnia's language.

    Attributes:
        icon: The symbol drawn first, e.g. ``"🎤"``.
        label: Text after the icon, cut with an ellipsis when long; ``""`` for the icon alone.
        tip: What hovering it says, in a tip opened above the bar; ``""`` for none. A button
            with a panel opens its panel instead.
        state: One lower-case word the bar styles the button by (``"listening"``,
            ``"recording"``, ``"transcribing"``, ``"error"``); ``""`` or any other word for the
            plain look.
        enabled: False draws the button dimmed and ``aria-disabled``: a click does nothing,
            and hovering it still shows its tip, which should say what makes it available.
    """

    icon: str
    label: str = ""
    tip: str = ""
    state: str = ""
    enabled: bool = True

    def __post_init__(self) -> None:
        if not _STATE.match(self.state):
            raise ValueError(
                f"a button state is one lower-case word, got {self.state!r}"
            )


@dataclass(frozen=True)
class BarButton:
    """A plugin's button in the bottom bar, declared once on enable.

    Attributes:
        order: Where it sits after Anki's Edit, lowest first. The keys in use are listed in
            :mod:`omnia.core.reviewer.bottom_bar` (and ADR-038); two equal keys sort by plugin id.
        click_op: The plugin's own ``pycmd`` op a click sends, as ``omnia:<plugin>:<op>``
            (registered with the web injector like any other); ``""`` for none.
        panel: The plugin draws a panel in the card webview, marked
            ``data-omnia-panel="<plugin id>"``: hovering the button opens it above the bar and a
            click keeps it open (:class:`~omnia.core.reviewer.bottom_bar.popover.Popover`).
    """

    order: int
    click_op: str = ""
    panel: bool = False

    def spec(self, plugin_id: str, look: ButtonLook) -> dict[str, Any]:
        """What the bar's script draws for this button with ``look``, as JSON-ready values.

        Args:
            plugin_id: The button's id (:func:`button_id`): its plugin's id, or
                ``<plugin id>.<name>`` for a further button. A click sends the plugin's own op.
        """
        owner = plugin_id.partition(".")[0]
        return {
            "plugin": plugin_id,
            "order": self.order,
            "icon": look.icon,
            "label": look.label,
            "state": look.state,
            # The accessible name: the tip is what a hover would say, the label what is shown.
            "name": look.tip or look.label or look.icon,
            "click": (
                f"{MESSAGE_PREFIX}{owner}:{self.click_op}" if self.click_op else ""
            ),
            "panel": self.panel,
            "enabled": look.enabled,
        }
