"""Say "done" on the answer side to move on: a key press by voice, never a grade (ADR-106).

On the back of a card whose "Say “done” to move on" is on (:class:`~.setup.DoneSetup`), a
take that says the word "done" (:class:`~.word.DoneWord`) answers the card exactly as Enter /
Space does: the reviewer's default ease (Good), through its own answer, so the ease pipeline
folds it as any key press and a grade measured from the spoken answer on the question side
replaces Good by the Grading order. Nothing is scored or matched, no ``VoiceResult`` is kept,
nothing is typed, and the take is not kept for the Pronunciation check.

It **starts** by itself in Auto, once ALL of the back's own audio has ended (the shared side
audio gate: its ``[sound:]`` clips and the template's HTML5 audio) and "Start listening after"
has passed; in Manual, on the first press of the record shortcut or the 🎤 on the back. From
then on it **keeps listening until it hears "done"**, one short take after another, each
endpointed like a hands-free answer (Anki's recorder records, the turn listener ends the take
after a pause, :data:`~.setup.TAKE_MS` at most) and transcribed on its own:

* another word: a tooltip says what was heard, and it listens again at once;
* nothing said within :data:`~.setup.REARM_MS`: it quietly listens again;
* the back's audio starting again (R, or the template's): the take is dropped and it waits for
  the audio to end, so a "done" said over it never counts;
* a press while it listens checks what was said so far.

It **stops** only when "done" is heard, the card is answered (a key, Auto Flip), the card or
side changes, Voice Answer or its switch is turned off, or no speech at all was heard for
"Stop after no speech for" (:class:`~.idle.IdleWatch`): then it says "Listening paused" and a
press starts it again. The Pronunciation check's open panel pauses it (:meth:`pause`); closing
the panel resumes it (:meth:`resume`). A failure (no microphone, a failed transcription) stops
it with a message, never a loop.

The question's controller owns the microphone while its own take runs (``busy``): a "done" is
listened for only once it is idle. No ``aqt`` import: the reviewer is reached through the
bridge.
"""

from __future__ import annotations

import time
from collections.abc import Callable
from typing import Any, Optional

from omnia.core.components.logs import get_logger
from omnia.core.intelligence.speech.listening.turn_detector import (
    NO_SPEECH,
    SPEECH_STARTED,
    TURN_ENDED,
    TurnEvent,
)
from omnia.core.language.i18n import shortcut_label, t
from omnia.plugins.reviewing.voice_answer.config import VoiceAnswerSettings
from omnia.plugins.reviewing.voice_answer.feedback.take import TakeFeedback, short
from omnia.plugins.reviewing.voice_answer.listening.card_reader import CardReader
from omnia.plugins.reviewing.voice_answer.listening.done.idle import IdleWatch
from omnia.plugins.reviewing.voice_answer.listening.done.setup import DoneSetup
from omnia.plugins.reviewing.voice_answer.listening.done.word import (
    DONE_LANGUAGE,
    DoneWord,
)
from omnia.plugins.reviewing.voice_answer.panel.record_button import RecordButton
from omnia.plugins.reviewing.voice_answer.panel.view import (
    IDLE,
    LISTENING,
    RECORDING,
    TRANSCRIBING,
    WAITING,
)
from omnia.plugins.reviewing.voice_answer.reviewer.bridge import ReviewerBridge

logger = get_logger("voice_answer")

#: How far past its timings (by the clock) a take may go undecided before the clock decides.
LISTEN_GRACE_MS = 2000
#: The recorder writes its file ~0.5 s after stop; past this a take that never came back is
#: dropped.
STOP_WATCHDOG_MS = 10_000


