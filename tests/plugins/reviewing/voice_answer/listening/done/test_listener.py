"""Saying "done" on the back, headless: waiting for the back's audio, listening until "done",
the answer as Enter gives it, re-arming after a miss or a silence, the idle limit, the
Pronunciation check's pause, and every way out.

The recorder, the listener, the gate, the speech provider and the clock are faked; timers are
the bridge's, fired by hand.
"""

from __future__ import annotations

from omnia.core.intelligence.speech.listening.pipelines import LISTEN_GRACE_MS
from omnia.core.intelligence.speech.listening.turn import (
    NO_SPEECH,
    SPEECH_STARTED,
    TURN_ENDED,
)
from omnia.plugins.reviewing.voice_answer.config import VoiceAnswerSettings
from omnia.plugins.reviewing.voice_answer.listening.card_reader import CardReader
from omnia.plugins.reviewing.voice_answer.listening.done.listener import DoneListener
from omnia.plugins.reviewing.voice_answer.listening.done.setup import REARM_MS
from omnia.plugins.reviewing.voice_answer.panel.record_button import RecordButton
from omnia.plugins.reviewing.voice_answer.panel.view import (
    ERROR,
    IDLE,
    LISTENING,
    RECORDING,
    WAITING,
)
from tests.plugins.reviewing.voice_answer.voice_fakes import (
    FakeBridge,
    FakeGate,
    FakeListener,
    FakeRecorder,
    FakeSTT,
    scoped,
    scoped_section,
)

ON = VoiceAnswerSettings(done_enabled=True)
MANUAL = VoiceAnswerSettings(done_enabled=True, done_mode="manual")
#: "Start listening after" on the answer side, as the default settings set it.
SETTLE_MS = round(ON.done_listen_after_seconds * 1000)
#: Five minutes, the default idle limit, in seconds.
IDLE_S = 5 * 60


class _Button(RecordButton):
    def __init__(self) -> None:
        self.states: list = []

    def draw(self, state=None) -> str:
        return ""

    def push(self, state) -> None:
        self.states.append(state)


class _Clock:
    def __init__(self) -> None:
        self.now = 1000.0

    def __call__(self) -> float:
        return self.now


class _Rig:
    """A "done" listener over fakes, on the back of card 7."""

    def __init__(self, settings=ON, *, said="Done.", section=None) -> None:
        self.bridge = FakeBridge(side="answer")
        self.recorder = FakeRecorder()
        self.listener = FakeListener()
        self.gate = FakeGate()
        self.stt = FakeSTT(said)
        self.clock = _Clock()
        self.button = _Button()
        self.busy = False
        #: The speech model each take was pinned to (``{}``: Voice Answer's own).
        self.pins: list[dict] = []
        reader = CardReader(
            settings,
            self.bridge,
            scoped(section) if section is not None else None,
        )
        self.done = DoneListener(
            settings,
            bridge=self.bridge,
            card=reader,
            recorder=self.recorder,
            listener=self.listener,
            gate=self.gate,
            transcriber=lambda **pin: self.pins.append(pin) or self.stt,
            button=self.button,
            busy=lambda: self.busy,
            clock=self.clock,
        )

    def show_answer(self) -> None:
        self.done.on_answer(self.bridge.card)

    def settle(self) -> None:
        self.bridge.fire_timers(SETTLE_MS)

    def say(self, words: str = "") -> None:
        """The learner speaks and pauses: the take ends and is checked."""
        if words:
            self.stt.text = words
        self.listener.emit(SPEECH_STARTED, 300)
        self.listener.emit(TURN_ENDED, 900)

    def silence(self, seconds: float) -> None:
        """A listen's window passes with nothing said."""
        self.clock.now += seconds
        self.listener.emit(NO_SPEECH, REARM_MS)


class TestDisabled:
    def test_off_nothing_is_listened_for(self):
        rig = _Rig(VoiceAnswerSettings())

        rig.show_answer()
        rig.bridge.fire_all_timers()

        assert (rig.done.phase, rig.listener.starts, rig.recorder.starts) == (
            IDLE,
            0,
            0,
        )
        assert not rig.done.claims()

    def test_off_for_this_note_type_only(self):
        rig = _Rig(ON, section=scoped_section(note_type={"done_enabled": False}))

        rig.show_answer()

        assert rig.done.phase == IDLE and not rig.done.claims()


