"""The items typed instead of said on the back of a card (TODO 78), headless: the bar shows only
where "done" or an item would be listened for (after the back's audio, or over it with "while
the audio plays" ticked), and never opens the microphone; Enter is one take judged as a spoken
one (right, wrong, "done", a near miss that is not the item), and replies with Anki's
comparison against the closest item; Anki's typing keys are held only while the bar has the
keyboard; the switch acts at once; nothing of the bar outlives its back.

The card's own audio is the gate's, started and ended by the test; Omnia's clips go through the
bridge's player, which keeps the gate busy until the test ends them.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any, Optional

import pytest

from omnia.plugins.reviewing.voice_answer.config import VoiceAnswerSettings
from omnia.plugins.reviewing.voice_answer.feedback.verdict import (
    CORRECT,
    INCORRECT,
    VerdictClips,
)
from omnia.plugins.reviewing.voice_answer.listening.card_reader import CardReader
from omnia.plugins.reviewing.voice_answer.listening.moving_on import BackListener
from omnia.plugins.reviewing.voice_answer.listening.moving_on.listener import (
    TYPED_RIGHT_MS,
    TYPING,
)
from omnia.plugins.reviewing.voice_answer.listening.voice_result import VoiceResult
from omnia.plugins.reviewing.voice_answer.matching.checker import AnswerChecker
from omnia.plugins.reviewing.voice_answer.matching.reference import ModelAnswer
from omnia.plugins.reviewing.voice_answer.panel.record_button import (
    ButtonState,
    RecordButton,
)
from omnia.plugins.reviewing.voice_answer.panel.view import IDLE, LISTENING, WAITING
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
_RESULT = {"done_aloud": True, "done_aloud_result": True}
#: What the bar's script is told to draw, and to take away.
_SHOW, _REMOVE = 'getElementById("qa")', 'getElementById("omnia-typed")'


class _Button(RecordButton):
    def __init__(self) -> None:
        self.states: list[ButtonState] = []

    def draw(self, state=None) -> str:
        return ""

    def push(self, state) -> None:
        self.states.append(state)


class _Aloud:
    """The prompt and the items' sounds, each ready at once."""

    def prompt(self, words: str, then, own=None) -> None:
        then(Path("prompt.mp3"))

    def item(self, item: str, language: str, make: bool, then, own=None) -> None:
        then(Path(f"_omnia_tts_{item}.mp3"))


class _Bridge(FakeBridge):
    """The bridge, whose player keeps the gate busy (Omnia's own clip) until the test ends it."""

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
    Antonyms, "Say a word to move on" on, the items typed (``keyboard``) on this computer;
    ``first`` is what its first spoken answer heard (None: not answered by voice); ``hide``:
    the note type ticks "Hide"."""

    def __init__(
        self,
        *,
        keyboard: bool = True,
        first: Optional[str] = None,
        hide: bool = False,
        **values: Any,
    ) -> None:
        values = {"done_enabled": True, **values}
        settings = VoiceAnswerSettings(**values)
        self.keyboard = keyboard
        self.gate = FakeGate()
        self.bridge = _Bridge(self.gate)
        self.bridge.card = FakeCard(
            fields={
                "Word": "brave",
                "Synonyms": "courageous<br>fearless",
                "Antonyms": "cowardly",
            }
        )
        self.recorder = FakeRecorder()
        self.listener = FakeListener()
        note_type = {"done_items": _SOURCES, "done_hide_items": hide}
        section = scoped_section(note_type=note_type, **values)
        reader = CardReader(settings, self.bridge, scoped(section))
        checker = AnswerChecker(settings, embedder=lambda: None, llm=lambda: None)
        self.first = None if first is None else _first(checker, first)
        self.done = BackListener(
            settings,
            bridge=self.bridge,
            card=reader,
            recorder=self.recorder,
            listener=self.listener,
            gate=self.gate,
            transcriber=lambda **_pin: FakeSTT(""),
            button=_Button(),
            checker=checker,
            result_for=lambda _card: self.first,
            clips=VerdictClips(Path("clips"), Path("cache")),
            aloud=_Aloud(),
            keyboard=lambda _round: self.keyboard,
        )

    def show_answer(self) -> None:
        self.done.on_answer(self.bridge.card)

    def run(self) -> None:
        """Each clip of Omnia's ends and each timer fires in turn, until it waits for an item,
        listens, or moves on."""
        while self.done.phase not in (TYPING, LISTENING) and not (
            self.bridge.default_answers
        ):
            if self.bridge.playing:
                self.end_clip()
                continue
            if not self.bridge.timers:
                break
            _ms, callback = self.bridge.timers.pop(0)
            callback()

    def end_clip(self) -> None:
        self.bridge.playing = False
        self.gate.audio_ends()

    def bar_shown(self) -> bool:
        return any(_SHOW in js for js in self.bridge.evals)

    def bar_removed(self) -> bool:
        return any(_REMOVE in js and _SHOW not in js for js in self.bridge.evals)

    def said(self) -> list[str]:
        """The verdicts Omnia's clips said, in order (item sounds and prompts aside)."""
        names = [Path(path).name for path in self.bridge.played]
        return [v for name in names for v, said in _SAID.items() if name in said]


