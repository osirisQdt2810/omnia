"""Speaking aloud with the items on the back of a card (TODO 58), headless: the prompt asked
once on a back, before its first listen (0.5 s → the prompt → the row's wait → listening; a
listen after that is never asked again), and the result of a take ("Correct" → 0.2 s → the
item's own sound → 0.2 s → the next card; "Incorrect" → today's rule), never over the card's
audio, and every way out: nothing of a back is heard once its card has gone.

Timers are the bridge's, fired in turn; the player is faked: a clip played makes the audio
gate busy until the test lets it end. A run of the back is read as a timeline of what was said,
waited for and done.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any, Optional

import pytest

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
from omnia.plugins.reviewing.voice_answer.listening.answer_side.setup import REARM_MS
from omnia.plugins.reviewing.voice_answer.listening.audio_gate import (
    QuestionAudioGate,
)
from omnia.plugins.reviewing.voice_answer.listening.card_reader import CardReader
from omnia.plugins.reviewing.voice_answer.listening.items_aloud.setup import (
    AFTER_CLIP_MS,
    ASK_AFTER_MS,
)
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
    TRANSCRIBING,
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
#: The prompt for those fields, "done" accepted beside them.
_ASKED = "Say a synonym, or an antonym, or done, to move on"
_SAID = {v: {n for n, _w in words} for v, words in VerdictClips.WORDS.items()}
_ASK = {"done_aloud": True, "done_aloud_ask": True}
_RESULT = {"done_aloud": True, "done_aloud_result": True}
#: "Start listening after" on the back, as the default settings set it.
_DEFAULT = VoiceAnswerSettings(done_enabled=True)
SETTLE_MS = round(_DEFAULT.done_listen_after_seconds * 1000)


class _Button(RecordButton):
    """The 🎤 button: keeps every state it was shown in."""

    def __init__(self) -> None:
        self.states: list[ButtonState] = []

    def draw(self, state=None) -> str:
        return ""

    def push(self, state) -> None:
        self.states.append(state)


class _Aloud:
    """The prompt and the items' sounds: each is ready at once, unless ``defer`` holds it;
    an item in ``missing`` has none (None)."""

    def __init__(self) -> None:
        self.asked: list[str] = []
        self.items: list[tuple[str, str, bool]] = []
        self.missing: set[str] = set()
        self.no_prompt = False
        self.defer = False
        self.held: list[tuple[Any, Optional[Path]]] = []

    def prompt(self, words: str, then) -> None:
        self.asked.append(words)
        self._answer(None if self.no_prompt else Path("prompt.mp3"), then)

    def item(self, item: str, language: str, make: bool, then) -> None:
        self.items.append((item, language, make))
        found = None if item in self.missing else Path(f"_omnia_tts_{item}.mp3")
        self._answer(found, then)

    def deliver(self) -> None:
        held, self.held = self.held, []
        for then, clip in held:
            then(clip)

    def _answer(self, clip: Optional[Path], then) -> None:
        if self.defer:
            self.held.append((then, clip))
        else:
            then(clip)


class _Bridge(FakeBridge):
    """The bridge, whose player makes the gate busy and keeps a timeline."""

    def __init__(self, gate: FakeGate, timeline: list) -> None:
        super().__init__(side="answer")
        self._gate = gate
        self._timeline = timeline
        self.playing = False

    def play_file(self, path: str) -> None:
        super().play_file(path)
        name = Path(path).name
        self._timeline.append(("play", name))
        self.playing = True
        self._gate.audio_starts()

    def answer_default(self) -> None:
        super().answer_default()
        self._timeline.append(("move on",))


class _Rig:
    """The back's listener on a word card whose note type lists its Synonyms and Antonyms,
    "Say a word to move on" on, and ``values`` for every note type; ``first`` is what the
    card's first spoken answer to "brave" heard (None: not answered by voice)."""

    def __init__(
        self,
        *,
        said: str = "",
        first: Optional[str] = None,
        gate: Any = None,
        note_type: Optional[dict] = None,
        private_output: bool = False,
        **values: Any,
    ) -> None:
        values = {"done_enabled": True, **values}
        settings = VoiceAnswerSettings(**values)
        self.timeline: list = []
        self.now = 1000.0
        self.gate = gate or FakeGate()
        self.bridge = _Bridge(self.gate, self.timeline)
        self.bridge.card = FakeCard(
            fields={
                "Word": "brave",
                "Synonyms": "courageous<br>fearless",
                "Antonyms": "cowardly",
            }
        )
        self.listener = FakeListener()
        self.stt = FakeSTT(said)
        self.aloud = _Aloud()
        self.button = _Button()
        listed = {"done_items": _SOURCES, **(note_type or {})}
        section = scoped_section(note_type=listed, **values)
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
            clock=lambda: self.now,
            checker=checker,
            result_for=lambda _card: self.first,
            clips=VerdictClips(Path("clips"), Path("cache")),
            aloud=self.aloud,
            keyboard=lambda: settings.done_answer_by == "keyboard",
            private_output=lambda: private_output,
        )

    def show_answer(self) -> None:
        self.done.on_answer(self.bridge.card)

    def silence(self, seconds: float) -> None:
        """A listen's window passes with nothing said."""
        self.now += seconds
        self.listener.emit(NO_SPEECH, REARM_MS)

    def run(self) -> list:
        """Each clip ends and each timer fires in turn, until it listens, moves on, or has
        nothing left; the timeline of what was said, waited for and done."""
        while self.done.phase != LISTENING and not self.bridge.default_answers:
            if self.bridge.playing:
                self.end_clip()
                continue
            if not self.bridge.timers:
                break
            ms, callback = self.bridge.timers.pop(0)
            if ms:
                self.timeline.append(("wait", ms))
            callback()
        if self.done.phase == LISTENING:
            self.timeline.append(("listen",))
            self.listener.ready()
        return self.timeline

    def end_clip(self) -> None:
        self.bridge.playing = False
        self.gate.audio_ends()

    def say(self, words: str) -> None:
        """The learner speaks and pauses: the take ends and is checked; the timeline starts
        over from it."""
        self.bridge.timers.clear()  # the listen's own clock: over with the take
        self.timeline.clear()
        self.stt.text = words
        self.listener.emit(SPEECH_STARTED, 300)
        self.listener.emit(TURN_ENDED, 900)
        self.bridge.timers[:] = [
            (ms, cb) for ms, cb in self.bridge.timers if ms != STOP_WATCHDOG_MS
        ]


