"""Tests for Conversation View's pure logic: reading thread tags, ordering turns, spoilers."""

from __future__ import annotations

import json

import pytest

from omnia.core import i18n
from omnia.plugins.thread_view.config import ThreadViewSettings
from omnia.plugins.thread_view.logic import (
    ANSWER,
    LABELS,
    QUESTION,
    Conversation,
    LoadRequest,
    ThreadNote,
    ThreadSpec,
    button_payload,
)

_SPEC = ThreadSpec()


def _note(nid: int, *tags: str, prompt: str = "Q", answer: str = "", back: str = ""):
    fields = {"Prompt": prompt, "Answer": answer or f"A{nid}", "Back": back}
    return _SPEC.read(nid, ("thread::amazon", *tags), fields)


def _thread() -> list[ThreadNote]:
    """Three turns; turn 2's answer is in two parts; one practice variant in turn 2."""
    return [
        _note(1, "thread-step::01", "thread-part::1", prompt="Why us?"),
        _note(2, "thread-step::02", "thread-part::2", prompt="A project?"),
        _note(3, "thread-step::02", "thread-part::1", prompt="A project?"),
        _note(4, "thread-step::02", prompt="A project?", answer="whole answer"),
        _note(5, "thread-step::3", "thread-part::1", prompt="Questions?"),
    ]


def _payload(current: ThreadNote, side: str, *, show_later: bool = False) -> dict:
    return Conversation.of("amazon", _thread()).payload(
        current, side, show_later=show_later
    )


def _hidden(payload: dict) -> list[tuple[int, list[bool], bool]]:
    """``(step, [part hidden…], turn hidden)`` per turn."""
    return [
        (t["step"], [p["hidden"] for p in t["parts"]], t["hidden"])
        for t in payload["turns"]
    ]


class TestReadingTags:
    def test_step_and_part_read_numerically_padded_or_not(self):
        note = _SPEC.read(
            7, ["thread::a", "thread-step::03", "thread-part::10"], {"Answer": "x"}
        )
        assert (note.thread, note.step, note.part) == ("a", 3, 10)

    def test_a_note_without_a_thread_tag_has_no_button(self):
        assert _SPEC.thread_of(["vocab", "thread-step::1"]) is None
        assert _SPEC.thread_of(["vocab", "thread::interview-1"]) == "interview-1"

    def test_a_bare_prefix_names_no_thread(self):
        assert _SPEC.thread_of(["thread::"]) is None

    def test_a_tag_is_matched_without_case_as_anki_does(self):
        note = _SPEC.read(1, ["Thread::Amazon", "THREAD-STEP::2"], {})
        assert note.in_thread("amazon")
        assert note.step == 2

    def test_a_step_that_is_not_a_number_counts_as_missing(self):
        note = _SPEC.read(1, ["thread::a", "thread-step::intro", "thread-part::1"], {})
        assert note.step is None
        assert not note.is_content

    def test_the_most_specific_prefix_wins(self):
        spec = ThreadSpec(step_prefix="thread::step::", part_prefix="thread::part::")
        note = spec.read(1, ["thread::a", "thread::step::2", "thread::part::1"], {})
        assert (note.threads, note.step, note.part) == (("a",), 2, 1)

    def test_a_child_tag_is_another_thread(self):
        note = _SPEC.read(1, ["thread::a::b"], {})
        assert not note.in_thread("a")


class TestReadingFields:
    def test_the_answer_falls_back_when_empty(self):
        note = _SPEC.read(1, [], {"Prompt": "Q", "Answer": " ", "Back": "from back"})
        assert note.answer == "from back"

    def test_the_answer_falls_back_when_the_field_is_missing(self):
        assert _SPEC.read(1, [], {"Back": "b"}).answer == "b"

    def test_field_markup_is_read_as_plain_text(self):
        fields = {"Prompt": "<b>Why</b>&nbsp;us?", "Answer": "one<br>two[sound:a.mp3]"}
        note = _SPEC.read(1, [], fields)
        assert (note.question, note.answer) == ("Why us?", "one\ntwo")

    def test_script_markup_never_survives(self):
        note = _SPEC.read(1, [], {"Answer": "<script>alert(1)</script>hi"})
        assert "<" not in note.answer


