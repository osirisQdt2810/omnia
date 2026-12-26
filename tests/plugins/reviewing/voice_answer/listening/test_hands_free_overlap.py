"""Listening while the question's audio plays (TODO 79), headless: the question listens as it
shows, over its audio, which is never stopped; the first take with words is the one answer,
judged silently on the 🎤 and delivered only once the audio has ended; a take with no words is
no answer and it listens on; a listen that heard nothing goes on past the audio's end, and once
more before its silence counts; audio that starts late changes nothing; R keeps it waiting; early accept still ends a take; and none
of it unless the card asks and this computer's sound goes to headphones the microphone cannot
hear.

The card's own audio is the gate's, started and ended by the test.
"""

from __future__ import annotations

from omnia.core.intelligence.providers.stt.upload import TakeUpload
from omnia.core.intelligence.speech.listening.pipelines import TranscriptionSpeed
from omnia.core.intelligence.speech.listening.turn import (
    NO_SPEECH,
    PAUSED,
    SILENCE,
    SPEECH_STARTED,
    TURN_ENDED,
)
from omnia.plugins.reviewing.voice_answer.config import VoiceAnswerSettings
from omnia.plugins.reviewing.voice_answer.feedback.verdict.judge import (
    INCORRECT,
    VerdictJudge,
)
from omnia.plugins.reviewing.voice_answer.listening.hands_free import (
    HandsFreeController,
)
from omnia.plugins.reviewing.voice_answer.matching.checker import AnswerChecker
from omnia.plugins.reviewing.voice_answer.panel.record_button import (
    ButtonState,
    RecordButton,
)
from omnia.plugins.reviewing.voice_answer.panel.view import (
    IDLE,
    LISTENING,
    RECORDING,
    WAITING,
)
from tests.core.intelligence.speech.listening.synthetic import MONO_16K, tone
from tests.plugins.reviewing.voice_answer.voice_fakes import (
    SETTLE_MS,
    FakeBridge,
    FakeCard,
    FakeGate,
    FakeListener,
    FakeRecorder,
    FakeSTT,
)

#: A word card: its answer is one word.
WORD = {"Front": "To leap on suddenly", "Back": "pounce"}
#: Hands-free, listening over the question's audio, one listen per silence.
OVER = {"mode": "auto", "question_overlap": True, "listen_again": False}


class _Button(RecordButton):
    def __init__(self) -> None:
        self.states: list[ButtonState] = []

    def draw(self, state=None) -> str:
        return ""

    def push(self, state) -> None:
        self.states.append(state)


class _Rig:
    """A hands-free controller on the word card, ``private`` what this computer's devices say
    (headphones that switch nothing), the speech model last timed at 0.1 s."""

    def __init__(self, *, private: bool = True, **values) -> None:
        settings = VoiceAnswerSettings(**{**OVER, **values})
        self.bridge = FakeBridge(FakeCard(fields=WORD))
        self.recorder = FakeRecorder()
        self.listener = FakeListener()
        self.stt = FakeSTT("pounce")
        self.gate = FakeGate()
        self.button = _Button()
        self.private = private
        self.reads = 0
        speed = TranscriptionSpeed(lambda: 0.0)
        speed.record(TranscriptionSpeed.model_of({}), 0.1)
        self.controller = HandsFreeController(
            settings,
            bridge=self.bridge,
            recorder=self.recorder,
            transcriber=lambda **_pin: self.stt,
            checker=AnswerChecker(settings, embedder=lambda: None, llm=lambda: None),
            button=self.button,
            listener=self.listener,
            gate=self.gate,
            private_output=self._private_output,
            speed=speed,
        )

    def _private_output(self) -> bool:
        self.reads += 1
        return self.private

    @property
    def phase(self) -> str:
        return self.controller.phase

    def show_question_over_its_audio(self) -> None:
        """The question shows, its own audio playing."""
        self.gate.audio_starts()
        self.controller.on_question(self.bridge.card)

    def say(self, words: str) -> None:
        """The learner speaks and pauses: the take ends and is transcribed."""
        self.stt.text = words
        self.listener.emit(SPEECH_STARTED, 300)
        self.listener.emit(TURN_ENDED, 2500, SILENCE)

    def settle(self) -> None:
        self.bridge.fire_timers(SETTLE_MS)
        self.bridge.timers = [t for t in self.bridge.timers if t[0] != SETTLE_MS]

    def waits(self) -> list[int]:
        """Every timer set so far, in milliseconds."""
        return [ms for ms, _cb in self.bridge.timers]

    @property
    def label(self) -> str:
        return self.button.states[-1].text

    def heard(self) -> str:
        result = self.controller.result_for(self.bridge.card)
        return result.transcript if result is not None else ""


