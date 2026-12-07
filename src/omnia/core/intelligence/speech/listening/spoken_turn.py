"""One spoken turn → its text: record it, end it on a pause, transcribe it (no ``aqt`` import).

What a surface that takes dictation needs, and no more: the Assistant's composer fills its box
with what was said, and the learner edits it and sends it like typed text. Nothing here speaks
back (no TTS) and nothing here knows a card.

A turn, with one press of the microphone::

    idle ──press──> listening ──speech──> recording ──pause or press──> transcribing ──> idle
                        │                                                    (the text)
                        └── nothing said in time: idle, with an empty text

* **Recording stays Anki's own** (:class:`~omnia.core.intelligence.speech.audio.recorder.MicRecorder`): it records
  from the moment of the press, so nothing said before speech was detected is lost (ADR-045).
* **The end is heard, not pressed**: a :class:`~.turn_listener.TurnListener` measures the
  microphone off the main thread and ends the turn after a pause (:class:`~.endpointing.
  Endpointing`'s defaults: 1.2 s of silence, 6 s to start, 60 s at most). A press stops it early,
  so the same button is also press-to-talk.
* **Where the live listener cannot open** (a device another app holds exclusively), the turn is
  press-to-talk only: it records until the second press, or :data:`MAX_RECORDING_MS`.
* **The transcript** comes from the speech provider the caller builds (its own model choice,
  else Omnia's default), off the main thread; the first use of a local model downloads it under
  a progress window that says so.

Every timer and background result carries the TAKE it belongs to: a cancel, or the next press,
makes every late result of the take before it a no-op.

Voice Answer composes the same parts its own way, because a reviewer turn also waits for the
card's audio, holds Auto Flip and delivers into a card; this is the shape without a card.
"""

from __future__ import annotations

import re
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any, Optional

from omnia.core.components.logs import get_logger
from omnia.core.intelligence.speech.listening.endpointing import Endpointing
from omnia.core.intelligence.speech.listening.turn_detector import (
    NO_SPEECH,
    SPEECH_STARTED,
    TURN_ENDED,
    TurnEvent,
)
from omnia.core.language.i18n import Text, message_of, t, tr

logger = get_logger("speech_input")

IDLE = "idle"
LISTENING = "listening"
RECORDING = "recording"
TRANSCRIBING = "transcribing"

#: A turn recorded by presses alone stops itself after this long (Voice Answer's cap: two
#: minutes of WAV stays under the cloud transcription APIs' 25 MB upload limit).
MAX_RECORDING_MS = 120_000
#: Anki's recorder writes its file a moment after stop, and on failure never calls back; past
#: this the take is given up instead of saying "Transcribing…" for ever.
STOP_WATCHDOG_MS = 10_000
#: How far past the start timeout (by the clock) a listen may go undecided before the
#: microphone is taken to have sent nothing.
LISTEN_GRACE_MS = 2000

_SPACES = re.compile(r"\s+")
_NOTHING_HEARD = Text(
    "Nothing was heard — try again, a little closer to the microphone.",
    "Không nghe thấy gì — hãy thử lại, nói gần micro hơn một chút.",
)


@dataclass(frozen=True)
class TurnUpdate:
    """Where a turn is now, for whoever shows it.

    Attributes:
        phase: :data:`IDLE`, :data:`LISTENING`, :data:`RECORDING` or :data:`TRANSCRIBING`.
        text: The transcript, once the turn is over (``""``: nothing was said).
        done: True on the update that ends the turn with ``text``.
        error: Why the turn failed, in the current language (``""``: it did not).
        note: A line about the phase (a first-use download), in the current language.
    """

    phase: str
    text: str = ""
    done: bool = False
    error: str = ""
    note: str = ""


