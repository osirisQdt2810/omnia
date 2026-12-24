"""Listening while the back's own audio plays (TODO 77), headless: saying it again starts as the
back shows, over its audio, which is never stopped, and nothing of Omnia's is said over it; a
miss shows on the 🎤 alone and counts as a try; a right try or running out of tries waits for
the audio to end, then goes on as it would have, nothing skipped said later; a take running as
the audio ends is judged as any other; R is the audio playing again; "Say a word to move on"
over the audio only when its own box is ticked; and none of it unless this computer's sound goes
to headphones the microphone cannot hear.

The card's own audio is the gate's, started and ended by the test; Omnia's clips go through the
bridge's player, which keeps a timeline.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any, Optional

from omnia.core.intelligence.speech.listening.turn import (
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
from omnia.plugins.reviewing.voice_answer.listening.card_reader import CardReader
from omnia.plugins.reviewing.voice_answer.listening.moving_on import (
    MEDIA_GRACE_MS,
    STOP_WATCHDOG_MS,
    BackListener,
)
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

#: The note type's Synonyms and Antonyms move on (only a note type or card lists them).
_SOURCES = [{"field": "Synonyms"}, {"field": "Antonyms"}]
_SAID = {v: {n for n, _w in words} for v, words in VerdictClips.WORDS.items()}
#: Saying it again, its box "while the audio plays" ticked by default.
_AGAIN = {"say_again_when_wrong": True}


class _Button(RecordButton):
    def __init__(self) -> None:
        self.states: list[ButtonState] = []

    def draw(self, state=None) -> str:
        return ""

    def push(self, state) -> None:
        self.states.append(state)


class _Aloud:
    """The prompt and the items' sounds, each ready at once."""

    def __init__(self) -> None:
        self.asked: list[str] = []

    def prompt(self, words: str, then) -> None:
        self.asked.append(words)
        then(Path("prompt.mp3"))

    def item(self, item: str, language: str, make: bool, then) -> None:
        then(Path(f"_omnia_tts_{item}.mp3"))


class _Bridge(FakeBridge):
    """The bridge, whose player makes the gate busy (Omnia's own clip) until the test ends it."""

    def __init__(self, gate: FakeGate) -> None:
        super().__init__(side="answer")
        self._gate = gate
        self.playing = False

    def play_file(self, path: str) -> None:
        super().play_file(path)
        self.playing = True
        self._gate.audio_starts()


class _Rig:
    """The back's listener on a word card "brave" whose note type lists its Synonyms and
    Antonyms, with ``values`` for every note type; ``first`` is what its first spoken answer
    heard; ``private`` is what this computer's devices say (headphones that switch nothing).
    """

    def __init__(
        self, *, first: Optional[str] = "brief", private: bool = True, **values: Any
    ) -> None:
        settings = VoiceAnswerSettings(**values)
        self.gate = FakeGate()
        self.bridge = _Bridge(self.gate)
        self.bridge.card = FakeCard(
            fields={
                "Word": "brave",
                "Synonyms": "courageous<br>fearless",
                "Antonyms": "cowardly",
            }
        )
        self.listener = FakeListener()
        self.stt = FakeSTT("")
        self.aloud = _Aloud()
        self.button = _Button()
        self.reads = 0
        self.private = private
        self.verdict = False  # "Correct" / "Incorrect" is still being said
        section = scoped_section(note_type={"done_items": _SOURCES}, **values)
        reader = CardReader(settings, self.bridge, scoped(section))
        checker = AnswerChecker(settings, embedder=lambda: None, llm=lambda: None)
        self.first = None if first is None else _first(checker, first)
        self.done = BackListener(
            settings,
            bridge=self.bridge,
            card=reader,
            recorder=FakeRecorder(),
            listener=self.listener,
            gate=self.gate,
            transcriber=lambda **_pin: self.stt,
            button=self.button,
            checker=checker,
            result_for=lambda _card: self.first,
            clips=VerdictClips(Path("clips"), Path("cache")),
            aloud=self.aloud,
            private_output=self._private_output,
            saying_verdict=lambda: self.verdict,
        )

    def _private_output(self) -> bool:
        self.reads += 1
        return self.private

    def show_answer_over_its_audio(self) -> None:
        """The back shows, its own audio playing."""
        self.gate.audio_starts()
        self.done.on_answer(self.bridge.card)
        self.fire()

    def fire(self) -> None:
        """Every timer due now, in turn, and the ones they set, until it listens (a listen's
        own clock is the listen's, not a wait) or nothing is left."""
        for _ in range(20):
            if not self.bridge.timers or self.done.phase == LISTENING:
                self.listener.ready()
                return
            self.bridge.fire_all_timers()

    def audio_ends(self) -> None:
        """The card's audio ends; what waited for it runs, clips of its own ending too."""
        self.gate.audio_ends()
        self.fire()
        while self.bridge.playing:
            self.bridge.playing = False
            self.gate.audio_ends()
            self.fire()

    def say(self, words: str) -> None:
        """The learner speaks and pauses: the take ends and is checked."""
        self.speak(words)
        self.pause()

    def speak(self, words: str) -> None:
        self.stt.text = words
        self.listener.emit(SPEECH_STARTED, 300)

    def pause(self) -> None:
        self.listener.emit(TURN_ENDED, 900)
        self.bridge.timers[:] = [
            (ms, cb) for ms, cb in self.bridge.timers if ms != STOP_WATCHDOG_MS
        ]

    @property
    def clips(self) -> list[str]:
        """Omnia's clips played, by file name."""
        return [Path(path).name for path in self.bridge.played]


