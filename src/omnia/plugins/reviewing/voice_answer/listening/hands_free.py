"""Hands-free answers (Auto mode): the controller, listening and ending a turn on its own.

:class:`HandsFreeController` is :class:`~.controller.VoiceController` with the presses taken
away, on the cards whose note type is in Auto mode (any other card is answered exactly as the
base controller answers it). Like a voice chat, a question is answered in turns:

1. **waiting**: the question is shown, its own audio plays (:class:`QuestionAudioGate` says
   when it has ended), then "Start listening after" passes, and Auto Flip's question timer is
   held so the card is not turned over while it is being answered aloud;
2. **listening**: Anki's recorder records from here, so nothing said before speech is detected
   is lost, and the :class:`TurnListener` measures the microphone off the main thread;
3. **recording** once speech has started; the listener ends the turn after a pause as long as
   the end-of-speech silence, or at the maximum, and the take is transcribed and delivered as
   any other;
4. nothing said within the start timeout is an **empty answer**: never sent to the speech
   provider, and delivered like any other with "No answer" for a transcript. A take the
   recogniser found no words in is one too. The card's "When nothing is heard"
   (:class:`~omnia.plugins.reviewing.voice_answer.cards.after_transcribing.AfterTranscribing`) may
   instead keep the question on screen until the learner presses.

The shortcut or the 🎤 stops a turn early (what was said is transcribed); Esc cancels it
(:meth:`VoiceController.cancel`). Pressing a control of the card, typing into it, or showing
its answer before speaking takes over from listening. The card's own audio starting again (R,
or the template's) before anything was said sends the turn back to waiting, so it is never
recorded.

Two clocks guard the turn: the detector's (audio time, which is what the settings mean) and
the main thread's, which ends a listen the detector never decided and a turn that outlives its
maximum.

**When the live stream cannot be trusted** (ADR-099) — it delivers no audio by
:data:`~omnia.core.intelligence.speech.listening.endpointing.NO_AUDIO_MS`, only exact digital
silence, or Qt stops it with an error — the take is not lost and never becomes an empty answer:
listening stops, Anki's recorder keeps recording, and the learner presses to stop it
(:meth:`HandsFreeController._press_to_stop`); a recording stopped that way with no words in it
is a failed take ("Nothing was heard"), as in Manual mode, never an empty answer. Every listen ends with one log line of its format
and levels, which tells which of those happened.
"""

from __future__ import annotations

from typing import Any, Optional

from omnia.core.components.logs import get_logger
from omnia.core.intelligence.speech.listening.endpointing import (
    NO_AUDIO_MS,
    Endpointing,
)
from omnia.core.intelligence.speech.listening.turn_detector import (
    NO_SPEECH,
    SPEECH_STARTED,
    TURN_ENDED,
    TurnEvent,
)
from omnia.core.language.i18n import shortcut_label, t
from omnia.plugins.reviewing.voice_answer.listening.controller import VoiceController
from omnia.plugins.reviewing.voice_answer.panel.view import (
    IDLE,
    LISTENING,
    RECORDING,
    WAITING,
)

logger = get_logger("voice_answer")

#: How far past the start timeout (by the clock) a listen may go undecided. Audio arrives in
#: chunks, a little behind; past this the microphone is taken to have sent nothing.
LISTEN_GRACE_MS = 2000
#: How many times a card is listened to again when what was said answers nothing it offers
#: (a choice nobody named, an order with a line missing), before the learner is left to it.
MAX_RETRIES = 2


