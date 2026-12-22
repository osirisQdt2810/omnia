"""The fields a card template's swap pickers offer, by side, whatever they hold (pure, ADR-093)."""

from __future__ import annotations

from omnia.plugins.reviewing.memory_stage.stages.swap_choices import SwapChoices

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


_FILLED = ["Word", "Definition", "Example", "Picture", "Def audio", "Ex audio"]


def _others(name: str) -> list[str]:
    return [f for f in _FILLED if f != name]


class TestTheFront:
    def test_a_shown_field_offers_every_other_field_a_note_fills(self):
        front = "{{Definition}} {{Picture}} {{type:Word}} {{#Example}}x{{/Example}}"
        assert _CHOICES.front(front) == {
            "Definition": _others("Definition"),
            "Picture": _others("Picture"),
        }

    def test_a_field_inside_markup_offers_only_fields_of_its_kind(self):
        # The check refuses a text field in <audio src="…">: only audio is offered there.
        front = '<audio src="{{Def audio}}"></audio> {{Definition}}'
        assert _CHOICES.front(front) == {
            "Definition": _others("Definition"),
            "Def audio": ["Ex audio"],
        }

    def test_a_field_no_note_fills_is_never_offered(self):
        assert _CHOICES.front("{{Note}}{{Word}}") == {"Word": _others("Word")}


class TestTheBack:
    def test_any_shown_field_whatever_it_holds(self):
        back = "{{FrontSide}}{{Definition}}{{text:Def audio}}"
        assert _CHOICES.back(back) == {
            "Definition": _others("Definition"),
            "Def audio": _others("Def audio"),
        }

    def test_a_back_showing_no_note_field_offers_nothing(self):
        assert _CHOICES.back("{{FrontSide}}{{Note}}") == {}


class TestWithoutNotes:
    def test_every_shown_field_and_every_other_field(self):
        choices = SwapChoices.of(("A", "B", "C"), [])
        assert choices.front("{{A}}") == {"A": ["B", "C"]}
        assert choices.back("{{B}}") == {"B": ["A", "C"]}
