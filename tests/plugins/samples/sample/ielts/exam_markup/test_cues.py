"""Where answers are heard in a recording: ``Cues`` over the golden corpus."""

from __future__ import annotations

import pytest

from omnia.plugins.samples.sample.ielts.exam_markup import Cues, MarkupError
from tests.plugins.samples.sample.ielts.exam_markup.corpus import Corpus

_CORPUS = Corpus("cues")


class TestTheCorpus:
    """Every cues case parses to its times, or raises its error."""

    @pytest.mark.parametrize("case", _CORPUS.params())
    def test_each_case_reads_as_the_corpus_says(self, case):
        if "error" in case:
            with pytest.raises(MarkupError) as raised:
                Cues.parse(Corpus.text(case))
            assert {
                "line": raised.value.line,
                "message": raised.value.message,
            } == case["error"]
        else:
            assert Corpus.as_json(Cues.parse(Corpus.text(case))) == case["parsed"]


class TestCues:
    def test_a_cue_is_seconds_from_the_start(self):
        assert Cues.parse("31@10:00.5").times == {31: 600.5}
