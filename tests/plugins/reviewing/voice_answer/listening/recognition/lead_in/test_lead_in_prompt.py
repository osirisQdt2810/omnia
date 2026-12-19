"""Lead-in: the first candidate cut right before the answer is the prompt; a sentence answer's
question is it whole; with none, the take is heard as Light (else Off), and says why."""

from __future__ import annotations

from omnia.core.intelligence.providers.stt.provider import Transcript
from omnia.plugins.reviewing.voice_answer.listening.recognition import (
    HintCard,
    LeadInHint,
)
from omnia.plugins.reviewing.voice_answer.listening.recognition.hint import (
    MAX_PROMPT_CHARS,
)
from omnia.plugins.reviewing.voice_answer.listening.recognition.lead_in.lead_in_prompt import (
    AS_LIGHT,
    AS_OFF,
)
from tests.plugins.reviewing.voice_answer.voice_fakes import PromptedStt

POUNCE = "The cat was hiding in the bushes, ready to pounce."
CONTEXT = "To jump forward suddenly to attack someone. The cat pounced on the mouse."


def _hint(expected="pounce", lead_ins=(POUNCE,), context="") -> LeadInHint:
    return LeadInHint(
        HintCard(expected=expected, language="en", lead_ins=lead_ins, context=context)
    )


class TestThePrompt:
    def test_the_sentence_ends_where_the_answer_starts(self):
        built = _hint().prompt()
        assert (built.text, built.note) == (
            "The cat was hiding in the bushes, ready to",
            None,
        )

    def test_a_word_form_of_the_answer_cuts_the_sentence(self):
        assert _hint(lead_ins=("The cat pounced on the mouse.",)).prompt().text == (
            "The cat"
        )

    def test_candidates_are_tried_in_order_until_one_gives_a_lead_in(self):
        lead_ins = ("Hunting animals.", "Pounce now.", POUNCE)
        assert _hint(lead_ins=lead_ins).prompt().text == (
            "The cat was hiding in the bushes, ready to"
        )

    def test_a_long_lead_in_keeps_its_end_within_the_limit(self):
        text = _hint(lead_ins=("word " * 200 + "ready to pounce.",)).prompt().text
        assert len(text) <= MAX_PROMPT_CHARS and text.endswith("ready to")

    def test_a_sentence_answer_is_led_in_by_its_question_whole(self):
        hint = _hint(
            expected="I added an index on the join column.",
            lead_ins=("Tell me about a time you fixed a slow query.",),
        )
        assert hint.prompt().text == "Tell me about a time you fixed a slow query."

    def test_a_word_answer_never_takes_a_sentence_without_it(self):
        assert _hint(lead_ins=("Hunting animals.",), context=CONTEXT).prompt().note == (
            AS_LIGHT
        )


class TestTheFallback:
    def test_no_sentence_with_the_answer_runs_as_light_and_says_why(self):
        built = _hint(lead_ins=("The cat sat still.",), context=CONTEXT).prompt()
        assert built.text == (
            "To jump forward suddenly to attack someone. The cat … on the mouse."
        )
        assert built.note == AS_LIGHT and "heard at Light" in built.note

    def test_no_context_for_light_either_runs_as_off(self):
        built = _hint(lead_ins=()).prompt()
        assert (built.text, built.note) == ("", AS_OFF)

    def test_the_reason_reaches_the_hearing_of_a_prompted_take(self):
        stt = PromptedStt(Transcript("Pounds.", 0.9), Transcript("Pounce.", 0.9))
        hint = _hint(lead_ins=("The cat sat still.",), context=CONTEXT)

        heard = hint.transcribe(stt, b"a")

        assert heard.transcript == Transcript("Pounce.", 0.9)
        assert heard.note == AS_LIGHT
        assert stt.heard == [hint.prompt().text]


class TestWhatItLacks:
    def test_no_lead_in_field_names_the_lead_in_fields(self):
        line = _hint(lead_ins=()).missing("whisper-large-v3")
        assert line.startswith("Missing: Lead-in fields.")

    def test_a_lead_in_field_and_a_whisper_model_lack_nothing(self):
        assert _hint().missing("whisper-large-v3") is None

    def test_a_model_that_reads_no_prompt_cannot_use_it(self):
        assert (
            _hint()
            .missing("parakeet-tdt-0.6b-v2")
            .startswith("parakeet-tdt-0.6b-v2 reads no prompt")
        )
