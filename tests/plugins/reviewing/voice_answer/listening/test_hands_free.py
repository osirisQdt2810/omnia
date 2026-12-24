"""Hands-free turns, headless: waiting → listening → recording → transcribing, and every exit.

The listener and the audio gate are faked: a test says what the detector heard and when the
card's own audio starts and ends. Timers are the bridge's, fired by hand.
"""

from __future__ import annotations

from omnia.core.intelligence.speech.listening.endpointing import Endpointing
from omnia.core.intelligence.speech.listening.turn import (
    MAX_DURATION,
    NO_SPEECH,
    SILENCE,
    SPEECH_STARTED,
    TURN_ENDED,
)
from omnia.plugins.reviewing.voice_answer.config import VoiceAnswerSettings
from omnia.plugins.reviewing.voice_answer.listening.hands_free import (
    LISTEN_GRACE_MS,
    HandsFreeController,
)
from omnia.plugins.reviewing.voice_answer.matching.checker import AnswerChecker
from omnia.plugins.reviewing.voice_answer.panel.view import (
    IDLE,
    LISTENING,
    NO_ANSWER,
    RECORDING,
    TRANSCRIBING,
    WAITING,
)
from tests.plugins.reviewing.voice_answer.voice_fakes import (
    SETTLE_MS,
    FakeBridge,
    FakeCard,
    FakeGate,
    FakeListener,
    FakeRecorder,
    FakeSTT,
    scoped,
    scoped_section,
)

#: Hands-free, stopping at the first silence: what most tests here follow is one turn.
#: Listening again after a silence (the default) has its own tests, :class:`TestListeningAgain`.
AUTO = VoiceAnswerSettings(mode="auto", listen_again_seconds=0)
#: The listen watchdog and the turn's own backstop, at the default timings.
WATCHDOG_MS = 6000 + LISTEN_GRACE_MS
BACKSTOP_MS = 6000 + 60_000 + LISTEN_GRACE_MS


class _Rig:
    """A hands-free controller over fakes, and what each fake saw."""

    def __init__(
        self, settings=AUTO, *, bridge=None, stt=None, gate=None, section=None
    ) -> None:
        self.bridge = bridge or FakeBridge()
        self.recorder = FakeRecorder()
        self.stt = stt or FakeSTT()
        self.listener = FakeListener()
        self.gate = gate or FakeGate()
        self.changes: list[int] = []
        self.controller = HandsFreeController(
            settings,
            bridge=self.bridge,
            recorder=self.recorder,
            transcriber=lambda: self.stt,
            checker=AnswerChecker(
                settings, embedder=lambda: _Vectors(), llm=lambda: _LLM()
            ),
            on_change=lambda: self.changes.append(1),
            listener=self.listener,
            gate=self.gate,
            scoped=scoped(section) if section is not None else None,
        )

    @property
    def phase(self) -> str:
        return self.controller.phase

    def show_question(self) -> None:
        self.controller.on_question(self.bridge.card)

    def settle(self) -> None:
        self.bridge.fire_timers(SETTLE_MS)
        self.bridge.timers = [t for t in self.bridge.timers if t[0] != SETTLE_MS]

    def listen(self) -> None:
        """The question is shown, its audio has ended: the microphone opens."""
        self.show_question()
        self.settle()
        if isinstance(self.listener, FakeListener):
            self.listener.ready()

    def speak(self) -> None:
        self.listen()
        self.listener.emit(SPEECH_STARTED, 500)
        self.listener.emit(TURN_ENDED, 2900, SILENCE)

    def states(self) -> list[str]:
        """The phases the button was put in, in order (read off the STATE snippets)."""
        phases = []
        for js in self.bridge.evals:
            if '"phase": "' in js:
                phases.append(js.split('"phase": "', 1)[1].split('"', 1)[0])
        return phases


class _Vectors:
    def embed(self, texts):
        return [[1.0, 0.0] for _ in texts]


class _LLM:
    def generate_text(self, prompt, *, system=None, temperature=None, max_tokens=None):
        return '{"covered": [], "missed": [], "suggestion": "x"}'