def _verdict(timeline: list) -> str:
    """Which verdict the first clip of ``timeline`` said."""
    name = timeline[0][1]
    return next(verdict for verdict, names in _SAID.items() if name in names)


def _first(checker: AnswerChecker, heard: str) -> VoiceResult:
    """The first spoken answer to "brave", checked as the question's take checks it."""
    answer = ModelAnswer("brave")
    report = checker.first(heard, answer, "en")
    return VoiceResult.taken(
        7, heard, None, report=report, answer=answer, language="en"
    )


class TestAskAndWhileTheAudioPlays:
    """ "Ask for an item aloud" decides whether the prompt is said; the items' "while the audio
    plays" tick whether the items may overlap the card's audio, the prompt included."""

    @pytest.mark.parametrize("overlap", [False, True])
    def test_ask_off_no_prompt_whatever_the_tick(self, overlap):
        rig = _Rig(done_aloud=True, done_aloud_ask=False, done_overlap=overlap)
        rig.show_answer()
        rig.run()

        assert rig.aloud.asked == [] and "prompt.mp3" not in rig.bridge.played

    @pytest.mark.parametrize("way", ["voice", "keyboard"])
    def test_ask_on_tick_off_the_prompt_starts_only_after_the_audio(self, way):
        rig = _Rig(**_ASK, done_answer_by=way)
        rig.show_answer()  # the template's audio has not started yet
        rig.bridge.timers.pop(0)[1]()  # no wait: the pause before the prompt starts
        assert rig.bridge.timers[0][0] == ASK_AFTER_MS

        # The template plays its word a moment after the side shows, during that pause; a gap
        # before its definition reads as quiet, and the definition starts in the next pause.
        rig.gate.audio_starts()
        rig.bridge.timers.pop(0)[1]()
        rig.gate.audio_ends()
        rig.bridge.timers.pop(0)[1]()
        assert rig.bridge.timers[0][0] == ASK_AFTER_MS
        rig.gate.audio_starts()
        rig.bridge.timers.pop(0)[1]()
        assert rig.bridge.played == []
        rig.timeline.clear()

        rig.gate.audio_ends()

        assert rig.run()[:2] == [("wait", ASK_AFTER_MS), ("play", "prompt.mp3")]

    def test_ask_on_tick_on_the_phase_may_overlap(self):
        rig = _Rig(**_ASK, done_overlap=True, done_answer_by="keyboard")
        rig.gate.quiet = False  # the back plays its audio
        rig.show_answer()

        rig.bridge.timers.pop(0)[1]()

        # The bar waits for an item over the audio, as today; the prompt follows its end.
        assert rig.done.phase == TYPING and rig.bridge.played == []


