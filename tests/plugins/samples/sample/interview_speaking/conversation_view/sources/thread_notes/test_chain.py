"""A conversation written as a chain of notes in one thread: steps, parts, listed follow-ups."""

from __future__ import annotations

from omnia.plugins.samples.sample.interview_speaking.conversation_view.sources import (
    ThreadNotesSource,
)
from omnia.plugins.samples.sample.interview_speaking.conversation_view.spec import (
    ThreadSpec,
)

_SPEC = ThreadSpec()
_SOURCE = ThreadNotesSource()


def _note(nid: int, *tags: str, prompt: str = "Q", answer: str = "", **fields: str):
    values = {"Prompt": prompt, "Answer": answer or f"A{nid}", **fields}
    return _SPEC.read(nid, ("thread::mock", *tags), values)


def _steps(notes, current=None):
    return _SOURCE.conversation(current or notes[0], notes).steps


class TestTheSteps:
    def test_steps_and_parts_are_in_numeric_order(self):
        notes = [
            _note(1, "thread-step::10", "thread-part::1"),
            _note(2, "thread-step::2", "thread-part::10"),
            _note(3, "thread-step::02", "thread-part::9"),
        ]
        steps = _steps(notes)
        assert [s.tag for s in steps] == [2, 10]
        assert [a.part for a in steps[0].answers] == [9, 10]

    def test_a_chain_of_answered_follow_ups_is_one_step_each(self):
        notes = [
            _note(1, "thread-step::01", prompt="Main?"),
            _note(2, "thread-step::02", prompt="Why?"),
            _note(3, "thread-step::03", prompt="And at scale?"),
        ]
        steps = _steps(notes)
        assert [s.questions for s in steps] == [
            ("Main?",),
            ("Why?",),
            ("And at scale?",),
        ]
        assert [[a.text for a in s.answers] for s in steps] == [["A1"], ["A2"], ["A3"]]

    def test_a_step_with_parts_lists_only_its_parted_notes(self):
        notes = [
            _note(2, "thread-step::02", "thread-part::2", prompt="A project?"),
            _note(3, "thread-step::02", "thread-part::1", prompt="A project?"),
            _note(4, "thread-step::02", prompt="A project?", answer="whole answer"),
        ]
        (step,) = _steps(notes)
        assert step.questions == ("A project?",)
        assert [a.text for a in step.answers] == ["A3", "A2"]
        assert step.note_ids == (3, 2)

    def test_a_step_without_parts_lists_every_note_its_answer_once(self):
        notes = [
            _note(5, "thread-step::03", prompt="Optimal?", answer="Say why."),
            _note(6, "thread-step::03", prompt="Optimal?", answer="Say why."),
        ]
        (step,) = _steps(notes)
        assert [a.text for a in step.answers] == ["Say why."]
        assert step.note_ids == (5, 6)

    def test_a_note_without_a_step_or_of_another_thread_is_left_out(self):
        other = _SPEC.read(9, ["thread::mock::x", "thread-step::1"], {"Answer": "o"})
        loose = _note(1, "thread-part::1")
        notes = [loose, _note(2, "thread-step::1"), other]
        assert [s.note_ids for s in _steps(notes, current=notes[1])] == [(2,)]

    def test_a_wildcard_lookalike_found_by_the_search_is_left_out(self):
        inside = _SPEC.read(1, ["thread::a_b", "thread-step::1"], {"Answer": "in"})
        lookalike = _SPEC.read(2, ["thread::axb", "thread-step::1"], {"Answer": "out"})
        steps = _SOURCE.conversation(inside, [inside, lookalike]).steps
        assert [a.text for s in steps for a in s.answers] == ["in"]

    def test_differing_questions_of_one_step_are_all_kept(self):
        notes = [
            _note(1, "thread-step::1", "thread-part::1", prompt="Q one"),
            _note(2, "thread-step::1", "thread-part::2", prompt="Q two"),
            _note(3, "thread-step::1", "thread-part::3", prompt=""),
        ]
        assert _steps(notes)[0].questions == ("Q one", "Q two")

    def test_key_phrases_and_mocks_ride_with_their_step(self):
        notes = [
            _note(1, "thread-step::1", KeyPhrases="queue || back pressure"),
            _note(2, "thread-step::2", MockCard="45", Back="clarify || size"),
        ]
        first, second = _steps(notes)
        assert first.key_phrases == ("queue", "back pressure") and not first.mock
        assert second.mock


class TestListedFollowUps:
    def test_a_listed_question_no_note_asks_comes_after_the_answered_steps(self):
        notes = [
            _note(1, "thread-step::1", prompt="Main?", FollowUps="Why? || Have you?"),
            _note(2, "thread-step::2", prompt="Why?", FollowUps="Have you? || Scale?"),
        ]
        steps = _steps(notes)
        assert [s.questions for s in steps] == [
            ("Main?",),
            ("Why?",),
            ("Have you?",),
            ("Scale?",),
        ]
        assert [s.answered for s in steps] == [True, True, False, False]
        assert steps[2].tag is None and steps[2].note_ids == ()

    def test_a_question_asked_by_a_note_is_never_listed_again(self):
        notes = [
            _note(1, "thread-step::1", prompt="Main?", FollowUps="why ? "),
            _note(2, "thread-step::2", prompt="Why?"),
        ]
        assert [s.questions for s in _steps(notes)] == [("Main?",), ("Why?",)]

    def test_a_current_note_outside_any_thread_has_no_conversation(self):
        alone = ThreadSpec().read(1, ["vocab"], {"Prompt": "Q"})
        assert _SOURCE.conversation(alone, [alone]).steps == ()
        assert not _SOURCE.owns(alone) and _SOURCE.thread(alone) is None


class TestAnAnswerWithParts:
    def test_one_notes_parts_are_listed_one_by_one_numbered(self):
        notes = [
            _note(
                1,
                "thread-step::01",
                Parts="Without a cache, reads stall. || The catch is staleness.",
            ),
            _note(2, "thread-step::02"),
        ]

        steps = _steps(notes)

        assert [a.text for a in steps[0].answers] == [
            "① Without a cache, reads stall.",
            "② The catch is staleness.",
        ]
        assert [a.text for a in steps[1].answers] == ["A2"]
