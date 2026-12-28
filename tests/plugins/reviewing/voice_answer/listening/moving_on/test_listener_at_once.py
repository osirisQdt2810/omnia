"""Speaking as soon as ✓ or ✗ shows (ADR-156), headless: after a try the microphone opens with the
mark while Omnia still tells the result and reads the word back; the learner's confirmed speech
stops that, a noise does not, and nothing of Omnia's ending drops a take. Only the card's own audio
shuts the microphone, however it plays. On speakers, or with the setting off, every listen waits.

The audio gate is the real one, over a player that behaves as Anki's does (:class:`_Player`): it
queues, tells when a clip starts and ends, and a stopped clip is reported ended only later.
"""

from __future__ import annotations

import types
from pathlib import Path
from typing import Any, Optional

import pytest

from omnia.core.intelligence.speech.listening.turn import (
    LOUD_AT_TIMEOUT,
    NO_SPEECH,
    SPEECH_STARTED,
    TURN_ENDED,
)
from omnia.plugins.reviewing.voice_answer.config import VoiceAnswerSettings
from omnia.plugins.reviewing.voice_answer.feedback.verdict import (
    CORRECT,
    INCORRECT,
    VerdictClips,
)
from omnia.plugins.reviewing.voice_answer.listening.audio_gate import (
    QuestionAudioGate,
)
from omnia.plugins.reviewing.voice_answer.listening.card_reader import CardReader
from omnia.plugins.reviewing.voice_answer.listening.moving_on import (
    STOP_WATCHDOG_MS,
    BackListener,
)
from omnia.plugins.reviewing.voice_answer.listening.moving_on.listener import TYPING
from omnia.plugins.reviewing.voice_answer.listening.voice_result import VoiceResult
from omnia.plugins.reviewing.voice_answer.matching.checker import AnswerChecker
from omnia.plugins.reviewing.voice_answer.matching.reference import ModelAnswer
from omnia.plugins.reviewing.voice_answer.panel.record_button import (
    ButtonState,
    RecordButton,
)
from omnia.plugins.reviewing.voice_answer.panel.view import (
    IDLE,
    LISTENING,
    RECORDING,
    TRANSCRIBING,
    WAITING,
)
from tests.plugins.reviewing.voice_answer.voice_fakes import (
    FakeBridge,
    FakeCard,
    FakeListener,
    FakeRecorder,
    FakeSTT,
    scoped,
    scoped_section,
)

_VOICES = {n: v for v, words in VerdictClips.WORDS.items() for n, _w in words}
_TONES = {n: f"{v} tone" for v, n in VerdictClips.TONES.items()}
RIGHT, WRONG = f"{CORRECT} tone", f"{INCORRECT} tone"
#: Round 1 (Synonyms) and round 2 (Antonyms), each result told by a tone and the word read back.
_ROUNDS = {
    "done_enabled": True,
    "done2_enabled": True,
    "done_aloud": True,
    "done_aloud_result": True,
    "retry_told_by": "tone",
}
#: Saying the answer again, then round 1.
_AGAIN = {**_ROUNDS, "say_again_when_wrong": True, "say_again_practise": True}
_WORD = "_omnia_tts_disturb.mp3"


class _Player:
    """Anki's ``av_player``, as far as the gate sees it: one clip at a time off a queue."""

    def __init__(self) -> None:
        self.queue: list[Any] = []
        self.current: Any = None
        self.started: Any = None
        self.ended: Any = None

    def play(self, names: list[str]) -> None:
        """Clear the queue, stop what plays, then play ``names`` in turn (``play_tags``)."""
        self.queue = [types.SimpleNamespace(filename=name) for name in names]
        self._next()

    def stop(self) -> None:
        """``stop_and_clear_queue``: the stopped clip is reported ended later (:meth:`end`)."""
        self.queue = []

    def end(self) -> None:
        """The clip now playing has ended (or its stop is reported)."""
        if self.current is not None:
            self.ended()
            self.current = None
            self._next()

    def _next(self) -> None:
        if self.current is None and self.queue:
            self.current = self.queue.pop(0)
            self.started(self.current)


class _Bridge(FakeBridge):
    def __init__(self, player: _Player) -> None:
        super().__init__(side="answer")
        self._player = player

    def play_file(self, path: str) -> None:
        super().play_file(path)
        self._player.play([path])

    def stop_audio(self) -> None:
        super().stop_audio()
        self._player.stop()


