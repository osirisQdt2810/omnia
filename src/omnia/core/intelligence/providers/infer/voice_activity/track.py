"""``LiveTrack``: one listen's audio to a voice-activity model and its verdicts back.

Two daemon threads per listen: the **sender** opens the socket (which wakes this computer's
runtime and waits for the model to load), then sends what was fed, in order, audio fed before
it opened included; the **reader** keeps the probabilities as they come. The owner's calls never
wait for either. A failure is kept as one line in the learner's words (:attr:`LiveTrack.failure`)
and logged once; after :meth:`LiveTrack.close` nothing is a failure any more.
"""

from __future__ import annotations

import queue
import threading
from collections.abc import Callable
from typing import TYPE_CHECKING, Any, Optional

from omnia.core.components.logs import get_logger
from omnia.core.intelligence.providers.errors import ProviderError
from omnia.core.intelligence.providers.stt.voice_activity import SpeechTrack
from omnia.core.language.i18n import Text, tr

if TYPE_CHECKING:
    from omnia.core.intelligence.providers.infer.client import (
        ActivityEvent,
        ActivityStream,
    )

logger = get_logger("providers")

#: Put on the queue to end the sender.
_STOP = object()

UNREACHABLE = Text(
    "the omnia-infer that runs the model does not answer",
    "omnia-infer chạy model này không trả lời",
)
NOT_INSTALLED = Text(
    "its model is not installed: download Silero VAD in AI settings → 🔑 Keys → your "
    "omnia-infer's card → Voice-activity model",
    "model của nó chưa được cài: hãy tải Silero VAD trong Cài đặt AI → 🔑 Key → thẻ "
    "omnia-infer của bạn → Model nhận biết giọng nói",
)
TOO_OLD = Text(
    "this omnia-infer is too old for it: update it to 1.7 or newer",
    "omnia-infer này quá cũ: hãy cập nhật lên 1.7 trở lên",
)
STOPPED = Text("the model stopped in the middle", "model dừng giữa chừng")
SKIPPED = Text("the model skipped part of the audio", "model bỏ qua một đoạn âm thanh")


def _spawn_daemon(work: Callable[[], None], name: str) -> None:
    threading.Thread(target=work, name=name, daemon=True).start()


class LiveTrack(SpeechTrack):
    """One listen on one server (see the module docstring).

    Args:
        connect: Opens the socket (blocking; called on the sender thread).
        model: The model's id, for the log.
        spawn: ``(work, name)``: starts a thread (a daemon one by default; tests run inline).
    """

    def __init__(
        self,
        connect: Callable[[], ActivityStream],
        model: str = "",
        spawn: Callable[[Callable[[], None], str], None] = _spawn_daemon,
    ) -> None:
        self._connect = connect
        self._model = model
        self._spawn = spawn
        self._queue: queue.SimpleQueue[Any] = queue.SimpleQueue()
        self._lock = threading.Lock()
        self._over = False
        self._window_ms = 0.0
        self._probabilities: list[float] = []
        self._failure = ""

    # --- the owner's side ------------------------------------------------------------------
    @property
    def window_ms(self) -> float:
        return self._window_ms

    @property
    def probabilities(self) -> list[float]:
        return self._probabilities

    @property
    def failure(self) -> str:
        return self._failure

    def begin(self) -> None:
        """Start opening it."""
        self._spawn(self._send, "omnia-voice-activity-send")

    def feed(self, pcm16: bytes) -> None:
        if pcm16 and not self._over:
            self._queue.put(pcm16)

    def close(self) -> None:
        with self._lock:
            if self._over:
                return
            self._over = True
        # The sender closes the socket: a close on the network never waits on the owner.
        self._queue.put(_STOP)

    # --- the threads -----------------------------------------------------------------------
    def _send(self) -> None:
        socket: Optional[ActivityStream] = None
        try:
            socket = self._connect()
            self._spawn(lambda: self._read(socket), "omnia-voice-activity-read")
            while (item := self._queue.get()) is not _STOP and not self._over:
                socket.send_audio(item)
        # Boundary: a thread has no caller; whatever broke is the track's failure.
        except Exception as exc:
            self._fail(exc)
        finally:
            if socket is not None:
                socket.close()

    def _read(self, socket: ActivityStream) -> None:
        from omnia.core.intelligence.providers.infer.client import ActivityEventType

        try:
            for event in socket.events():
                if event.type == ActivityEventType.READY:
                    self._window_ms = event.window_ms
                elif event.type == ActivityEventType.ACTIVITY:
                    self._keep(event)
            self._fail(ProviderError(STOPPED))
        except Exception as exc:  # the server's refusal, or the socket failing
            self._fail(exc)

    def _keep(self, event: ActivityEvent) -> None:
        """Add the event's windows at their own places.

        Raises:
            ProviderError: Windows before them were never judged: every later verdict would be
                taken for another moment's.
        """
        known = len(self._probabilities) - event.first
        if known < 0:
            raise ProviderError(SKIPPED)
        self._probabilities.extend(event.probabilities[known:])

    def _fail(self, exc: Exception) -> None:
        with self._lock:
            if self._over:
                return
            self._over = True
            self._failure = self.readable(exc)
        self._queue.put(_STOP)
        logger.warning(
            "providers: voice activity with %s failed: %s",
            self._model or "the first installed model",
            exc,
        )

    @staticmethod
    def readable(exc: Exception) -> str:
        """``exc`` as the end of a sentence in the learner's words."""
        from omnia.core.intelligence.providers.infer.client import ErrorCode, InferError

        if isinstance(exc, ProviderError):
            return tr(exc.args[0] if exc.args else "")
        if not isinstance(exc, InferError):
            return tr(UNREACHABLE)
        if exc.code in (
            ErrorCode.MODEL_NOT_INSTALLED,
            ErrorCode.UNKNOWN_MODEL,
            ErrorCode.NOT_CONFIGURED,
            ErrorCode.MODEL_NOT_PREPARED,
        ):
            return tr(NOT_INSTALLED)
        if exc.code in (ErrorCode.NOT_FOUND, ErrorCode.FORBIDDEN):
            # A server older than 1.7 has no such route, and asks an admin's right for any
            # route it does not know.
            return tr(TOO_OLD)
        from omnia.core.system.native_runtimes.omnia_infer.report import refusal_text

        return tr(refusal_text(exc.code))