class TestWaitingForTheCard:
    def test_a_question_waits_a_moment_then_listens(self):
        rig = _Rig()

        rig.show_question()
        assert rig.phase == WAITING
        assert rig.listener.starts == 0

        rig.settle()
        assert rig.phase == LISTENING
        assert (rig.recorder.starts, rig.listener.starts) == (1, 1)
        # The microphone is open, but a word said now may be missed: it still says to wait.
        assert rig.states() == [WAITING, WAITING]

        rig.listener.ready()
        assert rig.states() == [WAITING, WAITING, LISTENING]

    def test_it_waits_start_listening_after_once_the_audio_has_ended(self):
        rig = _Rig(
            VoiceAnswerSettings(mode="auto", listen_after_seconds=2.5),
            gate=FakeGate(quiet=False),
        )

        rig.show_question()
        rig.gate.audio_ends()

        assert [ms for ms, _ in rig.bridge.timers] == [2500]
        rig.bridge.fire_timers(1000)
        assert rig.phase == WAITING
        rig.bridge.fire_timers(2500)
        assert rig.phase == LISTENING

    def test_a_card_without_audio_waits_the_same_from_when_it_shows(self):
        rig = _Rig(VoiceAnswerSettings(mode="auto", listen_after_seconds=1.5))

        rig.show_question()

        assert [ms for ms, _ in rig.bridge.timers] == [1500]

    def test_the_wait_is_the_configured_default(self):
        rig = _Rig()

        rig.show_question()

        assert [ms for ms, _ in rig.bridge.timers] == [SETTLE_MS]

    def test_it_waits_for_the_cards_own_audio_to_end(self):
        rig = _Rig(gate=FakeGate(quiet=False))

        rig.show_question()
        assert [ms for ms, _ in rig.bridge.timers] == []

        rig.gate.audio_ends()
        rig.settle()
        assert rig.phase == LISTENING

    def test_audio_that_starts_during_the_moment_is_waited_for_too(self):
        rig = _Rig()
        rig.show_question()

        rig.gate.audio_starts()
        rig.settle()
        assert rig.phase == WAITING

        rig.gate.audio_ends()
        rig.settle()
        assert rig.phase == LISTENING

    def test_audio_starting_while_listening_goes_back_to_waiting(self):
        rig = _Rig()
        rig.listen()

        rig.gate.audio_starts()
        assert rig.phase == WAITING
        assert (rig.recorder.stops, rig.listener.stops) == (1, 1)

        rig.gate.audio_ends()
        rig.settle()
        assert rig.phase == LISTENING
        assert rig.listener.starts == 2
        # The card's own audio was never recorded, so never transcribed.
        assert rig.stt.calls == []

    def test_audio_starting_mid_answer_does_not_cut_it(self):
        rig = _Rig()
        rig.listen()
        rig.listener.emit(SPEECH_STARTED, 500)

        rig.gate.audio_starts()

        assert rig.phase == RECORDING

    def test_auto_flip_is_held_on_the_question(self):
        rig = _Rig()

        rig.listen()

        assert rig.bridge.holds == [rig.bridge.card.id]

    def test_a_press_on_an_idle_question_holds_auto_flip_too(self):
        rig = _Rig()
        rig.listen()
        rig.controller.cancel()

        rig.controller.toggle()

        assert rig.bridge.holds == [rig.bridge.card.id] * 2

    def test_a_press_on_the_answer_side_holds_nothing(self):
        rig = _Rig(bridge=FakeBridge(side="answer"))

        rig.controller.toggle()

        assert rig.phase == LISTENING and rig.bridge.holds == []


class TestWhichCardsListen:
    def test_manual_mode_never_listens(self):
        rig = _Rig(VoiceAnswerSettings())

        rig.show_question()
        rig.controller.toggle()

        assert rig.phase == RECORDING  # the press records, as it always has
        assert rig.listener.starts == 0 and rig.bridge.holds == []

    def test_a_note_type_set_to_manual_does_not_listen(self):
        rig = _Rig(section=scoped_section({"mode": "manual"}, mode="auto"))

        rig.show_question()

        assert rig.phase == IDLE

    def test_a_note_type_set_to_auto_listens_while_the_mode_is_manual(self):
        rig = _Rig(section=scoped_section({"mode": "auto"}))

        rig.show_question()

        assert rig.phase == WAITING

    def test_another_note_type_follows_the_mode(self):
        rig = _Rig(
            section=scoped_section({"mode": "auto"}),
            bridge=FakeBridge(card=FakeCard(note_type_id=2002)),
        )

        rig.show_question()

        assert rig.phase == IDLE

    def test_only_a_hands_free_card_gets_the_esc_watcher(self):
        manual = _Rig(VoiceAnswerSettings())

        assert "__omniaVoiceWatch" in _Rig().controller.question_js(FakeBridge().card)
        assert "__omniaVoiceWatch" not in manual.controller.question_js(
            manual.bridge.card
        )