class _Button(RecordButton):
    def __init__(self) -> None:
        self.states: list[ButtonState] = []

    def draw(self, state=None) -> str:
        return ""

    def push(self, state) -> None:
        self.states.append(state)


class _Aloud:
    """The prompt and the items' sounds, each ready at once unless ``defer`` keeps it."""

    def __init__(self) -> None:
        self.asked: list[str] = []
        self.defer = False
        self.held: list[tuple[Any, Path]] = []

    def prompt(self, words: str, then, own=None) -> None:
        self.asked.append(words)
        self._answer(then, Path("prompt.mp3"))

    def item(self, item: str, language: str, make: bool, then, own=None) -> None:
        self._answer(then, Path(f"_omnia_tts_{item}.mp3"))

    def _answer(self, then, clip: Path) -> None:
        if self.defer:
            self.held.append((then, clip))
        else:
            then(clip)

    def deliver(self) -> None:
        held, self.held = self.held, []
        for then, clip in held:
            then(clip)


class _Rig:
    """The back of a card "perturb" (Synonyms: disturb, unsettle; Antonyms: calm, soothe),
    whose first spoken answer heard ``first`` (right by default: straight to round 1).
    """

    def __init__(
        self, *, first: str = "perturb", headphones: bool = True, **values: Any
    ) -> None:
        settings = VoiceAnswerSettings(**values)
        self.player = _Player()
        self.gate = QuestionAudioGate(still_playing=lambda: bool(self.player.queue))
        self.bridge = _Bridge(self.player)
        self.bridge.card = FakeCard(
            fields={
                "Word": "perturb",
                "Synonyms": "disturb<br>unsettle",
                "Antonyms": "calm<br>soothe",
            }
        )
        self.listener = FakeListener()
        self.recorder = FakeRecorder()
        self.stt = FakeSTT("")
        self.aloud = _Aloud()
        self.button = _Button()
        self.keyboard = False
        lists = {
            "done_items": [{"field": "Synonyms"}],
            "done2_items": [{"field": "Antonyms"}],
        }
        reader = CardReader(
            settings,
            self.bridge,
            scoped(scoped_section(note_type=lists, **values)),
        )
        checker = AnswerChecker(settings, embedder=lambda: None, llm=lambda: None)
        answer = ModelAnswer("perturb")
        result = VoiceResult.taken(
            7,
            first,
            None,
            report=checker.first(first, answer, "en"),
            answer=answer,
            language="en",
        )
        self.done = BackListener(
            settings,
            bridge=self.bridge,
            card=reader,
            recorder=self.recorder,
            listener=self.listener,
            gate=self.gate,
            transcriber=lambda **_pin: self.stt,
            button=self.button,
            checker=checker,
            result_for=lambda _card: result,
            clips=VerdictClips(Path("clips"), Path("cache")),
            aloud=self.aloud,
            private_output=lambda: headphones,
            keyboard=lambda _round: self.keyboard,
        )
        self.player.started = self.gate.clip_started
        self.player.ended = lambda: (self.gate.clip_ended(), self.done.clip_ended())

    # --- the card and the clock ---
    def show(self, *, audio: Optional[list[str]] = None) -> _Rig:
        """The back shows, playing ``audio``, until it listens or waits for that audio."""
        if audio:
            self.player.play(audio)
        self.done.on_answer(self.bridge.card)
        self.fire()
        self.bridge.played.clear()
        return self

    def replay(self) -> None:
        """R: the card's own clip, by Anki's player."""
        self.player.play(["perturb.mp3"])

    def fire(self) -> None:
        """Every pause due, in turn, the clips left to :meth:`end_clip`."""
        for _ in range(20):
            due = [t for t in self.bridge.timers if t[0] < 5000]
            if not due:
                return
            self.bridge.timers.clear()
            for _ms, callback in due:
                callback()

    def end_clip(self) -> None:
        self.player.end()
        self.fire()

    def finish(self) -> None:
        """Whatever still plays or waits goes on to its end."""
        for _ in range(12):
            self.fire()
            self.player.end()
        self.fire()

    # --- the learner ---
    def speak(self, words: str) -> None:
        self.stt.text = words
        self.listener.emit(SPEECH_STARTED, 300)

    def pause(self) -> None:
        self.listener.emit(TURN_ENDED, 900)
        self.bridge.timers[:] = [
            (ms, cb) for ms, cb in self.bridge.timers if ms != STOP_WATCHDOG_MS
        ]

    def say(self, words: str) -> None:
        self.speak(words)
        self.pause()

    # --- what came of it ---
    @property
    def told(self) -> list[str]:
        """Omnia's clips so far: a voice by its verdict, a tone by its own name."""
        names = [Path(path).name for path in self.bridge.played]
        return [_VOICES.get(name) or _TONES.get(name) or name for name in names]

    @property
    def mic(self) -> bool:
        """Whether the microphone is open."""
        return self.listener.listening and self.recorder.recording

    @property
    def shown(self) -> str:
        return self.button.states[-1].text

    @property
    def moved_on(self) -> bool:
        return self.bridge.default_answers == 1


