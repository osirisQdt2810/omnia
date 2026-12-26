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
   recogniser found no words in is one too. First, the card's "When nothing is heard, listen
   again after" (``listen_again_seconds``, ADR-117) listens again by itself after that wait,
   up to :data:`MAX_SILENT_RETRIES` times on a card (any key, a click in the card, Esc or
   showing the answer stops the wait); then its "When still nothing is heard"
   (:class:`~omnia.plugins.reviewing.voice_answer.cards.after_transcribing.AfterTranscribing`)
   may keep the question on screen until the learner presses. A listen that reached the start
   timeout having heard loud sound it never confirmed as a start is transcribed instead
   (:data:`~omnia.core.intelligence.speech.listening.turn.LOUD_AT_TIMEOUT`).

While it listens, the chip shows a live meter of what it hears and why the answer has not
started (:class:`~omnia.plugins.reviewing.voice_answer.panel.MeterChip`).

**Early accept** (a short answer): a take ends after the end-of-speech silence, but when the
card's answer is short (one target the matching strategy looks for, no key phrases:
:func:`~omnia.plugins.reviewing.voice_answer.matching.checker.short_answer`) and its speech model
is fast, the take so far is also transcribed at each short pause (:class:`~omnia.core.
intelligence.speech.listening.pipelines.InterimPass`). When that transcript is the card's
answer, judged exactly as the final answer is (the same check and matching strategy, then
the spoken verdict's rule: :class:`~omnia.plugins.reviewing.voice_answer.feedback.verdict.judge.
VerdictJudge` says Correct), the take ends at once and that hearing is the take's: delivered,
scored and kept for the Pronunciation check (with the whole recording) as any other. Anything
else never ends it: the learner keeps talking, or corrects themselves, and the take is judged
as ever once it ends. A card its own page answers (a choice, an order) is never accepted early.

**Listening while the question's audio plays** (TODO 79): with the card's "Listen while the
card's audio plays" on (``question_overlap``) and this computer's sound going to headphones the
microphone cannot hear (``private_output``, read as each question shows; never by filtering
what was heard), the question listens as it shows, over its own audio (whenever that starts: a
template plays a moment after its side shows), which is never stopped or cut; nothing of
Omnia's is said meanwhile. The question still has ONE graded take: the first take with words in
it is the answer. Taken while the audio plays, it is judged silently (the 🎤
shows what was heard, marked ✓ or ✗, :meth:`HandsFreeController._hold`), listening stops, and
it is delivered (the card turns over, graded as ever) only once the audio has ended; the audio
playing again (R) meanwhile is the audio playing. A take with no words (a silence, a noise) is
no answer: it listens on at once, never counted. The audio's end never closes a listen: a word
begun just then would be lost. One that then hears nothing opens once more, so silence is only
counted for a whole listen after the audio. Early accept still ends a short answer's take at a
short pause. Latency runs from where listening would have started without this (the audio's end
plus Start listening after); an answer begun sooner has none.

The shortcut or the 🎤 stops a turn early (what was said is transcribed); Esc cancels it
(:meth:`VoiceController.cancel`). Pressing a control of the card, typing into it, or showing
its answer before speaking takes over from listening. The card's own audio starting again (R,
or the template's) before anything was said sends the turn back to waiting, so it is never
recorded (unless the question may listen over its audio: then it keeps listening).

**While the learner reads something over the card** (``resting``: a panel open over it), nothing is
listened for: a hands-free take not yet heard is dropped (:meth:`HandsFreeController.rest`), no
listen opens by itself, and the question listens again, from its audio, once it is closed
(:meth:`HandsFreeController.resume`). Never when the learner had stopped it themselves, answered,
or turned the card over meanwhile; a press still listens at once.

Two clocks guard the turn: the detector's (audio time, which is what the settings mean) and
the main thread's, which ends a listen the detector never decided and a turn that outlives its
maximum; both are the core hands-free pipeline's (:class:`~omnia.core.intelligence.speech.
listening.HandsFreePipeline`), which routes what the listen hears to this controller's hooks.

**When the live stream cannot be trusted** (ADR-099) — it delivers no audio by
:data:`~omnia.core.intelligence.speech.listening.endpointing.NO_AUDIO_MS`, or Qt stops it with
an error — the take is not lost and never becomes an empty answer: listening stops, Anki's
recorder keeps recording, and the learner presses to stop it
(:meth:`HandsFreeController._press_to_stop`); a recording stopped that way with no words in it
is a failed take ("Nothing was heard"), as in Manual mode, never an empty answer. A microphone
that sends only exact digital silence
(:class:`~omnia.core.intelligence.speech.listening.SilentInput`) records nothing either, so it
is not a press-to-stop: the take stops and says "<microphone> sends no sound to this computer",
and ``on_silent_mic`` offers another microphone and the guide (ADR-117). Every listen ends with
one log line of its device, format and levels, which tells which of those happened.
"""

from __future__ import annotations

from collections.abc import Callable
from functools import partial
from typing import Any, Optional

from omnia.core.components.logs import get_logger
from omnia.core.intelligence.speech.listening.endpointing import Endpointing
from omnia.core.intelligence.speech.listening.pipelines import (
    LISTEN_GRACE_MS,
    HandsFreePipeline,
    InterimPass,
    Rearm,
    TranscriptionSpeed,
    TurnHooks,
)
from omnia.core.intelligence.speech.listening.runtime import (
    MeterReading,
    SilentInput,
)
from omnia.core.intelligence.speech.listening.turn import TurnEvent
from omnia.core.language.i18n import shortcut_label, t
from omnia.core.reviewer.side import QUESTION, CardSteps
from omnia.plugins.reviewing.voice_answer.feedback.take import short
from omnia.plugins.reviewing.voice_answer.feedback.verdict.judge import (
    CORRECT,
    VerdictJudge,
)
from omnia.plugins.reviewing.voice_answer.listening.controller import VoiceController
from omnia.plugins.reviewing.voice_answer.listening.recognition import Hearing
from omnia.plugins.reviewing.voice_answer.listening.voice_result import VoiceResult
from omnia.plugins.reviewing.voice_answer.matching.checker import short_answer
from omnia.plugins.reviewing.voice_answer.panel.meter_chip import MeterChip
from omnia.plugins.reviewing.voice_answer.panel.view import (
    IDLE,
    LISTENING,
    RECORDING,
    WAITING,
)

logger = get_logger("voice_answer")

#: How many times a card is listened to again when what was said answers nothing it offers
#: (a choice nobody named, an order with a line missing), before the learner is left to it.
MAX_RETRIES = 2
#: How many times a card is listened to again by itself after a listen that heard nothing,
#: while its "When nothing is heard, listen again after" is not Stop.
MAX_SILENT_RETRIES = 3


class HandsFreeController(VoiceController):
    """Answers hands-free where the note type's mode is Auto (see the module docstring).

    Args:
        *args: As :class:`VoiceController`.
        listener: Endpoints a turn (:class:`~omnia.core.intelligence.speech.listening.TurnListener`).
        gate: Says when the question's own audio has ended
            (:class:`~omnia.plugins.reviewing.voice_answer.listening.audio_gate.QuestionAudioGate`).
        on_silent_mic: Called with the microphone's name when it sends only digital silence:
            offers another microphone and the guide.
        private_output: Whether this computer's sound goes to headphones the microphone cannot
            hear and opening it switches nothing, read as each question shows when its card
            asks to listen over its audio (TODO 79).
        resting: Whether the learner is reading something over a card: nothing listens by
            itself on it.
        **kwargs: As :class:`VoiceController`.
    """

    def __init__(
        self,
        *args: Any,
        listener: Any,
        gate: Any,
        on_silent_mic: Callable[[str], None] = lambda _device: None,
        private_output: Callable[[], bool] = lambda: False,
        resting: Callable[[Any], bool] = lambda _card: False,
        **kwargs: Any,
    ) -> None:
        super().__init__(*args, **kwargs)
        self._resting = resting
        # The card whose question would be listening if nothing were read over it (None: none).
        self._rested: Optional[int] = None
        self._listener = listener
        self._turns = HandsFreePipeline(listener, self._bridge.single_shot)
        self._hooks = TurnHooks(
            on_speech=self._speech_started,
            on_end=self._turn_over,
            on_nothing=self._heard_nothing,
            on_lost=self._lost,
            on_meter=self._metered,
            on_ready=self._hears,
        )
        self._on_silent_mic = on_silent_mic
        self._meter = MeterChip()
        self._gate = gate
        # The card's own when a turn starts (its Recording settings); every card's until then.
        self._endpointing = Endpointing.from_settings(self._settings)
        # The take is hands-free: the listener ends it, and nothing said is an empty answer.
        self._hands_free = False
        # The take fell back to press-to-stop: no words in it is a failed take, not an answer.
        self._fallback = False
        # Turns heard again on this question because they answered nothing it offers.
        self._rearm = Rearm(times=MAX_RETRIES)
        # Listens opened again by themselves on this question after hearing nothing.
        self._silent_retries = Rearm(times=MAX_SILENT_RETRIES)
        # Whether the card's page is told that any key or click stops a wait to listen again.
        self._retry_armed = False
        # Hears a short answer's take so far at its short pauses (shared with the back).
        self._interim = InterimPass(self._bridge.run_in_background, self._speed)
        # A take a right interim hearing ended: that hearing, its check prompt and the take
        # so far, until the recorder hands the whole take back.
        self._early: Optional[tuple[Hearing, str, bytes]] = None
        self._private_output = private_output
        # This question may listen while its own audio plays (decided as it shows, TODO 79).
        self._over = False
        # The listen in progress opened while that audio played.
        self._opened_over = False
        # Where in the listen's audio (ms) the answer's latency starts (None: its audio still
        # plays), and how much audio the last listen took.
        self._ready_ms: Optional[int] = 0
        self._heard_ms = 0
        # The answer taken over the audio, delivered once the audio has ended (None: none).
        self._held: Optional[Callable[[], None]] = None
        gate.subscribe(self._audio_quiet, self._audio_busy)

    @property
    def interim(self) -> InterimPass:
        """What hears a take so far at its short pauses (the back shares it)."""
        return self._interim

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
        self._rearm.reset()
        self._silent_retries.reset()
        self._over = False
        self._rested = None
        if not self.hands_free(card):
            return
        steps = CardSteps.of(card)
        if steps is not None and steps.side != QUESTION:
            return  # shown, and no step asked yet: each is a question of its own
        if self._resting(card):
            self._rested = int(card.id)
            return
        self._open_question(card)

    def _open_question(self, card: Any) -> None:
        """Hands-free from the question's audio: listen over it, or wait for its end."""
        self._over = self._listens_over(card)
        if self._over:
            # At once: its audio, playing or about to, cannot reach the microphone.
            self._listen()
            if not self._opened_over:
                self._ready_ms = self.settle_ms
        else:
            self._await_audio(card)

    def _listens_over(self, card: Any) -> bool:
        """Whether ``card``'s question may listen while its audio plays: its setting is on,
        and the sound goes where the microphone cannot hear it (the devices read only then).
        """
        if self._card.settings(card).question_overlap is not True:
            return False
        return self._private_output()

    def on_answer_shown(self) -> None:
        """The answer was shown before anything was said: listening stands down.

        Once speech has started the turn goes on, and its result is shown on this side; an
        answer taken over the audio is delivered now.
        """
        if self._held is not None:
            self._release()
            return
        if self._hands_free and self._phase in (WAITING, LISTENING):
            self._stand_down()

    def toggle(self) -> None:
        """Hands-free, a press listens at once (not waiting for the card's audio), and a press
        while listening or recording stops the turn early and transcribes what was said. An
        answer taken over the audio waits for its end, whatever is pressed.
        """
        if self._held is not None:
            return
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
        self._rested = None
        if self._hands_free and self._phase in (WAITING, LISTENING, RECORDING):
            self._stand_down()

    def cancel(self) -> None:
        """Esc: drop the take in progress, and do not listen again by itself."""
        self._rested = None
        super().cancel()

    def rest(self) -> None:
        """The learner opened something to read over the card: a hands-free take not yet heard is
        dropped, to listen again once it is closed (:meth:`resume`)."""
        waiting = self._phase in (WAITING, LISTENING, RECORDING) and self._held is None
        if self._hands_free and waiting:
            rested = self._card_id
            self._stand_down()
            self._rested = rested

    def resume(self) -> None:
        """What was read is closed: the question :meth:`rest` stopped listens again, from its
        audio."""
        rested, self._rested = self._rested, None
        card = self._bridge.current_card()
        if (
            rested is None
            or card is None
            or int(card.id) != rested
            or self._phase != IDLE
            or self._bridge.side() != "question"
            or self.result_for(card) is not None
        ):
            return
        self._open_question(card)

    def _rests(self) -> bool:
        """Whether a listen about to open by itself waits for :meth:`resume` instead: the
        question on screen is being read over."""
        card = self._bridge.current_card()
        question = self._bridge.side() == "question"
        if card is None or not question or not self._resting(card):
            return False
        self._rested = int(card.id)
        return True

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
        """The card's own audio ended (the gate): an answer taken over it is delivered; a listen
        opened over it goes on (its latency starts as it would after the audio)."""
        if self._held is not None:
            self._release()
        elif self._phase == WAITING:
            self._settle(self._take)
        elif self._phase == LISTENING and self._opened_over:
            self._ready_ms = self._listener.heard_ms + self.settle_ms

    def _audio_busy(self) -> None:
        """The card's own audio started again: a listen that heard nothing yet waits again,
        unless the question may listen over its audio: then it goes on, or starts now when it
        was waiting to."""
        if self._over:
            if self._phase == LISTENING:
                self._opened_over, self._ready_ms = True, None
            elif self._phase == WAITING and self._held is None:
                self._listen()
            return
        if self._phase != LISTENING:
            return
        self._drop_listen()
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

    def _drop_listen(self) -> None:
        """Close the listen and drop what the recorder has (nothing was said)."""
        self._stop_listening()
        if self._recorder.recording:
            self._recorder.stop(lambda _data, _error: None)

    # --- an answer taken over the audio (TODO 79) ---------------------------------------
    def _hold(
        self, card: Any, text: str, confidence: Optional[float], language: str
    ) -> None:
        """A take judged while the question's audio plays: one with no words listens on at
        once (no answer, never counted); the first with words is the answer, shown on the 🎤
        marked ✓ or ✗ while it waits for the audio's end."""
        self._opened_over = False
        if not text:
            self._listen()
            return
        logger.info(
            "voice_answer: card %s answered over its audio: delivered once it ends",
            card.id,
        )
        if self._voice_input is not None and self._voice_input.expected(int(card.id)):
            # Its own page judges it once delivered: no mark yet.
            self._push(
                WAITING, short(text), t("Heard: {text}", "Đã nghe: {text}", text=text)
            )
        else:
            self._feedback.judged(text, self._is_right(card, text, language))
        self._take += 1
        self._phase = WAITING
        self._held = partial(self._deliver, card, text, confidence, language)

    def _release(self) -> None:
        """Deliver the answer held for the audio's end (or the answer shown by hand)."""
        held, self._held = self._held, None
        if held is not None:
            held()

    # --- a turn ---------------------------------------------------------------------------
    def _listen(self) -> None:
        """Open the microphone: Anki's recorder records, the listener endpoints."""
        self._disarm_retry()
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
        self._latency_s = None
        self._endpointing = Endpointing.from_settings(self._card.settings(card))
        self._arm_interim(card)
        try:
            self._turns.listen(self._endpointing, self._hooks, interim=self._interim)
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
        self._opened_over = self._over and not self._gate.quiet
        self._ready_ms = None if self._opened_over else 0
        self._card_id = int(card.id)
        self._language = self._card.language(card)
        if not held and self._bridge.side() == "question":
            self._bridge.hold_auto_flip(self._card_id)
        self._feedback.opening()

    # --- what the listen heard (the pipeline's hooks, main thread) ----------------------
    def _hears(self, event: TurnEvent) -> None:
        """The microphone sends sound and the room is measured: only now does the 🎤 say it
        listens, and the answer's latency start (a headset may take a second to switch).
        """
        if self._phase != LISTENING:
            return
        if self._ready_ms is not None:
            self._ready_ms = max(self._ready_ms, event.at_ms)
        self._tell_step(self._bridge.current_card())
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

    def _speech_started(self, event: TurnEvent) -> None:
        if self._phase == LISTENING:
            # The answer's latency: from listening (the card's audio over, plus Start
            # listening after) to where its first sound began; none for one begun sooner.
            ready = event.at_ms if self._ready_ms is None else self._ready_ms
            self._latency_s = max(0, event.at_ms - ready) / 1000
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

    def _turn_over(self) -> None:
        """A pause after speech, the maximum, or the stream lost while recording."""
        if self._phase in (LISTENING, RECORDING):
            self._stop()

    def _heard_nothing(self) -> None:
        """Nothing was said within the start timeout."""
        if self._phase == LISTENING:
            self._no_answer()

    def _lost(self, reason: object) -> None:
        """The live stream cannot tell a turn before any speech: press-to-stop, unless the
        microphone sends only digital silence, which nothing could record."""
        if self._phase != LISTENING:
            return
        if isinstance(reason, SilentInput):
            self._silent_microphone(reason.device)
        else:
            self._press_to_stop(reason)

    def _metered(self, reading: MeterReading) -> None:
        """What the listen hears now: the chip's meter, and why the answer has not started."""
        if self._phase == LISTENING:
            self._push(
                LISTENING,
                self._meter.label(reading),
                self._meter.why(reading)
                + "\n"
                + t(
                    "{shortcut}: stop now. Esc: cancel.",
                    "{shortcut}: dừng ngay. Esc: hủy.",
                    shortcut=shortcut_label(self._settings.shortcut),
                ),
            )

    def _silent_microphone(self, device: str) -> None:
        """The microphone sends only digital silence: stop, and say so (never press-to-stop:
        the recording is silent too)."""
        logger.warning("voice_answer: the microphone %r sends no sound", device)
        self._stop_listening()
        if self._recorder.recording:
            self._recorder.stop(lambda _data, _error: None)
        self._fail(
            t(
                "{microphone} sends no sound to this computer. Pick another microphone "
                "under Voice Answer › Microphone.",
                "{microphone} không gửi âm thanh nào tới máy tính này. Hãy chọn micro khác "
                "ở Voice Answer › Micro.",
                microphone=device or t("The microphone", "Micro"),
            )
        )
        self._on_silent_mic(device)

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

    # --- early accept: the take so far, right at a short pause ------------------------------
    def _arm_interim(self, card: Any) -> None:
        """Hear this take so far at its short pauses when a right answer may end it early: a
        short answer to the question, not one the card's own page takes, on a fast speech
        model."""
        pin = self._card.speech_pin(card)
        model = TranscriptionSpeed.model_of(pin)
        if not (self._interim.speed.fast(model) and self._early_answer(card)):
            self._interim.disarm()
            return
        hint, language = self._card.hint(card), self._card.language(card)

        def transcribe(audio: bytes) -> Callable[[], Hearing]:
            provider = self._transcriber(**pin)
            return lambda: hint.transcribe(provider, audio, language=language)

        self._interim.arm(
            model,
            transcribe,
            partial(self._right, card),
            partial(self._accept_early, self._take, hint.check_prompt),
        )

    def _early_answer(self, card: Any) -> bool:
        """Whether ``card`` may be answered early: a short answer on its question, which its
        own page does not take."""
        if self._bridge.side() != "question":
            return False
        if self._voice_input is not None and self._voice_input.expected(int(card.id)):
            return False
        if self._bridge.has_typing_box(card):
            answer = self._card.box_answer(card)
        else:
            answer = self._card.model_answer(card)
        return short_answer(answer, self._card.language(card))

    def _right(self, card: Any, hearing: Hearing) -> bool:
        """Whether ``hearing`` is ``card``'s answer, exactly as the final answer is judged: the
        check's first tier with the card's matching strategy, then the verdict's Correct.
        """
        transcript = hearing.transcript
        text = self._cleaner.clean(getattr(transcript, "text", ""))
        heard_in = str(getattr(transcript, "language", "") or "")
        return bool(text) and self._is_right(card, text, heard_in)

    def _is_right(self, card: Any, text: str, heard_in: str) -> bool:
        """Whether ``text`` (heard in ``heard_in``) is ``card``'s answer: the check's first
        tier with the card's matching strategy, then the verdict's Correct."""
        typed = self._bridge.has_typing_box(card)
        answer = (
            self._card.box_answer(card, text)
            if typed
            else self._card.model_answer(card)
        )
        language = self._card.language(card) or heard_in
        checker = self._checker.using(self._card.settings(card))
        result = VoiceResult.taken(
            int(card.id),
            text,
            None,
            report=checker.first(text, answer, language),
            answer=answer,
            language=language,
        )
        return VerdictJudge().judge(result) == CORRECT

    def _accept_early(self, take: int, prompt: str, hearing: Hearing) -> None:
        """The take so far is right: end it now, with that hearing for its transcript."""
        if take != self._take or self._phase != RECORDING:
            return
        logger.info(
            "voice_answer: card %s answered right at a short pause: the take ends early",
            self._card_id,
        )
        self._early = (hearing, prompt, self._interim.recording())
        self._stop()

    def _on_recorded(self, take: int, data: bytes, error: str) -> None:
        """A take ended early is not transcribed again: its right hearing is delivered, with
        the whole recording (the take so far, should the recorder fail) for the check.
        """
        early, self._early = self._early, None
        if early is None or take != self._take:
            super()._on_recorded(take, data, error)
            return
        hearing, prompt, kept = early
        self._recording = data if data and not error else kept
        self._on_heard(take, hearing, prompt)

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
        """An empty hands-free answer first listens again, as the card's "When nothing is
        heard, listen again after" says; then it goes as its "When still nothing is heard"
        says: shown (the card flips), or left on the question until the learner presses. Any
        answer with words in it, right or wrong, is delivered as always; one taken while the
        question's audio plays, once that audio has ended (:meth:`_hold`)."""
        if not text and self._hands_free and self._rests():
            self._stand_down()
            return
        over = self._opened_over and self._bridge.side() == "question"
        if over and not self._gate.quiet:
            self._hold(card, text, confidence, language)
            return
        if over and not text:
            # Part of this listen was the audio's: once more, for a whole one after it.
            ready = (self._ready_ms or 0) - self._heard_ms
            self._listen()
            self._ready_ms = ready
            return
        if not text and self._hands_free and self._listen_again(card):
            return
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

    def _listen_again(self, card: Any) -> bool:
        """Wait, then listen again by itself after a listen that heard nothing; False when
        the card's setting is Stop or its tries are used up."""
        seconds = float(self._card.settings(card).listen_again_seconds)
        if seconds <= 0 or not self._silent_retries.again():
            return False
        self._take += 1
        take = self._take
        self._phase = WAITING
        self._card_id = int(card.id)
        self._retry_armed = True
        self._bridge.eval(self._view.retry_js(True))
        self._push(
            WAITING,
            t("Nothing heard", "Không nghe thấy gì"),
            t(
                "Listening again in {seconds} s (try {count} of {most}). Any key or a click: "
                "stop. Esc: cancel.",
                "Sẽ nghe lại sau {seconds} giây (lần {count} trên {most}). Nhấn phím bất kỳ "
                "hoặc bấm: dừng. Esc: hủy.",
                seconds=f"{seconds:g}",
                count=self._silent_retries.count,
                most=MAX_SILENT_RETRIES,
            ),
        )
        self._bridge.single_shot(round(seconds * 1000), lambda: self._retry(take))
        return True

    def _retry(self, take: int) -> None:
        """The wait after a silence is over: listen again, unless it was stopped."""
        if take == self._take and self._phase == WAITING:
            self._listen()

    def _disarm_retry(self) -> None:
        """The card's page no longer takes any key or click as a stop."""
        if self._retry_armed:
            self._retry_armed = False
            self._bridge.eval(self._view.retry_js(False))

    def _accepts_empty(self) -> bool:
        # A press-to-stop take that heard nothing is the microphone's failure: never graded.
        return self._hands_free and not self._fallback

    def _not_understood(self, kind: str, text: str = "") -> None:
        """Say how to answer, then listen again: the learner only has to say it once more."""
        super()._not_understood(kind, text)
        if self._hands_free and not self._rests() and self._rearm.again():
            self._listen()

    def _again(self, heard: bool) -> None:
        """The page takes another answer (the rest of a part, or the next part): listen again
        at once, however many takes a long answer needs. A take that heard speech starts the
        count again; silence counts, so a silent learner is not listened to forever."""
        if not self._hands_free or self._rests():
            return
        if heard:
            self._rearm.reset()
            self._listen()
        elif self._rearm.again():
            self._listen()

    def _stop(self) -> None:
        self._stop_listening()
        super()._stop()

    def _reset(self) -> None:
        self._stop_listening()
        self._disarm_retry()
        self._hands_free = False
        self._fallback = False
        self._early = None
        self._opened_over = False
        self._held = None
        super()._reset()

    def _stand_down(self) -> None:
        """A hands-free take gives way: dropped, and the button back to idle."""
        self._abandon()
        self._button.push(self._idle_state())

    def _stop_listening(self) -> None:
        """Close the listen, and say in the log what it heard (format and levels, no audio)."""
        if self._listener.listening:
            logger.info("voice_answer: listen ended: %s", self._listener.summary())
            self._heard_ms = self._listener.heard_ms
        self._turns.cancel()
