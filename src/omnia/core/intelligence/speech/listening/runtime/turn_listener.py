"""Hands-free listening, live: the microphone's levels endpointed off the main thread.

The microphone stream (:class:`~omnia.core.intelligence.speech.audio.live_input.LiveMicInput`) delivers chunks on
the Qt main thread; :class:`TurnListener` only queues them there. A thread of its own reads them
as frames (:mod:`..features`: the level, and what the listen's voice activity reads besides)
and runs the detector (:mod:`..turn`), and every event it finds is
posted back to the main thread, where its owner (Voice Answer's hands-free controller, the
Assistant's microphone) acts on it. The main thread never measures
a sample.

A stream that cannot tell a turn is reported as :class:`InputLost` through the error callback,
never as a quiet room (ADR-099): the microphone stopped on its own, or, as :class:`SilentInput`
naming the device, the first :data:`~..endpointing.DEAD_INPUT_MS` of audio are exact digital
silence (all-zero samples: a CoreAudio input that cannot serve the format, a Bluetooth headset
whose microphone sends nothing to this computer). The owner decides what to do: fall back to a
take the learner stops by hand, or say the microphone sends no sound (ADR-117).
:meth:`TurnListener.summary` holds the device, levels and format of the last listen for one
diagnostic log line (never audio).

A listen is deaf at first: a Bluetooth headset sends zeros while it switches to its microphone,
and the detector measures the room before it looks for speech. Once both are over the listener
posts one :data:`~..turn.READY` event (ADR-141), so its owner says "Listening" only when a word
would be heard.

From then on a :class:`~.meter.MeterReading` is posted every
:data:`~.meter.METER_MS` of audio to whoever asked for one, for a live meter; and whoever asked
for the audio itself (live speech-to-text, ADR-120) gets each chunk with its format, on the
worker thread, before it is measured.

A listen in the AI mode asks its owner's :class:`~..activity.neural.SpeechSource` for the
voice-activity model as it starts, and tells it, once, when it had to do without (ADR-149).

Each :meth:`TurnListener.start` is a session with its own queue: a worker still finishing an
earlier session never sees the next one's audio, and an event it posts late carries the
callback of the session it belongs to (which the controller checks against its take).
"""

from __future__ import annotations

import queue
import threading
from collections.abc import Callable
from dataclasses import replace
from functools import partial
from typing import Any, Optional

from omnia.core.components.logs import get_logger
from omnia.core.intelligence.speech.audio.pcm_format import PcmFormat
from omnia.core.intelligence.speech.listening.activity import SpeechSource
from omnia.core.intelligence.speech.listening.endpointing import (
    DEAD_INPUT_MS,
    NEURAL,
    Endpointing,
)
from omnia.core.intelligence.speech.listening.features import SILENCE_DB, FrameReader
from omnia.core.intelligence.speech.listening.runtime.meter import (
    LevelMeter,
    MeterReading,
)
from omnia.core.intelligence.speech.listening.turn import (
    CALIBRATING,
    READY,
    TurnDetector,
    TurnEvent,
)

logger = get_logger("speech_input")

#: Put on a session's queue to end its worker.
_STOP = object()


class InputLost(Exception):  # noqa: N818 - a state the owner falls back on, not a fault
    """The live stream stopped, or sends exact digital silence: it cannot tell a turn.

    Not a quiet room: a real microphone always carries some noise.
    """


class SilentInput(InputLost):
    """The microphone opened, but sends only exact digital silence: no sound reaches Omnia.

    Args:
        device: The microphone's name, as the system shows it (``""``: unknown).
    """

    def __init__(self, device: str = "") -> None:
        super().__init__("the microphone sends only digital silence")
        self.device = device


def _spawn_daemon(work: Callable[[], None]) -> None:
    """Run ``work`` on a thread of its own that never keeps Anki from closing."""
    threading.Thread(target=work, name="omnia-voice-listen", daemon=True).start()


