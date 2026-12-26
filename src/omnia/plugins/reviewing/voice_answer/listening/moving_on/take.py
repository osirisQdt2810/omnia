"""One take on the back of a card: the microphone opened, the take ended and transcribed.

Each take is one core hands-free listen (:class:`~omnia.core.intelligence.speech.listening.
HandsFreePipeline`, with no early input check, and a stream that measured nothing is a silence
like any other) while Anki's recorder records; once it ends, the recording is transcribed off
the main thread with the card's own speech model (the one its question was heard with, never a
swap), hinted as the take's cue says. :class:`BackTake` reports what it heard, or why it could
not, to the listener (:class:`~.listener.BackListener`), which owns the take's number: a
result of a take the listener has moved on from is dropped here.

When the cue waits for something short ("done", an item, a short answer said again) and the
speech model is fast, the take so far is heard at each short pause too (:meth:`BackTake.arm`:
the core :class:`~omnia.core.intelligence.speech.listening.pipelines.InterimPass`, shared with
the question's take): what the listener accepts of it ends the take at once.

No ``aqt`` import: the reviewer is reached through the bridge.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any, Optional

from omnia.core.components.logs import get_logger
from omnia.core.intelligence.providers.stt.upload import TakeUpload
from omnia.core.intelligence.speech.listening.endpointing import Endpointing
from omnia.core.intelligence.speech.listening.pipelines import (
    HandsFreePipeline,
    InterimPass,
    TranscriptionSpeed,
    TurnHooks,
)
from omnia.core.language.i18n import t
from omnia.plugins.reviewing.voice_answer.listening.answer_side import Cue
from omnia.plugins.reviewing.voice_answer.listening.card_reader import CardReader
from omnia.plugins.reviewing.voice_answer.reviewer.bridge import ReviewerBridge

logger = get_logger("voice_answer")

#: The recorder writes its file ~0.5 s after stop; past this a take that never came back is
#: dropped.
STOP_WATCHDOG_MS = 10_000


class BackTake:
    """Opens, ends and transcribes the back's takes, one at a time.

    Args:
        bridge: The reviewer operations (timers, background work, the card on screen).
        card: Reads each card's speech model.
        recorder: Anki's recorder (shared with the question's controller).
        listener: Endpoints each take (shared with the question's controller).
        transcriber: Builds the configured speech provider, per take (pinned by keyword to the
            card's own speech model, as the question's take is).
        current: The listener's take number now: a result of another take is dropped.
        on_heard: Called with ``(take, transcript)`` once a take is transcribed.
        on_failed: Called with why a take could not be recorded or transcribed.
        on_stalled: Called when the recorder never handed a stopped take back.
        interim: Hears a take so far at its short pauses, and times every take's
            transcription (shared with the question's take).
    """

    def __init__(
        self,
        *,
        bridge: ReviewerBridge,
        card: CardReader,
        recorder: Any,
        listener: Any,
        transcriber: Callable[..., Any],
        current: Callable[[], int],
        on_heard: Callable[[int, Any], None],
        on_failed: Callable[[object], None],
        on_stalled: Callable[[], None],
        interim: InterimPass,
    ) -> None:
        self._bridge = bridge
        self._card = card
        self._recorder = recorder
        self._listener = listener
        self._turns = HandsFreePipeline(listener, bridge.single_shot)
        self._transcriber = transcriber
        self._current = current
        self._on_heard = on_heard
        self._on_failed = on_failed
        self._on_stalled = on_stalled
        self._interim = interim
        # When speech began in the take, in milliseconds of its listen (None: not heard yet).
        self._speech_at: Optional[int] = None
        # The take is with the speech provider (no longer waiting for the recorder).
        self._transcribing = False

    @property
    def transcribing(self) -> bool:
        """Whether a take is with the speech provider."""
        return self._transcribing

    def record(self) -> Optional[Exception]:
        """Start Anki's recorder; what kept it from starting (None: it records)."""
        self._speech_at = None
        try:
            self._recorder.start()
        # Boundary: whatever the platform's recorder raises is a message, not a crash.
        except Exception as exc:
            logger.warning("voice_answer: could not record on the back: %s", exc)
            return exc
        return None

    def speech_began(self, at_ms: int) -> None:
        """The listen heard speech begin ``at_ms`` into the take."""
        self._speech_at = at_ms

    def arm(
        self,
        cue: Cue,
        accepts: Callable[[Any], bool],
        on_accept: Callable[[Any], None],
    ) -> None:
        """Hear the next take so far at its short pauses when ``cue`` waits for something
        short and the speech model is fast: a transcript ``accepts`` takes goes to
        ``on_accept``."""
        pin = self._card.speech_pin(self._bridge.current_card())
        model = TranscriptionSpeed.model_of(pin)
        if not (self._interim.speed.fast(model) and cue.short):
            self._interim.disarm()
            return
        hint, language = cue.hint, cue.language

        def transcribe(audio: bytes) -> Callable[[], Any]:
            provider = self._transcriber(**pin)
            return lambda: hint.transcribe(
                provider, audio, language=language
            ).transcript

        self._interim.arm(model, transcribe, accepts, on_accept)

    def listen(self, endpointing: Endpointing, hooks: TurnHooks) -> Optional[Exception]:
        """Open the hands-free listen that ends the take; what kept it from opening (None:
        it listens). The recording is dropped when it cannot."""
        try:
            self._turns.listen(
                endpointing,
                hooks,
                check_input=False,
                deaf_is_lost=False,
                interim=self._interim,
            )
        # Boundary: Qt's audio input failing to open is the learner's to know, not a crash.
        except Exception as exc:
            logger.warning("voice_answer: could not listen on the back: %s", exc)
            self._recorder.stop(lambda _data, _error: None)
            self._interim.disarm()
            return exc
        return None

    def finish(self, take: int, cue: Cue) -> None:
        """Stop the recorder and transcribe take ``take`` as ``cue`` hears it."""
        self._recorder.stop(lambda data, error: self._recorded(take, cue, data, error))
        self._bridge.single_shot(STOP_WATCHDOG_MS, lambda: self._watchdog(take))

    def discard(self) -> None:
        """Close the listen and drop the recording."""
        self.close()
        if self._recorder.recording:
            self._recorder.stop(lambda _data, _error: None)

    def close(self) -> None:
        """Close the listen, and say in the log what it heard (format and levels, no audio)."""
        if self._listener.listening:
            logger.info("voice_answer: back listen ended: %s", self._listener.summary())
        self._turns.cancel()

    def reset(self) -> None:
        """Nothing is with the speech provider any more (its result is the take's past)."""
        self._transcribing = False

    def _watchdog(self, take: int) -> None:
        # Still waiting for the recorder itself: it failed silently.
        if take == self._current() and not self._transcribing:
            self._on_stalled()

    def _recorded(self, take: int, cue: Cue, data: bytes, error: str) -> None:
        if take != self._current():
            return
        if error or not data:
            self._on_failed(
                error or t("Nothing was recorded.", "Không ghi âm được gì.")
            )
            return
        if self._speech_at is not None:
            TakeUpload.shared().speech_began(data, self._speech_at / 1000)
        pin = self._card.speech_pin(self._bridge.current_card())
        try:
            # The card's own speech model: the one its question was heard with, never a swap.
            provider = self._transcriber(**pin)
        # Boundary: an unknown provider or a config that cannot build it is a message.
        except Exception as exc:
            self._on_failed(exc)
            return
        self._transcribing = True
        self._bridge.run_in_background(
            self._interim.speed.timed(
                TranscriptionSpeed.model_of(pin),
                lambda: cue.hear(provider, data),
            ),
            lambda heard: self._heard(take, heard),
            lambda exc: self._transcribe_failed(take, exc),
        )

    def _heard(self, take: int, transcript: Any) -> None:
        self._transcribing = False
        self._on_heard(take, transcript)

    def _transcribe_failed(self, take: int, exc: Exception) -> None:
        self._transcribing = False
        if take == self._current():
            logger.warning("voice_answer: transcribing on the back failed: %s", exc)
            self._on_failed(exc)