class TestSayItAgain:
    """The answer said again after a wrong one."""

    def test_over_the_cards_audio_wrong_is_silent_and_it_listens_on(self):
        rig = _Rig(first="disturb", **_AGAIN).show(audio=["perturb.mp3"])
        assert rig.mic

        rig.say("bother")

        assert rig.told == [] and rig.shown == "✗ bother"
        assert rig.mic and rig.listener.starts == 2

    def test_over_the_cards_audio_right_is_silent_and_round_one_waits_for_its_end(self):
        rig = _Rig(first="disturb", **_AGAIN).show(audio=["perturb.mp3"])

        rig.say("perturb")
        rig.fire()
        assert rig.told == [] and rig.shown == "✓ perturb"
        assert not rig.mic and rig.done.action == "say_again"

        rig.end_clip()
        assert rig.told == [] and rig.mic and rig.done.action == "done"

    def test_the_audio_over_wrong_opens_with_the_mark_and_a_low_tone(self):
        rig = _Rig(first="disturb", **_AGAIN).show()

        rig.say("bother")

        assert rig.told == [WRONG] and rig.player.current is not None
        assert rig.mic and rig.shown == "✗ bother"
        rig.listener.ready()
        assert rig.button.states[-1] == ButtonState(LISTENING, "✗ bother", "Try 2 of 3")

    def test_the_audio_over_right_opens_with_the_mark_for_round_one(self):
        rig = _Rig(first="disturb", **_AGAIN).show()

        rig.say("perturb")

        assert rig.told == [RIGHT] and rig.player.current is not None
        assert rig.mic and rig.shown == "✓ perturb" and rig.done.action == "done"
        rig.say("disturb")
        assert rig.bridge.tooltips[-1].startswith("Round 2")

    def test_right_and_nothing_after_it_moves_on_with_the_microphone_shut(self):
        rig = _Rig(
            first="disturb", say_again_when_wrong=True, retry_told_by="tone"
        ).show()

        rig.say("perturb")
        assert rig.told == [RIGHT] and not rig.mic and not rig.moved_on
        rig.finish()
        assert rig.moved_on

    def test_out_of_tries_opens_at_once_for_round_one(self):
        rig = _Rig(first="disturb", **_AGAIN, say_again_tries=1).show()

        rig.say("bother")

        assert rig.told == [WRONG] and rig.mic and rig.done.action == "done"

    def test_the_audio_ending_during_a_try_does_not_drop_it(self):
        rig = _Rig(first="disturb", **_AGAIN).show(audio=["perturb.mp3"])
        rig.speak("bother")

        rig.end_clip()
        assert rig.done.phase == RECORDING
        rig.pause()

        assert rig.told == [WRONG] and rig.mic


