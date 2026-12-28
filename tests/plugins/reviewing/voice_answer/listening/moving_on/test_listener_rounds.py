"""Round 2 on the back of a card (ADR-143), headless: an item of round 1 goes on to round 2
instead of the next card, each round with its own tries, prompt and hidden fields; "done" moves on
from either; a round with no items is skipped; the card is asked from round 1 when shown again.
"""

from __future__ import annotations

import json
import re

import pytest

from omnia.plugins.reviewing.voice_answer.listening.moving_on.listener import TYPING
from omnia.plugins.reviewing.voice_answer.panel.view import IDLE, LISTENING
from tests.plugins.reviewing.voice_answer.listening.moving_on.test_listener_aloud import (
    _ASK,
    _RESULT,
    _Rig,
)
from tests.plugins.reviewing.voice_answer.voice_fakes import FakeBridge

_SYN, _ANT = [{"field": "Synonyms"}], [{"field": "Antonyms"}]


def _rig(first=_SYN, second=_ANT, **values) -> _Rig:
    """Synonyms (courageous, fearless), then Antonyms (cowardly)."""
    note_type = {"done_items": first, "done2_items": second}
    note_type |= {k: values.pop(k) for k in list(values) if "hide" in k}
    rig = _Rig(note_type=note_type, **{"done2_enabled": True, **values})
    rig.show_answer()
    rig.run()
    return rig


def _moved_on(rig: _Rig) -> bool:
    return rig.bridge.default_answers == 1


class TestTheRounds:
    def test_an_item_of_each_then_the_next_card(self):
        rig = _rig()

        rig.say("courageous")
        rig.run()
        assert not _moved_on(rig) and rig.done.phase == LISTENING
        assert rig.bridge.tooltips[-1] == "Round 2: one more item, from Antonyms"

        rig.say("fearless")  # an item of round 1 is none of round 2
        rig.run()
        assert not _moved_on(rig)

        rig.say("cowardly")
        rig.run()
        assert _moved_on(rig) and rig.done.phase == IDLE

    def test_off_the_first_item_moves_on(self):
        rig = _rig(done2_enabled=False)
        rig.say("courageous")
        rig.run()

        assert _moved_on(rig)

    @pytest.mark.parametrize("before", [[], ["courageous"]])
    def test_done_moves_on_from_either(self, before):
        rig = _rig()
        for word in [*before, "done"]:
            rig.say(word)
            rig.run()

        assert _moved_on(rig)

    def test_done_can_be_refused_in_round_two_alone(self):
        rig = _rig(done2_word_too=False)
        rig.say("courageous")
        rig.run()
        rig.say("done")
        rig.run()

        assert not _moved_on(rig)

    @pytest.mark.parametrize(
        ("first", "second", "word"),
        [
            (_SYN, [{"field": "Word (family)"}], "courageous"),  # nothing in round 2
            ([], _ANT, "cowardly"),  # nothing in round 1: straight to round 2
        ],
    )
    def test_a_round_with_no_items_is_skipped(self, first, second, word):
        rig = _rig(first, second)
        rig.say(word)
        rig.run()

        assert _moved_on(rig)

    def test_the_item_said_does_not_count_twice(self):
        rig = _rig(second=_SYN)
        rig.say("courageous")
        rig.run()
        rig.say("courageous")
        rig.run()
        assert not _moved_on(rig)

        rig.say("fearless")
        rig.run()
        assert _moved_on(rig)

    def test_unless_it_is_the_only_one(self):
        rig = _rig(_ANT, _ANT)
        for _ in range(2):
            assert not _moved_on(rig)
            rig.say("cowardly")
            rig.run()

        assert _moved_on(rig)

    def test_shown_again_it_starts_from_round_one(self):
        rig = _rig()
        rig.say("courageous")
        rig.run()

        rig.show_answer()
        rig.run()
        rig.say("cowardly")
        rig.run()

        assert not _moved_on(rig)

    def test_after_an_idle_pause_a_press_goes_on_in_round_two(self):
        rig = _rig()
        rig.say("courageous")
        rig.run()
        rig.silence(3600)
        assert rig.done.phase == IDLE

        rig.done.toggle()
        rig.say("cowardly")
        rig.run()

        assert _moved_on(rig)


