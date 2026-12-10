"""The fields a card template's swap pickers offer, by side and kind (pure, ADR-093)."""

from __future__ import annotations

from omnia.plugins.reviewing.word_mastery.stages.swap_choices import SwapChoices

_FIELDS = ("Word", "Definition", "Example", "Picture", "Def audio", "Ex audio", "Note")
_NOTES = [
    {
        "Word": "resilient",
        "Definition": "able to recover",
        "Example": "She was resilient.",
        "Picture": '<img src="p.png">',
        "Def audio": "[sound:d.mp3]",
        "Ex audio": "e.mp3",
        "Note": "",
    }
]
_CHOICES = SwapChoices.of(_FIELDS, _NOTES)


class TestTheFront:
    def test_a_shown_field_offers_the_others_of_its_kind(self):
        front = "{{Definition}} {{Picture}} {{type:Word}} {{#Example}}x{{/Example}}"
        assert _CHOICES.front(front) == {
            "Definition": ["Word", "Example"],
            "Picture": [],
        }

    def test_a_field_no_note_fills_is_never_offered(self):
        assert _CHOICES.front("{{Note}}{{Word}}") == {"Word": ["Definition", "Example"]}


class TestTheBack:
    def test_only_audio_both_ways(self):
        back = "{{FrontSide}}{{Definition}}{{text:Def audio}}"
        assert _CHOICES.back(back) == {"Def audio": ["Ex audio"]}

    def test_a_back_with_no_audio_offers_nothing(self):
        assert _CHOICES.back("{{Definition}}") == {}


class TestWithoutNotes:
    def test_every_shown_field_and_every_other_field(self):
        choices = SwapChoices.of(("A", "B", "C"), [])
        assert choices.front("{{A}}") == {"A": ["B", "C"]}
        assert choices.back("{{B}}") == {"B": ["A", "C"]}
