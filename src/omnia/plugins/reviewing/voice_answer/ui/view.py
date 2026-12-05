"""Voice Answer's card webview scripts, built from ``gui/voice_answer/web`` (pure).

:class:`VoiceView` builds them. Every value reaches a script as JSON (``json.dumps``), never by
string concatenation, and the scripts write it with ``textContent``: a transcript is whatever
the learner said. The 🎤 button that draws through them is :mod:`.record_button`.
"""

from __future__ import annotations

import json
from typing import Any

import omnia.gui.voice_answer as _gui
from omnia.core.i18n import Text, tr
from omnia.core.reviewer.placement.corner import corner_css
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
    # Where the transcript goes when a hands-free listen heard nothing in time.
    "no_answer": Text("No answer", "Không có câu trả lời"),
}

IDLE = "idle"
RECORDING = "recording"
TRANSCRIBING = "transcribing"
ERROR = "error"
#: Hands-free (Auto mode): the card's own audio is still playing; the microphone is not open.
WAITING = "waiting"
#: Hands-free: the microphone is open and nothing has been said yet.
LISTENING = "listening"
#: Hands-free: nothing was said in time; the answer was empty (a look, not a phase).
NO_ANSWER = "no_answer"

#: Its corner on the card when it is not in the bar: where it always sat before the bar.
DEFAULT_CORNER = "bottom_left"


def _sections(name: str = "voice.js") -> dict[str, str]:
    """The ``// ===NAME===`` sections of one script under ``gui/voice_answer/web``."""
    text = read_asset(_gui.__file__, "web", name)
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
    def watch_js() -> str:
        """Install (once) what tells Python of Esc and of a click or a key in the card."""
        return _JS["WATCH"]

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
