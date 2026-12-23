"""A hands-free take heard so far, at each of its short pauses (pure).

A take ends after the end-of-speech silence (about a second): a pause shorter than that is a
pause, not the end. For an answer that is right the moment it is said, that second is a wait.
:class:`InterimPass` lets a surface end such a take sooner: while the take records, the
listen's audio is kept as it arrives (the live listener's chunks, downmixed to 16-bit mono:
:class:`~..streaming_dictation.capture.LiveCapture`), and each time the turn detector reports a
short pause (:data:`SHORT_PAUSE_MS` of silence after speech,
:data:`~...turn.events.PAUSED`) the WHOLE take, from its start up to that moment, is
transcribed off the main thread: never a fixed window, and never a cut in the middle of a word,
since the audio ends in that silence. The surface's ``accepts`` reads the result; only one it
accepts reaches ``on_accept``, which ends the take at once. Anything else changes nothing: the
take goes on, and is ended and judged as it always was.

It is a cost on the speech model, so it is guarded:

* at most one interim transcription runs at a time, across takes: a short pause that comes
  while one still runs is skipped;
* it runs only for a speech model known to be fast, its last transcription (a whole take's, or
  an interim one) having taken at most :data:`FAST_TRANSCRIPTION_S`
  (:class:`TranscriptionSpeed`): a slow remote model, or one never timed yet, is never asked.

Each :meth:`InterimPass.arm` is a session: :meth:`InterimPass.disarm` (the listen closing)
makes every late result of the one before a no-op. No ``aqt`` import: the background runner
is handed in.
"""

from __future__ import annotations

import time
from collections.abc import Callable, Hashable, Mapping
from dataclasses import replace
from functools import partial
from typing import TYPE_CHECKING, Any, Optional, TypeVar

from omnia.core.components.logs import get_logger
from omnia.core.intelligence.speech.audio.pcm_format import PcmFormat
from omnia.core.intelligence.speech.listening.endpointing import Endpointing

if TYPE_CHECKING:
    from omnia.core.intelligence.speech.listening.pipelines.streaming_dictation.capture import (
        LiveCapture,
    )

logger = get_logger("speech_input")

#: A pause this long after speech is a short pause: the take so far is heard at it. Long enough
#: not to fire between the syllables of one word, well short of any end-of-speech silence.
SHORT_PAUSE_MS = 300
#: A speech model whose last transcription took at most this many seconds is fast enough to be
#: asked at a short pause.
FAST_TRANSCRIPTION_S = 0.5

_T = TypeVar("_T")


class TranscriptionSpeed:
    """How long each speech model last took to transcribe (pure).

    Args:
        clock: Seconds, monotonic.
    """

    def __init__(self, clock: Callable[[], float] = time.monotonic) -> None:
        self._clock = clock
        self._last: dict[Hashable, float] = {}

    @staticmethod
    def model_of(pin: Mapping[str, str]) -> Hashable:
        """What one speech model is known by: its pin (``{provider, model, mode}``; ``{}``
        for the surface's own choice)."""
        return tuple(sorted(pin.items()))

    def timed(self, model: Hashable, op: Callable[[], _T]) -> Callable[[], _T]:
        """``op`` (a blocking transcription by ``model``), timing itself when it succeeds."""

        def run() -> _T:
            started = self._clock()
            result = op()
            self.record(model, self._clock() - started)
            return result

        return run

    def record(self, model: Hashable, seconds: float) -> None:
        """``model`` transcribed in ``seconds``."""
        self._last[model] = seconds

    def fast(self, model: Hashable) -> bool:
        """Whether ``model`` last transcribed in :data:`FAST_TRANSCRIPTION_S` or less (never
        timed: not known to be fast)."""
        seconds = self._last.get(model)
        return seconds is not None and seconds <= FAST_TRANSCRIPTION_S