class _Session:
    """One listen: its queue, its detector and where its events go."""

    def __init__(
        self,
        endpointing: Endpointing,
        on_event: Callable[[TurnEvent], None],
        on_error: Callable[[Exception], None],
        on_meter: Optional[Callable[[MeterReading], None]] = None,
        on_audio: Optional[Callable[[bytes, PcmFormat], None]] = None,
    ) -> None:
        self.queue: queue.SimpleQueue[Any] = queue.SimpleQueue()
        self.detector = TurnDetector(endpointing)
        self.frames: Optional[FrameReader] = None
        self.on_event = on_event
        self.on_error = on_error
        self.on_meter = on_meter
        self.on_audio = on_audio
        self.pcm: Optional[PcmFormat] = None
        self.meter = LevelMeter()
        # Health and diagnostics, written by the worker, read for one log line.
        self.device = ""
        self.format = ""
        self.chunks = 0
        self.silent_ms = 0
        self.received_ms = 0
        self.alive = False
        self.ready = False
        self.told = False
        self.peak_db = SILENCE_DB

    def check(self, level_db: float, frame_ms: int) -> bool:
        """Take one frame's level; False once the stream proves dead (digital silence)."""
        self.received_ms += frame_ms
        self.peak_db = max(self.peak_db, level_db)
        if self.alive:
            return True
        if level_db > SILENCE_DB:
            self.alive = True
            return True
        self.silent_ms += frame_ms
        return self.silent_ms < DEAD_INPUT_MS

    def became_ready(self) -> bool:
        """Whether speech can start the turn from this frame on (True once a listen)."""
        if self.ready or not self.alive or self.detector.state == CALIBRATING:
            return False
        self.ready = True
        return True

    def fell_back(self) -> str:
        """Why the listen just gave its voice-activity model up (once a listen; else ``""``)."""
        if self.told or not (why := self.detector.activity.fell_back):
            return ""
        self.told = True
        return why


