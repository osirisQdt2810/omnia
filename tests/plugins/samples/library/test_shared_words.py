"""The cards' word comparison is the twin of Python's: the same tables, the same answers."""

from __future__ import annotations

import json
import re

import pytest

from omnia.core.language.spelling import RULES, WordMatch, WrittenWord
from tests.conftest import REPO_ROOT
from tests.core.language.spelling.cases import LINES, OTHER, SAME
from tests.plugins.samples.library.ielts_page import run_page

_SOURCE = (REPO_ROOT / "docs/samples/shared/words/words.js").read_text("utf-8")


def _run(statement: str) -> list:
    return run_page(_SOURCE, statement)


class TestTheTables:
    def test_the_spelling_rules_are_the_same(self):
        (rules,) = _run("out.push(SampleWords.RULES);")

        assert [tuple(rule) for rule in rules] == [
            (british.pattern, re.sub(r"\\1", "$1", american))
            for british, american in RULES
        ]

    def test_the_short_forms_are_the_same(self):
        short, endings = _run("out.push(SampleWords.SHORT, SampleWords.ENDINGS);")

        assert short == dict(WrittenWord.SHORT)
        assert [(end, tuple(full)) for end, full in endings] == list(
            WrittenWord.ENDINGS.items()
        )


class TestTheAnswers:
    def test_one_word_or_two(self):
        pairs = json.dumps([*SAME, *OTHER])
        (said,) = _run(
            f"out.push({pairs}.map(function (p) {{ return SampleWords.same(p[0], p[1]); }}));"
        )

        assert said == [True] * len(SAME) + [False] * len(OTHER)

    @pytest.mark.parametrize(("line", "given", "ok", "extra"), LINES)
    def test_a_line(self, line, given, ok, extra):
        (found,) = _run(
            f"out.push(SampleWords.compare({json.dumps(line.split())}, {json.dumps(given)}));"
        )

        assert found == {"ok": ok, "extra": extra}

    def test_every_form_of_words_from_everywhere(self):
        words = [
            "Theo,",
            "the",
            "harbour's",
            "grey-green",
            "theatre",
            "won't",
            "re-open",
            "'til",
            "21",
            "May;",
            "he'd've",
        ]
        (forms,) = _run(
            f"out.push({json.dumps(words)}.map(SampleWords.forms).map(function (f) {{ return f.slice().sort(); }}));"
        )

        assert forms == [sorted(WrittenWord.forms(word)) for word in words]
        assert WordMatch.compare(words, " ".join(words)).got == len(words)
