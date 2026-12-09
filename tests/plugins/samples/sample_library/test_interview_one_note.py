"""Interview Speaking 1.6.0: one note per question, and old one-card notes keep their card.

A note with no marker field makes the cards its content asks for (Ask: Prompt and Answer; Order:
Parts; Shadow: Answer audio; Run: RunCues). A note made before 1.6.0 fills exactly one marker
(AskCard, OrderCard, ShadowCard or RunCard) and must make that card, and only that card, after
the update: losing one would drop its review history from the learner's study.

Anki's rule for whether a front makes a card is :meth:`CardTemplate.makes_card`. Each front
holds its body twice, once per branch of its gate, so only real note fields decide.
"""

from __future__ import annotations

import pytest

from omnia.plugins.samples.sample_library.catalog.document import (
    DOCUMENT_FILE,
    SampleDocument,
)
from tests.conftest import REPO_ROOT
from tests.plugins.samples.sample_library.learning_quiz_page import CardTemplate

_TEMPLATES = ("Ask", "Order", "Shadow", "Run")
_PROMPT = "Tell me about a project you are proud of."
_PARTS = "The situation || My task || What I did || The result"
_ANSWER = "Our checkout page was slow; I cached the product data; pages loaded faster."

#: Notes as 1.5.0 and earlier made them: one marker each, the fields that card read.
_OLD_SHAPE = {
    "Ask": {
        "Prompt": _PROMPT,
        "Answer": _ANSWER,
        "Back": _ANSWER,
        "Options": "A wrong answer || Another wrong answer",
        "Answer audio": "[sound:model.wav]",
        "AskCard": "x",
    },
    "Order": {
        "Prompt": _PROMPT,
        "Options": _PARTS,
        "Answer audio": "[sound:model.wav]",
        "StoryID": "proud",
        "OrderCard": "x",
    },
    "Shadow": {
        "Prompt": _PROMPT,
        "Back": "I cached the product data.",
        "Answer": _ANSWER,
        "Answer audio": "[sound:model.wav]",
        "ShadowCard": "x",
    },
    "Run": {
        "Prompt": _PROMPT,
        "Answer": _ANSWER,
        "RunCues": _PARTS,
        "Answer audio": "[sound:model.wav]",
        "RunCard": "x",
    },
}


@pytest.fixture(scope="module")
def fronts() -> dict[str, CardTemplate]:
    sample = SampleDocument.read(
        REPO_ROOT / "docs" / "samples" / "interview-speaking" / DOCUMENT_FILE
    )
    assert sample.note_type is not None
    return {
        t["name"]: CardTemplate(t["front"])
        for t in sample.note_type["templates"]
        if t["name"] in _TEMPLATES
    }


@pytest.fixture(scope="module")
def backs() -> dict[str, CardTemplate]:
    sample = SampleDocument.read(
        REPO_ROOT / "docs" / "samples" / "interview-speaking" / DOCUMENT_FILE
    )
    assert sample.note_type is not None
    return {t["name"]: CardTemplate(t["back"]) for t in sample.note_type["templates"]}


def _cards(fronts: dict[str, CardTemplate], note: dict[str, str]) -> list[str]:
    return [name for name in _TEMPLATES if fronts[name].makes_card(note)]


class TestOldOneCardNotesKeepTheirCard:
    @pytest.mark.parametrize("template", _TEMPLATES)
    def test_an_old_note_makes_exactly_its_marked_card(self, fronts, template):
        # Every old note also holds fields a new note's other cards read (Answer audio, an
        # Answer): its marker keeps it to the one card it always had.
        assert _cards(fronts, _OLD_SHAPE[template]) == [template]

    def test_an_old_order_note_without_parts_still_makes_its_order_card(self, fronts):
        note = _OLD_SHAPE["Order"]

        assert "Parts" not in note and fronts["Order"].makes_card(note)

    @pytest.mark.parametrize("template", _TEMPLATES)
    def test_an_old_note_with_only_its_marker_and_a_section_keeps_its_card(
        self, fronts, template
    ):
        # 1.5.0 made the card from the marker and any field under it; the marker alone is
        # enough now, so no old note makes fewer cards.
        note = {f"{template}Card": "x", "Section": "Behavioural"}

        assert _cards(fronts, note) == [template]

    def test_an_old_order_card_shows_its_options_in_order(self, fronts):
        shown = fronts["Order"].render(_OLD_SHAPE["Order"])

        assert f'class="hidden">{_PARTS}</div>' in shown

    def test_an_old_shadow_card_shows_its_back(self, fronts, backs):
        note = _OLD_SHAPE["Shadow"]

        for side in (fronts["Shadow"], backs["Shadow"]):
            shown = side.render(note)
            assert "I cached the product data." in shown
            assert _ANSWER not in shown


