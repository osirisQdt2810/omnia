"""The question paper's markup: ``QuestionSheet`` over the golden corpus, and its numbering."""

from __future__ import annotations

import pytest

from omnia.plugins.samples.sample.ielts.exam_markup import (
    KINDS,
    MarkupError,
    QuestionSheet,
)
from tests.plugins.samples.sample.ielts.exam_markup.corpus import Corpus

_CORPUS = Corpus("sheet")


class TestTheCorpus:
    """Every sheet case parses to its ``parsed`` tree, or raises its ``error``."""

    @pytest.mark.parametrize("case", _CORPUS.params())
    def test_each_case_reads_as_the_corpus_says(self, case):
        if "error" in case:
            with pytest.raises(MarkupError) as raised:
                QuestionSheet.parse(Corpus.text(case))
            assert {
                "line": raised.value.line,
                "message": raised.value.message,
            } == case["error"]
        else:
            sheet = QuestionSheet.parse(Corpus.text(case))
            assert Corpus.as_json(sheet) == case["parsed"]

    def test_the_corpus_reads_every_kind(self):
        read = {
            group["kind"]
            for case in _CORPUS.cases
            if "parsed" in case
            for group in case["parsed"]["groups"]
        }

        assert read == KINDS


class TestNumbering:
    def test_a_sheet_numbers_its_questions_in_one_run_from_its_first(self):
        sheet = QuestionSheet.parse(
            "## 14-15 | tfng | Write TRUE, FALSE or NOT GIVEN.\n"
            "14 Bees see red. {14}\n"
            "15 Bees count. {15}\n"
            "## 16-17 | mcq2 | Choose TWO letters.\n"
            "16 Which TWO? | A gym | B pool | C sauna"
        )

        assert sheet.numbers() == (14, 15, 16, 17)
        assert [group.numbers() for group in sheet.groups] == [(14, 15), (16, 17)]

    def test_a_group_of_one_question_is_written_with_one_number(self):
        sheet = QuestionSheet.parse("## 40 | short | Answer.\nWhere? {40}")

        assert (sheet.groups[0].first, sheet.groups[0].last) == (40, 40)

    def test_there_are_seventeen_kinds(self):
        assert len(KINDS) == 17


class TestErrors:
    def test_an_error_says_its_line_first(self):
        with pytest.raises(
            MarkupError, match=r"^line 3: question 3 lies outside group 1-2$"
        ):
            QuestionSheet.parse("## 1-2 | form | Complete.\nName: {1} {2}\nAge: {3}")

    def test_a_markup_error_is_a_value_error(self):
        with pytest.raises(ValueError):
            QuestionSheet.parse("")
