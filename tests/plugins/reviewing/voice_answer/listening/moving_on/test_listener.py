"""Moving on from the back by voice, headless: waiting for the back's audio, listening until
"done", the answer as Enter gives it, re-arming after a miss or a silence, the idle limit, the
Pronunciation check's pause, and every way out; and after the first answer's verdict, moving on
by itself when it was right, or saying the answer again until it is when it was wrong (TODO 48).

The recorder, the listener, the gate, the speech provider and the clock are faked; timers are
the bridge's, fired by hand.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from omnia.core.intelligence.providers.infer.hearing import ScoreSheet
from omnia.core.intelligence.providers.stt.upload import TakeUpload
from omnia.core.intelligence.speech.listening.pipelines import LISTEN_GRACE_MS
from omnia.core.intelligence.speech.listening.turn import (
    NO_SPEECH,
    SPEECH_STARTED,
    TURN_ENDED,
)
from omnia.core.language.notes.items import ItemReader, ItemSource
from omnia.plugins.reviewing.voice_answer.config import VoiceAnswerSettings
from omnia.plugins.reviewing.voice_answer.feedback.verdict import (
    CORRECT,
    INCORRECT,
    VerdictClips,
)
from omnia.plugins.reviewing.voice_answer.listening.answer_side.fields import (
    RULES_FOLDER,
)
from omnia.plugins.reviewing.voice_answer.listening.answer_side.setup import REARM_MS
from omnia.plugins.reviewing.voice_answer.listening.card_reader import CardReader
from omnia.plugins.reviewing.voice_answer.listening.moving_on import (
    MEDIA_GRACE_MS,
    BackListener,
)
from omnia.plugins.reviewing.voice_answer.listening.recognition import (
    HintAids,
)
from omnia.plugins.reviewing.voice_answer.listening.voice_result import VoiceResult
from omnia.plugins.reviewing.voice_answer.matching.checker import AnswerChecker
from omnia.plugins.reviewing.voice_answer.matching.reference import ModelAnswer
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
    FakeCard,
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


#: Where the fake verdict clips are (never read: the bridge only records what it plays).
_CLIPS = Path("clips")


class _Rig:
    """The back's listener over fakes, on the back of card 7, whose first spoken answer to
    "pounce" heard ``first`` (None: not answered by voice)."""

    def __init__(
        self, settings=ON, *, said="Done.", section=None, first=None, aids=None
    ) -> None:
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
            aids=aids,
        )
        checker = AnswerChecker(settings, embedder=lambda: None, llm=lambda: None)
        self.result = None if first is None else _first(checker, first)
        self.done = BackListener(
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
            checker=checker,
            result_for=lambda _card: self.result,
            clips=VerdictClips(_CLIPS, Path("cache")),
        )

    def show_answer(self) -> None:
        self.done.on_answer(self.bridge.card)

    def settle(self) -> None:
        self.bridge.fire_timers(SETTLE_MS)
        self.listener.ready()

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

    def clip_plays(self) -> None:
        """The clip just said starts and ends (Anki's player, through the gate)."""
        self.gate.audio_starts()
        self.gate.audio_ends()


def _first(checker: AnswerChecker, heard: str) -> VoiceResult:
    """The first spoken answer to "pounce", checked as the question's take checks it."""
    answer = ModelAnswer("pounce")
    report = checker.first(heard, answer, "en")
    return VoiceResult.taken(
        7, heard, None, report=report, answer=answer, language="en"
    )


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

    def test_a_note_type_switched_off_does_nothing_on_its_back(self):
        # Its settings would listen and move on; switched off, Voice Answer does not run there.
        section = scoped_section(
            note_type={"done_enabled": True, "move_on_when_right": True},
            switches={"": False},
        )
        rig = _Rig(ON, section=section, first="pounce")

        rig.show_answer()
        rig.bridge.fire_all_timers()

        assert (rig.done.action, rig.done.phase, rig.listener.starts) == (
            "wait",
            IDLE,
            0,
        )
        assert not rig.done.claims()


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
        # The button says so too: Listening → Recording → Transcribing, as on the question.
        assert rig.button.states[-1].phase == RECORDING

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


#: "Move on when it was right" on, "Say a word to move on" off.
RIGHT_MOVES_ON = VoiceAnswerSettings(move_on_when_right=True)
#: "Say it again when it was wrong" on, at most 3 tries (the default).
WRONG_AGAIN = VoiceAnswerSettings(say_again_when_wrong=True)
#: Saying it again, and a match moving on by itself.
AGAIN_THEN_ON = VoiceAnswerSettings(say_again_when_wrong=True, move_on_when_right=True)


#: Each verdict's clips, by file name.
_SAID = {v: [n for n, _w in words] for v, words in VerdictClips.WORDS.items()}


def _clip(name: str) -> str:
    return str(_CLIPS / name)


class TestMoveOnWhenItWasRight:
    def test_right_moves_on_once_the_verdict_and_the_audio_have_played(self):
        rig = _Rig(RIGHT_MOVES_ON, first="pounce")
        rig.gate.quiet = False  # the verdict and the card's audio play

        rig.show_answer()
        assert rig.done.phase == WAITING and rig.bridge.timers == []
        rig.gate.audio_ends()
        rig.bridge.fire_timers(MEDIA_GRACE_MS)

        assert rig.bridge.default_answers == 1
        assert rig.listener.starts == 0 and rig.done.phase == IDLE

    @pytest.mark.parametrize("done", [False, True])
    def test_it_waits_before_the_next_card_whether_or_not_a_word_moves_on(self, done):
        """ "Wait before the next card" is for every way of moving on, this one too."""
        rig = _Rig(
            RIGHT_MOVES_ON.copy(
                update={"done_next_after_seconds": 0.5, "done_enabled": done}
            ),
            first="pounce",
        )
        rig.show_answer()
        rig.gate.audio_ends()
        rig.bridge.fire_timers(MEDIA_GRACE_MS)
        assert rig.bridge.default_answers == 0

        rig.bridge.fire_timers(500)

        assert rig.bridge.default_answers == 1

    def test_the_wait_ends_with_its_card(self):
        rig = _Rig(
            RIGHT_MOVES_ON.copy(update={"done_next_after_seconds": 0.5}), first="pounce"
        )
        rig.show_answer()
        rig.gate.audio_ends()
        rig.bridge.fire_timers(MEDIA_GRACE_MS)

        rig.done.cancel()  # graded by a key meanwhile
        rig.bridge.fire_timers(500)

        assert rig.bridge.default_answers == 0

    def test_template_audio_starting_in_the_grace_is_waited_for(self):
        rig = _Rig(RIGHT_MOVES_ON, first="pounce")
        rig.show_answer()

        rig.gate.audio_starts()  # the template's own audio reports a moment later
        rig.bridge.fire_all_timers()
        assert rig.bridge.default_answers == 0

        rig.gate.audio_ends()
        rig.bridge.fire_all_timers()
        assert rig.bridge.default_answers == 1

    def test_done_is_not_listened_for_while_it_is_on(self):
        settings = VoiceAnswerSettings(move_on_when_right=True, done_enabled=True)
        rig = _Rig(settings, first="pounce")
        rig.gate.quiet = False

        rig.show_answer()
        rig.bridge.fire_all_timers()

        assert rig.listener.starts == 0 and rig.bridge.default_answers == 0

    def test_off_a_right_answer_listens_for_done_when_that_is_on(self):
        rig = _Rig(ON, first="pounce")
        rig.show_answer()
        rig.settle()

        rig.say("done")

        assert rig.bridge.default_answers == 1

    def test_off_with_done_off_the_card_just_waits(self):
        rig = _Rig(VoiceAnswerSettings(), first="pounce")

        rig.show_answer()
        rig.bridge.fire_all_timers()

        assert rig.done.phase == IDLE and rig.bridge.default_answers == 0
        assert not rig.done.claims()

    def test_a_wrong_answer_does_not_move_on(self):
        rig = _Rig(RIGHT_MOVES_ON, first="pounds")

        rig.show_answer()
        rig.bridge.fire_all_timers()

        assert rig.bridge.default_answers == 0 and rig.done.phase == IDLE

    def test_answered_first_by_a_key_or_auto_flip_it_stands_down(self):
        rig = _Rig(RIGHT_MOVES_ON, first="pounce")
        rig.gate.quiet = False
        rig.show_answer()

        rig.done.cancel()  # Auto Flip (or a key) answered first
        rig.gate.audio_ends()
        rig.bridge.fire_all_timers()

        assert rig.bridge.default_answers == 0


class TestSayItAgainWhenItWasWrong:
    def test_a_match_says_correct_then_moves_on(self):
        rig = _Rig(AGAIN_THEN_ON, first="pounds", said="pounce")
        rig.show_answer()
        rig.settle()
        assert rig.done.phase == LISTENING
        # An answer's own timings, each listen restarted after a silence.
        assert rig.listener.endpointing.max_speech_ms == 60_000

        rig.say()
        assert rig.bridge.played in ([_clip(n)] for n in _SAID[CORRECT])
        assert rig.bridge.default_answers == 0  # not before "Correct" has been said
        rig.clip_plays()
        rig.bridge.fire_timers(MEDIA_GRACE_MS)

        assert rig.bridge.default_answers == 1
        # Heard in the card's language, with the card's own hint.
        assert rig.stt.calls[0][1]["language"] == "en"

    def test_a_miss_says_not_quite_and_listens_again_after_the_clip(self):
        rig = _Rig(AGAIN_THEN_ON, first="pounds", said="bounce")
        rig.show_answer()
        rig.settle()

        rig.say()

        assert rig.bridge.played in ([_clip(n)] for n in _SAID[INCORRECT])
        assert rig.done.phase == WAITING
        assert rig.bridge.tooltips == ["Not quite — heard: “bounce”. Say it again."]
        assert rig.listener.starts == 1  # not while the clip plays
        rig.clip_plays()
        rig.settle()
        assert rig.done.phase == LISTENING and rig.listener.starts == 2

        rig.say("pounce")
        rig.clip_plays()
        rig.bridge.fire_timers(MEDIA_GRACE_MS)
        assert rig.bridge.default_answers == 1

    def test_after_the_last_try_the_card_just_waits(self):
        settings = VoiceAnswerSettings(say_again_when_wrong=True, say_again_tries=2)
        rig = _Rig(settings, first="pounds", said="bounce")
        rig.show_answer()
        rig.settle()

        rig.say()
        rig.clip_plays()
        rig.settle()
        rig.say()  # the second miss: the last try

        assert rig.done.phase == IDLE and rig.bridge.default_answers == 0
        assert rig.bridge.tooltips[-1] == (
            "Not quite — heard: “bounce”. The card waits for you."
        )
        rig.clip_plays()
        rig.bridge.fire_all_timers()
        assert rig.listener.starts == 2 and rig.done.phase == IDLE

        # A press says it again, its tries anew.
        assert rig.done.claims()
        rig.done.toggle()
        assert rig.done.phase == LISTENING

    def test_no_limit_keeps_listening(self):
        settings = VoiceAnswerSettings(say_again_when_wrong=True, say_again_tries=0)
        rig = _Rig(settings, first="pounds", said="bounce")
        rig.show_answer()
        rig.settle()

        for _ in range(12):
            rig.say()
            rig.clip_plays()
            rig.settle()

        assert rig.done.phase == LISTENING and rig.listener.starts == 13

    def test_nothing_said_goes_straight_to_the_word_that_moves_on(self):
        settings = VoiceAnswerSettings(say_again_when_wrong=True, done_enabled=True)
        rig = _Rig(settings, first="")
        rig.show_answer()
        rig.settle()

        assert rig.done.action == "done" and rig.done.phase == LISTENING
        rig.say("Done.")
        assert rig.bridge.default_answers == 1

    @pytest.mark.parametrize("move_on_when_right", [False, True])
    def test_a_match_moves_on_whatever_move_on_when_right_says(
        self, move_on_when_right
    ):
        settings = VoiceAnswerSettings(
            say_again_when_wrong=True, move_on_when_right=move_on_when_right
        )
        rig = _Rig(settings, first="pounds", said="pounce")
        rig.show_answer()
        rig.settle()

        rig.say()
        assert rig.bridge.played in ([_clip(n)] for n in _SAID[CORRECT])
        rig.clip_plays()
        rig.bridge.fire_timers(MEDIA_GRACE_MS)

        assert rig.bridge.default_answers == 1

    @pytest.mark.parametrize("move_on_when_right", [False, True])
    def test_said_right_it_stays_whatever_move_on_when_right_says(
        self, move_on_when_right
    ):
        settings = VoiceAnswerSettings(
            say_again_when_wrong=True,
            say_again_practise=True,
            say_again_tries=2,
            move_on_when_right=move_on_when_right,
            done_enabled=True,
        )
        rig = _Rig(settings, first="pounds", said="pounce")
        rig.show_answer()
        rig.settle()

        rig.say()
        assert rig.bridge.played in ([_clip(n)] for n in _SAID[CORRECT])
        rig.clip_plays()
        rig.settle()
        assert rig.bridge.default_answers == 0 and rig.done.phase == LISTENING
        assert rig.done.action == "done"  # said right once is enough: no more tries

        rig.say("Done.")
        assert rig.bridge.default_answers == 1

    def test_out_of_tries_falls_back_to_next(self):
        settings = VoiceAnswerSettings(
            say_again_when_wrong=True, say_again_tries=1, done_enabled=True
        )
        rig = _Rig(settings, first="pounds", said="bounce")
        rig.show_answer()
        rig.settle()

        rig.say()

        assert rig.bridge.tooltips[-1] == "Not quite — heard: “bounce”."
        rig.clip_plays()
        rig.settle()
        assert rig.done.phase == LISTENING
        rig.say("Done.")
        assert rig.bridge.default_answers == 0
        assert rig.bridge.tooltips[-1] == "Say “next” to go on — heard: “Done”"
        rig.say("Next.")
        assert rig.bridge.default_answers == 1

    def test_auto_flip_is_never_held_by_saying_it_again(self):
        settings = VoiceAnswerSettings(
            say_again_when_wrong=True, say_again_tries=1, done_enabled=True
        )
        rig = _Rig(settings, first="pounds", said="bounce")
        rig.show_answer()
        rig.settle()
        rig.say()

        assert rig.bridge.answer_holds == []

    def test_done_is_not_accepted_while_it_is_on(self):
        settings = VoiceAnswerSettings(say_again_when_wrong=True, done_enabled=True)
        rig = _Rig(settings, first="pounds", said="done")
        rig.show_answer()
        rig.settle()

        rig.say()

        assert rig.bridge.default_answers == 0
        assert rig.bridge.tooltips == ["Not quite — heard: “done”. Say it again."]

    def test_off_done_is_accepted_when_its_switch_is_on(self):
        rig = _Rig(ON, first="pounds")
        rig.show_answer()
        rig.settle()

        rig.say("done")

        assert rig.bridge.default_answers == 1 and rig.bridge.played == []

    def test_saying_nothing_is_no_try(self):
        settings = VoiceAnswerSettings(say_again_when_wrong=True, say_again_tries=1)
        rig = _Rig(settings, first="pounds")
        rig.show_answer()
        rig.settle()

        rig.silence(10)
        rig.stt.text = ""  # a take the speech model found no words in
        rig.say()

        assert rig.done.phase == LISTENING and rig.bridge.played == []

    def test_the_first_answer_is_never_replaced(self):
        rig = _Rig(WRONG_AGAIN, first="pounds", said="pounce")
        first = rig.result
        rig.show_answer()
        rig.settle()

        rig.say()

        assert rig.result is first and first.transcript == "pounds"


#: The note type's Synonyms and Antonyms move on (only a note type or card lists them).
_SOURCES = [{"field": "Synonyms"}, {"field": "Antonyms"}]


def _items_rig(*, first=None, said="Done.", aids=None, **values) -> _Rig:
    """A rig on a word card whose note type lists its Synonyms and Antonyms, "Say a word to
    move on" on, and ``values`` for every note type."""
    values = {"done_enabled": True, **values}
    rig = _Rig(
        VoiceAnswerSettings(**values),
        section=scoped_section(note_type={"done_items": _SOURCES}, **values),
        first=first,
        said=said,
        aids=aids,
    )
    rig.bridge.card = _word_card()
    return rig


def _word_card() -> FakeCard:
    return FakeCard(
        fields={
            "Word": "brave",
            "Synonyms": "courageous<br>fearless",
            "Antonyms": "cowardly<br>Fearless",
        }
    )


def _hiding_rig(first=None, **values) -> _Rig:
    """An items rig whose note type ticks "Hide"."""
    values = {"done_enabled": True, **values}
    rig = _Rig(
        VoiceAnswerSettings(**values),
        section=scoped_section(
            note_type={"done_items": _SOURCES, "done_hide_items": True}, **values
        ),
        first=first,
    )
    rig.bridge.card = _word_card()
    return rig


def _folds(rig: _Rig) -> list[str]:
    """What the bridge was told of the items' blocks, in order: fold or unfold."""
    return [
        "fold" if "omnia-folded-css" in js else "unfold"
        for js in rig.bridge.evals
        if "omnia-folded" in js
    ]


class TestHidingTheItems:
    """ "Hide": the items' blocks fold (their "Show <field>" buttons drawn)
    in the same step as the items step opens its listening, never at the flip, and show again
    once it is over."""

    def test_not_at_the_flip_but_with_the_listening_for_an_item(self):
        rig = _hiding_rig()
        rig.gate.quiet = False  # the back plays its audio
        rig.show_answer()
        rig.gate.audio_ends()
        assert rig.done.phase == WAITING and _folds(rig) == []  # no button yet

        rig.settle()  # the one step that opens the listening

        assert rig.done.phase == LISTENING and rig.listener.starts == 1
        assert _folds(rig) == ["fold"]

    def test_each_listen_of_the_step_folds_again_and_nothing_else_does(self):
        rig = _hiding_rig()
        rig.show_answer()
        rig.settle()

        rig.say("timid")  # a miss: it listens again

        assert rig.listener.starts == 2 and _folds(rig) == ["fold", "fold"]

    def test_never_while_saying_it_again(self):
        rig = _hiding_rig(first="pounds", say_again_when_wrong=True, say_again_tries=2)
        rig.show_answer()
        rig.settle()
        assert rig.done.action == "say_again" and rig.done.phase == LISTENING

        rig.say("bounce")  # "Not quite", and again
        rig.clip_plays()
        rig.settle()
        assert rig.done.phase == LISTENING and _folds(rig) == []
        rig.say("bounce")  # the last try: "Not quite", then the items are asked for
        assert rig.done.action == "done" and _folds(rig) == []  # while that clip plays
        rig.clip_plays()
        rig.settle()

        assert rig.done.phase == LISTENING and _folds(rig) == ["fold"]

    def test_in_manual_on_the_press(self):
        rig = _hiding_rig(done_mode="manual")
        rig.show_answer()
        rig.bridge.fire_all_timers()
        assert _folds(rig) == []

        rig.done.toggle()

        assert rig.done.phase == LISTENING and _folds(rig) == ["fold"]

    def test_they_show_by_themselves_and_stay_shown_at_the_next_listen(self):
        rig = _hiding_rig()
        rig.show_answer()
        rig.settle()

        rig.bridge.fire_timers(3000)
        rig.say("timid")  # a miss: it listens again

        assert rig.done.phase == LISTENING and rig.listener.starts == 2
        assert _folds(rig) == ["fold", "unfold"]

    def test_a_back_shown_again_folds_afresh(self):
        rig = _hiding_rig()
        rig.show_answer()
        rig.settle()
        rig.bridge.fire_timers(3000)

        rig.show_answer()
        rig.settle()

        assert _folds(rig) == ["fold", "unfold", "fold"]

    def test_a_right_item_shows_them_again(self):
        rig = _hiding_rig()
        rig.show_answer()
        rig.settle()

        rig.say("cowardly")

        assert _folds(rig) == ["fold", "unfold"] and rig.bridge.default_answers == 1

    def test_the_answer_given_after_the_tries_shows_them_again(self):
        rig = _hiding_rig(done_tries=1)
        rig.show_answer()
        rig.settle()

        rig.say("timid")

        assert _folds(rig) == ["fold", "unfold"]

    def test_leaving_the_card_shows_them_again(self):
        rig = _hiding_rig()
        rig.show_answer()
        rig.settle()

        rig.done.cancel()

        assert _folds(rig) == ["fold", "unfold"]

    def test_leaving_before_the_items_step_has_nothing_to_show(self):
        rig = _hiding_rig()
        rig.gate.quiet = False
        rig.show_answer()

        rig.done.cancel()

        assert _folds(rig) == []

    def test_off_by_default_nothing_folds(self):
        rig = _items_rig()
        rig.show_answer()
        rig.settle()
        rig.say("cowardly")
        rig.done.cancel()

        assert _folds(rig) == []


class TestItems:
    def test_an_item_said_answers_the_card(self):
        rig = _items_rig()
        rig.show_answer()
        rig.settle()

        rig.say("cowardly")

        assert rig.bridge.default_answers == 1

    @pytest.mark.parametrize("stem", [True, False])
    def test_another_form_of_an_item_counts_whatever_the_cards_stem_says(self, stem):
        rig = _items_rig(stem=stem)
        rig.bridge.card = FakeCard(fields={"Word": "upset", "Synonyms": "disturb"})
        rig.show_answer()
        rig.settle()

        rig.say("Disturbed.")

        assert rig.bridge.default_answers == 1

    @pytest.mark.parametrize("stem", [True, False])
    def test_with_word_forms_off_only_the_item_itself_counts(self, stem):
        rig = _items_rig(stem=stem, done_word_forms=False, match_strategy="exact")
        rig.bridge.card = FakeCard(fields={"Word": "upset", "Synonyms": "disturb"})
        rig.show_answer()
        rig.settle()

        rig.say("Disturbed.")
        assert rig.bridge.default_answers == 0

    def test_the_acoustic_check_corrects_a_take_to_its_closest_item(self):
        scored = []

        def score(audio, candidates, language):
            scored.append(list(candidates))
            fits = {"Fearful.": -1.0, "Fearless.": -1.05}
            return [fits.get(candidate, -9.0) for candidate in candidates]

        rig = _items_rig(aids=HintAids(scorer=score), hint_strength="acoustic")
        rig.show_answer()
        rig.settle()

        rig.say("Fearful.")

        assert rig.bridge.default_answers == 1
        assert scored == [["Fearful.", "Fearless."]]

    def test_word_list_checks_a_take_against_its_closest_item_too(self):
        def score(audio, candidates, language):
            fits = {"Fearful.": -1.0, "Fearless.": -1.05}
            return [fits.get(candidate, -9.0) for candidate in candidates]

        rig = _items_rig(aids=HintAids(scorer=score), hint_strength="word_list")
        rig.show_answer()
        rig.settle()

        rig.say("Fearful.")

        assert rig.bridge.default_answers == 1

    def test_word_list_moves_nothing_on_over_a_take_nobody_spoke_in(self):
        def silent(audio, candidates, language):
            count = len(candidates)
            return ScoreSheet((-1.0,) * count, (("k",),) * count, (), "espeak-ipa")

        rig = _items_rig(
            aids=HintAids(sheet=silent),
            hint_strength="word_list",
            scoring_method="sounds",
        )
        rig.show_answer()
        rig.settle()

        rig.say("Cowardly.")
        rig.say("Done.")

        assert rig.bridge.default_answers == 0

    def test_without_the_acoustic_check_a_take_off_an_item_is_no_item(self):
        rig = _items_rig()
        rig.show_answer()
        rig.settle()

        rig.say("Fearful.")

        assert rig.bridge.default_answers == 0
        assert rig.bridge.tooltips[-1] == "Not one of them — heard: “Fearful”"

    def test_done_still_moves_on_and_another_word_is_said_back(self):
        rig = _items_rig()
        rig.show_answer()
        rig.settle()

        rig.say("timid")
        assert rig.bridge.default_answers == 0
        assert rig.bridge.tooltips[-1] == "Not one of them — heard: “timid”"
        rig.say("Done.")
        assert rig.bridge.default_answers == 1

    def test_the_prompt_names_the_items_once(self):
        rig = _items_rig()
        rig.show_answer()
        rig.settle()

        # "Fearless" repeats "fearless" (case-folded): it is named once.
        assert rig.button.states[-1].title.startswith(
            "Say one of: courageous, fearless, cowardly, or “done”"
        )

    def test_it_asks_only_once_a_word_would_be_heard(self):
        rig = _items_rig()
        rig.show_answer()
        rig.bridge.fire_timers(SETTLE_MS)
        assert rig.listener.listening
        assert not any(state.phase == LISTENING for state in rig.button.states)

        rig.listener.ready()

        assert rig.button.states[-1].phase == LISTENING
        assert rig.button.states[-1].text == "Say an item…"

    @pytest.mark.parametrize("said", ["pounce", "bounce"])
    def test_the_items_come_only_once_saying_it_again_is_over(self, said):
        rig = _items_rig(
            first="pounds",
            said=said,
            say_again_when_wrong=True,
            say_again_practise=True,
            say_again_tries=1,
        )
        rig.show_answer()
        rig.settle()
        listening = rig.button.states[-1]
        assert (listening.text, listening.title) == ("Say it again…", "Try 1 of 1")

        rig.say()
        rig.clip_plays()
        assert not any(s.text == "Say an item…" for s in rig.button.states)
        assert not any("courageous" in tip for tip in rig.bridge.tooltips)
        rig.settle()

        listening = rig.button.states[-1]
        assert listening.text == "Say an item…"
        assert listening.title.startswith("Say one of: courageous")
        rig.say("courageous")
        assert rig.bridge.default_answers == 1

    def test_out_of_tries_keeps_the_items_and_listens_for_next(self):
        rig = _items_rig(
            first="pounds",
            said="bounce",
            say_again_when_wrong=True,
            say_again_tries=1,
            done_word_too=False,
        )
        rig.show_answer()
        rig.settle()

        rig.say()
        rig.clip_plays()
        rig.settle()
        assert rig.done.phase == LISTENING
        rig.say("Done.")
        assert rig.bridge.default_answers == 0
        rig.say("courageous")
        assert rig.bridge.default_answers == 1

    def test_next_moves_on_once_the_tries_ran_out(self):
        rig = _items_rig(
            first="pounds", said="bounce", say_again_when_wrong=True, say_again_tries=1
        )
        rig.show_answer()
        rig.settle()

        rig.say()
        rig.clip_plays()
        rig.settle()
        rig.say("Next.")

        assert rig.bridge.default_answers == 1

    def test_a_note_that_cannot_be_read_listens_for_done_only(self, monkeypatch):
        rig = _items_rig()

        def broken(card):
            raise KeyError("note gone")

        monkeypatch.setattr(rig.bridge, "note_fields", broken)
        rig.show_answer()
        rig.settle()

        rig.say("cowardly")
        assert rig.bridge.default_answers == 0
        assert rig.bridge.tooltips[-1] == "Say “done” to go on — heard: “cowardly”"
        rig.say("done")
        assert rig.bridge.default_answers == 1

    def test_a_card_with_blank_fields_listens_for_done_only(self):
        rig = _items_rig()
        rig.bridge.card = FakeCard()  # no Synonyms or Antonyms
        rig.show_answer()
        rig.settle()

        rig.say("cowardly")  # another note's item
        assert rig.bridge.default_answers == 0
        rig.say("done")

        assert rig.bridge.default_answers == 1

    def test_the_plugins_folder_is_read_without_writing(self, tmp_path):
        reader = ItemReader.in_folder(tmp_path, RULES_FOLDER)
        source = ItemSource.of(_SOURCES[0])

        items = source.read(reader, dict(_word_card().note().items()))

        assert [item.answer for item in items] == ["courageous", "fearless"]
        assert not (tmp_path / "voice_answer").exists()


class TestTheItemsLanguage:
    """A word card answered in Vietnamese lists English synonyms: they are heard as English."""

    def test_english_items_on_a_vietnamese_card_are_heard_in_english(self):
        rig = _items_rig(language="vi")
        rig.show_answer()
        rig.settle()

        rig.say("courageous")

        assert rig.bridge.default_answers == 1
        assert rig.stt.calls[0][1]["language"] == "en"

    def test_done_still_moves_on_there(self):
        rig = _items_rig(language="vi")
        rig.show_answer()
        rig.settle()

        rig.say("Done.")

        assert rig.bridge.default_answers == 1

    def test_vietnamese_items_beside_done_let_the_provider_detect(self):
        rig = _items_rig(language="en")
        rig.bridge.card = FakeCard(
            fields={"Synonyms": "dũng cảm<br>gan dạ", "Antonyms": "nhút nhát"}
        )
        rig.show_answer()
        rig.settle()

        rig.say("gan dạ")

        assert rig.bridge.default_answers == 1
        assert rig.stt.calls[0][1]["language"] == ""

    def test_vietnamese_items_alone_are_heard_in_vietnamese(self):
        rig = _items_rig(language="en", done_word_too=False)
        rig.bridge.card = FakeCard(fields={"Synonyms": "dũng cảm<br>gan dạ"})
        rig.show_answer()
        rig.settle()

        rig.say("dũng cảm")

        assert rig.bridge.default_answers == 1
        assert rig.stt.calls[0][1]["language"] == "vi"


def test_the_upload_is_told_where_speech_began(monkeypatch):
    """The wait before a word said on the back is not sent to the speech model."""
    told = []
    monkeypatch.setattr(
        TakeUpload, "speech_began", lambda _self, _audio, at: told.append(at)
    )
    rig = _Rig()
    rig.show_answer()
    rig.settle()

    rig.say("done")

    assert told == [0.3]
