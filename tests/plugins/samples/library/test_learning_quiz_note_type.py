"""The Learning Quiz sample as Anki and Omnia read it: its fields, its one card, its presets, the
styling its earlier cards keep, and the guides that explain it.

The field names and order are a contract with every importer that fills them; the guides quote the
card's own words, so those are pinned to the template.
"""

from __future__ import annotations

import re

import pytest

from omnia.core.reviewer.answer_events import reports_quiz
from omnia.plugins.samples.library.catalog import SampleCatalog
from tests.plugins.samples.library.learning_quiz_page import (
    SAMPLE_DIR,
    CardTemplate,
    templates,
)
from tests.plugins.samples.library.quiz_lesson import ROUND, SECOND

FIELDS = [
    "ID",
    "Track",
    "Module",
    "Round",
    "Title",
    "Context",
    "Opening",
    "Opening audio",
    "Ideas",
    "Figures",
    "Source",
    "Verified",
]
#: The cards of versions 1.x, which an update never deletes.
_KEPT_CARDS = {"Quiz", "Self"}
_SCRIPT = re.compile(r"<script>(.*?)</script>", re.S)


@pytest.fixture(scope="module")
def sample():
    return SampleCatalog(SAMPLE_DIR.parent).get("learning-quiz")


class TestTheNoteType:
    def test_it_is_listed_and_installable(self, sample):
        assert sample is not None
        assert sample.installable
        assert not sample.manifest.hidden
        assert sample.note_type.name == "Learning Quiz"

    def test_the_fields_are_the_contract_in_order(self, sample):
        assert list(sample.note_type.fields) == FIELDS
        assert set(ROUND) | set(SECOND) <= set(FIELDS)

    def test_the_id_comes_first_and_sorts(self, sample):
        # Anki refuses a note whose first field is empty and checks duplicates on it.
        assert sample.note_type.sort_field == "ID"
        assert sample.note_type.sort_index == 0

    def test_version_2_0_0_offers_installed_copies_the_update(self, sample):
        # 2.0.0: a note is a round of a lesson, on one card.
        assert sample.manifest.version == "2.0.0"
        assert sample.manifest.is_newer_than("1.5.0")


class TestTheCards:
    def test_a_round_makes_one_card(self):
        made = [
            n for n, (f, _) in templates().items() if CardTemplate(f).makes_card(ROUND)
        ]

        assert made == ["Lesson"]

    def test_a_note_of_an_earlier_version_makes_none(self):
        old = {"ID": "x", "Track": "x", "Module": "x", "Prompt": "x", "QuizCard": "y"}

        assert not any(CardTemplate(f).makes_card(old) for f, _ in templates().values())

    def test_no_new_card_takes_the_name_of_an_old_one(self):
        """An update rewrites a card type of the same name, and with it the old notes' cards."""
        assert not _KEPT_CARDS & set(templates())

    def test_the_old_cards_keep_their_styling(self, sample):
        css = sample.note_type.css

        for part in (".lq-opt", ".lq-typed", ".lq-check", ".lq-todo-box", ".lq-bar"):
            assert part in css

    def test_the_round_is_walked_by_idea_by_idea_and_scored_there(self):
        front, back = templates()["Lesson"]

        assert 'data-omnia-walk="quiz"' in front
        assert not reports_quiz(front + back)

    def test_no_script_holds_a_field_reference(self):
        # Anki fills in {{...}} anywhere in a template, comments and scripts included.
        for name, sides in templates().items():
            for side in sides:
                for script in _SCRIPT.findall(side):
                    assert "{{" not in script, name


class TestThePresets:
    def test_voice_and_auto_wait_for_their_switch(self, sample):
        settings = sample.manifest.settings.by_section

        for section in ("voice_answer", "auto_flip"):
            assert settings[section].switches() == {"Lesson": False}

    def test_thinking_costs_no_grade(self, sample):
        bands = sample.manifest.settings.by_section["answer_grading"].scopes()["Lesson"]

        assert bands["choice_slow_seconds"] == 0

    def test_the_teacher_speaks_with_the_teachers_voice(self, sample):
        (row,) = sample.smart_notes_entry["fields"]

        assert (row["field"], row["audio_split"], row["audio_tag"]) == (
            "Opening audio",
            "items",
            "html5",
        )
        assert row["voice"] == "en-GB-OliverNeural"  # as in the other lessons

    def test_the_rounds_are_learned_in_the_order_they_are_added(self, sample):
        rows = {r.feature: r.setting for r in sample.manifest.recommended}

        assert "gathered by Deck" in rows["Deck options"]
        assert "Order gathered" in rows["Deck options"]


class TestTheGuides:
    @pytest.fixture(scope="class")
    def guides(self) -> dict[str, str]:
        return {
            language: " ".join(
                (SAMPLE_DIR / name).read_text(encoding="utf-8").split()
            )  # one line: a quoted phrase may wrap
            for language, name in (("en", "guide.md"), ("vi", "guide.vi.md"))
        }

    def test_both_guides_have_the_same_headings(self):
        def levels(name: str) -> list[str]:
            lines = (SAMPLE_DIR / name).read_text(encoding="utf-8").splitlines()
            return [line.split(" ")[0] for line in lines if line.startswith("#")]

        assert levels("guide.md") == levels("guide.vi.md")

    # The sections every sample guide opens with, in order, are pinned for all samples in
    # test_bundled_samples.py.
    def test_the_setup_step_names_what_install_sets_up(self, sample):
        guide = (SAMPLE_DIR / "guide.md").read_text(encoding="utf-8")
        setup = guide.split("\n1. ", 1)[1].split("\n2. ", 1)[0]
        by_install = {
            row.feature
            for row in sample.manifest.recommended
            if "set up" in row.setting.lower()
        }

        assert by_install and all(f"**{name}" in setup for name in by_install)

    @pytest.mark.parametrize(
        "words",
        [
            "I don\u2019t know",
            "Start over",
            "No audio yet",
            "Opening audio has not one clip for each sentence",
        ],
    )
    def test_the_guides_quote_the_cards_own_words(self, guides, words):
        front, _ = templates()["Lesson"]
        # The scripts write what is not ASCII as escapes.
        shown = re.sub(r"\\u([0-9a-f]{4})", lambda m: chr(int(m[1], 16)), front)

        assert words in shown
        for guide in guides.values():
            assert words.replace("\u2019", "'") in guide

    def test_every_line_a_round_may_hold_is_explained(self, guides):
        front, _ = templates()["Lesson"]
        keys = re.search(r"var LINE = /\^\(([a-z|]+)\):", front)

        assert keys is not None
        for guide in guides.values():
            assert not [key for key in keys[1].split("|") if f"{key}:" not in guide]

    def test_the_guides_recommend_the_deck_preset(self, guides):
        for guide in guides.values():
            for words in (
                "| New card gather order | Deck |",
                "| New card sort order | Order gathered |",
                "| Insertion order | Sequential |",
                "desired retention 0.90",
            ):
                assert words in guide, words
