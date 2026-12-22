"""The transcript: ``Script`` over the golden corpus, and where each answer is heard."""

from __future__ import annotations

import pytest

from omnia.plugins.samples.sample.ielts.exam_markup import MarkupError, Script
from tests.plugins.samples.sample.ielts.exam_markup.corpus import Corpus

_CORPUS = Corpus("script")


class TestTheCorpus:
    """Every script case parses to its lines or raises its error, and places its answers."""

    @pytest.mark.parametrize("case", _CORPUS.params())
    def test_each_case_reads_as_the_corpus_says(self, case):
        if "error" in case:
            with pytest.raises(MarkupError) as raised:
                Script.parse(Corpus.text(case))
            assert {
                "line": raised.value.line,
                "message": raised.value.message,
            } == case["error"]
        else:
            script = Script.parse(Corpus.text(case))
            assert Corpus.as_json(script) == case["parsed"]
            assert {
                str(number): script.line_of(number) for number in script.numbers()
            } == case["line_of"]


class TestScript:
    def test_questions_come_in_the_order_they_are_heard(self):
        script = Script.parse("A(m): At [Q12]noon. || B(f): Not [Q11]ten, [Q13]two.")

        assert script.numbers() == (12, 11, 13)

    def test_an_unmarked_question_is_a_key_error(self):
        script = Script.parse("A(f): The deposit is [Q2]fifty pounds.")

        with pytest.raises(KeyError):
            script.line_of(3)