class HandsFreeController(VoiceController):
    """Answers hands-free where the note type's mode is Auto (see the module docstring).

    Args:
        *args: As :class:`VoiceController`.
        listener: Endpoints a turn (:class:`~omnia.core.intelligence.speech.listening.TurnListener`).
        gate: Says when the question's own audio has ended
            (:class:`~omnia.plugins.reviewing.voice_answer.listening.audio_gate.QuestionAudioGate`).
        **kwargs: As :class:`VoiceController`.
    """

    def __init__(self, *args: Any, listener: Any, gate: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        self._listener = listener
        self._gate = gate
        # The card's own when a turn starts (its Recording settings); every card's until then.
        self._endpointing = Endpointing.from_settings(self._settings)
        # The take is hands-free: the listener ends it, and nothing said is an empty answer.
        self._hands_free = False
        # The take fell back to press-to-stop: no words in it is a failed take, not an answer.
        self._fallback = False
        # Turns heard again on this question because they answered nothing it offers.
        self._retries = 0
        gate.subscribe(self._audio_quiet, self._audio_busy)

    def hands_free(self, card: Any) -> bool:
        """Whether ``card`` is answered hands-free (Auto mode, for its card's setup)."""
        return self._card.hands_free(card)

    # --- what the plugin calls --------------------------------------------------------------
    def question_js(self, card: Any) -> str:
        """The button, and on a hands-free card what tells Python of Esc and a takeover."""
        js = super().question_js(card)
        if self.hands_free(card):
            js += self._view.watch_js()
        return js

    def on_question(self, card: Any) -> None:
        """A new take, with nothing carried over; a hands-free card waits, then listens."""
        super().on_question(card)
        self._retries = 0
        if self.hands_free(card):
            self._await_audio(card)

    def on_answer_shown(self) -> None:
        """The answer was shown before anything was said: listening stands down.

        Once speech has started the turn goes on, and its result is shown on this side.
        """
        if self._hands_free and self._phase in (WAITING, LISTENING):
            self._stand_down()

    def toggle(self) -> None:
        """Hands-free, a press listens at once (not waiting for the card's audio), and a press
        while listening or recording stops the turn early and transcribes what was said.
        """
        if self._phase == LISTENING:
            self._stop()
            return
        if self._phase == WAITING:
            self._listen()
            return
        card = self._bridge.current_card() if self._phase == IDLE else None
        if card is not None and self.hands_free(card):
            self._listen()
            return
        super().toggle()

    def take_over(self) -> None:
        """The learner answers the card another way (a press or a key in it): stand down.

        Only a hands-free take: a recording the learner started by hand is theirs to stop.
        """
        if self._hands_free and self._phase in (WAITING, LISTENING, RECORDING):
            self._stand_down()

    # --- waiting for the card's own audio ---------------------------------------------------
    def _await_audio(self, card: Any) -> None:
        self._take += 1
        self._phase = WAITING
        self._hands_free = True
        self._fallback = False
        self._card_id = int(card.id)
        self._bridge.hold_auto_flip(self._card_id)
        self._push(
            WAITING,
            t("Waiting…", "Đang chờ…"),
            t(
                "Listens once the card's audio has finished. {shortcut}: listen now. Esc: "
                "cancel.",
                "Sẽ nghe khi audio của thẻ phát xong. {shortcut}: nghe ngay. Esc: hủy.",
                shortcut=shortcut_label(self._settings.shortcut),
            ),
        )
        if self._gate.quiet:
            self._settle(self._take)

    def _settle(self, take: int) -> None:
        self._bridge.single_shot(self.settle_ms, lambda: self._listen_after_audio(take))

    @property
    def settle_ms(self) -> int:
        """How long after the card's audio ends listening starts ("Start listening after", as
        the card on screen reads it).

        The settings model keeps it at 1 s or more, long enough for the room's echo to die down
        and for a template that starts its audio a moment late to say so.
        """
        settings = self._card.settings(self._bridge.current_card())
        return round(float(settings.listen_after_seconds) * 1000)

    def _listen_after_audio(self, take: int) -> None:
        # Busy again since (a template's audio started late): the gate says when it ends.
        if take == self._take and self._phase == WAITING and self._gate.quiet:
            self._listen()

    def _audio_quiet(self) -> None:
        """The card's own audio ended (the gate)."""
        if self._phase == WAITING:
            self._settle(self._take)

    def _audio_busy(self) -> None:
        """The card's own audio started again: a listen that heard nothing yet waits again."""
        if self._phase != LISTENING:
            return
        self._stop_listening()
        if self._recorder.recording:
            self._recorder.stop(lambda _data, _error: None)
        self._take += 1
        self._phase = WAITING
        self._push(
            WAITING,
            t("Waiting…", "Đang chờ…"),
            t(
                "The card is playing audio; listening resumes when it ends.",
                "Thẻ đang phát audio; sẽ nghe tiếp khi nó kết thúc.",
            ),
        )

    # --- a turn ---------------------------------------------------------------------------
    def _listen(self) -> None:
        """Open the microphone: Anki's recorder records, the listener endpoints."""
        card = self._bridge.current_card()
        if card is None:
            self._reset()
            return
        # A question that waited for its audio already holds Auto Flip; one pressed has not.
        # A re-listen after an answer that placed nothing comes from ERROR and holds again:
        # harmless only because Auto Flip's hold is a flag, not a count (a counted hold would
        # then need as many releases, and its timer would never run).
        held = self._phase == WAITING
        try:
            self._recorder.start()
        # Boundary: as for a pressed recording, the platform's recorder failing is a message.
        except Exception as exc:
            logger.warning("voice_answer: could not start recording: %s", exc)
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
        self._latency_s = None
        self._endpointing = Endpointing.from_settings(self._card.settings(card))
        try:
            self._listener.start(
                self._endpointing,
                lambda event: self._on_turn(take, event),
                lambda exc: self._on_listen_failed(take, exc),
            )
        # Boundary: Qt's audio input failing to open (no device, no permission) is a message.
        except Exception as exc:
            logger.warning("voice_answer: could not listen: %s", exc)
            self._recorder.stop(lambda _data, _error: None)
            self._fail(
                t(
                    "Could not listen for your answer: {error}. Press {shortcut} to try "
                    "again.",
                    "Không nghe được câu trả lời của bạn: {error}. Nhấn {shortcut} để thử "
                    "lại.",
                    error=exc,
                    shortcut=shortcut_label(self._settings.shortcut),
                )
            )
            return
        self._phase = LISTENING
        self._hands_free = True
        self._fallback = False
        self._card_id = int(card.id)
        self._language = self._card.language(card)
        if not held and self._bridge.side() == "question":
            self._bridge.hold_auto_flip(self._card_id)
        self._push(
            LISTENING,
            t("Listening…", "Đang nghe…"),
            t(
                "Say your answer; it ends when you pause. {shortcut}: stop now. Esc: cancel.",
                "Hãy nói câu trả lời; nó kết thúc khi bạn ngừng nói. {shortcut}: dừng ngay. "
                "Esc: hủy.",
                shortcut=shortcut_label(self._settings.shortcut),
            ),
        )
        timing = self._endpointing
        self._bridge.single_shot(NO_AUDIO_MS, lambda: self._input_check(take))
        self._bridge.single_shot(
            timing.start_timeout_ms + LISTEN_GRACE_MS,
            lambda: self._listen_watchdog(take),
        )
        self._bridge.single_shot(
            timing.start_timeout_ms + timing.max_speech_ms + LISTEN_GRACE_MS,
            lambda: self._auto_stop(take),
        )

    def _on_turn(self, take: int, event: TurnEvent) -> None:
        """What the listener heard (main thread): speech began, the turn ended, or nothing."""
        if take != self._take:
            return
        if event.kind == SPEECH_STARTED and self._phase == LISTENING:
            # The answer's latency: from listening (the card's audio over, plus Start
            # listening after) to where its first sound began.
            self._latency_s = event.at_ms / 1000
            self._phase = RECORDING
            self._push(
                RECORDING,
                t("Recording…", "Đang ghi âm…"),
                t(
                    "Stops after a pause of {seconds} s. {shortcut}: stop now. Esc: cancel.",
                    "Dừng sau khi bạn ngừng nói {seconds} giây. {shortcut}: dừng ngay. "
                    "Esc: hủy.",
                    seconds=f"{self._endpointing.end_silence_ms / 1000:g}",
                    shortcut=shortcut_label(self._settings.shortcut),
                ),
            )
        elif event.kind == TURN_ENDED and self._phase in (LISTENING, RECORDING):
            self._stop()
        elif event.kind == NO_SPEECH and self._phase == LISTENING:
            self._no_answer()

    def _on_listen_failed(self, take: int, exc: Exception) -> None:
        """The live stream failed or was lost: keep what was said, or press-to-stop."""
        if take != self._take:
            return
        if self._phase == RECORDING:
            self._stop()
        elif self._phase == LISTENING:
            self._press_to_stop(exc)

    def _input_check(self, take: int) -> None:
        """Early, by the clock: a listen that measured no audio becomes press-to-stop."""
        live = take == self._take and self._phase == LISTENING
        if live and self._listener.heard_ms == 0:
            self._press_to_stop("no audio arrived")

    def _listen_watchdog(self, take: int) -> None:
        """Past the start timeout by the clock and still undecided: no answer, or no sound."""
        if take != self._take or self._phase != LISTENING:
            return
        if self._listener.heard_ms == 0:
            self._press_to_stop("no audio by the start timeout")
            return
        self._no_answer()

    def _press_to_stop(self, reason: object) -> None:
        """The live stream cannot tell a turn: stop listening, keep Anki's recording.

        The take goes on as a recording the learner stops (the shortcut or the 🎤), and is
        transcribed as in Manual mode; Esc still cancels it, and the maximum still stops it.
        A new take number, so a late event of the listen is ignored.
        """
        logger.warning(
            "voice_answer: live listening fell back to press-to-stop: %s", reason
        )
        self._stop_listening()
        self._take += 1
        take = self._take
        self._phase = RECORDING
        self._fallback = True
        self._push(
            RECORDING,
            t("Recording…", "Đang ghi âm…"),
            t(
                "Omnia could not hear the microphone live: press {shortcut} to stop. Esc: "
                "cancel.",
                "Omnia không nghe trực tiếp được micro: nhấn {shortcut} để dừng. Esc: hủy.",
                shortcut=shortcut_label(self._settings.shortcut),
            ),
        )
        self._bridge.single_shot(
            self._endpointing.max_speech_ms + LISTEN_GRACE_MS,
            lambda: self._auto_stop(take),
        )

    def _no_answer(self) -> None:
        """Nothing was said in time: an empty answer, delivered like any other."""
        self._stop_listening()
        if self._recorder.recording:
            self._recorder.stop(lambda _data, _error: None)
        card = self._bridge.current_card()
        if card is None or int(card.id) != self._card_id:
            self._reset()
            return
        self._deliver(card, "", None, "")

    # --- the base controller's hooks ------------------------------------------------------
    def _deliver(
        self, card: Any, text: str, confidence: Optional[float], language: str
    ) -> None:
        """An empty hands-free answer goes as the card's "When nothing is heard" says: shown
        (the card flips), or left on the question until the learner presses. Any answer with
        words in it, right or wrong, is delivered as always."""
        if text or not self._hands_free or not self._card.after(card).stays_when_silent:
            super()._deliver(card, text, confidence, language)
        else:
            self._fail(
                t(
                    "Nothing was heard. Press {shortcut} to answer.",
                    "Không nghe thấy gì. Nhấn {shortcut} để trả lời.",
                    shortcut=shortcut_label(self._settings.shortcut),
                )
            )

    def _accepts_empty(self) -> bool:
        # A press-to-stop take that heard nothing is the microphone's failure: never graded.
        return self._hands_free and not self._fallback

    def _not_understood(self, kind: str, text: str = "") -> None:
        """Say how to answer, then listen again: the learner only has to say it once more."""
        super()._not_understood(kind, text)
        if self._hands_free and self._retries < MAX_RETRIES:
            self._retries += 1
            self._listen()

    def _stop(self) -> None:
        self._stop_listening()
        super()._stop()

    def _reset(self) -> None:
        self._stop_listening()
        self._hands_free = False
        self._fallback = False
        super()._reset()

    def _stand_down(self) -> None:
        """A hands-free take gives way: dropped, and the button back to idle."""
        self._abandon()
        self._button.push(self._idle_state())

    def _stop_listening(self) -> None:
        """Close the listen, and say in the log what it heard (format and levels, no audio)."""
        if self._listener.listening:
            logger.info("voice_answer: listen ended: %s", self._listener.summary())
        self._listener.stop()
