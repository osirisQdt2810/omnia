"""A transcript that repeats its prompt is thrown away and the take heard again without it."""

from __future__ import annotations

from omnia.core.intelligence.providers.stt.provider import Transcript
from omnia.plugins.reviewing.voice_answer.listening.recognition import (
    AnswerHint,
    ContextHint,
    Hearing,
    HintCard,
)
from omnia.plugins.reviewing.voice_answer.listening.recognition.echo import (
    ECHO_RUN,
    ListEcho,
    PromptEcho,
)
from tests.plugins.reviewing.voice_answer.voice_fakes import PromptedStt

#: The learner's note for "pounce", as Light reads it (its definition, then its example).
POUNCE_CONTEXT = (
    "To suddenly jump on a person or animal after waiting to attack them. "
    "The cat was hiding in the bushes, ready to pounce."
)
#: What Whisper wrote on 19/12 for a faint "pounce" said into a Bluetooth headset (Light).
POUNCE_ECHO = (
    "The cat was hiding in the bushes, ready to attack someone or something, after waiting "
    "to attack them The cat was… attack him"
)


class TestTheRealCase:
    def test_the_echo_of_lights_context_is_heard_again_without_the_prompt(self):
        hint = ContextHint(HintCard(expected="pounce", context=POUNCE_CONTEXT))
        prompt = hint.prompt().text
        stt = PromptedStt(Transcript("Pounce.", 0.6), Transcript(POUNCE_ECHO, 0.8))

        hearing = hint.transcribe(stt, b"audio")

        assert hearing == Hearing(Transcript("Pounce.", 0.6), prompt)
        assert stt.heard == [prompt, ""]

    def test_it_is_an_echo_by_the_run_and_by_the_share(self):
        prompt = ContextHint(
            HintCard(expected="pounce", context=POUNCE_CONTEXT)
        ).prompt()

        assert PromptEcho(prompt.text, ("pounce",)).repeats(POUNCE_ECHO)


class TestWhatIsAnEcho:
    PROMPT = "Tell me about a time you had to estimate latency before writing any code."

    def test_six_prompt_words_in_a_row_are_an_echo(self):
        assert ECHO_RUN == 6
        assert PromptEcho(self.PROMPT).repeats("um tell me about a time you had to")

    def test_most_of_the_prompt_in_order_is_an_echo(self):
        assert PromptEcho(self.PROMPT).repeats(
            "tell me about time you had estimate latency writing code"
        )

    def test_an_answer_that_borrows_a_few_words_is_not(self):
        assert not PromptEcho(self.PROMPT).repeats(
            "we estimated latency from the p99 of the old service before any code"
        )

    def test_a_short_prompt_is_never_judged(self):
        assert not PromptEcho("ready to …").repeats("ready to")

    def test_a_prompt_that_names_the_answer_is_said_back_by_a_right_answer(self):
        answer = "Training pays off in the long run because skills compound over time."

        assert not PromptEcho(answer, (answer,)).repeats(answer)


class TestAWordListWrittenBack:
    PROMPT = "done, pounce, market, orange, needle."

    def test_the_whole_list_or_any_other_word_of_it_is_an_echo(self):
        echo = ListEcho(self.PROMPT, ("pounce",))

        for text in (self.PROMPT, "Done.", "Done, pounce.", "Pounce, market."):
            assert echo.repeats(text), text

    def test_the_answer_alone_or_another_word_is_not(self):
        echo = ListEcho(self.PROMPT, ("pounce",))

        for text in ("Pounce.", "pounce, pounce", "Pounds.", "Marketing.", ""):
            assert not echo.repeats(text), text

    def test_the_general_rule_never_judges_so_short_a_list(self):
        assert not PromptEcho(self.PROMPT, ("pounce",)).repeats(self.PROMPT)


class TestLevelsThatNameTheAnswer:
    def test_full_keeps_a_right_answer_said_back(self):
        answer = "Training pays off in the long run because skills compound over time."
        hint = AnswerHint(HintCard(expected=answer))
        stt = PromptedStt(Transcript("Training pays.", 0.9), Transcript(answer, 0.9))

        hearing = hint.transcribe(stt, b"audio")

        assert hearing.transcript.text == answer
        assert stt.heard == [hint.prompt().text]
