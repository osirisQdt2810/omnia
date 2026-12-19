"""Light: the card's context with the answer masked; no context left is Off, said why."""

from __future__ import annotations

from omnia.plugins.reviewing.voice_answer.listening.recognition import (
    ContextHint,
    HintCard,
)
from omnia.plugins.reviewing.voice_answer.listening.recognition.hint import (
    MAX_PROMPT_CHARS,
)

CONTEXT = "To jump forward suddenly to attack someone, after waiting. The cat pounced on the mouse."


def test_the_context_is_sent_with_the_answer_masked():
    hint = ContextHint(HintCard(expected="pounce", context=CONTEXT))

    assert hint.prompt().text == (
        "To jump forward suddenly to attack someone, after waiting. The cat … on the mouse."
    )


def test_a_sentence_card_hints_with_the_question_and_hides_its_key_phrases():
    hint = ContextHint(
        HintCard(
            expected="We sized the cache for p99 latency first.",
            key_phrases=("latency",),
            context="Tell me about a time you had to estimate latency before writing code.",
        )
    )

    assert hint.prompt().text == (
        "Tell me about a time you had to estimate … before writing code."
    )


def test_a_long_context_is_cut_within_the_limit():
    hint = ContextHint(HintCard(expected="x", context="word " * 300))
    assert len(hint.prompt().text) <= MAX_PROMPT_CHARS


def test_no_context_runs_as_off_and_says_so():
    for context in ("", "Pounce."):
        built = ContextHint(HintCard(expected="pounce", context=context)).prompt()
        assert built.text == "" and "no context" in built.note


class TestWhatItLacks:
    def test_no_context_names_the_context_fields(self):
        bare = ContextHint(HintCard(expected="pounce", language="en"))
        assert bare.missing("whisper-base").startswith("Missing: Context fields.")
        told = ContextHint(
            HintCard(expected="pounce", language="en", context="The cat … waits.")
        )
        assert told.missing("whisper-base") is None
