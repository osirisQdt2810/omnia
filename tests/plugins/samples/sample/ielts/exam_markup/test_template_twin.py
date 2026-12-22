"""The exam markup's JavaScript twin in the card templates, held to the Python's golden corpus.

The Exam cards read their question paper, answer key, script and cues in the browser with the
``/* ielts-markup:begin */ ... /* ielts-markup:end */`` block (``window.IELTSMarkup``). Every
copy of that block is the same, byte for byte; this runs it in node over the four corpus files
the Python reference is tested on, and asks for the same results: the same parse, the same
error line and message, the same accepted answers and marks, the same line of each ``[Qn]``.
Skips without node, like the other script tests.
"""

from __future__ import annotations

import json

import pytest

from tests.plugins.samples.library.ielts_page import IeltsSample, run_page
from tests.plugins.samples.sample.ielts.exam_markup.corpus import PARSERS, Corpus

#: What the node side runs per case: the parse (or its MarkupError), then the case's checks.
_RUN = """
var M = window.IELTSMarkup;
function attempt(fn) {
  try { return {parsed: fn()}; } catch (e) {
    if (e instanceof M.MarkupError) return {error: {line: e.line, message: e.message}};
    throw e;
  }
}
CASES.forEach(function (c) {
  var text = Array.isArray(c.text) ? c.text.join("\\n") : c.text, got;
  if (c.parser === "sheet") got = attempt(function () { return M.sheet.parse(text); });
  if (c.parser === "answers") got = attempt(function () { return M.answers.parse(text, c.numbers); });
  if (c.parser === "script") got = attempt(function () { return M.script.parse(text); });
  if (c.parser === "cues") got = attempt(function () { return M.cues.parse(text); });
  if (got.parsed && c.accepts) {
    got.accepts = c.accepts.map(function (a) {
      return [a[0], a[1], M.answers.accepts(got.parsed, a[0], a[1])];
    });
  }
  if (got.parsed && c.marks) {
    got.marks = c.marks.map(function (m) {
      return {given: m.given, right: M.answers.mark(got.parsed, m.given)};
    });
  }
  if (got.parsed && c.parser === "script") {
    got.line_of = {};
    M.script.numbers(got.parsed).forEach(function (n) {
      got.line_of[n] = M.script.lineOf(got.parsed, n);
    });
  }
  out.push(got);
});
"""


def _cases() -> list[dict]:
    return [
        {**case, "parser": parser}
        for parser in PARSERS
        for case in Corpus(parser).cases
    ]


@pytest.fixture(scope="module")
def twin() -> str:
    """The block, the same in every template side that carries it, Reading's and Listening's."""
    block = IeltsSample("ielts-reading").block("ielts-markup")
    assert IeltsSample("ielts-listening").block("ielts-markup") == block
    return block


@pytest.fixture(scope="module")
def results(twin) -> list[dict]:
    """What the twin made of every case, in :func:`_cases` order (one node run)."""
    return run_page(twin, f"var CASES = {json.dumps(_cases())};", _RUN)


class TestTheTwinReadsTheCorpus:
    @pytest.mark.parametrize(
        "index, case",
        [
            pytest.param(i, case, id=f"{case['parser']}: {case['name']}")
            for i, case in enumerate(_cases())
        ],
    )
    def test_each_case_reads_as_the_python_reads_it(self, results, index, case):
        got = results[index]

        if "error" in case:
            assert got == {"error": case["error"]}
        else:
            assert got["parsed"] == case["parsed"]
            for check in ("accepts", "marks", "line_of"):
                if check in case:
                    assert got[check] == case[check]

    def test_every_corpus_case_was_run(self, results):
        assert len(results) == len(_cases())
