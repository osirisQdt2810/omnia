"""The answer key: ``AnswerKey`` over the golden corpus, its accepted forms and its marking."""

from __future__ import annotations

import pytest

from omnia.plugins.samples.sample.ielts.exam_markup import (
    AnswerKey,
    MarkupError,
    QuestionSheet,
)
from tests.plugins.samples.sample.ielts.exam_markup.corpus import Corpus

_CORPUS = Corpus("answers")


def _key(case) -> AnswerKey:
    return AnswerKey.parse(Corpus.text(case), case["numbers"])


def _numbered(given: dict[str, object]) -> dict[int, object]:
    return {int(number): value for number, value in given.items()}


class TestTheCorpus:
    """Every answers case parses to its key or raises its error, and grades as it says."""

    @pytest.mark.parametrize("case", _CORPUS.params())
    def test_each_case_reads_as_the_corpus_says(self, case):
        if "error" in case:
            with pytest.raises(MarkupError) as raised:
                _key(case)
            assert {
                "line": raised.value.line,
                "message": raised.value.message,
            } == case["error"]
        else:
            assert Corpus.as_json(_key(case)) == case["parsed"]

    @pytest.mark.parametrize(
        "case", [p for p in _CORPUS.params() if "accepts" in p.values[0]]
    )
    def test_each_answer_is_accepted_as_the_corpus_says(self, case):
        key = _key(case)

        verdicts = [
            [number, given, key.accepts(number, given)]
            for number, given, _ in case["accepts"]
        ]

        assert verdicts == case["accepts"]

    @pytest.mark.parametrize(
        "case", [p for p in _CORPUS.params() if "marks" in p.values[0]]
    )
    def test_each_paper_is_marked_as_the_corpus_says(self, case):
        key = _key(case)

        for marking in case["marks"]:
            assert key.mark(_numbered(marking["given"])) == _numbered(marking["right"])


class TestAnswerKey:
    def test_a_sheet_numbers_its_key(self):
        sheet = QuestionSheet.parse(
            "## 8 | short | Answer.\nWhere? {8}\n"
            "## 9-10 | mcq2 | Choose TWO letters.\n9 Which TWO? | A gym | B pool | C sauna"
        )

        key = AnswerKey.parse("(the) hall || A,C", sheet.numbers())

        assert [answer.number for answer in key.answers] == [8, 9, 10]
        assert key.answer(10).pair == (9, 10)

    def test_a_question_outside_the_key_is_a_key_error(self):
        key = AnswerKey.parse("garden", [1])

        with pytest.raises(KeyError):
            key.accepts(2, "garden")

    def test_a_question_left_out_of_a_paper_is_wrong(self):
        key = AnswerKey.parse("garden || 14", [1, 2])

        assert key.mark({1: "Garden"}) == {1: True, 2: False}