class TurnListener:
    """Listens for one turn at a time and reports its events on the main thread.

    Args:
        mic: The live input: ``start(on_chunk) -> PcmFormat`` and ``stop()``, main thread.
        post: Runs a callback on the main thread (from the worker).
        spawn: Starts the worker; a daemon thread by default (tests run it inline).
        speech: Gives a listen in the AI mode its voice-activity model, and hears when it did
            without; None: such a listen judges as Robust, silently.
    """

    def __init__(
        self,
        mic: Any,
        *,
        post: Callable[[Callable[[], None]], None],
        spawn: Callable[[Callable[[], None]], None] = _spawn_daemon,
        speech: Optional[SpeechSource] = None,
    ) -> None:
        self._speech = speech
        self._mic = mic
        self._post = post
        self._spawn = spawn
        self._session: Optional[_Session] = None
        # The last listen, open or closed, for :meth:`summary`.
        self._last: Optional[_Session] = None

    @property
    def listening(self) -> bool:
        """Whether a listen is open."""
        return self._session is not None

    @property
    def heard_ms(self) -> int:
        """Milliseconds of audio the open listen has measured (0 when none is open)."""
        return self._session.detector.heard_ms if self._session is not None else 0

    @property
    def received_ms(self) -> int:
        """Milliseconds of audio the open listen was sent (0 when none is open): ahead of
        :attr:`heard_ms` while a voice-activity model loads and the audio waits for it.
        """
        return self._session.received_ms if self._session is not None else 0

    def start(
        self,
        endpointing: Endpointing,
        on_event: Callable[[TurnEvent], None],
        on_error: Callable[[Exception], None],
        on_meter: Optional[Callable[[MeterReading], None]] = None,
        on_audio: Optional[Callable[[bytes, PcmFormat], None]] = None,
    ) -> None:
        """Open the microphone and listen for one turn (an open listen is closed first).

        Args:
            endpointing: The turn's timings, sensitivity and noise handling.
            on_event: Called on the main thread with each event the detector finds.
            on_error: Called on the main thread when the stream fails or is lost.
            on_meter: Called on the main thread with a reading every ``METER_MS`` once
                the listen is ready (None: no meter).
            on_audio: Called ON THE WORKER THREAD with each chunk and its format, before it
                is measured (None: the audio goes nowhere else). It must not block.

        Raises:
            Exception: Whatever opening the microphone raises; nothing is left open then.
        """
        self.stop()
        noise = endpointing.noise
        if noise.mode == NEURAL and self._speech is not None:
            noise = replace(noise, detector=self._speech.detector(noise))
            endpointing = replace(endpointing, noise=noise)
        session = _Session(endpointing, on_event, on_error, on_meter, on_audio)
        pcm = self._mic.start(session.queue.put, partial(self._mic_stopped, session))
        session.pcm = pcm
        session.device = str(getattr(self._mic, "device_name", "") or "")
        activity = session.detector.activity
        session.frames = FrameReader(
            pcm,
            spectrum=activity.needs_spectrum,
            samples=activity.needs_samples,
        )
        session.format = str(pcm)
        self._session = self._last = session
        self._spawn(partial(self._work, session))

    def summary(self) -> dict[str, Any]:
        """The last listen's format and levels, for one diagnostic log line (no audio)."""
        session = self._last
        if session is None:
            return {}
        detector = session.detector
        return {
            "device": session.device,
            "format": session.format,
            "heard_ms": detector.heard_ms,
            "chunks": session.chunks,
            "peak_db": round(session.peak_db, 1),
            "floor_db": round(detector.floor_db, 1),
            "start_db": round(detector.start_db(), 1),
        }

    def stop(self) -> None:
        """Close the microphone and end the worker. Safe when nothing is open."""
        session, self._session = self._session, None
        if session is not None:
            self._mic.stop()
            session.queue.put(_STOP)

    def _mic_stopped(self, session: _Session, why: str) -> None:
        """The microphone stopped on its own (main thread): the listen cannot go on."""
        if self._session is session:
            logger.warning("speech_input: the microphone stopped: %s", why)
            session.on_error(InputLost(f"the microphone stopped ({why})"))

    def _work(self, session: _Session) -> None:
        """The worker: measure each chunk and post what the detector finds, until done."""
        try:
            while True:
                chunk = session.queue.get()
                if chunk is _STOP or session.frames is None:
                    return
                session.chunks += 1
                if session.on_audio is not None and session.pcm is not None:
                    session.on_audio(chunk, session.pcm)
                frames = session.frames.feed(chunk)
                frame_ms = session.frames.frame_ms
                for frame in frames:
                    if not session.check(frame.level_db, frame_ms):
                        lost = SilentInput(session.device)
                        self._post(partial(session.on_error, lost))
                        return
                    events = session.detector.hear(frame)
                    if session.became_ready():
                        ready = TurnEvent(READY, session.detector.heard_ms)
                        self._post(partial(session.on_event, ready))
                    reading = session.meter.feed(
                        frame.level_db, frame_ms, session.detector
                    )
                    metered = session.ready and session.on_meter is not None
                    if reading is not None and metered:
                        self._post(partial(session.on_meter, reading))
                    for event in events:
                        self._post(partial(session.on_event, event))
                    if why := session.fell_back():
                        self._fell_back(why)
                    if session.detector.done:
                        return
        # Boundary: a worker thread has no caller to raise to; the controller says so instead.
        except Exception as exc:
            logger.exception("speech_input: hands-free listening failed")
            self._post(partial(session.on_error, exc))
        finally:
            session.detector.activity.close()

    def _fell_back(self, why: str) -> None:
        """The AI mode listens as Robust from here (worker): said once a listen."""
        logger.warning("speech_input: AI listening as Robust: %s", why)
        if self._speech is not None:
            self._post(partial(self._speech.fell_back, why))