class TestATurn:
    def test_speech_turns_listening_into_recording(self):
        rig = _Rig()
        rig.listen()

        rig.listener.emit(SPEECH_STARTED, 500)

        assert rig.phase == RECORDING
        assert rig.states()[-1] == RECORDING

    def test_the_end_of_the_turn_is_transcribed_and_delivered(self):
        rig = _Rig()

        rig.speak()

        assert rig.recorder.stops == 1 and len(rig.stt.calls) == 1
        assert rig.listener.listening is False
        assert (
            rig.controller.result_for(rig.bridge.card).transcript == "It will pay off"
        )
        assert rig.bridge.answers_shown == 1
        assert rig.states() == [
            WAITING,
            WAITING,
            LISTENING,
            RECORDING,
            TRANSCRIBING,
            IDLE,
        ]

    def test_a_leading_ellipsis_is_neither_matched_nor_shown(self):
        rig = _Rig(stt=FakeSTT(text="…. It will pay off."))

        rig.speak()

        result = rig.controller.result_for(rig.bridge.card)
        assert result.transcript == "It will pay off"
        assert result.payload()["transcript"] == "It will pay off"

    def test_the_answer_keeps_when_its_speech_began(self):
        rig = _Rig()

        rig.speak()  # speech began 500 ms into the listen

        result = rig.controller.result_for(rig.bridge.card)
        assert (result.latency_s, result.spoken().latency_s) == (0.5, 0.5)

    def test_the_microphone_getting_ready_is_not_the_learners_time(self):
        rig = _Rig()
        rig.show_question()
        rig.settle()

        rig.listener.ready(1500)  # a headset switched to its microphone first
        rig.listener.emit(SPEECH_STARTED, 1900)
        rig.listener.emit(TURN_ENDED, 4000, SILENCE)

        assert rig.controller.result_for(rig.bridge.card).latency_s == 0.4

    def test_the_maximum_ends_the_turn_like_a_pause(self):
        rig = _Rig()
        rig.listen()
        rig.listener.emit(SPEECH_STARTED, 500)

        rig.listener.emit(TURN_ENDED, 60_500, MAX_DURATION)

        assert rig.phase == IDLE and len(rig.stt.calls) == 1

    def test_the_listener_is_given_the_settings_timings(self):
        rig = _Rig(
            VoiceAnswerSettings(
                mode="auto",
                start_timeout_seconds=4,
                end_silence_seconds=2.5,
                max_duration_seconds=30,
                sensitivity="high",
            )
        )

        rig.listen()

        assert rig.listener.endpointing == Endpointing(
            start_timeout_ms=4000,
            end_silence_ms=2500,
            max_speech_ms=30_000,
            sensitivity="high",
        )

    def test_an_event_from_an_earlier_question_is_ignored(self):
        rig = _Rig()
        rig.listen()
        late = rig.listener._on_event

        rig.show_question()  # the next card
        from omnia.core.intelligence.speech.listening.turn import TurnEvent

        late(TurnEvent(TURN_ENDED, 3000, SILENCE))

        assert rig.phase == WAITING and rig.stt.calls == []


class TestNoAnswer:
    def test_silence_until_the_start_timeout_is_an_empty_answer(self):
        rig = _Rig()
        rig.listen()

        rig.listener.emit(NO_SPEECH, 6000)

        result = rig.controller.result_for(rig.bridge.card)
        assert result.empty and result.transcript == ""
        assert rig.stt.calls == []  # never sent to the speech provider
        assert rig.recorder.stops == 1  # the recording is dropped
        assert rig.bridge.answers_shown == 1  # and the review goes on
        assert rig.states()[-1] == NO_ANSWER
        assert rig.bridge.tooltips == []

    def test_the_empty_answer_is_shown_as_no_answer(self):
        rig = _Rig()
        rig.listen()
        rig.listener.emit(NO_SPEECH, 6000)

        js = rig.controller.answer_js(rig.bridge.card)

        assert '"transcript": ""' in js and '"no_answer": "No answer"' in js

    def test_on_a_typing_card_the_empty_answer_is_submitted(self):
        rig = _Rig(bridge=FakeBridge(box=True))
        rig.listen()

        rig.listener.emit(NO_SPEECH, 6000)

        assert '("", true)' in rig.bridge.evals[-1]
        assert rig.controller.result_for(rig.bridge.card).typed

    def test_a_turn_the_recogniser_found_no_words_in_is_an_empty_answer(self):
        rig = _Rig(stt=FakeSTT(text="  "))

        rig.speak()

        assert rig.controller.result_for(rig.bridge.card).empty
        assert rig.states()[-1] == NO_ANSWER and rig.bridge.tooltips == []

    def test_an_empty_answer_runs_no_slower_check(self):
        rig = _Rig(
            VoiceAnswerSettings(
                mode="auto",
                listen_again_seconds=0,
                semantic_check=True,
                llm_feedback=True,
            )
        )
        rig.listen()

        rig.listener.emit(NO_SPEECH, 6000)

        assert rig.controller.result_for(rig.bridge.card).pending == set()
        assert rig.bridge.labels == []

    def test_the_clock_ends_a_listen_the_detector_never_decided(self):
        rig = _Rig()
        rig.listen()
        rig.listener.heard_ms = 5400

        rig.bridge.fire_timers(WATCHDOG_MS)

        assert rig.controller.result_for(rig.bridge.card).empty

    def test_a_microphone_that_sends_nothing_becomes_press_to_stop(self):
        rig = _Rig()
        rig.listen()

        rig.bridge.fire_timers(WATCHDOG_MS)

        assert rig.phase == RECORDING and rig.recorder.recording
        assert rig.listener.listening is False
        assert rig.controller.result_for(rig.bridge.card) is None


