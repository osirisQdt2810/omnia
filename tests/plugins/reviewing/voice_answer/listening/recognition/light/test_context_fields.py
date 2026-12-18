"""Light's context: the picked Context fields, else Definition, Meaning, Example by name."""

from __future__ import annotations

from omnia.plugins.reviewing.voice_answer.listening.recognition.light import (
    ContextFields,
)

NOTE = {
    "Word": "pounce",
    "Example": "The cat <b>pounced</b> on the mouse.[sound:cat.mp3]",
    "Meaning (VI)": "vồ",
    "Definition": "To jump forward suddenly to attack someone, after waiting",
}


def test_by_name_definition_then_meaning_then_example_joined_as_sentences():
    fields = ContextFields()
    assert fields.names(NOTE) == ("Definition", "Meaning (VI)", "Example")
    assert fields.text({k: v for k, v in NOTE.items() if k != "Meaning (VI)"}) == (
        "To jump forward suddenly to attack someone, after waiting. The cat pounced on the "
        "mouse."
    )


def test_picked_fields_in_their_order_markup_and_sounds_stripped():
    assert (
        ContextFields("Example, Missing").text(NOTE) == "The cat pounced on the mouse."
    )


def test_no_context_field_is_no_context():
    assert ContextFields().text({"Front": "pounce", "Back": "vồ"}) == ""
