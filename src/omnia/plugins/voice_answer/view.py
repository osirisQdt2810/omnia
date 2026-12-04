"""Voice Answer in the reviewer, as the learner sees it (pure).

* :class:`VoiceView` — the card webview's scripts, built from ``gui/voice_answer/web``. Every
  value reaches a script as JSON (``json.dumps``), never by string concatenation, and the scripts
  write it with ``textContent``: a transcript is whatever the learner said.
* :class:`RecordButton` — the 🎤 button wherever it is: in a corner of the card
  (:class:`CardRecordButton`) or in Anki's bottom bar (:class:`BarRecordButton`, ADR-038). The
  controller says which state the button is in; the button says it where it is.
"""

from __future__ import annotations

import json
from abc import ABC, abstractmethod
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any, Optional

import omnia.gui.voice_answer as _gui
from omnia.core.i18n import Text, tr
from omnia.core.reviewer.bottom_bar import BottomBar, ButtonLook
from omnia.core.reviewer.corner import corner_css
from omnia.gui.assets import read_asset

#: The answer panel's headings. Here rather than in the script so all wording stays in Python;
#: :meth:`VoiceView.render_js` hands the script each one in the interface language.
LABELS = {
    "heard": Text("You said:", "Bạn đã nói:"),
    "paraphrased": Text("(in other words)", "(nói cách khác)"),
    "similarity": Text(
        "Meaning close to the model answer:", "Độ gần nghĩa với đáp án mẫu:"
    ),
    "feedback": Text("AI feedback:", "Nhận xét của AI:"),
    # One line per slower check still running (``VoiceResult.pending``), so a panel drawn before
    # the meaning check (whose first run downloads its model) does not look finished.
    "pending_meaning": Text("Checking the meaning…", "Đang kiểm tra nghĩa…"),
    "pending_feedback": Text("Asking the AI for feedback…", "Đang nhờ AI nhận xét…"),
}

IDLE = "idle"
RECORDING = "recording"
TRANSCRIBING = "transcribing"
ERROR = "error"

#: The button's symbol.
ICON = "🎤"
#: Its corner on the card when it is not in the bar: where it always sat before the bar.
DEFAULT_CORNER = "bottom_left"


def _sections() -> dict[str, str]:
    text = read_asset(_gui.__file__, "web", "voice.js")
    sections: dict[str, str] = {}
    for block in text.split("// ===")[1:]:
        header, _, body = block.partition("\n")
        sections[header.strip().rstrip("=")] = body.strip()
    return sections


_JS = _sections()
#: The corner rules shared by every corner widget, then the button's and the panel's own look.
CSS = corner_css("#omnia-voice-btn", "omnia-voice-at--") + read_asset(
    _gui.__file__, "web", "voice.css"
)


class VoiceView:
    """Builds the snippets the plugin evaluates in the reviewer."""

    @staticmethod
    def button_js(show: bool, corner: str = DEFAULT_CORNER) -> str:
        """Create (once) the microphone button in ``corner``; ``show`` False keeps it hidden."""
        return (
            _JS["BUTTON"]
            .replace("__SHOW__", json.dumps(bool(show)))
            .replace("__CORNER__", json.dumps(corner))
        )

    @staticmethod
    def state_js(phase: str, text: str = "", title: str = "") -> str:
        """Put the button in ``phase`` (idle/recording/transcribing/error) with a label."""
        state = {"phase": phase, "text": text, "title": title}
        return _JS["STATE"].replace("__STATE__", json.dumps(state))

    @staticmethod
    def fill_js(text: str, submit: bool) -> str:
        """Type ``text`` into Anki's answer box, then (``submit``) answer as Enter would."""
        return (
            _JS["FILL"]
            .replace("__TEXT__", json.dumps(text))
            .replace("__SUBMIT__", json.dumps(bool(submit)))
        )

    @staticmethod
    def remove_js() -> str:
        """Take the button, the panel and ``window.omniaVoice`` off the page."""
        return _JS["REMOVE"]

    @staticmethod
    def render_js(payload: dict[str, Any]) -> str:
        """Publish ``payload`` to the template and draw the answer panel (unless it does)."""
        labels = {key: tr(text) for key, text in LABELS.items()}
        return _JS["RENDER"].replace(
            "__PAYLOAD__", json.dumps({**payload, "labels": labels})
        )


# ponytail: this module holds both the card scripts and the RecordButton strategy below, inside a
# flat package of 13 modules -- when voice_answer is layered (domain/services/integration/ui, the
# restructure series), move ButtonState, RecordButton and its two buttons to a ui/ module of
# their own.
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

    def draw(self, state: Optional[ButtonState] = None) -> str:
        if state is not None:
            self.push(state)
        return ""

    def push(self, state: ButtonState) -> None:
        look = ButtonLook(ICON, state.text, state.title, state.phase)
        self._bar.show(self._plugin_id, look)
