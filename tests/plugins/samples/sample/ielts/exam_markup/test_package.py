"""The exam markup as a package: its exports, its golden corpus, and loading it without Omnia."""

from __future__ import annotations

import subprocess
import sys

import pytest

from omnia.plugins.samples.sample.ielts import exam_markup
from tests.conftest import SRC_ROOT
from tests.plugins.samples.sample.ielts.exam_markup.corpus import PARSERS, Corpus

#: The folder holding ``exam_markup``, which a plain script puts on ``sys.path``.
_IELTS = SRC_ROOT / "omnia" / "plugins" / "samples" / "sample" / "ielts"


class TestExports:
    def test_every_exported_name_is_there(self):
        missing = [
            name for name in exam_markup.__all__ if not hasattr(exam_markup, name)
        ]

        assert missing == []


class TestTheGoldenCorpus:
    """The corpus files stay what the JavaScript twin's test reads too."""

    @pytest.mark.parametrize("parser", PARSERS)
    def test_case_names_are_unique(self, parser):
        names = [case["name"] for case in Corpus(parser).cases]

        assert len(names) == len(set(names))

    @pytest.mark.parametrize("parser", PARSERS)
    def test_a_case_is_either_parsed_or_an_error_named_so(self, parser):
        odd = [
            case["name"]
            for case in Corpus(parser).cases
            if ("parsed" in case) == ("error" in case)
            or case["name"].startswith("error:") != ("error" in case)
        ]

        assert odd == []


class TestLoadsWithoutOmnia:
    """The content tools load it in a plain Python: no Anki, none of Omnia's dependencies."""

    def test_a_plain_python_imports_it_as_a_top_level_package(self):
        script = (
            "import sys\n"
            f"sys.path.insert(0, {str(_IELTS)!r})\n"
            "import exam_markup\n"
            "sheet = exam_markup.QuestionSheet.parse('## 1 | short | Answer.\\nWhere? {1}')\n"
            "key = exam_markup.AnswerKey.parse('(the) hall', sheet.numbers())\n"
            "print(key.accepts(1, 'Hall'), any(m.startswith('omnia') for m in sys.modules))\n"
        )

        done = subprocess.run(
            [sys.executable, "-I", "-c", script],
            capture_output=True,
            text=True,
            timeout=60,
            check=False,
        )

        assert done.returncode == 0, done.stderr
        assert done.stdout.split() == ["True", "False"]