class TestASoundPlayedMidListen:
    """A word's 🔊 on the back, played while the microphone is open, never becomes a take: the
    listen is dropped and starts again after the clip, through the real audio gate."""

    @pytest.mark.parametrize("speaking", [False, True])
    @pytest.mark.parametrize("action", ["items", "say it again"])
    def test_the_listen_is_dropped_and_starts_again(self, action, speaking):
        again = action == "say it again"
        rig = _Rig(
            first="clown" if again else None,
            gate=QuestionAudioGate(still_playing=lambda: False),
            say_again_when_wrong=again,
            say_again_overlap=False,
        )
        rig.show_answer()
        assert rig.run()[-1] == ("listen",)
        if speaking:
            rig.listener.emit(SPEECH_STARTED, 300)

        rig.gate.media_busy()
        assert rig.done.phase == WAITING and not rig.listener.listening
        rig.listener.emit(TURN_ENDED, 900)  # late: of the listen that was dropped

        rig.gate.media_idle()
        assert rig.run()[-1] == ("listen",)
        assert rig.stt.calls == [] and rig.bridge.default_answers == 0


class TestAskForAnItemAloud:
    def test_a_pause_the_prompt_the_rows_wait_then_it_listens(self):
        rig = _Rig(**_ASK)
        rig.show_answer()

        assert rig.run() == [
            ("wait", ASK_AFTER_MS),
            ("play", "prompt.mp3"),
            ("wait", 300),
            ("listen",),
        ]
        assert rig.aloud.asked[-1] == _ASKED

    def test_the_wait_after_it_is_the_rows(self):
        rig = _Rig(**_ASK, done_aloud_ask_pause_seconds=1.2)
        rig.show_answer()

        assert ("wait", 1200) in rig.run()

    def test_or_done_is_said_only_while_done_moves_on(self):
        rig = _Rig(**_ASK, done_word_too=False)
        rig.show_answer()
        rig.run()

        assert rig.aloud.asked[-1] == "Say a synonym, or an antonym, to move on"

    def test_it_follows_the_backs_audio_never_over_it(self):
        rig = _Rig(**_ASK)
        rig.gate.quiet = False  # the back plays its audio
        rig.show_answer()

        # Made while the audio plays, so it is ready when asked for; nothing is said yet.
        assert rig.aloud.asked == [_ASKED] and rig.bridge.timers == []
        rig.gate.audio_ends()

        assert rig.run()[:2] == [("wait", ASK_AFTER_MS), ("play", "prompt.mp3")]

    def test_it_is_asked_once_a_word_it_heard_is_listened_past_at_once(self):
        rig = _Rig(**_ASK)
        rig.show_answer()
        rig.run()

        rig.say("timid")

        assert rig.bridge.tooltips[-1] == "Not one of them — heard: “timid”"
        assert rig.run() == [("listen",)]
        assert rig.bridge.played == ["prompt.mp3"]

    def test_it_is_never_asked_again_on_the_same_back(self):
        rig = _Rig(**_ASK)
        rig.show_answer()
        rig.run()

        for word in ("timid", "brief", "happy"):
            rig.say(word)
            rig.run()

        assert rig.bridge.played == ["prompt.mp3"]

    def test_the_cards_audio_again_during_a_listen_is_followed_by_the_pause_alone(
        self,
    ):
        rig = _Rig(**_ASK)
        rig.show_answer()
        rig.run()
        rig.timeline.clear()

        rig.gate.audio_starts()  # R: the card's audio again, before anything was said
        rig.bridge.timers.clear()  # the dropped listen's own clock
        rig.gate.audio_ends()

        assert rig.run() == [("wait", AFTER_CLIP_MS), ("listen",)]
        assert rig.bridge.played == ["prompt.mp3"]

    def test_after_the_idle_pause_a_press_listens_at_once_unasked(self):
        rig = _Rig(**_ASK)
        rig.show_answer()
        rig.run()
        rig.silence(5 * 60)
        assert rig.done.phase == IDLE

        rig.done.toggle()

        assert rig.done.phase == LISTENING and rig.bridge.played == ["prompt.mp3"]

    def test_the_back_shown_again_is_asked_again(self):
        rig = _Rig(**_ASK)
        rig.show_answer()
        rig.run()
        rig.done.cancel()  # undone: the same card's back is shown again
        rig.bridge.timers.clear()  # the cancelled listen's own clock
        rig.timeline.clear()

        rig.show_answer()

        assert rig.run()[:2] == [("wait", ASK_AFTER_MS), ("play", "prompt.mp3")]

    def test_out_of_tries_the_items_are_asked_for_once(self):
        rig = _Rig(
            **_ASK,
            first="brief",
            say_again_when_wrong=True,
            say_again_tries=1,
        )
        rig.show_answer()
        # Saying the answer again is not asked for: the verdict's clip said it.
        assert rig.run() == [("wait", SETTLE_MS), ("listen",)]

        rig.say("bold")  # the last try missed: the items move on from now on
        assert _verdict(rig.run()) == INCORRECT
        assert rig.timeline[1:] == [
            ("wait", ASK_AFTER_MS),
            ("play", "prompt.mp3"),
            ("wait", 300),
            ("listen",),
        ]
        rig.say("timid")

        assert rig.run() == [("listen",)]
        assert rig.bridge.played.count("prompt.mp3") == 1

    def test_a_quiet_relisten_after_a_silence_is_not_asked(self):
        rig = _Rig(**_ASK)
        rig.show_answer()
        rig.run()
        played = list(rig.bridge.played)

        rig.listener.emit(NO_SPEECH, REARM_MS)

        assert rig.done.phase == LISTENING and rig.bridge.played == played

    def test_a_prompt_that_cannot_be_made_is_skipped(self):
        rig = _Rig(**_ASK)
        rig.aloud.no_prompt = True
        rig.show_answer()

        assert rig.run() == [("wait", ASK_AFTER_MS), ("wait", 300), ("listen",)]

    def test_a_note_without_items_is_not_asked(self):
        rig = _Rig(**_ASK)
        rig.bridge.card = FakeCard()  # no Synonyms or Antonyms
        rig.show_answer()

        # Start listening after, as always.
        assert rig.run() == [("wait", SETTLE_MS), ("listen",)]
        assert rig.aloud.asked == []

    def test_off_it_listens_after_start_listening_after(self):
        rig = _Rig()
        rig.show_answer()

        assert rig.run() == [("wait", SETTLE_MS), ("listen",)]

    def test_in_manual_the_press_is_answered_with_the_prompt(self):
        rig = _Rig(**_ASK, done_mode="manual")
        rig.show_answer()
        assert rig.run() == [] and rig.done.phase == IDLE

        rig.done.toggle()

        assert rig.run() == [
            ("wait", ASK_AFTER_MS),
            ("play", "prompt.mp3"),
            ("wait", 300),
            ("listen",),
        ]

    def test_a_press_while_it_asks_stops_its_clip_and_listens_at_once(self):
        rig = _Rig(**_ASK)
        rig.show_answer()
        rig.bridge.timers.pop(0)[1]()  # the settle
        rig.bridge.timers.pop(0)[1]()  # the pause: the prompt plays
        assert rig.bridge.playing and rig.done.phase == WAITING

        rig.done.toggle()

        assert rig.bridge.stops == 1 and rig.done.phase == LISTENING

    def test_ready_while_the_cards_audio_plays_again_it_waits_for_it_to_end(self):
        rig = _Rig(**_ASK)
        rig.aloud.defer = True
        rig.show_answer()
        rig.run()
        rig.gate.audio_starts()  # R: the card's audio again

        rig.aloud.deliver()
        assert rig.bridge.played == []
        rig.gate.audio_ends()
        rig.aloud.defer = False
        rig.timeline.clear()

        # The pause before it runs again from the audio's end.
        assert rig.run() == [
            ("wait", ASK_AFTER_MS),
            ("play", "prompt.mp3"),
            ("wait", 300),
            ("listen",),
        ]

    def test_leaving_the_card_while_it_is_made_says_nothing(self):
        rig = _Rig(**_ASK)
        rig.aloud.defer = True
        rig.show_answer()
        rig.run()

        rig.done.cancel()
        rig.aloud.deliver()
        rig.timeline.clear()

        assert rig.bridge.played == [] and rig.run() == []


