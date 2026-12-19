"""Live dictation: one spoken turn whose words appear while it is spoken (ADR-120).

The live sibling of :class:`~..dictation.DictationPipeline`, for the Assistant's composer: the
same press, the same turn detector and endpointing (a hands-free listen,
:class:`~..hands_free.HandsFreePipeline`, with :class:`~...endpointing.Endpointing`'s
defaults), the same :class:`~..dictation.TurnUpdate`; but the audio goes to a live
speech-to-text provider (:class:`~omnia.core.intelligence.providers.stt.StreamingSTTProvider`)
as it is captured, so the box fills with words while the learner speaks, and the final pass
replaces them once the turn ends. Two passes::

    idle ──press──> listening ──speech──> recording ──pause, press, Esc or the server's
                                    │      (partials)     endpoint──> transcribing ──> idle
                                    │                                 (final pass)   (the text)
                                    └── nothing said in time: idle, with an empty text

* **The audio is the live listener's** (:class:`~...runtime.TurnListener`): its chunks, on its
  worker thread, downmixed to 16-bit mono and fed to the provider (:class:`~.capture.
  LiveCapture`), from the press on, so nothing said before speech was detected is lost. There is
  no recorder: the capture is the recording.
* **Words while speaking**: each partial is reported as a tentative :class:`TurnUpdate`; the
  provider's callbacks come from its own threads and are posted to the main thread here.
* **The end** is the turn detector's pause, the second press, Esc, the maximum, or the server's
  endpoint, whichever comes first; then the provider's final pass, watched by a clock.
* **When live fails** (the stream cannot open, the server refuses the language, it ends without
  its final pass), the turn goes on recording and is transcribed whole when it ends, with the
  offline provider (:class:`~..dictation.Transcription`), so no question is lost. When the live
  INPUT is unusable before any speech (ADR-099), the turn ends saying so (``live_lost``): the
  next press is better taken from a whole recording.

Every callback carries the TAKE it belongs to: a cancel, or the next press, makes every late
result of the take before it a no-op. Main thread only; no ``aqt`` import: Anki's parts are
reached lazily (:meth:`StreamingDictationPipeline.in_anki`).
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any, Optional

from omnia.core.components.logs import get_logger
from omnia.core.intelligence.providers.stt.streaming import StreamListener
from omnia.core.intelligence.speech.listening.endpointing import Endpointing
from omnia.core.intelligence.speech.listening.pipelines.dictation import (
    IDLE,
    LISTENING,
    RECORDING,
    TRANSCRIBING,
    Transcription,
    TurnUpdate,
)
from omnia.core.intelligence.speech.listening.pipelines.hands_free import (
    HandsFreePipeline,
    TurnHooks,
)
from omnia.core.intelligence.speech.listening.pipelines.pipeline import ListenPipeline
from omnia.core.intelligence.speech.listening.pipelines.streaming_dictation.capture import (
    LiveCapture,
)
from omnia.core.intelligence.speech.listening.turn import TurnEvent
from omnia.core.language.i18n import Text, message_of, t, tr

logger = get_logger("speech_input")

#: How long the final pass may take after the turn ends before the recording is transcribed
#: whole instead (a server that went quiet).
FINAL_WATCHDOG_MS = 15_000
_NOTHING_HEARD = Text(
    "Nothing was heard — try again, a little closer to the microphone.",
    "Không nghe thấy gì — hãy thử lại, nói gần micro hơn một chút.",
)
_LIVE_FAILED = Text(
    "Live transcription stopped ({error}): the question is transcribed when you finish.",
    "Chép lời trực tiếp đã dừng ({error}): câu hỏi sẽ được chép khi bạn nói xong.",
)
_NO_LIVE_INPUT = Text(
    "The microphone cannot be heard live, so live transcription cannot run: press again to "
    "record your question and have it transcribed when you stop.",
    "Không nghe được micro trực tiếp nên không chép lời trực tiếp được: hãy nhấn lại để ghi âm "
    "câu hỏi và chép lời khi bạn dừng.",
)


class StreamingDictationPipeline(ListenPipeline):
    """Takes one live spoken turn at a time and reports it (see the module docstring).

    Main thread only.

    Args:
        listener: Endpoints a turn and hands over its audio (:class:`~...runtime.
            TurnListener`).
        streamer: Builds the live provider, per turn (a settings change applies to the next).
        transcriber: Builds the offline provider a failed live turn falls back on.
        background: ``(op, on_done, on_failed, label)``: runs ``op`` off the main thread and
            its result back on it.
        timer: ``(milliseconds, callback)``: runs ``callback`` once on the main thread later.
        post: Runs a callback on the main thread (from any thread).
        language: The language the turn is spoken in (``""``: the model's own).
        endpointing: When a turn starts and ends.
    """

    def __init__(
        self,
        *,
        listener: Any,
        streamer: Callable[[], Any],
        transcriber: Callable[[], Any],
        background: Callable[..., None],
        timer: Callable[[int, Callable[[], None]], None],
        post: Callable[[Callable[[], None]], None],
        language: Callable[[], str] = lambda: "",
        endpointing: Optional[Endpointing] = None,
    ) -> None:
        super().__init__()
        self._turns = HandsFreePipeline(listener, timer)
        self._streamer = streamer
        self._transcription = Transcription(transcriber, background)
        self._timer = timer
        self._post = post
        self._language = language
        self._endpointing = endpointing or Endpointing()
        self._report: Callable[[TurnUpdate], None] = lambda _update: None
        self._phase = IDLE
        self._provider: Optional[Any] = None
        self._capture: Optional[LiveCapture] = None
        self._heard = ""
        self._live_failed = False
        self._hooks = TurnHooks(
            on_speech=self._speech_started,
            on_end=self._stop,
            on_nothing=self._nothing_said,
            on_lost=self._listen_lost,
        )

    @classmethod
    def in_anki(
        cls,
        streamer: Callable[[], Any],
        transcriber: Callable[[], Any],
        language: Callable[[], str] = lambda: "",
    ) -> StreamingDictationPipeline:
        """A live turn on the default microphone (or the one chosen for it)."""
        from omnia.core.intelligence.speech.audio.live_input import LiveMicInput
        from omnia.core.intelligence.speech.listening.runtime import TurnListener
        from omnia.core.system import anki_compat

        def background(op: Any, on_done: Any, on_failed: Any, label: Any) -> None:
            anki_compat.run_in_background(
                op,
                on_success=on_done,
                on_failure=on_failed,
                label=label,
                uses_collection=False,
            )

        return cls(
            listener=TurnListener(LiveMicInput(), post=anki_compat.run_on_main),
            streamer=streamer,
            transcriber=transcriber,
            background=background,
            timer=anki_compat.single_shot,
            post=anki_compat.run_on_main,
            language=language,
        )

    @property
    def phase(self) -> str:
        """Where the turn is: idle, listening, recording or transcribing."""
        return self._phase

    # --- what the surface calls ---------------------------------------------------------
    def press(self, report: Callable[[TurnUpdate], None]) -> None:
        """Start a turn, or end the one in progress (its final pass follows).

        Pressed while the final pass runs, it does nothing: the text is on its way.
        """
        if self._phase in (LISTENING, RECORDING):
            self._stop()
        elif self._phase == IDLE:
            self._report = report
            self._start()

    def stop(self) -> None:
        """End the turn in progress and keep what was said (Esc): as a second press."""
        if self._phase in (LISTENING, RECORDING):
            self._stop()

    def cancel(self) -> None:
        """Drop the turn in progress, whatever it is; nothing is reported but the end."""
        if self._phase == IDLE:
            return
        self._abandon()
        self._report(TurnUpdate(IDLE))

    # --- a turn -------------------------------------------------------------------------
    def _start(self) -> None:
        try:
            provider = self._streamer()
        # Boundary: a speech choice that cannot be built is a message, not a crash.
        except Exception as exc:
            self._fail(message_of(exc))
            return
        take = self._next_take()
        self._provider = provider
        self._heard = ""
        self._live_failed = provider is None
        language = self._language()

        def open_utterance(live: Any, sample_rate: int) -> None:
            live.start(sample_rate, language, self._listener_for(take))

        self._capture = LiveCapture(provider, open_utterance)
        try:
            self._turns.listen(
                self._endpointing,
                self._hooks,
                check_input=False,
                on_audio=self._capture.take,
            )
        # Boundary: a live input that cannot open leaves nothing to stream from.
        except Exception as exc:
            logger.info("speech_input: no live listening for a live turn: %s", exc)
            self._lost()
            return
        self._phase = LISTENING
        self._push(LISTENING)

    def _listener_for(self, take: int) -> StreamListener:
        """The provider's callbacks, each posted to the main thread with its take."""
        return StreamListener(
            on_partial=lambda text: self._post(lambda: self._partial(take, text)),
            on_final=lambda transcript: self._post(
                lambda: self._final(take, transcript)
            ),
            on_error=lambda exc: self._post(lambda: self._live_error(take, exc)),
            on_endpoint=lambda: self._post(lambda: self._endpoint(take)),
        )

    def _speech_started(self, _event: TurnEvent) -> None:
        if self._phase == LISTENING:
            self._phase = RECORDING
            self._push(RECORDING)

    def _partial(self, take: int, text: str) -> None:
        if take != self._take or self._phase not in (
            LISTENING,
            RECORDING,
            TRANSCRIBING,
        ):
            return
        self._heard = text.strip()
        self._report(TurnUpdate(self._phase, text=self._heard, tentative=True))

    def _endpoint(self, take: int) -> None:
        """The server heard the speaker stop: the turn ends, as on a pause."""
        if take == self._take and self._phase in (LISTENING, RECORDING):
            self._stop()

    def _listen_lost(self, reason: object) -> None:
        """Before any speech, the live stream cannot tell a turn: live cannot run."""
        if self._phase == LISTENING:
            logger.warning(
                "speech_input: live listening lost for a live turn: %s", reason
            )
            self._lost()

    def _lost(self) -> None:
        self._abandon()
        self._report(
            TurnUpdate(IDLE, done=True, error=tr(_NO_LIVE_INPUT), live_lost=True)
        )

    def _nothing_said(self) -> None:
        """Nothing was said in time: the turn ends empty."""
        self._abandon()
        self._report(TurnUpdate(IDLE, done=True, note=tr(_NOTHING_HEARD)))

    def _stop(self) -> None:
        """The turn is over: the microphone closes, and the final pass (or the whole
        recording's transcription) follows."""
        self._turns.cancel()
        if self._capture is not None:
            self._capture.close()
        self._phase = TRANSCRIBING
        take = self._take
        self._report(
            TurnUpdate(TRANSCRIBING, text=self._heard, tentative=bool(self._heard))
        )
        if self._capture is None or not self._capture.sample_rate:
            self._end(self._heard)  # no audio arrived at all
            return
        if self._live_failed or self._provider is None:
            self._transcribe_whole(take)
            return
        self._provider.finish()
        self._timer(FINAL_WATCHDOG_MS, lambda: self._final_late(take))

    def _final(self, take: int, transcript: Any) -> None:
        if take != self._take or self._phase == IDLE or self._live_failed:
            return
        text = (
            " ".join(str(getattr(transcript, "text", "") or "").split()) or self._heard
        )
        self._end(text)

    def _final_late(self, take: int) -> None:
        if take == self._take and self._phase == TRANSCRIBING and not self._live_failed:
            logger.warning(
                "speech_input: no final pass in time; transcribing the recording"
            )
            self._drop_live()
            self._transcribe_whole(take)

    def _live_error(self, take: int, exc: Exception) -> None:
        """The live utterance failed: the turn goes on, and is transcribed whole."""
        if take != self._take or self._phase == IDLE or self._live_failed:
            return
        logger.warning("speech_input: live transcription failed: %s", exc)
        self._drop_live()
        if self._phase == TRANSCRIBING:
            self._transcribe_whole(take)
            return
        self._report(
            TurnUpdate(
                self._phase,
                text=self._heard,
                tentative=bool(self._heard),
                note=tr(_LIVE_FAILED.format(error=message_of(exc))),
            )
        )

    def _drop_live(self) -> None:
        self._live_failed = True
        if self._capture is not None:
            self._capture.drop_live()
        if self._provider is not None:
            self._provider.cancel()

    def _transcribe_whole(self, take: int) -> None:
        """The recording, transcribed once by the offline provider."""
        data = self._capture.wav() if self._capture is not None else b""
        if not data:
            self._end(self._heard)
            return
        try:
            self._transcription.start(
                data,
                lambda text: self._transcribed(take, text),
                lambda exc: self._transcribe_failed(take, exc),
            )
        # Boundary: an offline provider that cannot be built is a message.
        except Exception as exc:
            self._fail(message_of(exc))

    def _transcribed(self, take: int, text: str) -> None:
        if take == self._take and self._phase == TRANSCRIBING:
            self._end(text or self._heard)

    def _transcribe_failed(self, take: int, exc: Exception) -> None:
        if take == self._take and self._phase == TRANSCRIBING:
            logger.warning("speech_input: transcription failed: %s", exc)
            self._fail(
                t(
                    "Transcription failed: {error}",
                    "Chép lời thất bại: {error}",
                    error=exc,
                )
            )

    # --- state helpers ------------------------------------------------------------------
    def _end(self, text: str) -> None:
        self._phase = IDLE
        self._provider = None
        if not text:
            self._report(TurnUpdate(IDLE, done=True, note=tr(_NOTHING_HEARD)))
            return
        self._report(TurnUpdate(IDLE, text=text, done=True))

    def _abandon(self) -> None:
        """End the take: stop listening and drop the utterance; ignore late results."""
        self._turns.cancel()
        if self._capture is not None:
            self._capture.close()
        if self._provider is not None:
            self._provider.cancel()
        self._provider = None
        self._next_take()
        self._phase = IDLE

    def _fail(self, message: str) -> None:
        self._phase = IDLE
        if self._provider is not None:
            self._provider.cancel()
        self._provider = None
        self._report(TurnUpdate(IDLE, done=True, error=str(message)))

    def _push(self, phase: str) -> None:
        self._report(TurnUpdate(phase, text=self._heard, tentative=bool(self._heard)))