class TestSayAWord:
    """Round 1, then round 2."""

    @pytest.mark.parametrize("headphones", [True, False])
    @pytest.mark.parametrize("told", ["tone", "voice"])
    def test_the_microphone_is_shut_until_the_cards_audio_ends(self, told, headphones):
        values = {**_ROUNDS, "retry_told_by": told}
        rig = _Rig(headphones=headphones, **values).show(audio=["a.mp3", "b.mp3"])
        assert not rig.mic and rig.done.phase == WAITING

        rig.end_clip()
        assert not rig.mic  # the second clip
        rig.end_clip()

        assert rig.mic and rig.told == []

    def test_the_former_tick_box_changes_nothing(self):
        rig = _Rig(**_ROUNDS, done_overlap=True).show(audio=["perturb.mp3"])

        assert not rig.mic

    def test_wrong_opens_with_the_mark_and_a_low_tone(self):
        rig = _Rig(**_ROUNDS).show()

        rig.say("table")

        assert rig.told == [WRONG] and rig.player.current is not None
        assert rig.mic and rig.shown == "✗ table"

    def test_right_opens_with_the_mark_for_round_two_while_the_word_is_read(self):
        rig = _Rig(**_ROUNDS).show()

        rig.say("disturb")
        assert rig.told == [RIGHT] and rig.mic and rig.shown == "✓ disturb"
        rig.end_clip()

        assert rig.told == [RIGHT, _WORD] and rig.mic
        assert rig.listener.starts == 2  # one listen all along, not one per clip
        rig.finish()
        assert rig.mic and rig.listener.starts == 2 and not rig.moved_on

    def test_speech_stops_the_reading_and_is_round_twos_answer(self):
        rig = _Rig(**_ROUNDS).show()
        rig.say("disturb")
        rig.end_clip()

        rig.speak("calm")
        assert rig.bridge.stops == 1 and rig.done.phase == RECORDING
        rig.end_clip()  # the player reports the stopped clip only now
        assert rig.done.phase == RECORDING and rig.mic
        rig.pause()

        assert rig.told == [RIGHT, _WORD, RIGHT]
        rig.finish()
        assert rig.told[-1] == "_omnia_tts_calm.mp3" and rig.moved_on

    def test_speech_over_the_tone_leaves_the_word_unread(self):
        rig = _Rig(**_ROUNDS).show()
        rig.say("disturb")

        rig.speak("calm")
        rig.finish()

        assert rig.told == [RIGHT] and rig.done.phase == RECORDING

    def test_out_of_tries_the_answer_is_read_with_the_microphone_open(self):
        rig = _Rig(**_ROUNDS, done_tries=1).show()

        rig.say("table")
        assert rig.mic and rig.shown == "✗ table"
        rig.fire()
        assert rig.told == ["prompt.mp3"] and rig.aloud.asked == ["The answer is"]
        rig.end_clip()
        assert rig.told == ["prompt.mp3", _WORD] and rig.mic

        rig.speak("calm")
        assert rig.bridge.stops == 1
        rig.pause()
        rig.finish()
        assert rig.moved_on

    def test_the_last_round_right_keeps_it_shut_until_the_next_card(self):
        rig = _Rig(**{**_ROUNDS, "done2_enabled": False}).show()

        rig.say("disturb")
        assert rig.told == [RIGHT] and not rig.mic
        rig.end_clip()
        assert rig.told == [RIGHT, _WORD] and not rig.mic and not rig.moved_on
        rig.finish()

        assert rig.moved_on and rig.listener.starts == 1

    def test_the_prompt_of_round_two_is_said_under_the_open_microphone(self):
        rig = _Rig(**_ROUNDS, done_aloud_ask=True).show()
        rig.finish()
        rig.bridge.played.clear()

        rig.say("disturb")
        rig.finish()

        assert rig.told == [RIGHT, _WORD, "prompt.mp3"]
        assert rig.mic and rig.listener.starts == 2


class TestTheSettings:
    def test_a_voice_tells_it_by_default_and_speech_stops_it_too(self):
        values = {**_ROUNDS}
        del values["retry_told_by"]
        rig = _Rig(**values).show()

        rig.say("table")
        assert rig.told == [INCORRECT] and rig.mic
        rig.speak("disturb")

        assert rig.bridge.stops == 1

    @pytest.mark.parametrize(
        "how", [{"headphones": False}, {"speak_at_once": False}], ids=str
    )
    @pytest.mark.parametrize(
        ("first", "word", "values", "last"),
        [
            ("disturb", "bother", _AGAIN, WRONG),
            ("disturb", "perturb", _AGAIN, RIGHT),
            ("perturb", "table", _ROUNDS, WRONG),
            ("perturb", "disturb", _ROUNDS, _WORD),
            ("perturb", "table", {**_ROUNDS, "done_tries": 1}, _WORD),
        ],
        ids=["again wrong", "again right", "wrong", "right", "out of tries"],
    )
    def test_on_speakers_or_switched_off_it_waits_for_the_last_word(
        self, how, first, word, values, last
    ):
        rig = _Rig(first=first, **{**values, **how}).show()

        rig.say(word)
        assert not rig.mic
        rig.fire()
        while rig.player.current is not None:
            assert not rig.mic
            rig.end_clip()

        assert rig.told[-1] == last
        assert rig.mic and rig.listener.starts == 2 and rig.bridge.stops == 0

    def test_the_answers_own_verdict_and_its_wait_are_not_touched(self):
        # The verdict clip and its pause go in front of the card's sounds (the announcer's).
        rig = _Rig(**_ROUNDS).show(audio=["clips/wrong.mp3", "silence.wav", "a.mp3"])

        for _ in range(3):
            assert not rig.mic
            rig.end_clip()
        assert rig.mic