class TestAuto:
    def test_it_waits_for_all_the_backs_audio_then_listens(self):
        rig = _Rig()
        rig.gate.quiet = False  # the back is playing its audio

        rig.show_answer()
        assert rig.done.phase == WAITING and rig.bridge.timers == []

        rig.gate.audio_ends()
        rig.settle()

        assert rig.done.phase == LISTENING and rig.listener.starts == 1
        # A take is 3 s at most, whatever the question's own settings say.
        assert rig.listener.endpointing.max_speech_ms == 3000

    def test_audio_starting_again_drops_the_take_until_it_ends(self):
        rig = _Rig()
        rig.show_answer()
        rig.settle()
        rig.listener.emit(SPEECH_STARTED, 300)  # "done" said over the audio...

        rig.gate.audio_starts()

        assert rig.done.phase == WAITING
        assert (rig.listener.listening, rig.recorder.recording) == (False, False)
        rig.gate.audio_ends()
        rig.settle()
        assert rig.done.phase == LISTENING and rig.stt.calls == []

    def test_done_answers_as_enter_does(self):
        rig = _Rig(said="Okay, done.")
        rig.show_answer()
        rig.settle()

        rig.say()

        assert rig.bridge.default_answers == 1
        assert rig.done.phase == IDLE and rig.bridge.tooltips == []
        # Heard in English, whatever the card's language.
        assert rig.stt.calls[0][1]["language"] == "en"

    def test_the_hint_follows_hint_strength(self):
        biased = _Rig()
        plain = _Rig(VoiceAnswerSettings(done_enabled=True, hint_strength="off"))
        for rig in (biased, plain):
            rig.show_answer()
            rig.settle()
            rig.say()

        assert biased.stt.prompts and "done" in biased.stt.prompts[0]
        assert plain.stt.prompts == []

    def test_the_questions_take_keeps_the_microphone_until_it_is_idle(self):
        rig = _Rig()
        rig.busy = True
        rig.show_answer()

        rig.settle()
        assert rig.listener.starts == 0 and rig.done.phase == WAITING

        rig.busy = False
        rig.settle()
        assert rig.listener.starts == 1


class TestItKeepsListeningUntilDone:
    def test_every_miss_says_what_was_heard_and_listens_again_at_once(self):
        rig = _Rig(said="down")
        rig.show_answer()
        rig.settle()

        for _ in range(6):
            rig.say()

        assert rig.bridge.default_answers == 0
        assert rig.listener.starts == 7 and rig.done.phase == LISTENING
        assert rig.bridge.tooltips[0] == "Say “done” to go on — heard: “down”"
        assert len(rig.bridge.tooltips) == 6
        # Each take is transcribed on its own.
        assert len(rig.stt.calls) == 6

        rig.say("done")
        assert rig.bridge.default_answers == 1

    def test_nothing_said_in_time_quietly_listens_again(self):
        rig = _Rig()
        rig.show_answer()
        rig.settle()

        rig.silence(10)
        rig.silence(10)

        assert rig.done.phase == LISTENING and rig.listener.starts == 3
        assert rig.bridge.tooltips == [] and rig.stt.calls == []
        assert not rig.recorder.held  # each silent take was dropped, never transcribed

    def test_the_clock_decides_a_listen_the_detector_never_did(self):
        rig = _Rig()
        rig.show_answer()
        rig.settle()

        rig.bridge.fire_timers(REARM_MS + LISTEN_GRACE_MS)

        assert rig.done.phase == LISTENING and rig.listener.starts == 2

    def test_an_empty_take_listens_again_without_a_tooltip(self):
        rig = _Rig(said="")
        rig.show_answer()
        rig.settle()

        rig.say()

        assert rig.bridge.tooltips == [] and rig.listener.starts == 2


class TestManual:
    def test_nothing_until_the_first_press_then_until_done(self):
        rig = _Rig(MANUAL, said="dawn")
        rig.show_answer()
        rig.bridge.fire_all_timers()
        assert rig.done.phase == IDLE and rig.listener.starts == 0
        assert rig.done.claims()

        rig.done.toggle()
        assert rig.done.phase == LISTENING

        rig.say()  # a miss: it listens again by itself, no press needed
        assert rig.done.phase == LISTENING and rig.listener.starts == 2

        rig.say("done")
        assert rig.bridge.default_answers == 1

    def test_a_press_while_it_listens_checks_now(self):
        rig = _Rig(MANUAL)
        rig.show_answer()
        rig.done.toggle()
        rig.listener.emit(SPEECH_STARTED, 300)
        assert rig.done.phase == RECORDING

        rig.done.toggle()

        assert rig.bridge.default_answers == 1

    def test_on_the_question_it_is_not_a_done(self):
        rig = _Rig(MANUAL)
        rig.bridge.side_value = "question"

        assert not rig.done.claims()