def _first(checker: AnswerChecker, heard: str) -> VoiceResult:
    """The first spoken answer to "brave", checked as the question's take checks it."""
    answer = ModelAnswer("brave")
    report = checker.first(heard, answer, "en")
    return VoiceResult.taken(
        7, heard, None, report=report, answer=answer, language="en"
    )


class TestWhenTheBarShows:
    def test_after_the_backs_audio_where_it_would_listen(self):
        rig = _Rig()
        rig.gate.quiet = False  # the back plays its audio
        rig.show_answer()
        assert not rig.bar_shown()

        rig.gate.audio_ends()
        rig.run()

        assert rig.done.phase == TYPING and rig.bar_shown()

    def test_never_opens_the_microphone(self):
        rig = _Rig()
        rig.show_answer()
        rig.run()

        assert rig.recorder.starts == 0 and rig.listener.starts == 0

    def test_said_on_this_computer_it_listens_as_before(self):
        rig = _Rig(keyboard=False)
        rig.show_answer()
        rig.run()

        assert rig.done.phase == LISTENING and not rig.bar_shown()

    def test_saying_it_again_stays_spoken(self):
        rig = _Rig(first="timid", say_again_when_wrong=True, say_again_overlap=False)
        rig.show_answer()
        rig.run()

        assert rig.done.phase == LISTENING and not rig.bar_shown()

    def test_in_manual_it_shows_on_the_press(self):
        rig = _Rig(done_mode="manual")
        rig.show_answer()
        rig.run()
        assert rig.done.phase == IDLE and not rig.bar_shown()

        rig.done.toggle()

        assert rig.done.phase == TYPING and rig.bar_shown()

    def test_the_bar_says_what_to_type(self):
        rig = _Rig()
        rig.show_answer()
        rig.run()

        assert '"placeholder": "Type an item\\u2026"' in rig.bridge.evals[-1]