class TestSayTheResultAndTheItem:
    def test_right_correct_a_pause_the_item_a_pause_then_the_next_card(self):
        rig = _Rig(**_RESULT)
        rig.show_answer()
        rig.run()

        rig.say("courageous")
        timeline = rig.run()

        assert _verdict(timeline) == CORRECT
        assert timeline[1:] == [
            ("wait", 200),
            ("play", "_omnia_tts_courageous.mp3"),
            ("wait", 200),
            ("move on",),
        ]
        # The item the learner matched, in the items' language, made only when asked to.
        assert rig.aloud.items == [("courageous", "en", False)]

    def test_it_never_moves_on_before_the_items_sound_has_ended(self):
        rig = _Rig(**_RESULT)
        rig.show_answer()
        rig.run()
        rig.say("cowardly")
        rig.end_clip()  # "Correct"
        rig.bridge.fire_all_timers()  # the settle
        rig.bridge.fire_all_timers()  # 0.2 s: the item plays

        rig.bridge.fire_all_timers()

        assert rig.bridge.playing and rig.bridge.default_answers == 0

    def test_auto_flip_is_held_until_the_card_moves_on(self):
        rig = _Rig(**_RESULT)
        rig.show_answer()
        rig.run()

        rig.say("courageous")
        rig.run()

        # The hold ends with the answer: nothing to release.
        assert rig.bridge.answer_holds == [("hold", 7)]

    def test_wrong_incorrect_then_it_listens_again_as_before(self):
        rig = _Rig(**_RESULT)
        rig.show_answer()
        rig.run()

        rig.say("timid")
        timeline = rig.run()

        assert _verdict(timeline) == INCORRECT
        assert timeline[1:] == [("wait", SETTLE_MS), ("listen",)]
        assert rig.bridge.default_answers == 0 and rig.aloud.items == []

    def test_wrong_with_asking_on_listens_half_a_second_after_the_clip_unasked(self):
        rig = _Rig(**{**_RESULT, **_ASK})
        rig.show_answer()
        rig.run()

        rig.say("timid")
        timeline = rig.run()

        # "Incorrect", then the fixed half second (so the listen never hears its end).
        assert _verdict(timeline) == INCORRECT
        assert timeline[1:] == [("wait", AFTER_CLIP_MS), ("listen",)]
        assert rig.bridge.played.count("prompt.mp3") == 1

    def test_right_the_button_shows_the_item_heard_while_the_result_is_said(self):
        rig = _Rig(**_RESULT)
        rig.show_answer()
        rig.run()

        rig.say("courageous")
        assert rig.bridge.playing  # "Correct"
        heard = ButtonState(WAITING, "✓ courageous", "Heard: courageous")
        assert rig.button.states[-1] == heard
        rig.end_clip()
        rig.bridge.fire_all_timers()  # the settle
        rig.bridge.fire_all_timers()  # 0.2 s: the item's own sound plays
        assert rig.bridge.played[-1] == "_omnia_tts_courageous.mp3"
        assert rig.button.states[-1] == heard

        rig.run()

        assert rig.bridge.default_answers == 1
        assert rig.button.states[-1].phase == IDLE

    def test_wrong_the_button_shows_the_word_heard_until_it_listens_again(self):
        rig = _Rig(**_RESULT)
        rig.show_answer()
        rig.run()

        rig.say("timid")
        assert rig.bridge.playing  # "Incorrect"
        # The take was transcribed, and the button has left it for what was heard.
        assert rig.button.states[-2].phase == TRANSCRIBING
        assert rig.button.states[-1] == ButtonState(WAITING, "✗ timid", "Heard: timid")

        rig.run()

        assert rig.button.states[-1].phase == LISTENING

    def test_done_moves_on_without_a_result(self):
        rig = _Rig(**_RESULT)
        rig.show_answer()
        rig.run()

        rig.say("Done.")

        assert rig.timeline == [("move on",)]

    def test_a_missing_sound_is_skipped_and_the_card_still_moves_on(self):
        rig = _Rig(**_RESULT)
        rig.aloud.missing.add("courageous")
        rig.show_answer()
        rig.run()

        rig.say("courageous")
        timeline = rig.run()

        assert timeline[1:] == [("wait", 200), ("wait", 200), ("move on",)]

    def test_making_missing_sounds_is_asked_for_when_it_is_on(self):
        rig = _Rig(**_RESULT, done_aloud_make_sounds=True)
        rig.show_answer()
        rig.run()

        rig.say("courageous")
        rig.run()

        assert rig.aloud.items == [("courageous", "en", True)]

    def test_a_sound_still_being_made_is_waited_for(self):
        rig = _Rig(**_RESULT, done_aloud_make_sounds=True)
        rig.show_answer()
        rig.run()
        rig.aloud.defer = True

        rig.say("courageous")
        assert rig.run()[1:] == [("wait", 200)]

        rig.aloud.deliver()

        assert rig.run()[2:] == [
            ("play", "_omnia_tts_courageous.mp3"),
            ("wait", 200),
            ("move on",),
        ]

    def test_the_cards_audio_playing_while_the_sound_is_made_keeps_the_item(self):
        rig = _Rig(**_RESULT, done_aloud_make_sounds=True)
        rig.show_answer()
        rig.run()
        rig.aloud.defer = True
        rig.say("courageous")
        assert rig.run()[1:] == [("wait", 200)]  # the item's sound is being made

        rig.gate.audio_starts()  # the card's own audio starts and ends meanwhile
        rig.gate.audio_ends()
        rig.run()
        rig.aloud.deliver()

        timeline = rig.run()
        assert ("play", "_omnia_tts_courageous.mp3") in timeline
        assert timeline[-1] == ("move on",)

    def test_leaving_the_card_while_the_item_is_said_drops_the_rest(self):
        rig = _Rig(**_RESULT)
        rig.show_answer()
        rig.run()
        rig.say("courageous")

        rig.done.cancel()  # a key answered the card, the card changed, or the review ended

        rig.end_clip()
        rig.bridge.fire_all_timers()
        assert rig.bridge.played[1:] == [] and rig.bridge.default_answers == 0
        assert rig.bridge.answer_holds == [("hold", 7), ("release", 7)]

    def test_the_card_changed_while_its_sound_was_made(self):
        rig = _Rig(**_RESULT, done_aloud_make_sounds=True)
        rig.show_answer()
        rig.run()
        rig.aloud.defer = True
        rig.say("courageous")
        rig.run()

        rig.done.cancel()
        rig.aloud.deliver()

        assert rig.bridge.played[1:] == [] and rig.run()[-1] == ("wait", 200)
        assert rig.bridge.default_answers == 0