class TestStoppingEarly:
    def test_a_press_while_listening_stops_and_transcribes(self):
        rig = _Rig()
        rig.listen()

        rig.controller.toggle()

        assert rig.listener.listening is False
        assert len(rig.stt.calls) == 1 and rig.phase == IDLE

    def test_a_press_while_recording_stops_and_transcribes(self):
        rig = _Rig()
        rig.listen()
        rig.listener.emit(SPEECH_STARTED, 500)

        rig.controller.toggle()

        assert len(rig.stt.calls) == 1

    def test_a_press_while_waiting_listens_at_once(self):
        rig = _Rig(gate=FakeGate(quiet=False))
        rig.show_question()

        rig.controller.toggle()

        assert rig.phase == LISTENING

    def test_a_press_on_an_idle_hands_free_card_listens(self):
        rig = _Rig()
        rig.listen()
        rig.controller.cancel()

        rig.controller.toggle()

        assert rig.phase == LISTENING and rig.listener.starts == 2

    def test_the_clock_stops_a_turn_that_outlives_its_maximum(self):
        rig = _Rig()
        rig.listen()
        rig.listener.emit(SPEECH_STARTED, 500)

        rig.bridge.fire_timers(BACKSTOP_MS)

        assert len(rig.stt.calls) == 1


class TestCancel:
    def test_esc_while_listening_drops_the_take(self):
        rig = _Rig()
        rig.listen()

        rig.controller.cancel()

        assert rig.phase == IDLE
        assert (rig.recorder.stops, rig.listener.stops) == (1, 1)
        assert rig.stt.calls == [] and rig.bridge.answers_shown == 0
        assert rig.controller.result_for(rig.bridge.card) is None

    def test_esc_while_transcribing_drops_the_late_result(self):
        rig = _Rig()
        rig.bridge.defer = True
        rig.speak()
        assert rig.phase == TRANSCRIBING

        rig.controller.cancel()
        rig.bridge.run_deferred()

        assert rig.controller.result_for(rig.bridge.card) is None
        assert rig.bridge.answers_shown == 0

    def test_esc_cancels_a_recording_started_by_hand(self):
        rig = _Rig(VoiceAnswerSettings())
        rig.controller.toggle()

        rig.controller.cancel()

        assert rig.phase == IDLE and rig.recorder.stops == 1 and rig.stt.calls == []

    def test_esc_with_nothing_running_does_nothing(self):
        rig = _Rig(VoiceAnswerSettings())

        rig.controller.cancel()

        assert rig.bridge.evals == []


class TestTakingOver:
    def test_a_press_in_the_card_stands_listening_down(self):
        rig = _Rig()
        rig.listen()

        rig.controller.take_over()

        assert rig.phase == IDLE and rig.listener.listening is False
        assert rig.states()[-1] == IDLE

    def test_a_press_while_waiting_means_it_never_listens(self):
        rig = _Rig()
        rig.show_question()

        rig.controller.take_over()
        rig.settle()

        assert rig.phase == IDLE and rig.listener.starts == 0

    def test_a_recording_started_by_hand_is_not_taken_over(self):
        rig = _Rig(VoiceAnswerSettings())
        rig.controller.toggle()

        rig.controller.take_over()

        assert rig.phase == RECORDING

    def test_showing_the_answer_before_speaking_stands_down(self):
        rig = _Rig()
        rig.listen()

        rig.controller.on_answer_shown()

        assert rig.phase == IDLE

    def test_showing_the_answer_mid_answer_lets_it_finish(self):
        rig = _Rig()
        rig.listen()
        rig.listener.emit(SPEECH_STARTED, 500)

        rig.controller.on_answer_shown()

        assert rig.phase == RECORDING


class TestFailures:
    def test_a_microphone_that_cannot_open_is_said_so(self):
        rig = _Rig()
        rig.recorder.fail_start = OSError("no input device")

        rig.listen()

        assert rig.phase == IDLE and rig.listener.starts == 0
        assert rig.bridge.tooltips == ["Could not open the microphone: no input device"]

    def test_a_listener_that_cannot_open_drops_the_recording(self):
        rig = _Rig()
        rig.listener.fail_start = OSError("no microphone is connected")

        rig.listen()

        assert rig.phase == IDLE and rig.recorder.stops == 1
        assert rig.bridge.tooltips[-1].startswith("Could not listen for your answer")

    def test_a_listener_failure_mid_answer_keeps_what_was_said(self):
        rig = _Rig()
        rig.listen()
        rig.listener.emit(SPEECH_STARTED, 500)

        rig.listener.fail(RuntimeError("bad frame"))

        assert len(rig.stt.calls) == 1

    def test_a_listener_failure_before_speech_becomes_press_to_stop(self):
        rig = _Rig()
        rig.listen()

        rig.listener.fail(RuntimeError("bad frame"))

        assert rig.phase == RECORDING and rig.recorder.recording
        rig.controller.toggle()
        assert len(rig.stt.calls) == 1

    def test_leaving_the_reviewer_closes_the_microphone(self):
        rig = _Rig()
        rig.listen()

        rig.controller.on_review_end()

        assert rig.listener.listening is False and rig.recorder.recording is False