class TestWhatIsNoSpeech:
    def test_a_take_with_no_words_is_no_try_and_the_reading_goes_on(self):
        rig = _Rig(**_ROUNDS, done2_tries=1).show()
        rig.say("disturb")

        # A loud breath the listen never confirmed as speech.
        rig.stt.text = ""
        rig.listener.emit(TURN_ENDED, 900, LOUD_AT_TIMEOUT)
        assert rig.bridge.stops == 0 and rig.mic
        rig.finish()

        assert rig.told == [RIGHT, _WORD] and not rig.moved_on and rig.mic

    def test_nor_does_a_silence_stop_it(self):
        rig = _Rig(**_ROUNDS).show()
        rig.say("disturb")

        rig.listener.emit(NO_SPEECH, 10_000)

        assert rig.bridge.stops == 0 and rig.mic
        rig.end_clip()
        assert rig.told == [RIGHT, _WORD]

    def test_a_take_ended_with_words_but_no_confirmed_speech_ends_the_reading(self):
        rig = _Rig(**_ROUNDS).show()
        rig.say("disturb")
        rig.end_clip()

        rig.stt.text = "table"
        rig.listener.emit(TURN_ENDED, 900, LOUD_AT_TIMEOUT)
        rig.finish()

        assert rig.told == [RIGHT, _WORD, WRONG] and rig.mic


def _r(rig: _Rig) -> Any:
    rig.replay()
    return rig.player.end


def _template(rig: _Rig) -> Any:
    rig.gate.media_busy()
    return rig.gate.media_idle


class TestTheCardsAudioStartsMeanwhile:
    """R, a replay button (both through Anki's player) or the template's own HTML5 audio."""

    @pytest.mark.parametrize("play", [_r, _template])
    def test_a_word_waits_for_its_end_then_what_was_left_is_said(self, play):
        rig = _Rig(**_ROUNDS).show()
        rig.say("disturb")
        assert rig.mic

        ends = play(rig)
        rig.end_clip()  # the tone, cut or ended
        rig.fire()
        assert not rig.mic and rig.done.phase == WAITING
        assert rig.told == [RIGHT]  # nothing over the card's audio

        ends()
        rig.finish()
        assert rig.told == [RIGHT, _WORD]
        assert rig.mic and not rig.moved_on

    @pytest.mark.parametrize("play", [_r, _template])
    def test_saying_it_again_goes_on_over_it(self, play):
        rig = _Rig(first="disturb", **_AGAIN).show()
        rig.say("bother")

        play(rig)
        rig.player.end()

        assert rig.mic and rig.listener.starts == 2

    def test_a_replay_of_the_words_own_sound_is_the_cards(self):
        rig = _Rig(**_ROUNDS).show()
        rig.say("disturb")
        rig.finish()
        assert rig.mic

        rig.player.play([_WORD])  # its button on the card

        assert not rig.mic and rig.done.phase == WAITING

    def test_a_take_being_written_down_is_told_after_it(self):
        rig = _Rig(**_ROUNDS).show()
        rig.bridge.defer = True
        rig.say("disturb")
        assert rig.done.phase == TRANSCRIBING

        rig.replay()
        rig.bridge.run_deferred()
        rig.fire()
        assert rig.told == [] and rig.shown == "✓ disturb" and not rig.mic

        rig.finish()
        assert rig.told == [RIGHT, _WORD] and rig.mic

    def test_a_wordless_take_being_written_down_keeps_what_was_left_to_say(self):
        rig = _Rig(**_ROUNDS).show()
        rig.say("disturb")
        rig.bridge.defer = True
        rig.stt.text = ""
        rig.listener.emit(TURN_ENDED, 900, LOUD_AT_TIMEOUT)

        rig.replay()
        rig.end_clip()  # the tone, cut
        rig.bridge.run_deferred()
        rig.fire()
        assert rig.told == [RIGHT] and not rig.mic

        rig.finish()
        assert rig.told == [RIGHT, _WORD] and rig.mic