#: The ways a key or Auto Flip answers the card: both through the reviewer's own answer, which
#: is "transition" while the answer is saved, then ``reviewer_did_answer_card`` (the back's
#: ``cancel``) and the next card's question.
_ANSWERED = ("a key", "Auto Flip")


class TestNothingOfTheBackOutlivesIt:
    """The card changes while the prompt is being made, waits its turn or plays: nothing of the
    old back is heard after the change, and a clip of its own still playing is stopped.
    """

    @staticmethod
    def _answered(rig: _Rig, meanwhile=lambda: None) -> None:
        """The card is answered (``meanwhile`` happens while the answer is saved), then the
        next card's question shows and its own audio plays."""
        rig.bridge.side_value = "transition"
        meanwhile()
        rig.done.cancel()  # reviewer_did_answer_card
        TestNothingOfTheBackOutlivesIt._next_question(rig)

    @staticmethod
    def _next_question(rig: _Rig) -> None:
        """The next card's question shows (``reviewer_will_play_question_sounds``, then
        ``reviewer_did_show_question``), and its own audio plays."""
        rig.bridge.card = FakeCard(8)
        rig.bridge.side_value = "question"
        rig.done.cancel()
        rig.gate.audio_starts()

    @staticmethod
    def _later(rig: _Rig) -> None:
        """Whatever was still under way ends: the clip is made, the timers fire, the new
        card's audio ends."""
        rig.aloud.deliver()
        rig.bridge.fire_all_timers()
        rig.gate.audio_ends()
        rig.bridge.fire_all_timers()
        rig.bridge.fire_all_timers()

    @staticmethod
    def _making_the_prompt() -> _Rig:
        """A back whose prompt is still being made (a slow Sound model) when the card goes."""
        rig = _Rig(**_ASK)
        rig.aloud.defer = True
        rig.show_answer()
        rig.run()
        assert rig.done.phase == WAITING and rig.bridge.played == []
        return rig

    @pytest.mark.parametrize("way", _ANSWERED)
    def test_a_prompt_made_while_the_card_is_answered_is_never_said(self, way):
        rig = self._making_the_prompt()

        self._answered(rig, meanwhile=rig.aloud.deliver)
        self._later(rig)

        assert rig.bridge.played == []
        assert rig.done.phase == IDLE

    @pytest.mark.parametrize("way", _ANSWERED)
    def test_a_prompt_made_after_the_card_was_answered_is_never_said(self, way):
        rig = self._making_the_prompt()

        self._answered(rig)
        self._later(rig)

        assert rig.bridge.played == []

    @pytest.mark.parametrize("way", _ANSWERED)
    def test_a_prompt_whose_turn_comes_while_the_card_is_answered_is_never_said(
        self, way
    ):
        rig = _Rig(**_ASK)
        rig.show_answer()
        rig.bridge.fire_all_timers()  # the settle: the pause before the prompt is set

        self._answered(rig, meanwhile=rig.bridge.fire_all_timers)
        self._later(rig)

        assert rig.bridge.played == []

    @pytest.mark.parametrize("way", _ANSWERED)
    def test_a_prompt_still_playing_is_stopped_before_the_next_card_plays(self, way):
        rig = _Rig(**_ASK)
        rig.show_answer()
        rig.bridge.fire_all_timers()  # the settle
        rig.bridge.fire_all_timers()  # the pause: the prompt plays
        assert rig.bridge.playing and rig.bridge.played == ["prompt.mp3"]

        rig.bridge.side_value = "transition"
        rig.done.cancel()  # reviewer_did_answer_card
        assert rig.bridge.stops == 1  # before the next card's question plays its audio
        self._next_question(rig)
        self._later(rig)

        assert rig.bridge.played == ["prompt.mp3"] and rig.bridge.stops == 1

    def test_an_items_sound_still_playing_is_stopped_when_a_key_answers(self):
        rig = _Rig(**_RESULT)
        rig.show_answer()
        rig.run()
        rig.say("courageous")
        rig.end_clip()  # "Correct"
        rig.bridge.fire_all_timers()  # the settle
        rig.bridge.fire_all_timers()  # 0.2 s: the item's sound plays
        assert rig.bridge.played[-1] == "_omnia_tts_courageous.mp3"
        played = len(rig.bridge.played)

        self._answered(rig)
        self._later(rig)

        assert rig.bridge.stops == 1
        assert len(rig.bridge.played) == played and rig.bridge.default_answers == 0

    def test_moved_on_by_voice_the_prompt_made_later_is_never_said(self):
        rig = self._making_the_prompt()
        rig.done.toggle()  # a press: it listens at once, the prompt still being made
        assert rig.done.phase == LISTENING

        rig.say("Done.")
        assert rig.timeline == [("move on",)]
        self._answered(rig)
        self._later(rig)

        assert rig.bridge.played == []

    def test_the_next_question_shown_drops_a_prompt_being_made(self):
        rig = self._making_the_prompt()

        self._next_question(rig)
        self._later(rig)

        assert rig.bridge.played == [] and rig.done.phase == IDLE

    def test_the_next_question_shown_stops_a_prompt_still_playing(self):
        rig = _Rig(**_ASK)
        rig.show_answer()
        rig.bridge.fire_all_timers()  # the settle
        rig.bridge.fire_all_timers()  # the pause: the prompt plays

        self._next_question(rig)
        self._later(rig)

        assert rig.bridge.played == ["prompt.mp3"] and rig.bridge.stops == 1

    def test_the_prompt_is_never_started_on_a_question(self):
        rig = _Rig(**_ASK)
        rig.show_answer()
        rig.bridge.fire_all_timers()  # the settle

        # The next question is on screen, before any hook has told the back.
        rig.bridge.card = FakeCard(8)
        rig.bridge.side_value = "question"
        rig.bridge.fire_all_timers()
        self._later(rig)

        assert rig.bridge.played == [] and rig.done.phase == IDLE


