"""Voice Answer's card webview scripts, built from ``gui/reviewing/voice_answer/web`` (pure).

:class:`VoiceView` builds them. Every value reaches a script as JSON (``json.dumps``), never by
string concatenation, and the scripts write it with ``textContent``: a transcript is whatever
the learner said. The 🎤 button that draws through them is :mod:`.record_button`.

The answer panel is drawn as its card's "Answer panel" says: Full (every line), Compact (what
was heard and the verdict mark on one line; with AI feedback, a "More" toggle opening the full
panel under it) or Off (nothing drawn; the template contract is still published).
"""

from __future__ import annotations

import json
from typing import Any

import omnia.gui.reviewing.voice_answer as _gui
from omnia.core.language.i18n import Text, tr
from omnia.core.reviewer.placement.corner import corner_css
from omnia.gui.shell.kit.assets import ScriptSections, read_asset
from omnia.plugins.reviewing.voice_answer.listening.answer_side.fields import (
    FULL,
    PANELS,
)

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
    "heard_all": Text("heard: {text}", "đã nghe: {text}"),
    # The Compact panel's verdict mark (a "no_answer" verdict reads :data:`LABELS`' own), and
    # its toggle opening the full panel when AI feedback is on.
    "verdict_correct": Text("✓ Correct", "✓ Đúng"),
    "verdict_incorrect": Text("✗ Not quite", "✗ Chưa đúng"),
    "more": Text("More", "Xem thêm"),
    "less": Text("Less", "Thu gọn"),
}
#: The heading of the line a card its own page answered shows on its back.
HEARD_LABEL = Text("Heard:", "Đã nghe:")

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


_JS = ScriptSections(_gui.__file__, "web", "voice.js")
#: Runs a snippet once Anki has drawn the card. Anki's ``_showAnswer`` swaps ``#qa`` in a queued
#: action, only after the back's images and ``@import`` stylesheets have loaded (up to most of a
#: second), so anything appended to ``#qa`` right after ``reviewer_did_show_answer`` is wiped. The
#: snippet joins the same queue. The ``try`` is load-bearing: a throw would reject Anki's queue
#: and stop every later card from being drawn. Outside a reviewer page it runs at once.
_AFTER_RENDER = (
    "(function (run) {\n"
    '  if (typeof _queueAction === "function") {\n'
    "    _queueAction(function () {\n"
    '      try { run(); } catch (e) { console.error("omnia voice_answer:", e); }\n'
    "    });\n"
    "  } else {\n"
    "    run();\n"
    "  }\n"
    "})(function () {\n"
)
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
    def retry_js(armed: bool) -> str:
        """Say whether listening waits to listen again after a silence: while it does, any key
        or click in the card is a takeover (:meth:`watch_js`)."""
        return _JS["RETRY"].replace("__ARMED__", json.dumps(bool(armed)))

    @staticmethod
    def remove_js() -> str:
        """Take the button, the panel and ``window.omniaVoice`` off the page."""
        return _JS["REMOVE"]

    @staticmethod
    def render_js(payload: dict[str, Any], panel: str = FULL) -> str:
        """Publish ``payload`` to the template and draw the answer panel as ``panel`` (its
        card's "Answer panel": Full, Compact or Off; an unknown one is Full), unless the
        template draws it."""
        labels = {key: tr(text) for key, text in LABELS.items()}
        return VoiceView.after_render(
            _JS["RENDER"]
            .replace("__PAYLOAD__", json.dumps({**payload, "labels": labels}))
            .replace("__PANEL__", json.dumps(panel if panel in PANELS else FULL))
        )

    @staticmethod
    def heard_js(text: str) -> str:
        """Say what was heard, in one line where the back starts (a card its page answered)."""
        return VoiceView.after_render(
            _JS["HEARD"]
            .replace("__LABEL__", json.dumps(tr(HEARD_LABEL)))
            .replace("__TEXT__", json.dumps(text))
        )

    @staticmethod
    def after_render(js: str) -> str:
        """``js``, run once Anki has put the card in ``#qa`` (see :data:`_AFTER_RENDER`)."""
        return f"{_AFTER_RENDER}{js}\n}});"