class TestAnAnswerOverTheAudio:
    def test_it_listens_as_the_question_shows_and_never_stops_the_audio(self):
        rig = _Rig()

        rig.show_question_over_its_audio()

        assert (rig.phase, rig.listener.starts, rig.recorder.starts) == (
            LISTENING,
            1,
            1,
        )
        assert SETTLE_MS not in rig.waits() and not rig.gate.quiet
        assert rig.bridge.holds == [7]  # Auto Flip waits for the answer

    def test_right_it_shows_a_tick_and_turns_over_once_the_audio_ends(self):
        rig = _Rig()
        rig.show_question_over_its_audio()

        rig.say("pounce")

        assert rig.label == "✓ pounce"
        assert (rig.phase, rig.listener.starts) == (WAITING, 1)
        assert (rig.heard(), rig.bridge.answers_shown) == ("", 0)
        rig.gate.audio_ends()

        assert (rig.heard(), rig.bridge.answers_shown) == ("pounce", 1)
        assert SETTLE_MS not in rig.waits()  # no Start listening after: it turns over

    def test_wrong_it_shows_a_cross_and_is_graded_once_the_audio_ends(self):
        rig = _Rig()
        rig.show_question_over_its_audio()

        rig.say("bounce")

        assert rig.label == "✗ bounce" and rig.listener.starts == 1  # one take only
        rig.gate.audio_ends()
        assert (rig.heard(), rig.bridge.answers_shown) == ("bounce", 1)
        result = rig.controller.result_for(rig.bridge.card)
        assert VerdictJudge().judge(result) == INCORRECT

    def test_it_began_before_listening_would_have_no_latency(self):
        rig = _Rig()
        rig.show_question_over_its_audio()

        rig.say("pounce")
        rig.gate.audio_ends()

        assert rig.controller.result_for(rig.bridge.card).latency_s == 0.0

    def test_the_upload_is_told_where_speech_began(self, monkeypatch):
        told = []
        monkeypatch.setattr(
            TakeUpload, "speech_began", lambda _self, _audio, at: told.append(at)
        )
        rig = _Rig()
        rig.show_question_over_its_audio()

        rig.say("pounce")

        assert told == [0.3]

    def test_a_take_with_no_words_is_no_answer_and_it_listens_on(self):
        rig = _Rig()
        rig.show_question_over_its_audio()

        rig.say("")  # a noise the model heard no words in
        assert (rig.phase, rig.listener.starts) == (LISTENING, 2)
        rig.listener.emit(NO_SPEECH, 6000)  # a silence
        assert (rig.phase, rig.listener.starts) == (LISTENING, 3)
        rig.say("pounce")
        rig.gate.audio_ends()

        assert (rig.heard(), rig.bridge.answers_shown) == ("pounce", 1)

    def test_a_take_still_running_as_the_audio_ends_is_delivered_at_once(self):
        rig = _Rig()
        rig.show_question_over_its_audio()

        rig.listener.emit(SPEECH_STARTED, 300)
        rig.gate.audio_ends()
        assert rig.phase == RECORDING  # finished, not dropped
        rig.stt.text = "pounce"
        rig.listener.emit(TURN_ENDED, 2500, SILENCE)

        assert (rig.heard(), rig.bridge.answers_shown) == ("pounce", 1)

    def test_early_accept_ends_the_take_at_a_short_pause(self):
        rig = _Rig()
        rig.show_question_over_its_audio()

        rig.listener.emit(SPEECH_STARTED, 300)
        rig.listener.on_audio(tone(500, -20.0), MONO_16K)
        rig.listener.emit(PAUSED, 1100)

        assert rig.label == "✓ pounce" and rig.phase == WAITING
        rig.gate.audio_ends()
        assert (rig.heard(), rig.bridge.answers_shown) == ("pounce", 1)


class TestWhileItWaitsForTheAudio:
    def test_r_plays_the_audio_again_and_it_waits_for_that_too(self):
        rig = _Rig()
        rig.show_question_over_its_audio()
        rig.say("pounce")

        rig.gate.audio_starts()  # R

        assert rig.bridge.answers_shown == 0
        rig.gate.audio_ends()
        assert rig.bridge.answers_shown == 1

    def test_r_while_it_listens_keeps_the_listen(self):
        rig = _Rig()
        rig.show_question_over_its_audio()

        rig.gate.audio_starts()  # R

        assert (rig.phase, rig.listener.starts, rig.recorder.stops) == (LISTENING, 1, 0)

    def test_a_press_does_not_hurry_it(self):
        rig = _Rig()
        rig.show_question_over_its_audio()
        rig.say("pounce")

        rig.controller.toggle()

        assert (rig.phase, rig.listener.starts, rig.bridge.answers_shown) == (
            WAITING,
            1,
            0,
        )

    def test_showing_the_answer_by_hand_delivers_it_there(self):
        rig = _Rig()
        rig.show_question_over_its_audio()
        rig.say("pounce")

        rig.bridge.side_value = "answer"
        rig.controller.on_answer_shown()

        assert rig.heard() == "pounce"

    def test_esc_drops_it(self):
        rig = _Rig()
        rig.show_question_over_its_audio()
        rig.say("pounce")

        rig.controller.cancel()
        rig.gate.audio_ends()

        assert (rig.phase, rig.heard(), rig.bridge.answers_shown) == (IDLE, "", 0)