class InterimPass:
    """Transcribes a take so far at its short pauses (see the module docstring).

    Main thread only, but for :meth:`hear` (the listener's worker thread).

    Args:
        background: ``(op, on_done, on_failed)``: runs ``op`` off the main thread and its
            result back on it.
        speed: How fast each speech model is (shared with the surface's whole takes, which it
            times with :meth:`TranscriptionSpeed.timed`).
    """

    def __init__(
        self,
        background: Callable[..., None],
        speed: Optional[TranscriptionSpeed] = None,
    ) -> None:
        self._background = background
        self._speed = speed or TranscriptionSpeed()
        self._session = 0
        self._capture: Optional[LiveCapture] = None
        self._model: Hashable = ()
        # Builds the blocking transcription of the audio so far (main thread); reads its
        # result; ends the take with it. Any: the surface's own result type.
        self._transcribe: Callable[[bytes], Callable[[], Any]] = _nothing
        self._accepts: Callable[[Any], bool] = lambda _result: False
        self._on_accept: Callable[[Any], None] = lambda _result: None
        # An interim transcription runs (whichever take it was for).
        self._running = False

    @property
    def speed(self) -> TranscriptionSpeed:
        """How fast each speech model is."""
        return self._speed

    @property
    def armed(self) -> bool:
        """Whether the take now listened to is heard at its short pauses."""
        return self._capture is not None

    def arm(
        self,
        model: Hashable,
        transcribe: Callable[[bytes], Callable[[], Any]],
        accepts: Callable[[Any], bool],
        on_accept: Callable[[Any], None],
    ) -> bool:
        """Get ready for the next take, heard with ``model``: whether it is (the model is fast).

        Args:
            model: The speech model (:meth:`TranscriptionSpeed.model_of`).
            transcribe: Given the WAV of the take so far, the blocking transcription of it
                (built on the main thread, run off it).
            accepts: Whether a result ends the take (main thread; never blocks).
            on_accept: Ends the take with an accepted result.
        """
        # Here, not at the top: live dictation's package imports this one.
        from omnia.core.intelligence.speech.listening.pipelines.streaming_dictation.capture import (
            LiveCapture,
        )

        self.disarm()
        if not self._speed.fast(model):
            return False
        self._capture = LiveCapture(None, _no_utterance)
        self._model = model
        self._transcribe, self._accepts, self._on_accept = (
            transcribe,
            accepts,
            on_accept,
        )
        return True

    def endpointing(self, endpointing: Endpointing) -> Endpointing:
        """``endpointing``, reporting each short pause."""
        return replace(endpointing, pause_ms=SHORT_PAUSE_MS)

    def hear(self, chunk: bytes, pcm: PcmFormat) -> None:
        """One chunk of the take (the listener's worker thread)."""
        capture = self._capture
        if capture is not None:
            capture.take(chunk, pcm)

    def recording(self) -> bytes:
        """The take so far, as a WAV (``b""``: not armed, or nothing heard yet)."""
        return self._capture.wav() if self._capture is not None else b""

    def paused(self) -> None:
        """A short pause after speech: transcribe the take so far, unless one still runs."""
        if self._capture is None:
            return
        if self._running:
            logger.debug("speech_input: a short pause skipped: an interim pass runs")
            return
        audio = self._capture.wav()
        if not audio:
            return
        try:
            op = self._transcribe(audio)
        # Boundary: a provider that cannot be built costs the interim pass, never the take.
        except Exception as exc:
            logger.warning("speech_input: no interim pass: %s", exc)
            return
        self._running = True
        session = self._session
        self._background(
            self._speed.timed(self._model, op),
            partial(self._heard, session),
            partial(self._failed, session),
        )

    def disarm(self) -> None:
        """The take is over: keep nothing more, and drop every late result of it."""
        self._session += 1
        if self._capture is not None:
            self._capture.close()
        self._capture = None

    def _heard(self, session: int, result: Any) -> None:
        self._running = False
        if session == self._session and self._accepts(result):
            self._on_accept(result)

    def _failed(self, session: int, exc: Exception) -> None:
        self._running = False
        logger.info("speech_input: an interim pass failed (the take goes on): %s", exc)


def _nothing(_audio: bytes) -> Callable[[], Any]:
    return lambda: None


def _no_utterance(_provider: Any, _sample_rate: int) -> None:
    """Nothing live is opened: the take's audio is only kept."""
