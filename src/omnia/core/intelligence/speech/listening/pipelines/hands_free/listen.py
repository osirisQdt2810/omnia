"""One hands-free listen: opened on the live input, ended by itself, watched by two clocks.

What every surface that listens without a second press shares (Voice Answer's hands-free
answers and its "done" on the answer side, the Assistant's dictation): open the
:class:`~...runtime.TurnListener` for one turn, route what it hears by phase, and guard it with
the main thread's clock as well as the audio's own, because a stream can stall or never start:

* the listen hears from now on (:attr:`TurnHooks.on_ready`, optional): the microphone sends
  sound and the room is measured;
* the detector's events: speech started (:attr:`TurnHooks.on_speech`), the turn ended
  (:attr:`TurnHooks.on_end`), nothing said in time (:attr:`TurnHooks.on_nothing`);
* the listener losing the stream (ADR-099): during speech the turn simply ends; before it, the
  stream cannot tell a turn (:attr:`TurnHooks.on_lost`), and the surface falls back;
* a live meter (:attr:`TurnHooks.on_meter`, optional): what the listen hears, a few times a
  second, while no speech has started;
* an interim pass (:class:`~.interim.InterimPass`, optional, when armed): the take's audio kept,
  and the take so far transcribed at each short pause after speech;
* by the clock: no audio at all by :data:`~...endpointing.NO_AUDIO_MS` (when ``check_input``);
  still undecided past the start timeout plus :data:`LISTEN_GRACE_MS` (nothing said, or, with
  ``deaf_is_lost``, a stream that measured no audio); past the start timeout and the maximum
  plus that grace, the turn ends.

Each :meth:`HandsFreePipeline.listen` is a take: :meth:`HandsFreePipeline.cancel` (and the next
listen) drops every late event and timer of the one before. No ``aqt`` import: the listener and
the timer are handed in.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any, Optional

from omnia.core.components.logs import get_logger
from omnia.core.intelligence.speech.listening.endpointing import (
    NO_AUDIO_MS,
    Endpointing,
)
from omnia.core.intelligence.speech.listening.pipelines.pipeline import ListenPipeline
from omnia.core.intelligence.speech.listening.turn import (
    NO_SPEECH,
    PAUSED,
    READY,
    SPEECH_STARTED,
    TURN_ENDED,
    TurnEvent,
)

if TYPE_CHECKING:
    from omnia.core.intelligence.speech.audio.pcm_format import PcmFormat
    from omnia.core.intelligence.speech.listening.pipelines.hands_free.interim import (
        InterimPass,
    )
    from omnia.core.intelligence.speech.listening.runtime import MeterReading

logger = get_logger("speech_input")

#: How far past its timings (by the clock) a listen may go undecided. Audio arrives in chunks,
#: a little behind; past this the clock decides.
LISTEN_GRACE_MS = 2000

IDLE = "idle"
LISTENING = "listening"
SPEAKING = "speaking"


@dataclass(frozen=True)
class TurnHooks:
    """What a surface does with a listen's outcomes, each on the main thread.

    Attributes:
        on_speech: Speech started (the detector's event, placed where its sound began).
        on_end: The turn is over: a pause after speech, the maximum, or the stream lost
            during speech. The surface stops and keeps what was said.
        on_nothing: Nothing was said in time.
        on_lost: Before any speech, the stream cannot tell a turn (it stopped, sends only
            digital silence or no audio at all); called with why (an exception, or a line).
        on_meter: What the listen hears now, every ``METER_MS`` of audio while no speech has
            started (None: no meter).
        on_ready: The microphone sends sound and the room is measured: a word said from here
            on is heard (its event says how far into the listen). None: nobody asks.
    """

    on_speech: Callable[[TurnEvent], None]
    on_end: Callable[[], None]
    on_nothing: Callable[[], None]
    on_lost: Callable[[object], None]
    on_meter: Optional[Callable[[MeterReading], None]] = None
    on_ready: Optional[Callable[[TurnEvent], None]] = None


class HandsFreePipeline(ListenPipeline):
    """Opens one hands-free listen at a time (see the module docstring).

    Args:
        listener: Endpoints a turn (:class:`~...runtime.TurnListener`): ``start(endpointing,
            on_event, on_error)``, ``stop()``, ``received_ms``.
        timer: ``(milliseconds, callback)``: runs ``callback`` once on the main thread later.
    """

    def __init__(
        self, listener: Any, timer: Callable[[int, Callable[[], None]], None]
    ) -> None:
        super().__init__()
        self._listener = listener
        self._timer = timer
        self._phase = IDLE
        self._hooks: Optional[TurnHooks] = None
        self._deaf_is_lost = True
        self._interim: Optional[InterimPass] = None

    @property
    def phase(self) -> str:
        """``idle``, ``listening`` (no speech yet) or ``speaking``."""
        return self._phase

    def listen(
        self,
        endpointing: Endpointing,
        hooks: TurnHooks,
        *,
        check_input: bool = True,
        deaf_is_lost: bool = True,
        on_audio: Optional[Callable[[bytes, PcmFormat], None]] = None,
        interim: Optional[InterimPass] = None,
    ) -> None:
        """Open the live input and listen for one turn (a listen still open is dropped).

        Args:
            endpointing: The turn's timings, sensitivity and noise handling.
            hooks: Where its outcomes go.
            check_input: Fall back early when no audio at all arrives by ``NO_AUDIO_MS``.
            deaf_is_lost: At the start timeout, a stream that measured no audio is lost
                (:attr:`TurnHooks.on_lost`) rather than a silence (:attr:`TurnHooks.on_nothing`).
            on_audio: Each chunk and its format, ON THE LISTENER'S WORKER THREAD (live
                speech-to-text, ADR-120); None: the audio is only measured.
            interim: Hears the take so far at each short pause, when armed (it then takes the
                audio, so ``on_audio`` is not given with it); disarmed when the listen closes.

        Raises:
            Exception: Whatever opening the live input raises; nothing is left open then.
        """
        take = self._next_take()
        self._phase = IDLE
        # Only asked for when drawn: a listener without a meter is started as it always was.
        meter: dict[str, Any] = (
            {"on_meter": lambda reading: self._metered(take, reading)}
            if hooks.on_meter is not None
            else {}
        )
        self._interim = interim if interim is not None and interim.armed else None
        if self._interim is not None:
            endpointing = self._interim.endpointing(endpointing)
            on_audio = self._interim.hear
        if on_audio is not None:
            meter["on_audio"] = on_audio
        self._listener.start(
            endpointing,
            lambda event: self._heard(take, event),
            lambda exc: self._failed(take, exc),
            **meter,
        )
        self._phase = LISTENING
        self._hooks = hooks
        self._deaf_is_lost = deaf_is_lost
        if check_input:
            self._timer(NO_AUDIO_MS, lambda: self._input_check(take))
        self._timer(
            endpointing.start_timeout_ms + LISTEN_GRACE_MS,
            lambda: self._undecided(take),
        )
        self._timer(
            endpointing.start_timeout_ms + endpointing.max_speech_ms + LISTEN_GRACE_MS,
            lambda: self._time_up(take),
        )

    def cancel(self) -> None:
        """Close the listen: the live input stops, and nothing more of it is reported."""
        self._next_take()
        self._phase = IDLE
        self._listener.stop()
        if self._interim is not None:
            self._interim.disarm()
            self._interim = None

    # --- what the listener and the clocks say ----------------------------------------------
    def _heard(self, take: int, event: TurnEvent) -> None:
        if take != self._take or self._hooks is None:
            return
        if event.kind == READY and self._phase == LISTENING:
            if self._hooks.on_ready is not None:
                self._hooks.on_ready(event)
        elif event.kind == SPEECH_STARTED and self._phase == LISTENING:
            self._phase = SPEAKING
            self._hooks.on_speech(event)
        elif event.kind == TURN_ENDED and self._phase in (LISTENING, SPEAKING):
            self._hooks.on_end()
        elif event.kind == NO_SPEECH and self._phase == LISTENING:
            self._hooks.on_nothing()
        elif event.kind != PAUSED or self._phase != SPEAKING or self._interim is None:
            return
        else:
            self._interim.paused()

    def _metered(self, take: int, reading: MeterReading) -> None:
        live = take == self._take and self._phase == LISTENING
        if live and self._hooks is not None and self._hooks.on_meter is not None:
            self._hooks.on_meter(reading)

    def _failed(self, take: int, exc: Exception) -> None:
        """The live stream failed or was lost: keep what was said, or fall back."""
        if take != self._take or self._hooks is None:
            return
        logger.warning("speech_input: the live listen was lost: %s", exc)
        if self._phase == SPEAKING:
            self._hooks.on_end()
        elif self._phase == LISTENING:
            self._hooks.on_lost(exc)

    def _input_check(self, take: int) -> None:
        """Early, by the clock: a listen that was sent no audio cannot tell a turn."""
        live = take == self._take and self._phase == LISTENING
        if live and self._hooks is not None and self._listener.received_ms == 0:
            self._hooks.on_lost("no audio arrived")

    def _undecided(self, take: int) -> None:
        """Past the start timeout by the clock and still undecided: nothing said, or no sound."""
        if take != self._take or self._phase != LISTENING or self._hooks is None:
            return
        if self._deaf_is_lost and self._listener.received_ms == 0:
            self._hooks.on_lost("no audio by the start timeout")
            return
        self._hooks.on_nothing()

    def _time_up(self, take: int) -> None:
        live = take == self._take and self._phase in (LISTENING, SPEAKING)
        if live and self._hooks is not None:
            self._hooks.on_end()