class TestNothingSaidOverTheAudio:
    def test_the_listen_goes_on_past_the_audio(self):
        rig = _Rig()
        rig.show_question_over_its_audio()

        rig.gate.audio_ends()

        # A word begun as the audio ends is not lost between two listens.
        assert (rig.phase, rig.listener.starts, rig.recorder.stops) == (LISTENING, 1, 0)
        rig.say("pounce")
        assert (rig.heard(), rig.bridge.answers_shown) == ("pounce", 1)

    def test_a_gap_between_two_clips_keeps_it_too(self):
        rig = _Rig()
        rig.show_question_over_its_audio()

        rig.gate.audio_ends()
        rig.gate.audio_starts()

        assert (rig.phase, rig.listener.starts) == (LISTENING, 1)

    def test_silence_is_counted_only_for_a_whole_listen_after_the_audio(self):
        rig = _Rig()
        rig.show_question_over_its_audio()
        rig.gate.audio_ends()

        rig.listener.emit(NO_SPEECH, 6000)
        assert (rig.phase, rig.listener.starts, rig.bridge.answers_shown) == (
            LISTENING,
            2,
            0,
        )
        rig.listener.emit(NO_SPEECH, 6000)

        assert (rig.listener.starts, rig.bridge.answers_shown) == (2, 1)


class TestTheLatency:
    """It runs from where listening would have started after the audio."""

    def _latency(self, rig: _Rig, at_ms: int) -> float:
        rig.stt.text = "pounce"
        rig.listener.emit(SPEECH_STARTED, at_ms)
        rig.listener.emit(TURN_ENDED, at_ms + 2000, SILENCE)
        return rig.controller.result_for(rig.bridge.card).latency_s

    def test_an_answer_after_the_audio_is_timed_from_its_end_plus_the_wait(self):
        rig = _Rig()
        rig.show_question_over_its_audio()
        rig.listener.heard_ms = 2000
        rig.gate.audio_ends()

        assert self._latency(rig, 2000 + SETTLE_MS + 700) == 0.7

    def test_one_begun_within_the_wait_has_none(self):
        rig = _Rig()
        rig.show_question_over_its_audio()
        rig.listener.heard_ms = 2000
        rig.gate.audio_ends()

        assert self._latency(rig, 2100) == 0.0

    def test_it_runs_on_across_the_listen_opened_once_more(self):
        rig = _Rig()
        rig.show_question_over_its_audio()
        rig.listener.heard_ms = 2000
        rig.gate.audio_ends()
        rig.listener.heard_ms = 6000
        rig.listener.emit(NO_SPEECH, 6000)

        # 6 s of the first listen, then 0.5 s of this one.
        assert self._latency(rig, 500) == (6000 + 500 - 2000 - SETTLE_MS) / 1000


class TestTheGate:
    def test_speakers_or_a_shared_headset_wait_for_the_audio(self):
        rig = _Rig(private=False)

        rig.show_question_over_its_audio()

        assert (rig.phase, rig.listener.starts) == (WAITING, 0)
        rig.gate.audio_ends()
        rig.settle()
        assert rig.phase == LISTENING

    def test_off_it_waits_and_never_reads_the_devices(self):
        rig = _Rig(question_overlap=False)

        rig.show_question_over_its_audio()

        assert (rig.phase, rig.listener.starts, rig.reads) == (WAITING, 0, 0)

    def test_off_r_drops_a_listen_as_today(self):
        rig = _Rig(question_overlap=False)
        rig.show_question_over_its_audio()
        rig.gate.audio_ends()
        rig.settle()

        rig.gate.audio_starts()  # R

        assert rig.phase == WAITING

    def test_manual_never_listens(self):
        rig = _Rig(mode="manual")

        rig.show_question_over_its_audio()

        assert (rig.phase, rig.listener.starts, rig.reads) == (IDLE, 0, 0)

    def test_audio_that_starts_late_does_not_delay_the_listen(self):
        rig = _Rig()

        rig.controller.on_question(rig.bridge.card)  # a template's audio is not on yet
        assert (rig.phase, rig.listener.starts) == (LISTENING, 1)
        rig.gate.audio_starts()

        assert (rig.phase, rig.listener.starts, rig.recorder.stops) == (LISTENING, 1, 0)
        rig.say("pounce")
        assert (rig.label, rig.bridge.answers_shown) == ("✓ pounce", 0)
        rig.gate.audio_ends()
        assert rig.bridge.answers_shown == 1

    def test_a_question_with_no_audio_listens_and_delivers_at_once(self):
        rig = _Rig()
        rig.controller.on_question(rig.bridge.card)

        rig.listener.emit(SPEECH_STARTED, SETTLE_MS + 400)
        rig.stt.text = "pounce"
        rig.listener.emit(TURN_ENDED, SETTLE_MS + 2000, SILENCE)

        assert (rig.heard(), rig.bridge.answers_shown) == ("pounce", 1)
        assert rig.controller.result_for(rig.bridge.card).latency_s == 0.4