class TestALiveStreamItCannotTrust:
    """ADR-099: a dead or silent live stream never becomes an empty answer; press to stop."""

    @staticmethod
    def _real_listener(rig):
        """A real :class:`TurnListener` over the fake microphone, its worker run inline."""
        from omnia.core.intelligence.speech.listening.runtime.turn_listener import (
            TurnListener,
        )
        from tests.plugins.reviewing.voice_answer.voice_fakes import FakeLiveInput

        mic = FakeLiveInput()
        listener = TurnListener(mic, post=lambda cb: cb(), spawn=lambda work: None)
        rig.listener = listener
        rig.controller._listener = listener
        rig.controller._turns._listener = listener
        return mic, listener

    @staticmethod
    def _run_worker(listener) -> None:
        """Run the open session's worker inline over what the microphone queued."""
        from omnia.core.intelligence.speech.listening.runtime import turn_listener

        session = listener._session
        session.queue.put(turn_listener._STOP)
        listener._work(session)

    def test_digital_silence_stops_and_says_the_microphone_sends_no_sound(self):
        from tests.core.intelligence.speech.listening.synthetic import silence

        silent: list[str] = []
        rig = _Rig()
        rig.controller._on_silent_mic = silent.append
        mic, listener = self._real_listener(rig)
        mic.device_name = "BT Headset"
        rig.listen()

        # Exact zeros past the start timeout: a headset whose microphone sends nothing to
        # this computer. Before ADR-099 this was an empty "No answer", graded Again; before
        # ADR-117 a silent fall-back to press-to-stop that seemed to hang on "Recording…".
        mic.send(silence(7000))
        self._run_worker(listener)

        assert rig.controller.result_for(rig.bridge.card) is None  # no "No answer"
        assert rig.phase == IDLE and not rig.recorder.recording
        assert mic.active is False
        assert silent == ["BT Headset"]
        assert any(
            "BT Headset sends no sound to this computer" in text
            for text in rig.bridge.tooltips
        )
        assert rig.stt.calls == []

    def test_a_bluetooth_switch_of_about_a_second_of_zeros_is_not_silent(self):
        from tests.core.intelligence.speech.listening.synthetic import (
            noise,
            silence,
            tone,
        )

        rig = _Rig()
        rig.controller._on_silent_mic = lambda _device: None
        mic, listener = self._real_listener(rig)
        rig.listen()

        # A headset switching to its call profile: ~1.2 s of zeros, then the room and a voice.
        mic.send(silence(1200) + noise(500, -60.0) + tone(800, -22.0))
        self._run_worker(listener)

        assert rig.phase == RECORDING  # speech started: not lost, not press-to-stop

    def test_no_audio_by_no_audio_ms_becomes_press_to_stop(self):
        from omnia.core.intelligence.speech.listening.endpointing import NO_AUDIO_MS

        rig = _Rig()
        rig.listen()

        rig.bridge.fire_timers(NO_AUDIO_MS)

        assert rig.phase == RECORDING and rig.recorder.recording
        assert rig.listener.listening is False

    def test_audio_by_no_audio_ms_keeps_listening(self):
        from omnia.core.intelligence.speech.listening.endpointing import NO_AUDIO_MS

        rig = _Rig()
        rig.listen()
        rig.listener.heard_ms = 900

        rig.bridge.fire_timers(NO_AUDIO_MS)

        assert rig.phase == LISTENING

    def test_the_microphone_stopping_while_listening_becomes_press_to_stop(self):
        rig = _Rig()
        mic, _listener = self._real_listener(rig)
        rig.listen()

        mic.stop_with("IOError")

        assert rig.phase == RECORDING and rig.recorder.recording

    def test_the_microphone_stopping_while_recording_stops_the_turn(self):
        rig = _Rig()
        mic, _listener = self._real_listener(rig)
        rig.listen()
        turns = rig.controller._turns
        turns._heard(turns.take, _started())

        mic.stop_with("IOError")

        assert rig.phase != RECORDING and len(rig.stt.calls) == 1

    def test_a_late_event_of_the_lost_listen_is_ignored(self):
        rig = _Rig()
        rig.listen()
        on_event = rig.listener._on_event
        rig.listener.fail(RuntimeError("lost"))

        from omnia.core.intelligence.speech.listening.turn import TurnEvent

        on_event(TurnEvent(TURN_ENDED, 900, SILENCE))

        assert rig.phase == RECORDING and rig.stt.calls == []

    def test_a_press_to_stop_take_with_no_words_is_a_failed_take(self):
        rig = _Rig(stt=FakeSTT(text="  "))
        rig.listen()
        rig.listener.fail(RuntimeError("lost"))

        rig.controller.toggle()

        # Heard with the prompt, then once more plainly (the fixed retry): still no words.
        assert len(rig.stt.calls) == 2
        assert rig.controller.result_for(rig.bridge.card) is None  # no "No answer"
        assert rig.bridge.answers_shown == 0
        assert rig.bridge.tooltips[-1].startswith("Nothing was heard")

    def test_the_next_hands_free_take_takes_an_empty_answer_again(self):
        rig = _Rig(stt=FakeSTT(text="  "))
        rig.listen()
        rig.listener.fail(RuntimeError("lost"))
        rig.controller.toggle()

        rig.speak()

        assert rig.controller.result_for(rig.bridge.card).empty

    def test_esc_still_cancels_and_the_maximum_still_stops(self):
        rig = _Rig()
        rig.listen()
        rig.listener.fail(RuntimeError("lost"))
        rig.bridge.fire_timers(60_000 + LISTEN_GRACE_MS)
        assert len(rig.stt.calls) == 1

        other = _Rig()
        other.listen()
        other.listener.fail(RuntimeError("lost"))
        other.controller.cancel()
        assert other.phase == IDLE and not other.recorder.recording

    def test_every_listen_ends_with_a_log_line(self, caplog):
        rig = _Rig()
        with caplog.at_level("INFO"):
            rig.speak()
        assert any("listen ended" in r.getMessage() for r in caplog.records)