class TestTriesAtTheItems:
    """ "Tries at most" (``done_tries``): a take with words naming no item is a try, a silence
    or a take with no words never is; once they are used up, the first item is the answer
    given and the card moves on."""

    def test_misses_count_and_silences_do_not(self):
        rig = _Rig(done_tries=2)
        rig.show_answer()
        rig.run()

        rig.say("timid")
        rig.silence(10)
        rig.say("")  # a noise with no words in it
        assert rig.run() == [("listen",)] and rig.bridge.default_answers == 0
        rig.say("happy")

        assert rig.bridge.default_answers == 1 and rig.bridge.played == []
        assert rig.bridge.tooltips[-1] == (
            "Not one of them — heard: “happy”. The answer is “courageous”."
        )
        assert "✗ happy" in [state.text for state in rig.button.states]

    def test_with_the_result_on_it_says_the_answer_is_then_the_item(self):
        rig = _Rig(done_tries=1, **_RESULT)
        rig.show_answer()
        rig.run()

        rig.say("timid")

        # No "Incorrect": "The answer is", the first item's own sound, then the next card.
        assert rig.run() == [
            ("wait", 200),
            ("play", "prompt.mp3"),
            ("wait", 200),
            ("play", "_omnia_tts_courageous.mp3"),
            ("wait", 200),
            ("move on",),
        ]
        assert rig.aloud.asked[-1] == "The answer is"

    def test_no_limit_keeps_listening(self):
        rig = _Rig(done_tries=0)
        rig.show_answer()
        rig.run()

        for word in ("timid", "brief", "happy", "small", "quiet"):
            rig.say(word)
            assert rig.run() == [("listen",)]

        assert rig.bridge.default_answers == 0

    def test_a_right_item_after_misses_is_correct_as_ever(self):
        rig = _Rig(done_tries=2, **_RESULT)
        rig.show_answer()
        rig.run()
        rig.say("timid")
        rig.run()

        rig.say("fearless")

        assert _verdict(rig.run()) == CORRECT
        assert rig.bridge.default_answers == 1

    def test_the_back_shown_again_counts_anew(self):
        rig = _Rig(done_tries=2)
        rig.show_answer()
        rig.run()
        rig.say("timid")
        rig.done.cancel()  # undone: the same card's back is shown again

        rig.show_answer()
        rig.run()
        rig.say("brief")

        assert rig.bridge.default_answers == 0
