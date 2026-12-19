"""``LiveUtterance``: one live utterance's I/O with omnia-infer, on threads of its own.

Pure, apart from the client it opens: no ``aqt``/``anki``. Two daemon threads per utterance:

* the **sender** wakes the endpoint's runtime, opens the stream (``InferClient.
  stream_transcription``), then sends what was queued, audio and the final ``finish``, in order:
  audio fed before the socket opened is kept, never lost;
* the **reader** turns each server event into the listener's callback: ``ready``, ``partial``,
  ``endpoint``, then ``final`` (the end), or an ``error``.

:meth:`LiveUtterance.cancel` closes the socket at once: both threads end, and nothing more is
reported. A failure reaches ``on_error`` once, as a :class:`~omnia.core.intelligence.providers.
errors.ProviderError` in the learner's words.
"""

from __future__ import annotations

import queue
import threading
from collections.abc import Callable
from typing import Any, Optional

from omnia.core.components.logs import get_logger
from omnia.core.intelligence.providers.errors import ProviderError
from omnia.core.intelligence.providers.stt.provider import Transcript
from omnia.core.intelligence.providers.stt.streaming import StreamListener
from omnia.core.language.i18n import Text

logger = get_logger("providers")

#: Put on the queue after the last audio: ask for the final pass.
_FINISH = object()
#: Put on the queue to end the sender without a final.
_STOP = object()

#: The server has no live transcription (older than omnia-infer 1.5).
TOO_OLD = Text(
    "This omnia-infer cannot transcribe live: update it to 1.5 or newer.",
    "omnia-infer này chưa chép lời trực tiếp được: hãy cập nhật lên 1.5 trở lên.",
)
#: The model is not a live one.
NOT_LIVE = Text(
    "{model} cannot transcribe live: pick a speech model marked live in the Assistant's Model "
    "section.",
    "{model} không chép lời trực tiếp được: hãy chọn một model giọng nói có dấu trực tiếp trong "
    "phần Model của Trợ lý.",
)
#: A language the model does not follow live.
WRONG_LANGUAGE = Text(
    "{model} does not transcribe this language live.",
    "{model} không chép lời trực tiếp ngôn ngữ này.",
)
#: The stream ended without its final pass.
NO_FINAL = Text(
    "The live transcription ended before its final pass.",
    "Phiên chép lời trực tiếp kết thúc trước khi có bản cuối.",
)


def _spawn_daemon(work: Callable[[], None], name: str) -> None:
    threading.Thread(target=work, name=name, daemon=True).start()


class LiveUtterance:
    """One utterance on one endpoint (see the module docstring).

    Args:
        open_stream: Opens the stream (wakes the runtime, connects, sends the start); called on
            the sender thread. Returns a ``TranscriptStream``.
        model: The model's id, for the messages.
        listener: Where the utterance reports.
        spawn: ``(work, name)``: starts a thread (a daemon one by default; tests run inline).
    """

    def __init__(
        self,
        open_stream: Callable[[], Any],
        model: str,
        listener: StreamListener,
        spawn: Callable[[Callable[[], None], str], None] = _spawn_daemon,
    ) -> None:
        self._open_stream = open_stream
        self._model = model
        self._listener = listener
        self._spawn = spawn
        self._queue: queue.SimpleQueue[Any] = queue.SimpleQueue()
        self._stream: Optional[Any] = None
        self._lock = threading.Lock()
        self._over = False

    @property
    def over(self) -> bool:
        """Whether it ended: final, error or cancel."""
        return self._over

    def begin(self) -> None:
        """Start the sender (which opens the stream, then starts the reader)."""
        self._spawn(self._send, "omnia-live-stt-send")

    def feed(self, pcm16: bytes) -> None:
        if pcm16 and not self._over:
            self._queue.put(bytes(pcm16))

    def finish(self) -> None:
        if not self._over:
            self._queue.put(_FINISH)

    def cancel(self) -> None:
        """End it now; nothing more is reported."""
        with self._lock:
            self._over = True
            stream = self._stream
        self._queue.put(_STOP)
        if stream is not None:
            stream.cancel()

    # --- the threads -----------------------------------------------------------------------
    def _send(self) -> None:
        try:
            stream = self._open_stream()
        # Boundary: a stream that cannot open is the listener's error, never a thread's crash.
        except Exception as exc:
            self._fail(exc)
            return
        with self._lock:
            if self._over:
                stream.cancel()
                return
            self._stream = stream
        self._spawn(lambda: self._read(stream), "omnia-live-stt-read")
        while True:
            item = self._queue.get()
            if item is _STOP:
                return
            try:
                if item is _FINISH:
                    stream.finish()
                    return
                stream.send_audio(item)
            except OSError as exc:
                if not self._over:
                    self._fail(exc)
                return

    def _read(self, stream: Any) -> None:
        from omnia.core.intelligence.providers.infer.client import StreamEventType

        finished = False
        try:
            for event in stream.events():
                if self._over:
                    return
                if event.type == StreamEventType.READY:
                    self._listener.on_ready()
                elif event.type == StreamEventType.PARTIAL:
                    self._listener.on_partial(str(event.text or ""))
                elif event.type == StreamEventType.ENDPOINT:
                    self._listener.on_endpoint()
                elif event.type == StreamEventType.FINAL:
                    finished = True
                    self._end()
                    self._listener.on_final(
                        Transcript(
                            str(event.text or ""), language=str(event.language or "")
                        )
                    )
                    return
        # Boundary: the server's refusal, or the socket failing, ends the utterance once.
        except Exception as exc:
            if not self._over:
                self._fail(exc)
            return
        if not finished and not self._over:
            self._fail(ProviderError(NO_FINAL))

    def _end(self) -> None:
        with self._lock:
            self._over = True
        self._queue.put(_STOP)

    def _fail(self, exc: Exception) -> None:
        with self._lock:
            if self._over:
                return
            self._over = True
            stream = self._stream
        self._queue.put(_STOP)
        if stream is not None:
            stream.close()
        logger.warning(
            "providers: live transcription with %s failed: %s", self._model, exc
        )
        self._listener.on_error(self.readable(exc, self._model))

    @staticmethod
    def readable(exc: Exception, model: str) -> Exception:
        """``exc`` in the learner's words: an omnia-infer refusal as its message."""
        from omnia.core.intelligence.providers.infer.client import ErrorCode, InferError

        if not isinstance(exc, InferError):
            return exc if isinstance(exc, ProviderError) else ProviderError(str(exc))
        if exc.code == ErrorCode.LANGUAGE_UNSUPPORTED:
            return ProviderError(WRONG_LANGUAGE.format(model=model), status_code=400)
        if exc.status == 404 and exc.code == ErrorCode.NOT_FOUND:
            return ProviderError(TOO_OLD, status_code=404)
        if exc.code == ErrorCode.BAD_REQUEST and "live" in exc.message:
            return ProviderError(NOT_LIVE.format(model=model), status_code=400)
        from omnia.core.system.native_runtimes.omnia_infer.report import (
            not_installed_text,
            refusal_text,
        )

        if exc.code in (ErrorCode.MODEL_NOT_INSTALLED, ErrorCode.UNKNOWN_MODEL):
            return ProviderError(not_installed_text(model), status_code=exc.status)
        return ProviderError(refusal_text(exc.code), status_code=exc.status)
