"""↻ Try again: a new take recorded inside the Pronunciation check (no ``aqt`` import).

The loop the panel is for is listen → say → see the fit: ▶ Replay mine, 🔊 Hear the answer, then
↻ Try again, on one row. :class:`Retake` records the new take with Voice Answer's own microphone
(press to start, press again to stop, or it stops by itself after :data:`MAX_SECONDS`) and hands
the bytes to the check, which hears and weighs it as it did the first. The card's answer and
grade stay the first take's: this take is only looked at.

One microphone: while Voice Answer records or transcribes an answer (``busy``) it waits, and
starting fails with the recorder's own reason (no device, no permission). A recorder that never
answers its stop is given up on after :data:`STOP_WATCHDOG_MS`.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from omnia.core.components.logs import get_logger
from omnia.core.language.i18n import Text, t, tr

logger = get_logger("voice_answer")

#: The longest new take: as long as an answer may be.
MAX_SECONDS = 30
#: How long a stopped recorder may take to hand the take over.
STOP_WATCHDOG_MS = 8000

BUSY = Text(
    "Voice Answer is using the microphone: try again once it is done.",
    "Voice Answer đang dùng micro: hãy thử lại khi nó xong.",
)
NOTHING = Text("Nothing was recorded.", "Không ghi âm được gì.")
NOT_SAVED = Text("The recording could not be saved.", "Không lưu được bản ghi âm.")
#: The button's words: its label, its label while a new take records, its tooltip.
WORDS = {
    "label": Text("↻ Try again", "↻ Thử lại"),
    "stop": Text("■ Stop", "■ Dừng"),
    "title": Text(
        "Say it again without leaving the panel: the new take is heard and weighed the same "
        "way. The card's grade stays.",
        "Nói lại mà không rời bảng: bản ghi mới được nghe và so như lần đầu. Điểm của thẻ "
        "giữ nguyên.",
    ),
}


class Retake:
    """Records one new take at a time for the panel.

    Args:
        recorder: Voice Answer's ``MicRecorder`` (``start``, ``stop(on_done(bytes, error))``).
        timer: ``(milliseconds, callback)``, once, on the Qt thread.
        busy: Whether Voice Answer is recording or transcribing an answer now.
    """

    def __init__(
        self,
        recorder: Any,
        timer: Callable[[int, Callable[[], None]], None],
        busy: Callable[[], bool] = lambda: False,
    ) -> None:
        self._recorder = recorder
        self._timer = timer
        self._busy = busy
        # Bumped by every start and cancel: a late callback of an older take is dropped.
        self._take = 0
        self._recording = False
        self._stopping = False
        # Where the take in progress goes once stopped.
        self._on_take: Callable[[bytes], None] = lambda _data: None
        self._on_error: Callable[[str], None] = lambda _error: None

    @property
    def recording(self) -> bool:
        """Whether a new take is being recorded (or handed over)."""
        return self._recording or self._stopping

    def payload(self) -> dict[str, Any]:
        """The button as the panel draws it: its words, and whether a new take records."""
        recording = self.recording
        return {
            "label": tr(WORDS["stop" if recording else "label"]),
            "title": tr(WORDS["title"]),
            "recording": recording,
        }

    def start(
        self, on_take: Callable[[bytes], None], on_error: Callable[[str], None]
    ) -> bool:
        """Start a new take; ``on_take`` gets it once stopped, ``on_error`` why there is none.

        Returns:
            Whether recording started (``on_error`` was told why not).
        """
        if self.recording:
            return False
        if self._busy():
            on_error(tr(BUSY))
            return False
        try:
            self._recorder.start()
        # Boundary: whatever the platform's recorder raises is a line in the panel.
        except Exception as exc:
            logger.warning("voice_answer: could not start the retake: %s", exc)
            on_error(
                t(
                    "Could not open the microphone: {error}",
                    "Không mở được micro: {error}",
                    error=exc,
                )
            )
            return False
        self._take += 1
        self._recording = True
        self._on_take, self._on_error = on_take, on_error
        take = self._take
        self._timer(
            MAX_SECONDS * 1000, lambda: self._stop_take(take, on_take, on_error)
        )
        return True

    def stop(self) -> None:
        """Stop the new take; it is handed over once the recorder wrote it."""
        if self._recording:
            self._stop_take(self._take, self._on_take, self._on_error)

    def cancel(self) -> None:
        """Drop the take in progress (the card changed, the panel went)."""
        self._take += 1
        if self._recording:
            self._recorder.stop(lambda _data, _error: None)
        self._recording = self._stopping = False

    def _stop_take(
        self,
        take: int,
        on_take: Callable[[bytes], None],
        on_error: Callable[[str], None],
    ) -> None:
        if take != self._take or not self._recording:
            return
        self._recording, self._stopping = False, True

        def done(data: bytes, error: str) -> None:
            if take != self._take or not self._stopping:
                return
            self._stopping = False
            if error or not data:
                on_error(error or tr(NOTHING))
            else:
                on_take(data)

        def watchdog() -> None:
            if take == self._take and self._stopping:
                self._stopping = False
                on_error(tr(NOT_SAVED))

        self._recorder.stop(done)
        self._timer(STOP_WATCHDOG_MS, watchdog)
