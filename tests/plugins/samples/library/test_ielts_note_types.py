"""The four IELTS note types as a whole: their frozen fields, their cards and what each reports.

Notes are written and imported privately against the field lists frozen here (one list per
note type, in note type order): a field renamed, moved or dropped would strand every imported
note, so each list is pinned. Each card needs its marker field (its front sits inside the
marker's section, and Anki makes a card only when its front renders a field), reports its own
quiz only where no Omnia feature grades it, and the blocks every member copies are one. What
each card does on the page is in each member's own tests (``test_ielts_<member>_cards.py``);
that every side runs with no ``pycmd`` and no Omnia script is ``test_templates_without_omnia``'s.
"""

from __future__ import annotations

import pytest

from omnia.core.reviewer.answer_events import QUIZ_MESSAGE, reports_quiz
from tests.plugins.samples.library.ielts_page import IeltsSample

#: Each note type's fields, in order (the frozen spec; Listening lost Pair's six fields).
_FIELDS = {
    "ielts-listening": (
        "IELTS Listening",
        (
            "ID",
            "Kind",
            "Part",
            "Context",
            "Accent",
            "Script",
            "Gap",
            "Answer",
            "Accept",
            "Options",
            "Trap",
            "Instruction",
            "Echo",
            "ExamCard",
            "Test",
            "Sheet",
            "Figure",
            "Answers",
            "Cues",
            "Audio",
            "Audio 2",
            "Audio 3",
            "Echo audio",
            "Exam audio",
            "VI",
            "Source",
            "Verified",
            "Title",
            "Task",
            "Speakers",
            "Topic",
            "Ideas",
            "Cues 2",
            "Cues 3",
        ),
    ),
    "ielts-reading": (
        "IELTS Reading",
        (
            "ID",
            "Kind",
            "Passage",
            "Title",
            "Para",
            "Text",
            "Heading",
            "KeySentence",
            "Paraphrase",
            "Pairs",
            "Statement",
            "Scale",
            "Answer",
            "Evidence",
            "Why",
            "ExamCard",
            "Test",
            "Section",
            "Paragraphs",
            "Figure",
            "Questions",
            "Answers",
            "VI",
            "Source",
            "Verified",
            "Intro",
            "Topic",
            "Ideas",
        ),
    ),
    "ielts-writing": (
        "IELTS Writing",
        (
            "ID",
            "Kind",
            "Task",
            "Type",
            "Frame",
            "Ask",
            "Figure",
            "Model",
            "Points",
            "Weak",
            "Fixed",
            "Fixes",
            "Prompt",
            "Outline",
            "Parts",
            "KeyPhrases",
            "Twin",
            "ExamCard",
            "Test",
            "Words",
            "ModelBand",
            "ModelNote",
            "Rubric",
            "VI",
            "Source",
            "Verified",
            "Title",
            "Context",
            "Opening",
            "Opening audio",
            "Ideas",
            "Sentences",
        ),
    ),
    "ielts-speaking": (
        "IELTS Speaking",
        (
            "ID",
            "Kind",
            "Part",
            "Topic",
            "Prompt",
            "Bullets",
            "Idea",
            "KeyPhrases",
            "Answer",
            "Parts",
            "RunCues",
            "FollowUps",
            "Prompt audio",
            "Answer audio",
            "Parts audio",
            "ExamCard",
            "Test",
            "Rubric",
            "VI",
            "Source",
            "Verified",
            "Title",
            "Context",
            "Cue",
            "Ideas",
            "Title 3",
            "Context 3",
            "Ideas 3",
            "Opening",
            "Opening audio",
            "Question audio",
            "Model audio",
            "Question audio 3",
            "Model audio 3",
        ),
    ),
}

#: Each card, in card order, with the fields it needs (its front sits inside their sections).
_MARKERS = {
    "ielts-listening": {
        "Fill in": ("Ideas",),
        "Dictation": ("Ideas",),
        "Exam": ("ExamCard",),
    },
    "ielts-reading": {
        "Main idea": ("Ideas",),
        "Find the sentence": ("Ideas",),
        "True or False": ("Ideas",),
        "Exam": ("ExamCard",),
    },
    "ielts-writing": {
        # Task 1's four need the figure; Task 2's a note with none (_WITHOUT).
        "Plan 1": ("Ideas", "Figure"),
        "Frame 1": ("Sentences", "Figure"),
        "Fix 1": ("Sentences", "Figure"),
        "Draft 1": ("Ideas", "Figure"),
        "Plan 2": ("Ideas",),
        "Frame 2": ("Sentences",),
        "Fix 2": ("Sentences",),
        "Draft 2": ("Ideas",),
        "Exam": ("ExamCard",),
    },
    "ielts-speaking": {
        # Part 1's three are for a note with no cue card (_WITHOUT).
        "Ask 1": ("Ideas",),
        "Shadow 1": ("Ideas",),
        "Talk 1": ("Ideas",),
        "Ask 2": ("Ideas", "Cue"),
        "Shadow 2": ("Ideas", "Cue"),
        "Talk 2": ("Ideas", "Cue"),
        "Ask 3": ("Ideas 3",),
        "Shadow 3": ("Ideas 3",),
        "Talk 3": ("Ideas 3",),
        "Exam": ("ExamCard",),
    },
}
#: The cards that need a field to be empty.
_WITHOUT = {
    **{("ielts-speaking", f"{card} 1"): "Cue" for card in ("Ask", "Shadow", "Talk")},
    **{
        ("ielts-writing", f"{card} 2"): "Figure"
        for card in ("Plan", "Frame", "Fix", "Draft")
    },
}