class TestTheIdleLimit:
    def test_no_speech_for_five_minutes_pauses_until_a_press(self):
        rig = _Rig()
        rig.show_answer()
        rig.settle()

        rig.silence(IDLE_S - 1)
        assert rig.done.phase == LISTENING
        rig.silence(1)

        assert rig.done.phase == IDLE and not rig.listener.listening
        assert rig.bridge.tooltips == ["Listening paused: press 🎤 to listen again"]
        assert rig.button.states[-1].title == rig.bridge.tooltips[0]
        rig.bridge.fire_all_timers()
        assert rig.done.phase == IDLE

        rig.done.toggle()
        assert rig.done.phase == LISTENING

    def test_speech_starts_the_idle_wait_again(self):
        rig = _Rig(said="down")
        rig.show_answer()
        rig.settle()
        rig.silence(IDLE_S - 10)

        rig.say()  # speech: a miss, but not idle
        rig.silence(IDLE_S - 10)

        assert rig.done.phase == LISTENING

    def test_its_own_limit_per_note_type(self):
        rig = _Rig(
            ON,
            section=scoped_section(
                note_type={"done_idle_minutes": 1}, done_enabled=True
            ),
        )
        rig.show_answer()
        rig.settle()

        rig.silence(60)

        assert rig.done.phase == IDLE


class TestThePronunciationCheck:
    def test_open_pauses_listening_and_closing_resumes_it(self):
        rig = _Rig()
        rig.show_answer()
        rig.settle()
        assert rig.done.phase == LISTENING

        rig.done.pause()
        assert rig.done.phase == IDLE and not rig.listener.listening
        rig.bridge.fire_all_timers()
        assert rig.listener.starts == 1 and not rig.done.claims()

        rig.done.resume()
        assert rig.done.phase == WAITING
        rig.settle()

        assert rig.done.phase == LISTENING and rig.listener.starts == 2
        rig.say()
        assert rig.bridge.default_answers == 1

    def test_manual_resumes_only_once_it_was_pressed(self):
        rig = _Rig(MANUAL)
        rig.show_answer()
        rig.done.pause()

        rig.done.resume()

        assert rig.done.phase == IDLE

    def test_a_back_shown_while_it_is_open_waits_for_it_to_close(self):
        rig = _Rig()
        rig.done.pause()

        rig.show_answer()
        assert rig.done.phase == IDLE

        rig.done.resume()
        assert rig.done.phase == WAITING


class TestEveryWayOut:
    def test_cancel_drops_the_take_and_its_late_result(self):
        rig = _Rig()
        rig.show_answer()
        rig.settle()
        rig.bridge.defer = True
        rig.say()

        rig.done.cancel()  # a key press, Auto Flip, or the next card
        rig.bridge.run_deferred()

        assert rig.bridge.default_answers == 0 and rig.done.phase == IDLE
        assert rig.listener.starts == 1  # it does not listen again

    def test_cancel_while_listening_closes_the_microphone(self):
        rig = _Rig()
        rig.show_answer()
        rig.settle()

        rig.done.cancel()

        assert not rig.listener.listening and not rig.recorder.recording
        rig.done.resume()
        assert rig.done.phase == IDLE

    def test_a_take_ending_on_another_side_answers_nothing(self):
        rig = _Rig()
        rig.show_answer()
        rig.settle()
        rig.bridge.defer = True
        rig.say()

        rig.bridge.side_value = "question"  # Auto Flip answered; the next card is shown
        rig.bridge.run_deferred()

        assert rig.bridge.default_answers == 0

    def test_a_failure_stops_with_a_message_never_a_loop(self):
        rig = _Rig()
        rig.stt.error = RuntimeError("offline")
        rig.show_answer()
        rig.settle()

        rig.say()

        assert rig.done.phase == IDLE and rig.listener.starts == 1
        assert rig.button.states[-1].phase == ERROR
        assert "offline" in rig.bridge.tooltips[-1]


class TestTheCardsOwnSpeechModel:
    def test_done_is_heard_by_the_card_s_own_speech_model(self):
        """The model the question's take was heard with: no swap on the back (ADR-115)."""
        rig = _Rig(
            MANUAL,
            section=scoped_section(
                {
                    "done_enabled": True,
                    "done_mode": "manual",
                    "own_speech_provider": "custom:home",
                    "own_speech_model": "tiny",
                    "own_speech_mode": "cpu",
                }
            ),
        )
        rig.show_answer()
        rig.done.toggle()
        rig.say("done")
        assert rig.pins == [{"provider": "custom:home", "model": "tiny", "mode": "cpu"}]