def _started():
    from omnia.core.intelligence.speech.listening.turn import TurnEvent

    return TurnEvent(SPEECH_STARTED, 500)


def _when_nothing_heard(choice: str = "", **card) -> VoiceAnswerSettings:
    """Advanced › "When nothing is heard" set to ``choice`` (the default when blank), and
    ``card``'s other settings, hands-free."""
    setup = {**({"on_silence": choice} if choice else {}), **card}
    return VoiceAnswerSettings(mode="auto", listen_again_seconds=0, **setup)


class TestWhenNothingIsHeard:
    """ "When still nothing is heard", the child of a card's "Show the answer after
    transcribing"."""

    def test_a_note_type_with_no_setup_shows_the_answer_anyway(self):
        rig = _Rig(_when_nothing_heard())
        rig.listen()

        rig.listener.emit(NO_SPEECH, 6000)

        assert rig.bridge.answers_shown == 1
        assert rig.controller.result_for(rig.bridge.card).empty

    def test_show_the_answer_anyway_flips_as_before(self):
        rig = _Rig(_when_nothing_heard("show"))
        rig.listen()

        rig.listener.emit(NO_SPEECH, 6000)

        assert rig.bridge.answers_shown == 1
        assert rig.controller.result_for(rig.bridge.card).empty

    def test_stay_on_the_question_neither_flips_nor_listens(self):
        rig = _Rig(_when_nothing_heard("stay"))
        rig.listen()

        rig.listener.emit(NO_SPEECH, 6000)

        assert rig.listener.starts == 1 and rig.phase != LISTENING
        assert rig.bridge.answers_shown == 0
        assert rig.controller.result_for(rig.bridge.card) is None
        assert rig.bridge.tooltips[-1].startswith("Nothing was heard. Press")

    def test_after_staying_a_press_listens_again(self):
        rig = _Rig(_when_nothing_heard("stay"))
        rig.listen()
        rig.listener.emit(NO_SPEECH, 6000)

        rig.controller.toggle()

        assert rig.listener.starts == 2 and rig.phase == LISTENING

    def test_a_take_with_no_words_counts_as_nothing_heard(self):
        rig = _Rig(_when_nothing_heard("stay"), stt=FakeSTT(text="  "))

        rig.speak()

        assert rig.bridge.answers_shown == 0
        assert rig.controller.result_for(rig.bridge.card) is None

    def test_a_wrong_answer_still_flips_and_is_graded(self):
        rig = _Rig(_when_nothing_heard("stay"), stt=FakeSTT(text="Bananas are yellow."))

        rig.speak()

        assert rig.bridge.answers_shown == 1
        assert rig.controller.result_for(rig.bridge.card).transcript

    def test_with_its_parent_off_nothing_flips_whatever_it_says(self):
        rig = _Rig(_when_nothing_heard("stay", submit_after_transcribing=False))
        rig.listen()

        rig.listener.emit(NO_SPEECH, 6000)

        # The parent waits: an empty answer is kept, nothing flips, nothing is refused.
        assert rig.bridge.answers_shown == 0
        assert rig.controller.result_for(rig.bridge.card).empty

    def test_a_card_that_waits_never_flips(self):
        rig = _Rig(_when_nothing_heard(submit_after_transcribing=False))

        rig.speak()

        assert rig.bridge.answers_shown == 0

    def test_a_child_from_a_newer_build_reads_as_show_the_answer_anyway(self):
        rig = _Rig(_when_nothing_heard("vibrate"))
        rig.listen()

        rig.listener.emit(NO_SPEECH, 6000)

        assert rig.bridge.answers_shown == 1