class TestOneNotePerQuestion:
    def test_a_full_question_makes_all_four_cards(self, fronts):
        note = {
            "Prompt": _PROMPT,
            "Answer": _ANSWER,
            "Parts": _PARTS,
            "Answer audio": "[sound:model.wav]",
            "RunCues": _PARTS,
        }

        assert _cards(fronts, note) == list(_TEMPLATES)

    @pytest.mark.parametrize(
        ("added", "cards"),
        [
            ({}, ["Ask"]),
            ({"Parts": _PARTS}, ["Ask", "Order"]),
            ({"Answer audio": "[sound:model.wav]"}, ["Ask", "Shadow"]),
            ({"RunCues": _PARTS}, ["Ask", "Run"]),
        ],
    )
    def test_each_card_comes_from_its_own_content(self, fronts, added, cards):
        note = {"Prompt": _PROMPT, "Answer": _ANSWER, **added}

        assert _cards(fronts, note) == cards

    def test_options_are_the_ask_choices_never_the_order_parts(self, fronts):
        note = {"Prompt": _PROMPT, "Answer": _ANSWER, "Options": "A || B"}

        assert _cards(fronts, note) == ["Ask"]

    def test_the_order_card_reads_parts(self, fronts):
        note = {
            "Prompt": _PROMPT,
            "Answer": _ANSWER,
            "Options": "A wrong answer",
            "Parts": _PARTS,
        }

        shown = fronts["Order"].render(note)

        assert f'class="hidden">{_PARTS}</div>' in shown
        assert "A wrong answer" not in shown

    def test_the_shadow_card_shows_the_answer(self, fronts, backs):
        note = {
            "Prompt": _PROMPT,
            "Answer": _ANSWER,
            "Back": "Why it works: numbers.",
            "Answer audio": "[sound:model.wav]",
        }

        assert _ANSWER in fronts["Shadow"].render(note)
        assert _ANSWER in backs["Shadow"].render(note)

    @pytest.mark.parametrize("template", _TEMPLATES)
    def test_a_card_draws_its_body_once_and_plays_its_audio_once(
        self, fronts, template
    ):
        # The body is written once per branch of the gate; exactly one branch renders.
        full = {
            "Prompt": "P",
            "Answer": "ANSWER",
            "Parts": "PARTS",
            "Answer audio": "AUDIO",
            "RunCues": "CUES",
        }

        for note in (full, _OLD_SHAPE[template]):
            shown = fronts[template].render(note)
            assert shown.count('<div class="iv">') == 1, note
            assert shown.count(note["Answer audio"]) <= 1, note


class TestAnkisRule:
    """The two parts of Anki's rule the gates rely on, as Anki 25.09 applies them."""

    def test_a_negated_section_whose_field_is_filled_makes_no_card(self):
        assert not CardTemplate("{{^A}}{{B}}{{/A}}").makes_card({"A": "x", "B": "x"})

    def test_what_sits_under_the_card_name_makes_a_card_as_in_anki_26_9(self):
        assert CardTemplate("{{#Card}}{{B}}{{/Card}}").makes_card({"B": "x"})

    def test_no_template_leans_on_the_card_name(self):
        sample = (
            REPO_ROOT / "docs" / "samples" / "interview-speaking" / DOCUMENT_FILE
        ).read_text(encoding="utf-8")
        assert "{{#Card}}" not in sample and "{{^Card}}" not in sample
