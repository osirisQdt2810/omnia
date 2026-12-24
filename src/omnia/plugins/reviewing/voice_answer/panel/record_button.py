"""The 🎤 button, wherever it is drawn (pure).

:class:`RecordButton` is the strategy the controller drives: it says which state the button is
in (:class:`ButtonState`), and the button says it where it is, in a corner of the card
(:class:`CardRecordButton`, through the card webview's scripts) or in Anki's bottom bar
(:class:`BarRecordButton`, ADR-038).
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import Callable
from dataclasses import dataclass
from typing import Optional

from omnia.core.reviewer.bottom_bar import BarButton, BottomBar, ButtonLook
from omnia.plugins.reviewing.voice_answer.panel.view import VoiceView

#: The button's symbol.
ICON = "🎤"
#: Its place in the bottom bar: first after Edit, before Grading Status' ⚖ (20) (ADR-038).
BAR_ORDER = 10


@dataclass(frozen=True)
class ButtonState:
    """What the 🎤 button says: its phase, a short label and what hovering it explains."""

    phase: str
    text: str = ""
    title: str = ""


class RecordButton(ABC):
    """The 🎤 button, wherever it is drawn."""

    @abstractmethod
    def draw(self, state: Optional[ButtonState] = None) -> str:
        """Draw the button for a card being shown, in ``state`` (None: as it is).

        Returns the JS the card webview runs for it, ``""`` when it is not drawn there.
        """

    @abstractmethod
    def push(self, state: ButtonState) -> None:
        """Show ``state`` now, between two card shows."""


class CardRecordButton(RecordButton):
    """The button in a corner of the card webview (hidden when ``show`` is off).

    Args:
        eval_js: Runs JS in the card webview.
        show: Whether the button is visible; the shortcut works either way.
        corner: The corner it sits in.
    """

    def __init__(
        self, eval_js: Callable[[str], None], *, show: bool, corner: str
    ) -> None:
        self._eval = eval_js
        self._show = show
        self._corner = corner

    def draw(self, state: Optional[ButtonState] = None) -> str:
        js = VoiceView.button_js(self._show, self._corner)
        if state is not None:
            js += VoiceView.state_js(state.phase, state.text, state.title)
        return js

    def push(self, state: ButtonState) -> None:
        self._eval(VoiceView.state_js(state.phase, state.text, state.title))


class BarRecordButton(RecordButton):
    """The button in Anki's bottom bar, after Edit: drawn by the bar, nothing in the card.

    Its label is the phase's words (``Recording…``); the title is the tip hovering it shows,
    above the bar.
    """

    def __init__(self, bar: BottomBar, plugin_id: str) -> None:
        self._bar = bar
        self._plugin_id = plugin_id

    @classmethod
    def added(cls, bar: BottomBar, plugin_id: str) -> BarRecordButton:
        """The button, put in ``bar``; a click on it sends the plugin's ``toggle``."""
        bar.add_button(plugin_id, BarButton(order=BAR_ORDER, click_op="toggle"))
        return cls(bar, plugin_id)

    def draw(self, state: Optional[ButtonState] = None) -> str:
        if state is not None:
            self.push(state)
        return ""

    def push(self, state: ButtonState) -> None:
        look = ButtonLook(ICON, state.text, state.title, state.phase)
        self._bar.show(self._plugin_id, look)
