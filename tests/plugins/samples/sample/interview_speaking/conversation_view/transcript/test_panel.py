"""What the panel shows for the card on screen, and what waits behind "Show the rest"."""

from __future__ import annotations

import json

from omnia.core.language import i18n
from omnia.core.reviewer.side import ANSWER, QUESTION
from omnia.plugins.samples.sample.interview_speaking.conversation_view.sources import (
    ThreadNotesSource,
)
from omnia.plugins.samples.sample.interview_speaking.conversation_view.spec import (
    ThreadNote,
    ThreadSpec,
)
from omnia.plugins.samples.sample.interview_speaking.conversation_view.transcript import (
    LEARNING,
    SECURE,
    NoteProgress,
    PanelOptions,
    PanelView,
    Topic,
)

_SPEC = ThreadSpec()


def _note(nid: int, *tags: str, prompt: str = "Q", answer: str = ""):
    fields = {"Prompt": prompt, "Answer": answer or f"A{nid}"}
    return _SPEC.read(nid, ("thread::mock", *tags), fields)


def _thread() -> list[ThreadNote]:
    """Three steps; step 2's answer is in two parts; one practice variant in step 2."""
    return [
        _note(1, "thread-step::01", "thread-part::1", prompt="Why us?"),
        _note(2, "thread-step::02", "thread-part::2", prompt="A project?"),
        _note(3, "thread-step::02", "thread-part::1", prompt="A project?"),
        _note(4, "thread-step::02", prompt="A project?", answer="whole answer"),
        _note(5, "thread-step::3", "thread-part::1", prompt="Questions?"),
    ]


def _steps(current, side, progress=None, **options) -> list:
    options.setdefault("show_later", False)
    conversation = ThreadNotesSource().conversation(current, _thread())
    view = PanelView(
        conversation, current, side, progress or {}, PanelOptions(**options)
    )
    return view.steps()


def _hidden(steps: list) -> list[tuple[list[bool], bool]]:
    """``([part hidden…], step hidden)`` per step."""
    return [([p["hidden"] for p in s["parts"]], s["hidden"]) for s in steps]


class TestSpoilers:
    def test_question_side_hides_the_current_answer_and_later_steps(self):
        current = _thread()[2]  # step 2, part 1
        assert _hidden(_steps(current, QUESTION)) == [
            ([False], False),
            ([True, True], False),
            ([True], True),
        ]

    def test_answer_side_shows_the_current_answer_and_hides_what_follows(self):
        current = _thread()[2]
        assert _hidden(_steps(current, ANSWER)) == [
            ([False], False),
            ([False, True], False),
            ([True], True),
        ]

    def test_earlier_parts_of_the_current_step_stay_shown(self):
        current = _thread()[1]  # step 2, part 2
        assert _hidden(_steps(current, QUESTION))[1] == ([False, True], False)

    def test_a_practice_variant_hides_its_whole_step_on_the_question_side(self):
        variant = _thread()[3]  # step 2, no part
        assert _hidden(_steps(variant, QUESTION))[1] == ([True, True], False)
        assert _hidden(_steps(variant, ANSWER))[1] == ([False, False], False)

    def test_by_default_the_whole_transcript_shows_but_this_cards_answer(self):
        current = _thread()[2]
        assert _hidden(_steps(current, QUESTION, show_later=True)) == [
            ([False], False),
            ([True, False], False),
            ([False], False),
        ]
        assert PanelOptions().show_later and not PanelOptions().hide_unreached

    def test_the_current_step_is_marked(self):
        assert [s["current"] for s in _steps(_thread()[0], QUESTION)] == [
            True,
            False,
            False,
        ]

    def test_a_card_without_a_step_hides_every_answer_until_shown(self):
        loose = _SPEC.read(8, ["thread::mock"], {"Answer": "x"})
        question = _steps(loose, QUESTION)
        assert [s["current"] for s in question] == [False, False, False]
        assert _hidden(question) == [
            ([True], False),
            ([True, True], False),
            ([True], False),
        ]
        assert not any(p for parts, _h in _hidden(_steps(loose, ANSWER)) for p in parts)


class TestUnreachedSteps:
    def test_their_answers_wait_when_asked_and_never_this_cards(self):
        progress = {1: NoteProgress(LEARNING), 5: NoteProgress(locked=True)}
        current = _thread()[2]  # step 2: new, but the card's own

        steps = _steps(current, ANSWER, progress, show_later=True, hide_unreached=True)

        assert _hidden(steps) == [
            ([False], False),
            ([False, False], False),
            ([True], False),
        ]

    def test_off_every_answer_shows(self):
        progress = {5: NoteProgress(locked=True)}
        steps = _steps(_thread()[2], ANSWER, progress, show_later=True)
        assert _hidden(steps)[2] == ([False], False)


class TestWhatEachStepCarries:
    def test_its_progress_title_and_note(self):
        topic = Topic("sd::caching", "caching", "Interview::01 SD::1 Learn::04 Caching")
        progress = {
            1: NoteProgress(SECURE, recall=0.93, topics=(topic,)),
            5: NoteProgress(locked=True, waits_for=(("caching", 3),)),
        }

        steps = _steps(_thread()[0], ANSWER, progress)

        first, _second, third = steps
        assert first["progress"]["state"] == SECURE
        assert first["progress"]["recall"] == 0.93
        assert first["progress"]["topics"] == [
            {
                "key": "sd::caching",
                "label": "caching",
                "learnDeck": "Interview::01 SD::1 Learn::04 Caching",
            }
        ]
        assert third["progress"]["locked"] is True
        assert "caching (3 more cards secure)" in third["progress"]["reason"]
        assert [s["noteId"] for s in steps] == [1, 3, 5]
        assert json.loads(json.dumps(steps)) == steps
        assert steps[2]["title"] == "Turn 3"

    def test_a_listed_follow_up_has_no_answer_and_no_progress(self):
        main = _SPEC.read(
            1,
            ["thread::m", "thread-step::1"],
            {"Prompt": "Main?", "Answer": "A", "FollowUps": "Why?"},
        )
        conversation = ThreadNotesSource().conversation(main, [main])

        steps = PanelView(conversation, main, ANSWER, {}, PanelOptions()).steps()

        assert [s["answered"] for s in steps] == [True, False]
        assert steps[1]["progress"] is None and steps[1]["parts"] == []


class TestInVietnamese:
    def test_the_step_titles_follow_the_interface_language(self):
        i18n.set_language("vi")
        steps = _steps(_thread()[0], ANSWER)
        assert [s["title"] for s in steps] == ["Lượt 1", "Lượt 2", "Lượt 3"]