class TestSettings:
    def test_prefixes_and_fields_come_from_the_settings(self):
        settings = ThreadViewSettings(
            thread_prefix="conv::",
            step_prefix="turn::",
            part_prefix="piece::",
            question_field="Front",
            answer_field="Reply",
            fallback_field="Extra",
        )
        spec = ThreadSpec.from_settings(settings)
        note = spec.read(
            1,
            ["conv::x", "turn::2", "piece::1", "thread::y"],
            {"Front": "q", "Reply": "", "Extra": "e"},
        )
        assert (note.threads, note.step, note.part) == (("x",), 2, 1)
        assert (note.question, note.answer) == ("q", "e")

    def test_a_blank_setting_reads_as_its_default(self):
        settings = ThreadViewSettings(thread_prefix="  ", answer_field="")
        spec = ThreadSpec.from_settings(settings)
        assert (spec.thread_prefix, spec.answer_field) == ("thread::", "Answer")

    def test_the_defaults(self):
        settings = ThreadViewSettings()
        assert ThreadSpec.from_settings(settings) == ThreadSpec()
        assert (settings.position, settings.show_later_turns) == ("top_left", False)

    def test_a_key_from_a_newer_build_is_kept(self):
        # ADR-010: the section syncs; a key this build does not know must round-trip.
        settings = ThreadViewSettings.parse_obj({"future": 1, "position": "middle"})
        assert settings.dict()["future"] == 1


class TestSearch:
    def test_the_search_is_the_thread_tag(self):
        assert _SPEC.search("amazon-01") == '"tag:thread::amazon-01"'

    def test_quotes_and_backslashes_cannot_end_the_term(self):
        assert _SPEC.search('a"b\\c') == '"tag:thread::a\\"b\\\\c"'


class TestConversation:
    def test_turns_and_parts_are_in_numeric_order(self):
        notes = [
            _note(1, "thread-step::10", "thread-part::1"),
            _note(2, "thread-step::2", "thread-part::10"),
            _note(3, "thread-step::02", "thread-part::9"),
        ]
        conversation = Conversation.of("amazon", notes)
        assert [t.step for t in conversation.turns] == [2, 10]
        assert [p.number for p in conversation.turns[0].parts] == [9, 10]

    def test_a_shared_question_is_shown_once(self):
        turn = Conversation.of("amazon", _thread()).turns[1]
        assert turn.questions == ("A project?",)
        assert [p.text for p in turn.parts] == ["A3", "A2"]

    def test_notes_without_a_part_tag_are_never_listed(self):
        turns = Conversation.of("amazon", _thread()).turns
        texts = [p.text for t in turns for p in t.parts]
        assert "whole answer" not in texts
        assert 4 not in [p.note_id for t in turns for p in t.parts]

    def test_a_note_without_a_step_tag_is_left_out(self):
        notes = [
            _note(1, "thread-part::1"),
            _note(2, "thread-step::1", "thread-part::1"),
        ]
        turns = Conversation.of("amazon", notes).turns
        assert [p.note_id for t in turns for p in t.parts] == [2]

    def test_another_threads_notes_are_left_out(self):
        other = _SPEC.read(
            9,
            ["thread::amazon::x", "thread-step::1", "thread-part::1"],
            {"Answer": "o"},
        )
        turns = Conversation.of("amazon", [*_thread(), other]).turns
        assert 9 not in [p.note_id for t in turns for p in t.parts]

    def test_differing_questions_of_one_turn_are_all_kept(self):
        notes = [
            _note(1, "thread-step::1", "thread-part::1", prompt="Q one"),
            _note(2, "thread-step::1", "thread-part::2", prompt="Q two"),
            _note(3, "thread-step::1", "thread-part::3", prompt=""),
        ]
        assert Conversation.of("amazon", notes).turns[0].questions == ("Q one", "Q two")


