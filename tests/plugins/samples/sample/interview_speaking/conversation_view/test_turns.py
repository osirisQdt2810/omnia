"""Tests for ``domain/conversation``: ordering turns and parts, and what each side hides."""

from __future__ import annotations

import json

from omnia.core.language import i18n
from omnia.core.reviewer.side import ANSWER, QUESTION
from omnia.plugins.samples.sample.interview_speaking.conversation_view.spec import (
    ThreadNote,
    ThreadSpec,
)
from omnia.plugins.samples.sample.interview_speaking.conversation_view.turns import (
    Conversation,
)

_SPEC = ThreadSpec()


def _note(nid: int, *tags: str, prompt: str = "Q", answer: str = "", back: str = ""):
    fields = {"Prompt": prompt, "Answer": answer or f"A{nid}", "Back": back}
    return _SPEC.read(nid, ("thread::mock", *tags), fields)


def _thread() -> list[ThreadNote]:
    """Three turns; turn 2's answer is in two parts; one practice variant in turn 2."""
    return [
        _note(1, "thread-step::01", "thread-part::1", prompt="Why us?"),
        _note(2, "thread-step::02", "thread-part::2", prompt="A project?"),
        _note(3, "thread-step::02", "thread-part::1", prompt="A project?"),
        _note(4, "thread-step::02", prompt="A project?", answer="whole answer"),
        _note(5, "thread-step::3", "thread-part::1", prompt="Questions?"),
    ]


def _turns(current: ThreadNote, side: str, *, show_later: bool = False) -> list:
    return Conversation.of("mock", _thread()).panel_turns(
        current, side, show_later=show_later
    )


def _hidden(turns: list) -> list[tuple[int, list[bool], bool]]:
    """``(step, [part hidden…], turn hidden)`` per turn."""
    return [(t["step"], [p["hidden"] for p in t["parts"]], t["hidden"]) for t in turns]


class TestConversation:
    def test_turns_and_parts_are_in_numeric_order(self):
        notes = [
            _note(1, "thread-step::10", "thread-part::1"),
            _note(2, "thread-step::2", "thread-part::10"),
            _note(3, "thread-step::02", "thread-part::9"),
        ]
        conversation = Conversation.of("mock", notes)
        assert [t.step for t in conversation.turns] == [2, 10]
        assert [p.number for p in conversation.turns[0].parts] == [9, 10]

    def test_a_shared_question_is_shown_once(self):
        turn = Conversation.of("mock", _thread()).turns[1]
        assert turn.questions == ("A project?",)
        assert [p.text for p in turn.parts] == ["A3", "A2"]

    def test_notes_without_a_part_tag_are_never_listed(self):
        turns = Conversation.of("mock", _thread()).turns
        texts = [p.text for t in turns for p in t.parts]
        assert "whole answer" not in texts
        assert 4 not in [p.note_id for t in turns for p in t.parts]

    def test_a_note_without_a_step_tag_is_left_out(self):
        notes = [
            _note(1, "thread-part::1"),
            _note(2, "thread-step::1", "thread-part::1"),
        ]
        turns = Conversation.of("mock", notes).turns
        assert [p.note_id for t in turns for p in t.parts] == [2]

    def test_another_threads_notes_are_left_out(self):
        other = _SPEC.read(
            9,
            ["thread::mock::x", "thread-step::1", "thread-part::1"],
            {"Answer": "o"},
        )
        turns = Conversation.of("mock", [*_thread(), other]).turns
        assert 9 not in [p.note_id for t in turns for p in t.parts]

    def test_a_wildcard_lookalike_found_by_the_search_is_left_out(self):
        # The tag search for thread::a_b also finds thread::axb; only a_b's notes are listed.
        notes = [
            _SPEC.read(
                1, ["thread::a_b", "thread-step::1", "thread-part::1"], {"Answer": "in"}
            ),
            _SPEC.read(
                2,
                ["thread::axb", "thread-step::1", "thread-part::2"],
                {"Answer": "out"},
            ),
        ]
        turns = Conversation.of("a_b", notes).turns
        assert [p.text for t in turns for p in t.parts] == ["in"]

    def test_a_note_with_two_thread_tags_is_listed_in_both(self):
        both = _SPEC.read(
            1,
            ["thread::mock", "thread::drill", "thread-step::1", "thread-part::1"],
            {"Answer": "shared"},
        )
        for thread in ("mock", "drill"):
            assert Conversation.of(thread, [both]).turns[0].parts[0].text == "shared"

    def test_differing_questions_of_one_turn_are_all_kept(self):
        notes = [
            _note(1, "thread-step::1", "thread-part::1", prompt="Q one"),
            _note(2, "thread-step::1", "thread-part::2", prompt="Q two"),
            _note(3, "thread-step::1", "thread-part::3", prompt=""),
        ]
        assert Conversation.of("mock", notes).turns[0].questions == ("Q one", "Q two")


class TestSpoilers:
    def test_question_side_hides_the_current_answer_and_later_turns(self):
        current = _thread()[2]  # turn 2, part 1
        assert _hidden(_turns(current, QUESTION)) == [
            (1, [False], False),
            (2, [True, True], False),
            (3, [True], True),
        ]

    def test_answer_side_shows_the_current_answer_and_hides_what_follows(self):
        current = _thread()[2]  # turn 2, part 1
        assert _hidden(_turns(current, ANSWER)) == [
            (1, [False], False),
            (2, [False, True], False),
            (3, [True], True),
        ]

    def test_earlier_parts_of_the_current_turn_stay_shown(self):
        current = _thread()[1]  # turn 2, part 2
        assert _hidden(_turns(current, QUESTION))[1] == (2, [False, True], False)

    def test_a_practice_variant_hides_its_whole_turn_on_the_question_side(self):
        variant = _thread()[3]  # turn 2, no part
        assert _hidden(_turns(variant, QUESTION))[1] == (2, [True, True], False)
        assert _hidden(_turns(variant, ANSWER))[1] == (2, [False, False], False)

    def test_show_later_turns_reveals_what_follows_but_not_this_cards_answer(self):
        current = _thread()[2]  # turn 2, part 1
        assert _hidden(_turns(current, QUESTION, show_later=True)) == [
            (1, [False], False),
            (2, [True, False], False),
            (3, [False], False),
        ]

    def test_the_current_turn_is_marked(self):
        turns = _turns(_thread()[0], QUESTION)
        assert [t["current"] for t in turns] == [True, False, False]

    def test_a_card_without_a_step_hides_every_answer_until_shown(self):
        loose = _SPEC.read(8, ["thread::mock"], {"Answer": "x"})
        question = _turns(loose, QUESTION)
        assert [t["current"] for t in question] == [False, False, False]
        assert _hidden(question) == [
            (1, [True], False),
            (2, [True, True], False),
            (3, [True], False),
        ]
        assert not any(
            p for _s, parts, _h in _hidden(_turns(loose, ANSWER)) for p in parts
        )

    def test_the_turns_are_json_with_titles(self):
        turns = _turns(_thread()[0], ANSWER)
        assert json.loads(json.dumps(turns)) == turns
        assert turns[2]["title"] == "Turn 3"
        assert turns[1]["questions"] == ["A project?"]


class TestInVietnamese:
    def test_the_turn_titles_follow_the_interface_language(self):
        i18n.set_language("vi")
        turns = _turns(_thread()[0], ANSWER)
        assert [t["title"] for t in turns] == ["Lượt 1", "Lượt 2", "Lượt 3"]