class DoneListener:
    """Listens for "done" on the back of the card on screen (see the module docstring).

    Args:
        settings: The plugin's settings snapshot (its shortcut is named in the words).
        bridge: The reviewer operations.
        card: Reads the settings each card reads (shared with the question's controller).
        recorder: Anki's recorder (shared with the question's controller).
        listener: Endpoints each take (shared with the question's controller).
        gate: Says when the side's own audio has ended (shared with the question's controller).
        transcriber: Builds the configured speech provider, per take.
        button: The 🎤 button, which says what the take is doing.
        busy: Whether the question's controller holds the microphone (its take runs).
        clock: Seconds, monotonic, for the idle limit.
    """

    def __init__(
        self,
        settings: VoiceAnswerSettings,
        *,
        bridge: ReviewerBridge,
        card: CardReader,
        recorder: Any,
        listener: Any,
        gate: Any,
        transcriber: Callable[[], Any],
        button: RecordButton,
        busy: Callable[[], bool] = lambda: False,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self._settings = settings
        self._bridge = bridge
        self._card = card
        self._recorder = recorder
        self._listener = listener
        self._gate = gate
        self._transcriber = transcriber
        self._feedback = TakeFeedback(settings, button, bridge)
        self._busy = busy
        self._idle = IdleWatch(clock)
        self._phase = IDLE
        self._take = 0
        self._card_id: Optional[int] = None
        # Listening is on for this back (Auto, or Manual once pressed) until it stops.
        self._started = False
        # The Pronunciation check's panel is open.
        self._paused = False
        # The take is with the speech provider (no longer waiting for the recorder).
        self._transcribing = False
        self._setup = DoneSetup()
        gate.subscribe(self._audio_quiet, self._audio_busy)

    @property
    def phase(self) -> str:
        """``idle`` / ``waiting`` / ``listening`` / ``recording`` / ``transcribing``."""
        return self._phase

    # --- what the plugin calls --------------------------------------------------------
    def on_answer(self, card: Any) -> None:
        """A back was shown: Auto starts, waiting for its audio; Manual waits for a press."""
        self._abandon()
        setup = self._setup_of(card)
        self._started = setup.enabled and setup.hands_free
        if self._started:
            self._idle.heard()
            if not self._paused:
                self._await_audio(card)

    def cancel(self) -> None:
        """Leaving the card, a key press, Auto Flip answering, or switched off: stop."""
        self._started = False
        if self._phase == IDLE:
            return
        self._abandon()
        self._feedback.push(IDLE, "", self._feedback.idle_state().title)

    def pause(self) -> None:
        """The Pronunciation check's panel opened: nothing is listened for until it closes."""
        self._paused = True
        if self._phase != IDLE:
            self._abandon()
            self._feedback.push(IDLE, "", self._feedback.idle_state().title)

    def resume(self) -> None:
        """The panel closed: listening goes on where it had started, from the back's audio."""
        if not self._paused:
            return
        self._paused = False
        card = self._bridge.current_card()
        on_back = self._bridge.side() == "answer" and card is not None
        if self._started and on_back and self._setup_of(card).enabled:
            self._idle.heard()
            self._await_audio(card)

    def claims(self) -> bool:
        """Whether the record shortcut / 🎤 is for "done" now (not the question's take)."""
        if self._phase != IDLE:
            return True
        if self._paused or self._busy() or self._bridge.side() != "answer":
            return False
        return self._setup_of(self._bridge.current_card()).enabled

    def toggle(self) -> None:
        """A press: start listening now (Manual's start, or after a pause); while a take runs,
        check what was said so far."""
        if self._phase == WAITING:
            self._listen()
        elif self._phase in (LISTENING, RECORDING):
            self._stop()
        elif self._phase == IDLE:
            self._started = True
            self._idle.heard()
            self._listen()

    # --- waiting for the back's own audio ---------------------------------------------
    def _await_audio(self, card: Any) -> None:
        self._take += 1
        self._phase = WAITING
        self._card_id = int(card.id)
        self._setup = self._setup_of(card)
        if self._gate.quiet:
            self._settle(self._take)

    def _settle(self, take: int) -> None:
        self._bridge.single_shot(
            self._setup.settle_ms, lambda: self._listen_after_audio(take)
        )

    def _listen_after_audio(self, take: int) -> None:
        if take != self._take or self._phase != WAITING or not self._gate.quiet:
            return
        if self._busy():
            # The question's take still has the microphone: look again a moment later.
            self._settle(take)
            return
        self._listen()

    def _audio_quiet(self) -> None:
        """The side's own audio ended (the gate)."""
        if self._phase == WAITING:
            self._settle(self._take)

    def _audio_busy(self) -> None:
        """The side's own audio started again: the take is dropped until it ends."""
        if self._phase not in (LISTENING, RECORDING):
            return
        self._discard()
        self._take += 1
        self._phase = WAITING

    # --- a take -------------------------------------------------------------------------
    def _listen(self) -> None:
        """Open the microphone: the recorder records, the listener ends the take."""
        card = self._bridge.current_card()
        if card is None:
            self._reset()
            return
        try:
            self._recorder.start()
        # Boundary: whatever the platform's recorder raises is a message, not a crash.
        except Exception as exc:
            logger.warning("voice_answer: could not record a done: %s", exc)
            self._failed(exc)
            return
        self._take += 1
        take = self._take
        self._card_id = int(card.id)
        self._setup = self._setup_of(card)
        timing = self._setup.endpointing
        try:
            self._listener.start(
                timing,
                lambda event: self._on_turn(take, event),
                lambda exc: self._on_listen_failed(take, exc),
            )
        # Boundary: Qt's audio input failing to open is the learner's to know, not a crash.
        except Exception as exc:
            logger.warning("voice_answer: could not listen for done: %s", exc)
            self._recorder.stop(lambda _data, _error: None)
            self._failed(exc)
            return
        self._phase = LISTENING
        self._feedback.push(
            LISTENING,
            t("Say “done”…", "Hãy nói “done”…"),
            t(
                "Say “done” to move on. {shortcut}: check now.",
                "Hãy nói “done” để qua thẻ. {shortcut}: kiểm tra ngay.",
                shortcut=shortcut_label(self._settings.shortcut),
            ),
        )
        self._bridge.single_shot(
            timing.start_timeout_ms + LISTEN_GRACE_MS, lambda: self._watchdog(take)
        )
        self._bridge.single_shot(
            timing.start_timeout_ms + timing.max_speech_ms + LISTEN_GRACE_MS,
            lambda: self._auto_stop(take),
        )

    def _on_turn(self, take: int, event: TurnEvent) -> None:
        """What the listener heard (main thread): speech began, the take ended, or nothing."""
        if take != self._take:
            return
        if event.kind == SPEECH_STARTED and self._phase == LISTENING:
            self._phase = RECORDING
            self._idle.heard()
        elif event.kind == TURN_ENDED and self._phase in (LISTENING, RECORDING):
            self._stop()
        elif event.kind == NO_SPEECH and self._phase == LISTENING:
            self._silent()

    def _on_listen_failed(self, take: int, exc: Exception) -> None:
        """The live stream failed: check what was said, or stop with a message."""
        if take != self._take:
            return
        logger.warning("voice_answer: listening for done stopped: %s", exc)
        if self._phase == RECORDING:
            self._stop()
        elif self._phase == LISTENING:
            self._discard()
            self._failed(exc)

    def _watchdog(self, take: int) -> None:
        """Past the listen's window by the clock and nothing said: as no speech."""
        if take == self._take and self._phase == LISTENING:
            self._silent()

    def _auto_stop(self, take: int) -> None:
        if take == self._take and self._phase in (LISTENING, RECORDING):
            self._stop()

    def _silent(self) -> None:
        """Nothing was said in the window: listen again, quietly, unless idle too long."""
        self._discard()
        self._again()

    def _again(self) -> None:
        """Listen once more, or pause once no speech was heard for the idle limit."""
        if self._idle.expired(self._setup.idle_ms):
            self._idle_stop()
        else:
            self._listen()

    def _stop(self) -> None:
        """End the take and check it for "done"."""
        self._stop_listening()
        self._phase = TRANSCRIBING
        take = self._take
        self._feedback.push(TRANSCRIBING, t("Transcribing…", "Đang chép lời…"))
        self._recorder.stop(lambda data, error: self._on_recorded(take, data, error))
        self._bridge.single_shot(STOP_WATCHDOG_MS, lambda: self._stop_watchdog(take))

    def _stop_watchdog(self, take: int) -> None:
        # Still waiting for the recorder itself: it failed silently.
        if (
            take == self._take
            and self._phase == TRANSCRIBING
            and not self._transcribing
        ):
            self._failed(
                t("The recording could not be saved.", "Không lưu được bản ghi âm.")
            )

    def _on_recorded(self, take: int, data: bytes, error: str) -> None:
        if take != self._take:
            return
        if error or not data:
            self._failed(error or t("Nothing was recorded.", "Không ghi âm được gì."))
            return
        hint = self._setup.hint
        try:
            provider = self._transcriber()
        # Boundary: an unknown provider or a config that cannot build it is a message.
        except Exception as exc:
            self._failed(exc)
            return
        self._transcribing = True
        self._bridge.run_in_background(
            lambda: hint.transcribe(provider, data, language=DONE_LANGUAGE),
            lambda heard: self._on_heard(take, heard),
            lambda exc: self._on_transcribe_failed(take, exc),
        )

    def _on_transcribe_failed(self, take: int, exc: Exception) -> None:
        self._transcribing = False
        if take == self._take:
            logger.warning("voice_answer: transcribing a done failed: %s", exc)
            self._failed(exc)

    def _on_heard(self, take: int, transcript: Any) -> None:
        """The take's words: "done" answers the card; anything else listens again."""
        self._transcribing = False
        if take != self._take:
            return
        card = self._bridge.current_card()
        if (
            card is None
            or int(card.id) != self._card_id
            or self._bridge.side() != "answer"
        ):
            self._reset()
            return
        text = str(getattr(transcript, "text", "") or "").strip()
        if DoneWord.heard_in(text):
            logger.info("voice_answer: done heard on card %s: moving on", card.id)
            self._started = False
            self._reset()
            self._feedback.push(IDLE, "", self._feedback.idle_state().title)
            # As Enter would: the reviewer's default ease, through the ease pipeline.
            self._bridge.answer_default()
            return
        if text:
            logger.info("voice_answer: not done on card %s: listening again", card.id)
            self._bridge.tooltip(
                t(
                    "Say “done” to go on — heard: “{text}”",
                    "Hãy nói “done” để qua thẻ — đã nghe: “{text}”",
                    text=short(text),
                ),
                3000,
            )
        self._again()

    # --- state helpers ----------------------------------------------------------------
    def _setup_of(self, card: Any) -> DoneSetup:
        """What ``card``'s back does about "done" (nothing outside the reviewer)."""
        if card is None:
            return DoneSetup()
        return DoneSetup.of(self._card.settings(card))

    def _idle_stop(self) -> None:
        """No speech for the idle limit (the learner walked away): pause until a press."""
        logger.info("voice_answer: no speech for the idle limit: done listening paused")
        self._started = False
        self._reset()
        message = t(
            "Listening paused: press 🎤 to listen again",
            "Đã tạm dừng nghe: nhấn 🎤 để nghe lại",
        )
        self._feedback.push(IDLE, "", message)
        self._bridge.tooltip(message, 5000)

    def _failed(self, error: object) -> None:
        self._started = False
        self._reset()
        self._feedback.failed(
            t(
                "Could not listen for “done”: {error}",
                "Không nghe “done” được: {error}",
                error=error,
            )
        )

    def _discard(self) -> None:
        """Close the listen and drop the recording."""
        self._stop_listening()
        if self._recorder.recording:
            self._recorder.stop(lambda _data, _error: None)

    def _stop_listening(self) -> None:
        if self._listener.listening:
            logger.info("voice_answer: done listen ended: %s", self._listener.summary())
        self._listener.stop()

    def _abandon(self) -> None:
        """End the take, if any: drop it and ignore its late results."""
        if self._phase in (LISTENING, RECORDING):
            self._discard()
        self._take += 1
        self._reset()

    def _reset(self) -> None:
        self._phase = IDLE
        self._transcribing = False
        self._card_id = None