class TestLeaving:
    def _reading(self, **values: Any) -> _Rig:
        """Round 2 listens while round 1's word is read back."""
        rig = _Rig(**{**_ROUNDS, **values}).show()
        rig.say("disturb")
        rig.end_clip()
        assert rig.told == [RIGHT, _WORD] and rig.mic
        return rig

    def test_the_card_answered_or_turned_stops_it_all(self):
        rig = self._reading()

        rig.done.cancel()
        rig.finish()

        assert rig.bridge.stops == 1 and not rig.mic and rig.done.phase == IDLE
        assert rig.told == [RIGHT, _WORD] and not rig.moved_on

    def test_a_card_on_its_way_out_says_nothing_more(self):
        rig = _Rig(**_ROUNDS).show()
        rig.say("disturb")
        rig.bridge.side_value = "transition"

        rig.finish()

        assert rig.told == [RIGHT]

    def test_a_clip_ready_too_late_is_never_said(self):
        rig = _Rig(**_ROUNDS).show()
        rig.aloud.defer = True
        rig.say("disturb")
        rig.end_clip()
        assert rig.aloud.held

        rig.speak("calm")
        rig.aloud.deliver()

        assert rig.told == [RIGHT] and rig.done.phase == RECORDING

    def test_a_pause_stops_it_and_round_two_goes_on_after_it(self):
        rig = self._reading()

        rig.done.pause()
        rig.finish()
        assert rig.bridge.stops == 1 and not rig.mic and rig.done.phase == IDLE

        rig.done.resume()
        rig.finish()
        assert rig.told == [RIGHT, _WORD] and rig.mic
        rig.say("calm")
        rig.finish()
        assert rig.moved_on

    def test_a_press_stops_the_reading_and_it_listens_on(self):
        rig = self._reading()

        rig.done.toggle()
        assert rig.bridge.stops == 1 and rig.mic and rig.listener.starts == 2
        rig.finish()
        assert rig.told == [RIGHT, _WORD]

        rig.speak("calm")
        rig.done.toggle()  # the next one checks what was said so far
        rig.finish()
        assert rig.moved_on

    def test_auto_flip_is_held_until_the_word_was_read_or_the_learner_speaks(self):
        rig = self._reading()
        assert [call for call, _id in rig.bridge.answer_holds] == ["hold"]
        rig.finish()
        assert [call for call, _id in rig.bridge.answer_holds] == ["hold", "release"]

        rig = self._reading()
        rig.speak("calm")
        assert [call for call, _id in rig.bridge.answer_holds] == ["hold", "release"]

    def test_a_microphone_that_fails_stops_it_with_a_message(self):
        rig = _Rig(**_ROUNDS).show()
        rig.speak("disturb")
        rig.recorder.fail_start = OSError("no microphone")
        rig.pause()
        rig.finish()

        assert rig.done.phase == IDLE and rig.told == [RIGHT]
        assert [call for call, _id in rig.bridge.answer_holds] == ["hold", "release"]


class TestTyping:
    def test_typed_items_wait_as_before_for_the_word_to_be_read(self):
        rig = _Rig(**_ROUNDS)
        rig.keyboard = True
        rig.show()
        assert rig.done.phase == TYPING

        assert rig.done.typed("disturb")["right"]
        assert rig.done.typed("calm") == {"ok": False}
        rig.finish()

        assert rig.told == [RIGHT, _WORD] and rig.done.phase == TYPING
        assert rig.listener.starts == 0
        assert rig.done.typed("calm")["right"]

    def test_the_answer_is_said_again_at_once_and_then_the_bar_waits(self):
        rig = _Rig(first="disturb", **_AGAIN)
        rig.keyboard = True
        rig.show()

        rig.say("bother")
        assert rig.mic
        rig.say("perturb")
        assert not rig.mic and rig.done.phase == WAITING
        rig.finish()

        assert rig.done.phase == TYPING

    def test_switching_to_the_keyboard_mid_reading_shows_the_bar(self):
        rig = _Rig(**_ROUNDS).show()
        rig.say("disturb")
        rig.keyboard = True

        rig.done.switched()
        rig.finish()

        assert rig.done.phase == TYPING and not rig.mic