class TestACardsOwnTimings:
    """The Recording settings of the card on screen (its note type's own here)."""

    def test_the_wait_and_the_watchdog_are_the_note_types(self):
        rig = _Rig(
            section=scoped_section(
                {"listen_after_seconds": 2.0, "start_timeout_seconds": 10.0},
                mode="auto",
            )
        )

        assert rig.controller.settle_ms == 2000
        rig.show_question()
        rig.bridge.fire_timers(2000)

        assert rig.listener.endpointing.start_timeout_ms == 10000
        assert 10000 + LISTEN_GRACE_MS in [ms for ms, _ in rig.bridge.timers]


#: Hands-free with the default "When nothing is heard, listen again after" (3 s).
LISTENS_AGAIN = VoiceAnswerSettings(mode="auto")
RETRY_MS = 3000


def _armed(rig) -> list[bool]:
    """What the page was told, in order: whether a key or a click stops a wait."""
    return [
        "= true;" in js for js in rig.bridge.evals if "window.__omniaVoiceRetry =" in js
    ]


class TestListeningAgain:
    """ADR-117: a listen that hears nothing listens again by itself, a few times."""

    def test_by_default_it_waits_three_seconds_then_listens_again(self):
        rig = _Rig(LISTENS_AGAIN)
        rig.listen()

        rig.listener.emit(NO_SPEECH, 6000)

        assert rig.phase == WAITING and rig.listener.starts == 1
        assert rig.controller.result_for(rig.bridge.card) is None
        assert rig.bridge.answers_shown == 0
        assert rig.states()[-1] == WAITING
        rig.bridge.fire_timers(RETRY_MS)
        assert rig.phase == LISTENING and rig.listener.starts == 2

    def test_after_three_tries_it_stops_as_the_card_says(self):
        from omnia.plugins.reviewing.voice_answer.listening.hands_free import (
            MAX_SILENT_RETRIES,
        )

        rig = _Rig(LISTENS_AGAIN)
        rig.listen()
        for _ in range(MAX_SILENT_RETRIES):
            rig.listener.emit(NO_SPEECH, 6000)
            rig.bridge.fire_timers(RETRY_MS)

        rig.listener.emit(NO_SPEECH, 6000)

        assert MAX_SILENT_RETRIES == 3
        assert rig.listener.starts == 1 + MAX_SILENT_RETRIES
        assert rig.controller.result_for(rig.bridge.card).transcript == ""
        assert rig.states()[-1] == NO_ANSWER

    def test_a_take_with_no_words_listens_again_too(self):
        rig = _Rig(LISTENS_AGAIN, stt=FakeSTT(text="  "))

        rig.speak()

        assert rig.phase == WAITING
        rig.bridge.fire_timers(RETRY_MS)
        assert rig.phase == LISTENING

    def test_the_wait_follows_the_setting(self):
        rig = _Rig(VoiceAnswerSettings(mode="auto", listen_again_seconds=1.5))
        rig.listen()

        rig.listener.emit(NO_SPEECH, 6000)
        rig.bridge.fire_timers(RETRY_MS)
        assert rig.phase == WAITING
        rig.bridge.fire_timers(1500)
        assert rig.phase == LISTENING

    def test_stop_gives_the_empty_answer_at_once(self):
        rig = _Rig(VoiceAnswerSettings(mode="auto", listen_again_seconds=0))
        rig.listen()

        rig.listener.emit(NO_SPEECH, 6000)

        assert rig.controller.result_for(rig.bridge.card).transcript == ""

    def test_any_key_or_click_while_it_waits_stops_it(self):
        rig = _Rig(LISTENS_AGAIN)
        rig.listen()
        rig.listener.emit(NO_SPEECH, 6000)

        rig.controller.take_over()  # the card's script: a key or a click while armed
        rig.bridge.fire_timers(RETRY_MS)

        assert rig.phase == IDLE and rig.listener.starts == 1
        assert _armed(rig) == [True, False]

    def test_showing_the_answer_while_it_waits_stops_it(self):
        rig = _Rig(LISTENS_AGAIN)
        rig.listen()
        rig.listener.emit(NO_SPEECH, 6000)

        rig.controller.on_answer_shown()
        rig.bridge.fire_timers(RETRY_MS)

        assert rig.phase == IDLE and rig.listener.starts == 1

    def test_esc_while_it_waits_cancels(self):
        rig = _Rig(LISTENS_AGAIN)
        rig.listen()
        rig.listener.emit(NO_SPEECH, 6000)

        rig.controller.cancel()
        rig.bridge.fire_timers(RETRY_MS)

        assert rig.phase == IDLE and rig.listener.starts == 1

    def test_listening_again_tells_the_page_keys_no_longer_stop_it(self):
        rig = _Rig(LISTENS_AGAIN)
        rig.listen()
        rig.listener.emit(NO_SPEECH, 6000)

        rig.bridge.fire_timers(RETRY_MS)

        assert _armed(rig) == [True, False]

    def test_a_new_question_has_its_three_tries_again(self):
        rig = _Rig(LISTENS_AGAIN)
        for _ in range(2):
            rig.listen()
            for _ in range(3):
                rig.listener.emit(NO_SPEECH, 6000)
                rig.bridge.fire_timers(RETRY_MS)

        assert rig.listener.starts == 8 and rig.phase == LISTENING

    def test_a_microphone_that_sends_no_sound_is_not_listened_to_again(self):
        from omnia.core.intelligence.speech.listening import SilentInput

        silent: list[str] = []
        rig = _Rig(LISTENS_AGAIN)
        rig.controller._on_silent_mic = silent.append
        rig.listen()

        rig.listener.fail(SilentInput("BT Headset"))
        rig.bridge.fire_timers(RETRY_MS)

        assert rig.phase == IDLE and rig.listener.starts == 1
        assert silent == ["BT Headset"]


