"""What the 🎤 button and a tooltip tell the learner about a take (:class:`TakeFeedback`)."""

from __future__ import annotations

from omnia.core.language.i18n import shortcut_label, t
from omnia.core.reviewer.voice_input import NUMBER, ORDER
from omnia.plugins.reviewing.voice_answer.config import VoiceAnswerSettings
from omnia.plugins.reviewing.voice_answer.panel.record_button import (
    ButtonState,
    RecordButton,
)
from omnia.plugins.reviewing.voice_answer.panel.view import (
    ERROR,
    IDLE,
    LISTENING,
    NO_ANSWER,
    WAITING,
)
from omnia.plugins.reviewing.voice_answer.reviewer.bridge import ReviewerBridge

#: How the button marks a take on the back of a card: right, or not.
_RIGHT, _WRONG = "✓", "✗"  # i18n: keep (marks, not words)


def short(text: str, limit: int = 48) -> str:
    """``text`` cut to ``limit`` characters with an ellipsis, for the button's label."""
    return text if len(text) <= limit else text[: limit - 1].rstrip() + "…"


class TakeFeedback:
    """The button's state and the tooltips of a take, every word in Omnia's language.

    Args:
        settings: The plugin's settings snapshot (its shortcut is named in the words).
        button: Where the 🎤 button is drawn.
        bridge: The reviewer operations (its tooltip).
    """

    def __init__(
        self,
        settings: VoiceAnswerSettings,
        button: RecordButton,
        bridge: ReviewerBridge,
    ) -> None:
        self._settings = settings
        self._button = button
        self._bridge = bridge

    def push(self, phase: str, text: str, title: str = "") -> None:
        """Show the button in ``phase`` with ``text`` (its label) and ``title`` (its tip)."""
        self._button.push(ButtonState(phase, text, title))

    def idle_state(self) -> ButtonState:
        """The button at rest: it says how to answer by voice."""
        return ButtonState(
            IDLE,
            "",
            t(
                "Answer by voice ({shortcut})",
                "Trả lời bằng giọng nói ({shortcut})",
                shortcut=shortcut_label(self._settings.shortcut),
            ),
        )

    def heard(self, text: str) -> None:
        """The answer was taken: the button shows what was heard."""
        self.push(IDLE, short(text), t("Heard: {text}", "Đã nghe: {text}", text=text))

    def judged(self, text: str, right: bool) -> None:
        """A take was checked: the button shows what was heard, marked ✓ or ✗, while the back
        says its result, until it listens again or moves on (or, on a question answered over
        its audio, until that audio ends and the answer is delivered)."""
        mark = _RIGHT if right else _WRONG
        self.push(
            WAITING,
            f"{mark} {short(text)}".rstrip(),
            t("Heard: {text}", "Đã nghe: {text}", text=text),
        )

    def opening(self) -> None:
        """The microphone is opening and measures the room: a word said now may be missed, so
        the button still says to wait (ADR-141)."""
        self.push(
            WAITING,
            t("Waiting…", "Đang chờ…"),
            t(
                "The microphone is getting ready. Speak once this says it is listening.",
                "Micro đang chuẩn bị. Hãy nói khi nút này báo đang nghe.",
            ),
        )

    def listening_after(self, text: str, right: bool, title: str) -> None:
        """A take on the back was checked while the card's own audio plays, and it listens on
        at once with nothing said (TODO 77): the button keeps what was heard, marked ✓ or ✗,
        while it listens; ``title`` says what it listens for."""
        mark = _RIGHT if right else _WRONG
        self.push(LISTENING, f"{mark} {short(text)}".rstrip(), title)

    def failed(self, message: str) -> None:
        """The take failed: the button and a tooltip say why."""
        self.push(ERROR, "", message)
        self._bridge.tooltip(message, 5000)

    def no_answer(self) -> None:
        """Nothing was heard: the answer is empty, and how to answer again."""
        self.push(
            NO_ANSWER,
            t("No answer", "Không có câu trả lời"),
            t(
                "Nothing was heard, so the answer is empty. Press {shortcut} to answer again.",
                "Không nghe thấy gì, nên câu trả lời là trống. Nhấn {shortcut} để trả lời "
                "lại.",
                shortcut=shortcut_label(self._settings.shortcut),
            ),
        )

    def partial(self, text: str) -> None:
        """The card kept what was heard and waits for the rest: say it, and how to go on."""
        self.push(
            IDLE,
            short(text),
            t(
                "Heard: “{text}”. Keep going, or say the word the card names to go on.",
                "Đã nghe: “{text}”. Nói tiếp, hoặc nói từ mà thẻ chỉ ra để sang phần sau.",
                text=short(text),
            ),
        )

    def not_understood(self, kind: str, text: str = "") -> None:
        """What was said answers nothing the card offers: say what was heard, and how to answer.

        What was heard is the evidence: "to" for a shouted "two" tells the learner to speak
        more softly, which "say it again" alone never would.
        """
        if kind == ORDER:
            hint = t(
                "Say every line's number, in order: for example “three, one, two”.",
                "Hãy nói số của mọi dòng, theo thứ tự: ví dụ “ba, một, hai”.",
            )
        elif kind == NUMBER:
            hint = t(
                "Didn't catch a value: say just the value, for example “forty-two”.",
                "Chưa nghe ra giá trị: hãy chỉ nói giá trị, ví dụ “bốn mươi hai”.",
            )
        else:
            hint = t(
                "Didn't catch which one: say its number, its letter or its words.",
                "Chưa nghe ra lựa chọn nào: hãy nói số, chữ cái hoặc nội dung của nó.",
            )
        if text:
            hint += " " + t("Heard: “{text}”.", "Đã nghe: “{text}”.", text=short(text))
        self.push(ERROR, t("Say it again", "Nói lại"), hint)
        self._bridge.tooltip(hint, 4000)