class TestEnter:
    def test_an_item_moves_on_after_correct_and_its_sound(self):
        rig = _Rig(**_RESULT)
        rig.show_answer()
        rig.run()

        reply = rig.done.typed("fearless")

        assert reply["ok"] and reply["right"]
        rig.run()
        assert rig.said() == [CORRECT]
        assert "_omnia_tts_fearless.mp3" in [Path(p).name for p in rig.bridge.played]
        assert rig.bridge.default_answers == 1

    def test_a_right_item_with_nothing_said_shows_its_comparison_first(self):
        rig = _Rig()
        rig.show_answer()
        rig.run()

        rig.done.typed("cowardly")

        assert rig.bridge.default_answers == 0
        waits = []
        while rig.bridge.timers and not rig.bridge.default_answers:
            ms, callback = rig.bridge.timers.pop(0)
            waits.append(ms)
            callback()
        assert TYPED_RIGHT_MS in waits and rig.bridge.default_answers == 1

    @pytest.mark.parametrize("aloud", [False, True])
    def test_the_card_waits_as_long_as_it_is_told(self, aloud):
        """ "Wait before the next card": in place of the short look, and after what is read back."""
        rig = _Rig(done_next_after_seconds=0.5, **(_RESULT if aloud else {}))
        rig.show_answer()
        rig.run()

        rig.done.typed("fearless" if aloud else "cowardly")
        waits = []
        while not rig.bridge.default_answers:
            if rig.bridge.playing:
                rig.end_clip()
                continue
            ms, callback = rig.bridge.timers.pop(0)
            waits.append(ms)
            callback()

        assert 500 in waits and TYPED_RIGHT_MS not in waits
        assert rig.bridge.default_answers == 1

    def test_another_word_says_incorrect_and_waits_for_another_try(self):
        rig = _Rig(**_RESULT)
        rig.show_answer()
        rig.run()

        reply = rig.done.typed("timid")

        assert reply["ok"] and not reply["right"]
        assert rig.said() == [INCORRECT] and rig.bridge.default_answers == 0
        rig.run()
        assert rig.done.phase == TYPING

    def test_another_word_is_never_said_back_in_a_tooltip(self):
        rig = _Rig()
        rig.show_answer()
        rig.run()

        rig.done.typed("timid")

        assert rig.bridge.tooltips == []

    def test_done_moves_on(self):
        rig = _Rig()
        rig.show_answer()
        rig.run()

        assert rig.done.typed("done")["right"]
        rig.run()
        rig.bridge.fire_all_timers()
        assert rig.bridge.default_answers == 1

    def test_another_form_moves_on_a_misspelling_does_not(self):
        # Judged as the card's own answer: the item itself (stemmed), never a near miss.
        rig = _Rig()
        rig.show_answer()
        rig.run()

        # Close enough for a voice, never for a keyboard.
        for near in ("corageous", "fearles"):
            assert not rig.done.typed(near)["right"], near
        assert rig.done.typed("Cowardly!")["right"]

    def test_with_the_acoustic_check_on_a_typed_word_is_judged_by_answer_match_alone(
        self,
    ):
        # No audio to weigh: "fearful" stays itself, and is no item.
        rig = _Rig(hint_strength="acoustic")
        rig.show_answer()
        rig.run()

        assert not rig.done.typed("fearful")["right"]
        assert rig.done.typed("fearless")["right"]

    def test_it_is_compared_with_the_closest_item(self):
        rig = _Rig()
        rig.show_answer()
        rig.run()

        reply = rig.done.typed("cowardli")

        assert rig.bridge.compared[-1] == ("cowardly", "cowardli")
        # Anki's ids made classes: the back of a typing card keeps its own #typeans.
        assert "typeans" not in reply["compare"].replace("omnia-typed-compare", "")
        assert 'class="omnia-typed-compare"' in reply["compare"]

    @pytest.mark.parametrize("pick", ["fearless", "courageous"])
    def test_a_list_moves_on_with_each_word_in_its_own_colour(self, pick, monkeypatch):
        offered: list[list[str]] = []
        monkeypatch.setattr(
            "omnia.plugins.reviewing.voice_answer.listening.answer_side.setup.random.choice",
            lambda named: offered.append(named) or pick,
        )
        rig = _Rig(**_RESULT)
        rig.show_answer()
        rig.run()

        reply = rig.done.typed("happy,fearless, courageous , timid & shy")

        assert reply["right"] and rig.bridge.compared == []
        assert reply["compare"] == (
            '<code class="omnia-typed-compare"><span class="typeBad">happy</span>, '
            '<span class="typeGood">fearless</span>, '
            '<span class="typeGood">courageous</span>, '
            '<span class="typeBad">timid &amp; shy</span></code>'
        )
        # What is read back is one of the green words, at random.
        assert offered[-1] == ["fearless", "courageous"]
        rig.run()
        read = [Path(clip).name for clip in rig.bridge.played]
        assert [name for name in read if name.startswith("_omnia_tts_")] == [
            f"_omnia_tts_{pick}.mp3"
        ]

    def test_a_list_out_of_tries_shows_the_answer_under_it(self):
        rig = _Rig(done_tries=1)
        rig.show_answer()
        rig.run()

        reply = rig.done.typed("happy, glad")

        assert not reply["right"]
        assert reply["compare"].endswith(
            '<span class="typeBad">glad</span><br><span class="omnia-typed-arrow">&darr;'
            '</span><br><span class="typeGood">courageous</span></code>'
        )

    def test_typed_over_its_own_clip_stops_it_and_is_judged(self):
        rig = _Rig(**_RESULT)
        rig.show_answer()
        rig.run()
        rig.done.typed("timid")  # "Incorrect" plays
        assert rig.done.phase == WAITING and rig.bridge.playing

        reply = rig.done.typed("fearless")

        assert reply["right"] and rig.bridge.stops >= 1

    def test_refused_when_nothing_waits_for_it(self):
        rig = _Rig(keyboard=False)
        rig.show_answer()
        rig.run()

        assert rig.done.typed("fearless") == {"ok": False}
        assert rig.bridge.default_answers == 0

    def test_refused_once_it_moves_on(self):
        rig = _Rig(**_RESULT)
        rig.show_answer()
        rig.run()
        rig.done.typed("fearless")

        assert rig.done.typed("cowardly") == {"ok": False}

    def test_an_empty_enter_is_nothing(self):
        rig = _Rig()
        rig.show_answer()
        rig.run()

        assert rig.done.typed("   ") == {"ok": False}
        assert rig.done.phase == TYPING