class SpokenTurn:
    """Takes one spoken turn at a time and reports it (see the module docstring).

    Main thread only, like the recorder it drives.

    Args:
        recorder: ``start()``, ``stop(on_done(bytes, error))`` and ``recording`` (Anki's own).
        listener: Endpoints a turn (:class:`~.turn_listener.TurnListener`): ``start(
            endpointing, on_event, on_error)``, ``stop()``, ``heard_ms``.
        transcriber: Builds the speech-to-text provider, per turn, so a settings change applies
            to the next one.
        background: ``(op, on_done, on_failed, label)``: runs ``op`` off the main thread and
            its result back on it.
        timer: ``(milliseconds, callback)``: runs ``callback`` once on the main thread later.
        language: The language the turn is spoken in, or ``""`` to let the provider detect it.
        endpointing: When a turn starts and ends.
    """

    def __init__(
        self,
        *,
        recorder: Any,
        listener: Any,
        transcriber: Callable[[], Any],
        background: Callable[..., None],
        timer: Callable[[int, Callable[[], None]], None],
        language: Callable[[], str] = lambda: "",
        endpointing: Optional[Endpointing] = None,
    ) -> None:
        self._recorder = recorder
        self._listener = listener
        self._transcriber = transcriber
        self._background = background
        self._timer = timer
        self._language = language
        self._endpointing = endpointing or Endpointing()
        self._report: Callable[[TurnUpdate], None] = lambda _update: None
        self._phase = IDLE
        self._take = 0
        # True while the provider works on the recording (not while the recorder writes it).
        self._busy = False

    @classmethod
    def in_anki(
        cls, transcriber: Callable[[], Any], language: Callable[[], str] = lambda: ""
    ) -> SpokenTurn:
        """A turn on Anki's own recorder and the default microphone."""
        from omnia.core.intelligence.speech.audio.live_input import LiveMicInput
        from omnia.core.intelligence.speech.audio.recorder import MicRecorder
        from omnia.core.intelligence.speech.listening.turn_listener import TurnListener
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
            recorder=MicRecorder(),
            listener=TurnListener(LiveMicInput(), post=anki_compat.run_on_main),
            transcriber=transcriber,
            background=background,
            timer=anki_compat.single_shot,
            language=language,
        )

    @property
    def phase(self) -> str:
        """Where the turn is: idle, listening, recording or transcribing."""
        return self._phase

    # --- what the surface calls ---------------------------------------------------------
    def press(self, report: Callable[[TurnUpdate], None]) -> None:
        """The microphone was pressed: start a turn, or end the one in progress early.

        Pressed while transcribing, it does nothing: the text is on its way.
        """
        if self._phase in (LISTENING, RECORDING):
            self._stop()
        elif self._phase == IDLE:
            self._report = report
            self._start()

    def cancel(self) -> None:
        """Drop the turn in progress, whatever it is; nothing is transcribed or reported."""
        if self._phase == IDLE:
            return
        self._abandon()
        self._report(TurnUpdate(IDLE))

    # --- a turn -------------------------------------------------------------------------
    def _start(self) -> None:
        try:
            self._recorder.start()
        # Boundary: whatever the platform's recorder raises (no device, no permission) is
        # something to tell the learner, not a crash.
        except Exception as exc:
            logger.warning("speech_input: could not start recording: %s", exc)
            self._fail(
                t(
                    "Could not open the microphone: {error}",
                    "Không mở được micro: {error}",
                    error=exc,
                )
            )
            return
        self._take += 1
        take = self._take
        try:
            self._listener.start(
                self._endpointing,
                lambda event: self._on_turn(take, event),
                lambda exc: self._on_listen_failed(take, exc),
            )
        # Boundary: the live input failing to open leaves press-to-talk, which needs none.
        except Exception as exc:
            logger.info("speech_input: no live listening, press to stop: %s", exc)
            self._phase = RECORDING
            self._push(
                RECORDING,
                note=t(
                    "Recording… press the microphone again to stop.",
                    "Đang ghi âm… nhấn micro lần nữa để dừng.",
                ),
            )
            self._timer(MAX_RECORDING_MS, lambda: self._time_up(take))
            return
        self._phase = LISTENING
        self._push(LISTENING)
        timing = self._endpointing
        self._timer(
            timing.start_timeout_ms + LISTEN_GRACE_MS,
            lambda: self._listen_watchdog(take),
        )
        self._timer(
            timing.start_timeout_ms + timing.max_speech_ms + LISTEN_GRACE_MS,
            lambda: self._time_up(take),
        )

    def _on_turn(self, take: int, event: TurnEvent) -> None:
        if take != self._take:
            return
        if event.kind == SPEECH_STARTED and self._phase == LISTENING:
            self._phase = RECORDING
            self._push(RECORDING)
        elif event.kind == TURN_ENDED and self._phase in (LISTENING, RECORDING):
            self._stop()
        elif event.kind == NO_SPEECH and self._phase == LISTENING:
            self._nothing_said()

    def _on_listen_failed(self, take: int, exc: Exception) -> None:
        """The listener's worker failed: keep what was said, or say why nothing will be."""
        if take != self._take:
            return
        if self._phase == RECORDING:
            self._stop()
        elif self._phase == LISTENING:
            self._abandon()
            self._fail(
                t(
                    "Hands-free listening stopped: {error}",
                    "Nghe rảnh tay đã dừng: {error}",
                    error=exc,
                )
            )

    def _listen_watchdog(self, take: int) -> None:
        """Past the start timeout by the clock and still undecided: no answer, or no sound."""
        if take != self._take or self._phase != LISTENING:
            return
        if self._listener.heard_ms == 0:
            self._abandon()
            self._fail(
                t(
                    "No sound reached Omnia from the microphone. Check that it is "
                    "connected and that Anki may use it.",
                    "Omnia không nhận được âm thanh nào từ micro. Hãy kiểm tra micro đã "
                    "được cắm và Anki được phép dùng nó.",
                )
            )
            return
        self._nothing_said()

    def _time_up(self, take: int) -> None:
        if take == self._take and self._phase in (LISTENING, RECORDING):
            self._stop()

    def _nothing_said(self) -> None:
        """Nothing was said in time: the turn ends empty, never sent to the provider."""
        self._abandon()
        self._report(TurnUpdate(IDLE, done=True, note=tr(_NOTHING_HEARD)))

    def _stop(self) -> None:
        self._listener.stop()
        self._phase = TRANSCRIBING
        take = self._take
        self._push(TRANSCRIBING)
        self._recorder.stop(lambda data, error: self._on_recorded(take, data, error))
        self._timer(STOP_WATCHDOG_MS, lambda: self._stop_watchdog(take))

    def _stop_watchdog(self, take: int) -> None:
        # Still waiting for the recorder itself (not for the provider): it failed silently.
        if take == self._take and self._phase == TRANSCRIBING and not self._busy:
            self._fail(
                t("The recording could not be saved.", "Không lưu được bản ghi âm.")
            )

    def _on_recorded(self, take: int, data: bytes, error: str) -> None:
        if take != self._take:
            return
        if error or not data:
            self._fail(error or t("Nothing was recorded.", "Không ghi âm được gì."))
            return
        try:
            provider = self._transcriber()
            pending = provider.pending_download()
        # Boundary: an unknown provider or a config that cannot build it is a message.
        except Exception as exc:
            self._fail(message_of(exc))
            return
        label = None
        if pending:
            label = t(
                "Downloading {what} — first use only, then everything is offline…",
                "Đang tải {what} — chỉ lần đầu, sau đó mọi thứ chạy không cần mạng…",
                what=pending,
            )
        self._busy = True
        language = self._language()
        self._background(
            lambda: provider.transcribe(data, mime="audio/wav", language=language),
            lambda transcript: self._on_transcribed(take, transcript),
            lambda exc: self._on_transcribe_failed(take, exc),
            label,
        )

    def _on_transcribed(self, take: int, transcript: Any) -> None:
        self._busy = False
        if take != self._take:
            return
        text = _SPACES.sub(" ", str(getattr(transcript, "text", "") or "")).strip()
        self._phase = IDLE
        if not text:
            self._report(TurnUpdate(IDLE, done=True, note=tr(_NOTHING_HEARD)))
            return
        self._report(TurnUpdate(IDLE, text=text, done=True))

    def _on_transcribe_failed(self, take: int, exc: Exception) -> None:
        self._busy = False
        if take == self._take:
            logger.warning("speech_input: transcription failed: %s", exc)
            self._fail(
                t(
                    "Transcription failed: {error}",
                    "Chép lời thất bại: {error}",
                    error=exc,
                )
            )

    # --- state helpers ------------------------------------------------------------------
    def _abandon(self) -> None:
        """End the take: stop listening and recording (discarding it); ignore late results."""
        self._listener.stop()
        if self._recorder.recording:
            self._recorder.stop(lambda _data, _error: None)
        self._take += 1
        self._phase = IDLE
        self._busy = False

    def _fail(self, message: str) -> None:
        self._phase = IDLE
        self._busy = False
        self._report(TurnUpdate(IDLE, done=True, error=str(message)))

    def _push(self, phase: str, note: str = "") -> None:
        self._report(TurnUpdate(phase, note=note))