class TestTries:
    def test_each_round_counts_its_own(self):
        rig = _rig(done_tries=2, done2_tries=2)
        for word in ("table", "courageous", "table"):
            rig.say(word)
            rig.run()
        assert not _moved_on(rig)

        rig.say("chair")
        rig.run()
        assert _moved_on(rig)

    @pytest.mark.parametrize(("when", "moves_on"), [("always", False), ("right", True)])
    def test_round_one_out_of_tries(self, when, moves_on):
        rig = _rig(done_tries=1, done2_when=when)
        rig.say("table")
        rig.run()

        assert _moved_on(rig) is moves_on
        if not moves_on:
            # The answer given and what is asked now, in one line.
            assert "The answer is “courageous”. Round 2" in rig.bridge.tooltips[-1]


class TestSpokenAloud:
    def test_the_item_is_said_then_round_two_is_asked_for(self):
        rig = _rig(**{**_ASK, **_RESULT})
        rig.say("courageous")
        played = [step[1] for step in rig.run() if step[0] == "play"]

        assert played[1:] == ["_omnia_tts_courageous.mp3", "prompt.mp3"]
        assert rig.aloud.asked[-1] == "Say an antonym, or done, to move on"
        assert rig.done.phase == LISTENING and not _moved_on(rig)

    def test_auto_flip_is_held_between_the_rounds_and_let_go_after(self, monkeypatch):
        calls: list[str] = []
        monkeypatch.setattr(
            FakeBridge, "hold_auto_flip_answer", lambda self, _id: calls.append("hold")
        )
        monkeypatch.setattr(
            FakeBridge,
            "release_auto_flip_answer",
            lambda self, _id: calls.append("release"),
        )
        rig = _rig(**_RESULT)
        rig.say("courageous")
        assert calls == ["hold"]
        rig.run()

        assert calls == ["hold", "release"]


def _folded(rig: _Rig) -> list[str]:
    """The fields folded by the last fold or unfold run on the page."""
    for js in reversed(rig.bridge.evals):
        if "omnia-folded-css" in js:
            [spec] = re.findall(r'"labels": (\{.*?\})', js)
            return list(json.loads(spec))
        if "_omniaShown = null" in js:
            return []
    return []


class TestHide:
    """Each round hides its own fields only, when it asks, until its seconds or its end."""

    def test_round_one_hides_its_own_field_alone(self):
        rig = _rig(done_hide_items=True, done2_hide_items=True, **_RESULT)
        assert _folded(rig) == ["Synonyms"]

        rig.say(
            "courageous"
        )  # round 1 is over: its field shows, round 2's folds as it asks
        assert _folded(rig) == []
        rig.run()
        assert _folded(rig) == ["Antonyms"]

        rig.say("cowardly")
        rig.run()
        assert _folded(rig) == []

    def test_a_round_with_no_tick_hides_nothing(self):
        rig = _rig(done2_hide_items=True)
        assert _folded(rig) == []

        rig.say("courageous")
        rig.run()
        assert _folded(rig) == ["Antonyms"]

    def test_each_round_has_seconds_of_its_own(self):
        rig = _rig(done_hide_items=True, done2_hide_items=True, done2_hide_seconds=8)
        rig.bridge.fire_timers(3000)
        assert _folded(rig) == []

        rig.say("courageous")
        rig.run()
        assert _folded(rig) == ["Antonyms"]
        rig.bridge.fire_timers(8000)
        assert _folded(rig) == []

    def test_a_field_of_both_rounds_shows_between_them_and_folds_again(self):
        both = {"done_hide_items": True, "done2_hide_items": True}
        rig = _rig(second=[*_SYN, *_ANT], **both, **_RESULT)
        assert _folded(rig) == ["Synonyms"]
        rig.say("courageous")
        assert _folded(rig) == []
        rig.run()

        assert _folded(rig) == ["Synonyms", "Antonyms"]


