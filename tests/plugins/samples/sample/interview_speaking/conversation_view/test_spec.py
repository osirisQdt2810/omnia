"""Tests for ``domain/thread_spec``: reading thread tags and fields, and the thread search."""

from __future__ import annotations

import types

from omnia.plugins.samples.sample.interview_speaking.conversation_view.config import (
    ConversationViewNoteType,
    ConversationViewSettings,
)
from omnia.plugins.samples.sample.interview_speaking.conversation_view.spec import (
    ThreadSpec,
)

_SPEC = ThreadSpec()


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
        note = _SPEC.read(1, ["Thread::Mock", "THREAD-STEP::2"], {})
        assert note.in_thread("mock")
        assert note.step == 2

    def test_a_step_that_is_not_a_number_counts_as_missing(self):
        note = _SPEC.read(1, ["thread::a", "thread-step::intro", "thread-part::1"], {})
        assert note.step is None

    def test_the_most_specific_prefix_wins(self):
        spec = ThreadSpec(step_prefix="thread::step::", part_prefix="thread::part::")
        note = spec.read(1, ["thread::a", "thread::step::2", "thread::part::1"], {})
        assert (note.threads, note.step, note.part) == (("a",), 2, 1)

    def test_a_child_tag_is_another_thread(self):
        note = _SPEC.read(1, ["thread::a::b"], {})
        assert not note.in_thread("a")

    def test_with_two_thread_tags_the_first_opens(self):
        # Anki keeps a note's tags in alphabetical order, so "first" is alphabetical.
        note = _SPEC.read(1, ["thread::mock", "thread::drill"], {})
        assert note.thread == "mock"
        assert _SPEC.thread_of(["thread::mock", "thread::drill"]) == "mock"

    def test_with_two_thread_tags_the_note_is_in_both(self):
        note = _SPEC.read(1, ["thread::mock", "thread::drill"], {})
        assert note.in_thread("mock") and note.in_thread("drill")


class TestTheSearchSuperset:
    """Anki's ``tag:`` search reads ``_`` and ``*`` as wildcards; the exact match trims it."""

    def test_an_underscore_matches_only_itself(self):
        lookalike = _SPEC.read(1, ["thread::axb"], {})
        assert not lookalike.in_thread("a_b")
        assert _SPEC.read(2, ["thread::a_b"], {}).in_thread("a_b")

    def test_a_star_matches_only_itself(self):
        lookalike = _SPEC.read(1, ["thread::abc"], {})
        assert not lookalike.in_thread("a*")
        assert _SPEC.read(2, ["thread::a*"], {}).in_thread("a*")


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


class TestFromSettings:
    def test_prefixes_and_fields_come_from_the_settings(self):
        settings = ConversationViewSettings(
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
        settings = ConversationViewSettings(thread_prefix="  ", answer_field="")
        spec = ThreadSpec.from_settings(settings)
        assert (spec.thread_prefix, spec.answer_field) == ("thread::", "Answer")

    def test_the_defaults(self):
        settings = ConversationViewSettings()
        assert ThreadSpec.from_settings(settings) == ThreadSpec()
        assert (settings.position, settings.show_later_turns) == ("card_slot", True)


class TestThreadTag:
    def test_the_prefix_and_the_id(self):
        assert _SPEC.thread_tag("mock-01") == "thread::mock-01"
        assert ThreadSpec(thread_prefix="conv::").thread_tag("a") == "conv::a"


class TestWithFields:
    """A note type's entry names its own fields; the tags stay the feature's (ADR-040)."""

    def test_the_entrys_fields_replace_the_spec_fields_only(self):
        spec = ThreadSpec(thread_prefix="conv::").with_fields(
            ConversationViewNoteType(question_field="Front", answer_field="Back")
        )

        assert spec.thread_prefix == "conv::"
        assert (spec.question_field, spec.answer_field, spec.fallback_field) == (
            "Front",
            "Back",
            "Back",
        )

    def test_a_blank_or_missing_name_reads_as_its_default(self):
        spec = _SPEC.with_fields(ConversationViewNoteType(question_field=" "))
        assert spec.question_field == "Prompt"
        assert _SPEC.with_fields(None) == _SPEC


class TestTheListsANoteCarries:
    def test_follow_ups_key_phrases_and_a_mocks_rubric(self):
        note = _SPEC.read(
            1,
            ["thread::a", "thread-step::1"],
            {
                "FollowUps": "Why? || <b>How?</b>",
                "KeyPhrases": "p99<br>replicas",
                "MockCard": "45",
                "Back": "clarify || size",
            },
        )
        assert note.follow_ups == ("Why?", "How?")
        assert note.key_phrases == ("p99", "replicas")
        assert note.mock and note.rubric == ("clarify", "size")
        assert note.has_conversation

    def test_a_note_that_is_not_a_mock_has_no_rubric(self):
        note = _SPEC.read(
            1, [], {"Back": "an answer || not a rubric", "FollowUps": "x"}
        )
        assert not note.mock and note.rubric == ()
        assert note.has_conversation and note.thread is None

    def test_a_cheap_check_of_the_follow_ups_field(self):
        assert _SPEC.lists_follow_ups({"FollowUps": "<br> Why?"})
        assert not _SPEC.lists_follow_ups({"FollowUps": "<br>"})

    def test_an_entry_names_the_list_fields(self):
        entry = types.SimpleNamespace(
            follow_ups_field="Next", mock_field="", rubric_field="R"
        )
        spec = _SPEC.with_fields(entry)
        assert (spec.follow_ups_field, spec.mock_field, spec.rubric_field) == (
            "Next",
            "MockCard",
            "R",
        )


class TestTheParts:
    def test_parts_split_only_by_bars_and_a_single_one_is_the_whole_answer(self):
        spec = ThreadSpec()
        parted = spec.read(
            1, (), {"Answer": "A b.", "Parts": "<b>One</b> || two<br>lines"}
        )
        single = spec.read(2, (), {"Answer": "Whole.", "Parts": "only one"})

        assert parted.parts == ("One", "two lines")
        assert parted.paragraphs == ("① One", "② two lines")
        assert single.paragraphs == ("Whole.",)