class TestTheLiveMeter:
    """ADR-117: while it listens, the chip shows what it hears and why it has not started."""

    @staticmethod
    def _reading(level, *, voiced=False):
        from omnia.core.intelligence.speech.listening import MeterReading

        return MeterReading(level, -60.0, -51.0, voiced)

    def test_the_chip_shows_a_meter_and_why_it_waits(self):
        rig = _Rig()
        rig.listen()

        rig.listener.meter(self._reading(-56.0))

        # The snippet carries its state as JSON, non-ASCII escaped.
        state = rig.bridge.evals[-1].encode().decode("unicode_escape")
        assert "Listening… ●●○○○" in state
        assert "Too quiet to start" in state

    def test_loud_but_not_voice_like_says_so(self):
        rig = _Rig()
        rig.listen()

        rig.listener.meter(self._reading(-40.0))

        assert "not voice-like" in rig.bridge.evals[-1]

    def test_no_meter_once_speech_started(self):
        rig = _Rig()
        rig.listen()
        rig.listener.emit(SPEECH_STARTED, 500)
        drawn = len(rig.bridge.evals)

        rig.listener.meter(self._reading(-30.0, voiced=True))

        assert len(rig.bridge.evals) == drawn


class TestWhileSomethingIsRead:
    """Nothing listens by itself under a panel, and the question listens again after."""

    def _rig(self, *args, **kwargs):
        rig = _Rig(*args, **kwargs)
        rig.reading = False
        rig.controller._resting = lambda _card: rig.reading
        return rig

    def _open(self, rig) -> None:
        rig.reading = True
        rig.controller.rest()

    def _close(self, rig) -> None:
        rig.reading = False
        rig.controller.resume()

    def test_a_listen_is_dropped_and_starts_again_from_the_audio(self):
        rig = self._rig()
        rig.listen()

        self._open(rig)
        assert rig.phase == IDLE and rig.recorder.stops == 1

        self._close(rig)
        assert rig.phase == WAITING
        rig.settle()
        assert rig.phase == LISTENING and rig.listener.starts == 2

    def test_a_question_shown_under_it_waits_for_it_to_close(self):
        rig = self._rig()
        rig.reading = True

        rig.show_question()
        assert rig.phase == IDLE and rig.bridge.timers == []

        self._close(rig)
        assert rig.phase == WAITING

    def test_one_the_learner_had_cancelled_stays_so(self):
        rig = self._rig()
        rig.listen()
        rig.controller.cancel()

        self._open(rig)
        self._close(rig)

        assert rig.phase == IDLE

    def test_answering_it_by_hand_meanwhile_ends_it(self):
        rig = self._rig()
        rig.listen()
        self._open(rig)

        rig.controller.take_over()
        self._close(rig)

        assert rig.phase == IDLE

    def test_a_card_turned_over_meanwhile_is_not_listened_to(self):
        rig = self._rig()
        rig.listen()
        self._open(rig)

        rig.bridge.side_value = "answer"
        self._close(rig)

        assert rig.phase == IDLE

    def test_a_silence_found_meanwhile_neither_flips_nor_listens(self):
        rig = self._rig(VoiceAnswerSettings(mode="auto", listen_again_seconds=3))
        rig.listen()

        rig.reading = True  # closing the listen and hearing nothing cross
        rig.listener.emit(NO_SPEECH, 6000)
        assert rig.phase == IDLE and rig.bridge.answers_shown == 0

        self._close(rig)
        assert rig.phase == WAITING