class TestTyped:
    def test_round_two_has_a_bar_of_its_own(self):
        rig = _rig(done_answer_by="keyboard")
        assert rig.done.typed("courageous")["right"] is True
        rig.run()
        bars = [js for js in rig.bridge.evals if "omnia-typed" in js]
        assert 'getElementById("qa")' in bars[-1]  # drawn again
        assert 'getElementById("qa")' not in bars[-2]  # the one that held the item went

        assert not _moved_on(rig)
        rig.done.typed("cowardly")
        rig.run()
        assert _moved_on(rig)

    def test_enter_again_on_the_right_item_is_no_take_of_round_two(self):
        rig = _rig(done_answer_by="keyboard", done2_tries=1)
        rig.done.typed("courageous")

        assert rig.done.typed("courageous") == {"ok": False}
        rig.run()
        assert not _moved_on(rig)


class TestEachItsOwnWay:
    """A round is said or typed whatever the other is: only its own way shows."""

    def test_typed_then_said(self):
        rig = _rig(done_answer_by="keyboard", done2_answer_by="voice")
        assert rig.done.phase == TYPING and not rig.recorder.recording
        rig.done.typed("courageous")
        assert not rig.recorder.recording  # the comparison is seen first
        rig.run()

        assert rig.done.phase == LISTENING
        bars = [js for js in rig.bridge.evals if "omnia-typed" in js]
        assert 'getElementById("qa")' not in bars[-1]  # round 1's bar went
        assert rig.done.typed("cowardly") == {"ok": False}

        rig.say("cowardly")
        rig.run()
        assert _moved_on(rig)

    def test_said_then_typed(self):
        rig = _rig(done_answer_by="voice", done2_answer_by="keyboard")
        assert rig.done.phase == LISTENING
        rig.say("courageous")
        rig.run()

        assert rig.done.phase == TYPING and not rig.recorder.recording
        assert rig.done.typed("cowardly")["right"] is True
        rig.run()
        assert _moved_on(rig)

    def test_with_nothing_in_round_one_the_way_is_round_twos(self):
        rig = _rig([], _ANT, done_answer_by="voice", done2_answer_by="keyboard")

        assert rig.done.phase == TYPING


class TestBetweenTheRounds:
    def test_the_cards_audio_starting_then_does_not_drop_the_items_sound(self):
        rig = _rig(private_output=True, speak_at_once=False, **_RESULT)
        rig.say("courageous")
        rig.end_clip()  # "Correct"
        rig.gate.audio_starts()  # the template's next clip
        for _ms, callback in list(rig.bridge.timers):
            callback()
        assert rig.done.phase != LISTENING

        rig.bridge.timers.clear()
        rig.gate.audio_ends()
        rig.run()
        assert [item for item, *_ in rig.aloud.items] == ["courageous"]
        assert rig.done.phase == LISTENING

    def test_a_microphone_that_fails_then_lets_auto_flip_go(self, monkeypatch):
        rig = _rig(**_RESULT)
        rig.say("courageous")
        monkeypatch.setattr(rig.done._takes, "record", lambda: "no microphone")
        rig.run()

        assert [call for call, _ in rig.bridge.answer_holds] == ["hold", "release"]

    def test_a_field_with_nothing_left_to_say_is_not_asked_for(self):
        rig = _rig(_ANT, [*_SYN, *_ANT], **_ASK)
        rig.say("cowardly")
        rig.run()

        assert rig.bridge.tooltips[-1] == "Round 2: one more item, from Synonyms"
        assert rig.aloud.asked[-1] == "Say a synonym, or done, to move on"