def _first(checker: AnswerChecker, heard: str) -> VoiceResult:
    """The first spoken answer to "brave", checked as the question's take checks it."""
    answer = ModelAnswer("brave")
    report = checker.first(heard, answer, "en")
    return VoiceResult.taken(
        7, heard, None, report=report, answer=answer, language="en"
    )


def _verdicts(clips: list[str]) -> list[str]:
    """Which verdict each clip said (its name, for any other clip)."""
    return [
        next((verdict for verdict, names in _SAID.items() if clip in names), clip)
        for clip in clips
    ]


class TestSayingItAgainOverTheAudio:
    def test_it_listens_as_the_back_shows_and_never_stops_the_audio(self):
        rig = _Rig(**_AGAIN)

        rig.show_answer_over_its_audio()

        assert (rig.done.phase, rig.listener.starts) == (LISTENING, 1)
        assert rig.bridge.stops == 0 and rig.clips == []

    def test_a_miss_shows_on_the_button_alone_and_it_listens_on(self):
        rig = _Rig(**_AGAIN)
        rig.show_answer_over_its_audio()

        rig.say("bold")

        assert rig.clips == []  # no "Not quite" over the card's audio
        assert (rig.done.phase, rig.listener.starts) == (LISTENING, 2)
        state = rig.button.states[-1]
        assert (state.text, state.title) == ("✗ bold", "Try 2 of 3")
        assert rig.bridge.tooltips == ["Not quite — heard: “bold”. Say it again."]
        rig.audio_ends()
        assert rig.clips == []  # nothing skipped is said afterwards

    def test_each_miss_is_a_try_and_running_out_acts_once_the_audio_ends(self):
        rig = _Rig(**_AGAIN, say_again_tries=2)
        rig.show_answer_over_its_audio()

        rig.say("bold")
        rig.say("bald")

        assert (rig.done.phase, rig.listener.starts) == (WAITING, 2)
        assert rig.clips == [] and len(rig.bridge.tooltips) == 1
        rig.audio_ends()

        assert rig.done.phase == IDLE and rig.clips == []
        assert rig.bridge.tooltips[-1] == (
            "Not quite — heard: “bald”. The card waits for you."
        )
        assert rig.bridge.default_answers == 0

    def test_a_right_try_passes_silently_and_moves_on_after_the_audio(self):
        rig = _Rig(**_AGAIN, move_on_when_right=True)
        rig.show_answer_over_its_audio()

        rig.say("brave")

        assert rig.button.states[-1].text == "✓ brave"
        assert (rig.done.phase, rig.bridge.default_answers) == (WAITING, 0)
        rig.audio_ends()

        assert rig.bridge.default_answers == 1 and rig.clips == []

    def test_said_right_over_the_audio_the_items_come_once_it_ends(self):
        # Even with their own box ticked: one step, then the audio's end, then the next.
        rig = _Rig(
            **_AGAIN, say_again_practise=True, done_enabled=True, done_overlap=True
        )
        rig.show_answer_over_its_audio()

        rig.say("brave")
        assert (rig.done.action, rig.done.phase) == ("say_again", WAITING)
        assert rig.bridge.default_answers == 0
        rig.audio_ends()

        assert (rig.done.action, rig.done.phase) == ("done", LISTENING)
        assert rig.button.states[-1].text == "Say an item…"
        rig.say("courageous")
        assert rig.bridge.default_answers == 1

    def test_nothing_said_starts_the_items_over_the_audio(self):
        rig = _Rig(first="", **_AGAIN, done_enabled=True, done_overlap=True)

        rig.show_answer_over_its_audio()

        assert (rig.done.action, rig.done.phase) == ("done", LISTENING)
        assert rig.button.states[-1].text == "Say an item…"

    def test_out_of_tries_starts_the_items_once_the_audio_ends(self):
        rig = _Rig(
            **_AGAIN,
            say_again_tries=1,
            done_enabled=True,
            done_aloud=True,
            done_aloud_ask=True,
        )
        rig.show_answer_over_its_audio()

        rig.say("bold")
        assert rig.clips == [] and rig.done.action == "say_again"
        rig.audio_ends()

        # Asked once, as today, never "Not quite": what was skipped is not said later.
        assert rig.clips == ["prompt.mp3"]
        assert (rig.done.action, rig.done.phase) == ("done", LISTENING)
        rig.say("courageous")
        assert rig.bridge.default_answers == 1

    def test_a_take_running_as_the_audio_ends_is_judged_as_any_other(self):
        rig = _Rig(**_AGAIN)
        rig.show_answer_over_its_audio()

        rig.speak("bold")
        rig.gate.audio_ends()
        assert rig.done.phase == RECORDING  # finished, not dropped
        rig.pause()

        assert _verdicts(rig.clips) == [INCORRECT]

    def test_the_audio_playing_again_keeps_the_listen(self):
        rig = _Rig(**_AGAIN)
        rig.show_answer_over_its_audio()
        rig.audio_ends()

        rig.gate.audio_starts()  # R

        assert (rig.done.phase, rig.listener.starts) == (LISTENING, 1)
        rig.say("bold")
        assert rig.clips == []  # the audio plays again: nothing is said over it

    def test_its_box_unticked_it_waits_for_the_audio_as_before(self):
        rig = _Rig(**_AGAIN, say_again_overlap=False)
        rig.show_answer_over_its_audio()

        assert (rig.done.phase, rig.listener.starts) == (WAITING, 0)
        rig.audio_ends()
        assert rig.done.phase == LISTENING
        rig.gate.audio_starts()  # R drops the take, as before
        assert rig.done.phase == WAITING


