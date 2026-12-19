"""Lead-in's candidates: the picked fields, else Example / Sentence / Context by name, else (a
sentence answer) Prompt / Question; markup stripped, empty fields left out."""

from __future__ import annotations

from omnia.plugins.reviewing.voice_answer.listening.recognition.lead_in import (
    LeadInFields,
)

VOCABULARY = {
    "Word": "pounce",
    "Definition": "To jump forward suddenly to attack someone.",
    "Example 1": "The cat was hiding in the bushes, ready to <b>pounce</b>.[sound:a.mp3]",
    "Example 1 (vi)": "Con mèo nấp trong bụi.",
    "Example 1 (cloze)": "ready to {{c1::pounce}}",
    "Example 2": "",
    "Context": "Hunting animals.",
}
INTERVIEW = {
    "Prompt": "Tell me about a time you fixed a slow query.",
    "Prompt audio": "[sound:q.mp3]",
    "Answer": "I added an index on the join column.",
}


def test_by_name_the_example_fields_in_the_note_s_order():
    assert LeadInFields().names(VOCABULARY) == ("Example 1", "Example 2", "Context")
    assert LeadInFields().names(
        {"Sentence": "x", "Examples": "y", "example 3": "z"}
    ) == (
        "Sentence",
        "Examples",
        "example 3",
    )


def test_their_text_has_markup_stripped_and_empty_fields_left_out():
    assert LeadInFields().texts(VOCABULARY) == (
        "The cat was hiding in the bushes, ready to pounce.",
        "Hunting animals.",
    )


def test_a_sentence_answer_reads_the_question_fields_by_name():
    assert LeadInFields().names(INTERVIEW, sentence=True) == ("Prompt",)
    assert LeadInFields().names(INTERVIEW) == ()


def test_picked_fields_are_tried_in_their_order_whatever_the_answer():
    fields = LeadInFields("Context, Missing, Example 1")
    assert fields.names(VOCABULARY) == ("Context", "Example 1")
    assert fields.names(VOCABULARY, sentence=True) == ("Context", "Example 1")


def test_no_such_field_is_no_candidate():
    assert LeadInFields().texts({"Front": "pounce", "Back": "vồ"}) == ()