class TestTheKeys:
    def test_held_while_the_bar_has_the_keyboard(self):
        rig = _Rig()
        rig.show_answer()
        rig.run()

        rig.done.typing_focus(True)

        assert rig.bridge.typing_keys_held

    def test_esc_or_a_click_elsewhere_gives_them_back(self):
        rig = _Rig()
        rig.show_answer()
        rig.run()
        rig.done.typing_focus(True)

        rig.done.typing_focus(False)

        assert not rig.bridge.typing_keys_held

    def test_never_held_without_a_bar_waiting(self):
        rig = _Rig(keyboard=False)
        rig.show_answer()
        rig.run()

        rig.done.typing_focus(True)

        assert not rig.bridge.typing_keys_held

    def test_given_back_and_the_bar_gone_when_the_card_is_left(self):
        rig = _Rig()
        rig.show_answer()
        rig.run()
        rig.done.typing_focus(True)

        rig.done.cancel()

        assert not rig.bridge.typing_keys_held and rig.bar_removed()
        assert rig.done.typed("fearless") == {"ok": False}

    def test_given_back_when_it_moves_on(self):
        rig = _Rig()
        rig.show_answer()
        rig.run()
        rig.done.typing_focus(True)
        rig.done.typed("fearless")

        rig.run()
        rig.bridge.fire_all_timers()

        assert rig.bridge.default_answers == 1 and not rig.bridge.typing_keys_held


class TestTheSwitch:
    def test_to_voice_the_bar_goes_and_it_listens(self):
        rig = _Rig()
        rig.show_answer()
        rig.run()
        rig.done.typing_focus(True)

        rig.keyboard = False
        rig.done.switched()

        assert rig.done.phase == LISTENING and rig.bar_removed()
        assert not rig.bridge.typing_keys_held

    def test_to_keyboard_the_microphone_closes_and_the_bar_shows(self):
        rig = _Rig(keyboard=False)
        rig.show_answer()
        rig.run()

        rig.keyboard = True
        rig.done.switched()

        assert rig.done.phase == TYPING and not rig.listener.listening
        assert rig.bar_shown()

    def test_nothing_starts_where_nothing_was_listening(self):
        rig = _Rig(done_mode="manual")
        rig.show_answer()

        rig.done.switched()

        assert rig.done.phase == IDLE and not rig.bar_shown()