class TestSilentOverTheAudio:
    """Speaking over the audio is optional: the listen goes on past its end, and what is said
    from then on is judged, and answered aloud, as after any audio."""

    def _after_the_audio(self, rig: _Rig) -> list:
        """The audio ends; what the back then waits for, until it listens."""
        before = len(rig.bridge.timers)
        rig.gate.audio_ends()
        waits = [ms for ms, _cb in rig.bridge.timers[before:]]
        rig.fire()
        return waits

    def test_silent_then_right_after_it_moves_on(self):
        rig = _Rig(**_AGAIN, move_on_when_right=True)
        rig.show_answer_over_its_audio()

        waits = self._after_the_audio(rig)

        # The same listen goes on: a word begun as the audio ends is not lost between two.
        assert waits == []
        assert (rig.done.phase, rig.listener.starts) == (LISTENING, 1)
        rig.say("brave")
        assert _verdicts(rig.clips) == [CORRECT]
        rig.bridge.playing = False
        rig.gate.audio_ends()
        rig.bridge.fire_timers(MEDIA_GRACE_MS)
        assert rig.bridge.default_answers == 1

    def test_silent_then_wrong_after_it_says_not_quite_as_today(self):
        rig = _Rig(**_AGAIN, say_again_tries=1)
        rig.show_answer_over_its_audio()
        rig.listener.emit(NO_SPEECH, 3000)  # a silence over the audio: no try
        assert rig.done.phase == LISTENING

        self._after_the_audio(rig)
        rig.say("bold")

        assert _verdicts(rig.clips) == [INCORRECT]
        # The one try it has is this one: no silence over the audio was counted.
        assert rig.bridge.tooltips[-1] == (
            "Not quite — heard: “bold”. The card waits for you."
        )

    def test_a_take_with_no_words_over_the_audio_is_no_try(self):
        rig = _Rig(**_AGAIN, say_again_tries=1)
        rig.show_answer_over_its_audio()

        rig.say("")  # speech that transcribes to nothing
        assert (rig.done.phase, rig.clips, rig.bridge.tooltips) == (LISTENING, [], [])
        waits = self._after_the_audio(rig)

        assert waits == []
        assert rig.done.phase == LISTENING
        rig.say("bold")
        assert _verdicts(rig.clips) == [INCORRECT]
        assert rig.bridge.tooltips[-1].endswith("The card waits for you.")