class TestSpoilers:
    def test_question_side_hides_the_current_answer_and_later_turns(self):
        current = _thread()[2]  # turn 2, part 1
        assert _hidden(_payload(current, QUESTION)) == [
            (1, [False], False),
            (2, [True, True], False),
            (3, [True], True),
        ]

    def test_answer_side_shows_the_current_answer_and_hides_what_follows(self):
        current = _thread()[2]  # turn 2, part 1
        assert _hidden(_payload(current, ANSWER)) == [
            (1, [False], False),
            (2, [False, True], False),
            (3, [True], True),
        ]

    def test_earlier_parts_of_the_current_turn_stay_shown(self):
        current = _thread()[1]  # turn 2, part 2
        assert _hidden(_payload(current, QUESTION))[1] == (2, [False, True], False)

    def test_a_practice_variant_hides_its_whole_turn_on_the_question_side(self):
        variant = _thread()[3]  # turn 2, no part
        assert _hidden(_payload(variant, QUESTION))[1] == (2, [True, True], False)
        assert _hidden(_payload(variant, ANSWER))[1] == (2, [False, False], False)

    def test_show_later_turns_reveals_what_follows_but_not_this_cards_answer(self):
        current = _thread()[2]  # turn 2, part 1
        assert _hidden(_payload(current, QUESTION, show_later=True)) == [
            (1, [False], False),
            (2, [True, False], False),
            (3, [False], False),
        ]

    def test_the_current_turn_is_marked(self):
        payload = _payload(_thread()[0], QUESTION)
        assert [t["current"] for t in payload["turns"]] == [True, False, False]

    def test_a_card_without_a_step_hides_every_answer_until_shown(self):
        loose = _SPEC.read(8, ["thread::amazon"], {"Answer": "x"})
        question = _payload(loose, QUESTION)
        assert [t["current"] for t in question["turns"]] == [False, False, False]
        assert _hidden(question) == [
            (1, [True], False),
            (2, [True, True], False),
            (3, [True], False),
        ]
        assert not any(
            p for _s, parts, _h in _hidden(_payload(loose, ANSWER)) for p in parts
        )

    def test_the_payload_is_json_with_titles(self):
        payload = _payload(_thread()[0], ANSWER)
        assert json.loads(json.dumps(payload)) == payload
        assert payload["ok"] is True
        assert payload["turns"][2]["title"] == "Turn 3"
        assert payload["turns"][1]["questions"] == ["A project?"]


class TestButtonPayload:
    def test_carries_the_note_side_corner_and_every_label(self):
        payload = button_payload(42, ANSWER, "bottom_right")
        assert (payload["note_id"], payload["side"], payload["position"]) == (
            42,
            "answer",
            "bottom_right",
        )
        assert set(payload["labels"]) == set(LABELS)

    def test_an_unknown_corner_or_side_reads_as_the_default(self):
        payload = button_payload(1, "elsewhere", "middle")
        assert (payload["side"], payload["position"]) == ("question", "top_left")

    def test_the_labels_follow_the_interface_language(self):
        i18n.set_language("vi")
        labels = button_payload(1, QUESTION, "top_left")["labels"]
        assert labels["interviewer"] == "Người phỏng vấn:"
        assert labels["show_rest"] == "Xem phần còn lại"

    def test_the_turn_titles_follow_the_interface_language(self):
        i18n.set_language("vi")
        payload = _payload(_thread()[0], ANSWER)
        assert [t["title"] for t in payload["turns"]] == ["Lượt 1", "Lượt 2", "Lượt 3"]


class TestLoadRequest:
    @pytest.mark.parametrize(
        "args,expected",
        [
            (["12", "answer"], (12, "answer")),
            (["12"], (12, "question")),
            (["12", "elsewhere"], (12, "question")),
        ],
    )
    def test_reads_the_note_and_side(self, args, expected):
        request = LoadRequest.parse({"args": args})
        assert request is not None
        assert (request.note_id, request.side) == expected

    @pytest.mark.parametrize(
        "data", [{}, {"args": []}, {"args": ["-1"]}, {"args": ["x"]}, {"args": [3]}]
    )
    def test_refuses_a_malformed_message(self, data):
        assert LoadRequest.parse(data) is None