class TestTriesAtTheItems:
    """ "Tries at most": a wrong item typed is a try; the last one gives the answer, shown
    against what was typed, and the card moves on."""

    def test_the_last_try_is_shown_against_the_first_item_then_it_moves_on(self):
        rig = _Rig(done_tries=2)
        rig.show_answer()
        rig.run()
        rig.done.typed("timid")
        rig.run()
        assert rig.done.phase == TYPING

        reply = rig.done.typed("bold")

        assert reply["ok"] and not reply["right"]
        assert rig.bridge.compared[-1] == ("courageous", "bold")
        assert rig.bridge.default_answers == 0  # the comparison shows first
        rig.run()
        assert rig.bridge.default_answers == 1

    def test_with_the_result_on_it_says_the_answer_not_incorrect(self):
        rig = _Rig(done_tries=1, **_RESULT)
        rig.show_answer()
        rig.run()

        rig.done.typed("timid")
        rig.run()

        played = [Path(p).name for p in rig.bridge.played]
        assert rig.said() == [] and played == [
            "prompt.mp3",
            "_omnia_tts_courageous.mp3",
        ]
        assert rig.bridge.default_answers == 1


def _fold_steps(rig: _Rig) -> list[str]:
    """The bar and the items' blocks, as the bridge was told of them, in order."""
    steps = []
    for js in rig.bridge.evals:
        if "omnia-folded-css" in js:
            steps.append("fold")
        elif "omnia-folded" in js:
            steps.append("unfold")
        elif _SHOW in js and "omnia-typed" in js:
            steps.append("bar")
    return steps


class TestHidingTheItems:
    """ "Hide" typed: the items' blocks fold (their "Show <field>" buttons
    drawn) right with the typing bar, never at the flip nor while the card's audio, a prompt
    or Say it again still run; a right item, the answer given or leaving shows them again.
    """

    def test_they_fold_with_the_bar_not_at_the_flip(self):
        rig = _Rig(hide=True, done_aloud=True)
        rig.gate.quiet = False  # the back plays its audio
        rig.show_answer()
        assert _fold_steps(rig) == []
        rig.gate.audio_ends()
        assert _fold_steps(rig) == []  # the prompt is still to be said

        rig.run()

        assert rig.done.phase == TYPING and _fold_steps(rig) == ["bar", "fold"]

    def test_never_while_saying_it_again(self):
        rig = _Rig(
            hide=True,
            first="timid",
            say_again_when_wrong=True,
            say_again_overlap=False,
        )
        rig.show_answer()
        rig.run()

        assert rig.done.phase == LISTENING and _fold_steps(rig) == []

    def test_they_show_by_themselves_with_the_bar_still_open(self):
        rig = _Rig(hide=True)
        rig.show_answer()
        rig.run()

        rig.bridge.fire_timers(3000)

        assert rig.done.phase == TYPING and _fold_steps(rig) == [
            "bar",
            "fold",
            "unfold",
        ]
        assert not rig.bar_removed()

    def test_a_right_item_shows_them_again(self):
        rig = _Rig(hide=True)
        rig.show_answer()
        rig.run()
        rig.done.typed("timid")
        rig.run()
        # Each bar of the step folds with it (a block folded already is left as it is).
        assert _fold_steps(rig) == ["bar", "fold", "bar", "fold"]

        rig.done.typed("cowardly")

        assert _fold_steps(rig)[-1] == "unfold" and rig.bridge.default_answers == 0

    def test_the_answer_given_after_the_tries_shows_them_again(self):
        rig = _Rig(hide=True, done_tries=1)
        rig.show_answer()
        rig.run()

        rig.done.typed("timid")

        assert _fold_steps(rig) == ["bar", "fold", "unfold"]

    def test_leaving_the_card_shows_them_again(self):
        rig = _Rig(hide=True)
        rig.show_answer()
        rig.run()

        rig.done.cancel()

        assert _fold_steps(rig) == ["bar", "fold", "unfold"]
        assert rig.bar_removed()