class TestAudioThatReportsLate:
    """A template's own audio starts, and is reported, a moment after the back shows."""

    def test_a_back_still_waiting_listens_as_its_audio_starts(self):
        rig = _Rig(**_AGAIN)
        rig.done.on_answer(rig.bridge.card)  # nothing plays yet
        assert rig.done.phase == WAITING

        rig.gate.audio_starts()
        rig.fire()

        assert (rig.done.phase, rig.listener.starts) == (LISTENING, 1)

    def test_unticked_it_waits_for_its_end(self):
        rig = _Rig(**_AGAIN, say_again_overlap=False)
        rig.done.on_answer(rig.bridge.card)

        rig.gate.audio_starts()
        rig.fire()

        assert (rig.done.phase, rig.listener.starts) == (WAITING, 0)


class TestTheVerdictComesFirst:
    """ "Incorrect" is said, then the card's audio plays, and only then does it listen."""

    def test_the_microphone_opens_with_the_cards_audio_not_with_the_verdict(self):
        rig = _Rig(**_AGAIN)
        rig.verdict = True
        rig.show_answer_over_its_audio()
        rig.gate.audio_starts()  # the pause's clip starts: still the verdict
        rig.fire()
        assert (rig.done.phase, rig.listener.starts) == (WAITING, 0)

        rig.verdict = False
        rig.done.verdict_said()
        rig.fire()

        assert (rig.done.phase, rig.listener.starts) == (LISTENING, 1)
        assert rig.clips == [] and rig.bridge.stops == 0

    def test_a_card_with_no_audio_is_still_asked_its_prompt(self):
        rig = _Rig(
            first="brave",
            done_enabled=True,
            done_overlap=True,
            done_aloud=True,
            done_aloud_ask=True,
        )
        rig.verdict = True
        rig.show_answer_over_its_audio()
        assert rig.done.phase == WAITING

        rig.verdict = False
        rig.done.verdict_said()
        rig.audio_ends()  # nothing follows the verdict

        assert rig.clips == ["prompt.mp3"] and rig.done.phase == LISTENING

    def test_the_card_left_while_the_verdict_was_said_opens_nothing(self):
        rig = _Rig(**_AGAIN)
        rig.verdict = True
        rig.show_answer_over_its_audio()

        rig.verdict = False
        rig.done.verdict_said()
        rig.done.cancel()
        rig.fire()

        assert (rig.done.phase, rig.listener.starts) == (IDLE, 0)


class TestTheItemsOverTheAudio:
    def test_not_by_default_they_start_once_the_audio_ends(self):
        rig = _Rig(first="brave", done_enabled=True)
        rig.show_answer_over_its_audio()

        assert (rig.done.phase, rig.listener.starts) == (WAITING, 0)
        rig.audio_ends()
        assert rig.done.phase == LISTENING

    def test_ticked_another_word_is_shown_and_an_item_is_said_after_the_audio(self):
        rig = _Rig(
            first="brave",
            done_enabled=True,
            done_overlap=True,
            done_aloud=True,
            done_aloud_result=True,
        )
        rig.show_answer_over_its_audio()
        assert rig.done.phase == LISTENING

        rig.say("timid")
        assert rig.clips == [] and rig.button.states[-1].text == "✗ timid"
        rig.say("courageous")
        assert rig.clips == [] and rig.bridge.default_answers == 0
        rig.audio_ends()

        # "Correct" and the item's own sound, deferred, never "Incorrect".
        assert _verdicts(rig.clips) == [CORRECT, "_omnia_tts_courageous.mp3"]
        rig.fire()
        assert rig.bridge.default_answers == 1

    def test_ticked_the_prompt_is_asked_once_the_audio_ends(self):
        rig = _Rig(
            first="brave",
            done_enabled=True,
            done_overlap=True,
            done_aloud=True,
            done_aloud_ask=True,
        )
        rig.show_answer_over_its_audio()
        assert rig.done.phase == LISTENING and rig.clips == []

        rig.audio_ends()

        assert rig.clips == ["prompt.mp3"]
        assert (rig.done.phase, rig.listener.starts) == (LISTENING, 2)


class TestTheGate:
    def test_speakers_or_a_shared_headset_wait_for_the_audio(self):
        rig = _Rig(**_AGAIN, private=False)
        rig.show_answer_over_its_audio()

        assert (rig.done.phase, rig.listener.starts) == (WAITING, 0)

    def test_the_devices_are_read_as_each_back_shows(self):
        rig = _Rig(**_AGAIN)

        rig.show_answer_over_its_audio()
        rig.done.on_answer(rig.bridge.card)

        assert rig.reads == 2

    def test_nor_are_they_read_when_no_box_would_act(self):
        rig = _Rig(first="brave", done_enabled=True)

        rig.show_answer_over_its_audio()

        assert rig.reads == 0