#: Which side of each card reports a quiz of its own. A lesson card
#: reports none, it tells Omnia of each idea: a second quiz would turn that grading off.
#: Every Exam reports from both sides (turned over early, the back hands the paper in).
_REPORTS = {
    ("ielts-listening", "Fill in"): (False, False),
    ("ielts-listening", "Dictation"): (False, False),
    ("ielts-listening", "Exam"): (True, True),
    ("ielts-reading", "Main idea"): (False, False),
    ("ielts-reading", "Find the sentence"): (False, False),
    ("ielts-reading", "True or False"): (False, False),
    ("ielts-reading", "Exam"): (True, True),
    ("ielts-writing", "Exam"): (True, True),
    ("ielts-speaking", "Exam"): (True, True),
    **{
        ("ielts-speaking", f"{card} {part}"): (False, False)
        for card in ("Ask", "Shadow", "Talk")
        for part in (1, 2, 3)
    },
    **{
        ("ielts-writing", f"{card} {task}"): (False, False)
        for card in ("Plan", "Frame", "Fix", "Draft")
        for task in (1, 2)
    },
}

_SAMPLES = {sample_id: IeltsSample(sample_id) for sample_id in _FIELDS}


class TestTheFrozenFields:
    @pytest.mark.parametrize("sample_id", list(_FIELDS))
    def test_each_note_type_has_exactly_its_frozen_fields_in_order(self, sample_id):
        name, fields = _FIELDS[sample_id]
        note_type = _SAMPLES[sample_id].note_type

        assert note_type["name"] == name
        assert tuple(note_type["fields"]) == fields

    @pytest.mark.parametrize(
        ("sample_id", "count"),
        [
            ("ielts-listening", 34),
            ("ielts-reading", 28),
            ("ielts-writing", 32),
            ("ielts-speaking", 34),
        ],
    )
    def test_the_counts_the_import_checks(self, sample_id, count):
        assert len(_SAMPLES[sample_id].note_type["fields"]) == count

    @pytest.mark.parametrize("sample_id", list(_FIELDS))
    def test_a_note_is_found_and_sorted_by_its_id(self, sample_id):
        # The import finds a note by ID; Anki refuses a note whose first field is empty.
        note_type = _SAMPLES[sample_id].note_type

        assert note_type["fields"][0] == "ID" and note_type["sort_field"] == "ID"


class TestTheCards:
    @pytest.mark.parametrize("sample_id", list(_MARKERS))
    def test_each_note_type_has_its_cards_in_order(self, sample_id):
        assert list(_SAMPLES[sample_id].templates) == list(_MARKERS[sample_id])

    @pytest.mark.parametrize(
        ("sample_id", "template"),
        [(s, t) for s, cards in _MARKERS.items() for t in cards],
    )
    def test_each_card_needs_its_marker(self, sample_id, template):
        # Which notes fill what is each member's own test (TestWhichNotesGetWhichCards).
        sample = _SAMPLES[sample_id]
        markers = _MARKERS[sample_id][template]
        every = {field: "x" for field in sample.note_type["fields"]}
        without = _WITHOUT.get((sample_id, template))
        if without is not None:
            assert not sample.makes_card(template, every)
            every[without] = ""

        assert sample.makes_card(template, every)
        for marker in markers:
            assert not sample.makes_card(template, {**every, marker: ""}), marker

    @pytest.mark.parametrize(("sample_id", "template"), sorted(_REPORTS))
    def test_each_side_reports_its_own_quiz_only_where_nothing_else_grades(
        self, sample_id, template
    ):
        front, back = _SAMPLES[sample_id].templates[template]

        assert (reports_quiz(front), reports_quiz(back)) == _REPORTS[
            (sample_id, template)
        ]

    def test_every_card_is_in_the_table(self):
        assert set(_REPORTS) == {(s, t) for s, cards in _MARKERS.items() for t in cards}


#: The blocks all four note types copy, and the ones only the two question-paper members do.
_EVERY_MEMBER = ("ielts-kit", "ielts-shell", "ielts-base-css", "ielts-shell-css")
_PAPER_MEMBERS = ("ielts-listening", "ielts-reading")
_PAPER = ("ielts-markup", "ielts-paper", "ielts-paper-css")


class TestTheSharedBlocks:
    @pytest.mark.parametrize("name", _EVERY_MEMBER)
    def test_every_member_carries_one_and_the_same_copy(self, name):
        assert len({sample.block(name) for sample in _SAMPLES.values()}) == 1

    @pytest.mark.parametrize("name", _PAPER)
    def test_the_paper_members_share_the_paper_and_the_others_have_none(self, name):
        copies = {s: sample.copies(name) for s, sample in _SAMPLES.items()}

        assert len({_SAMPLES[s].block(name) for s in _PAPER_MEMBERS}) == 1
        assert [s for s, found in copies.items() if found] == list(_PAPER_MEMBERS)

    @pytest.mark.parametrize("sample_id", list(_SAMPLES))
    def test_the_exam_shell_is_on_both_sides_of_every_exam(self, sample_id):
        copies = _SAMPLES[sample_id].copies("ielts-shell")

        assert set(copies) == {"Exam front", "Exam back"}

    def test_the_kit_never_reports_a_quiz(self):
        # It is on every side: a report in it would make every card a quiz card.
        assert QUIZ_MESSAGE not in _SAMPLES["ielts-reading"].block("ielts-kit")
