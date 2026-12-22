"""The exam markup's golden corpus: one ``corpus_<parser>.json`` per parser, beside these tests.

The parsers are ``sheet``, ``answers``, ``script`` and ``cues``. Each file is
``{"about": ..., "cases": [...]}``, and a case has a unique ``name``, the field's ``text`` (a
string, or a list of lines joined by a newline) and either ``parsed``, the parse result as JSON
(tuples as lists, mapping keys as strings), or ``error``, the ``line`` and ``message`` of the
MarkupError, its ``name`` starting ``error:``. Answer cases add the sheet's ``numbers`` and their
``accepts`` and ``marks`` checks; script cases add ``line_of``; each file's ``about`` says how.

The templates' JavaScript twin is tested against the same files, so they stay plain JSON with
nothing only Python reads.
"""

from __future__ import annotations

import dataclasses
import json
from typing import Any

import pytest

from tests.conftest import REPO_ROOT

#: Where the corpus files sit.
CORPUS_DIR = (
    REPO_ROOT / "tests" / "plugins" / "samples" / "sample" / "ielts" / "exam_markup"
)
#: The parsers, one corpus file each.
PARSERS = ("sheet", "answers", "script", "cues")


class Corpus:
    """The cases of one parser's corpus file."""

    def __init__(self, parser: str) -> None:
        path = CORPUS_DIR / f"corpus_{parser}.json"
        self.cases: list[dict[str, Any]] = json.loads(path.read_text(encoding="utf-8"))[
            "cases"
        ]

    def params(self) -> list[Any]:
        """The cases as pytest parameters, each named by its case."""
        return [pytest.param(case, id=case["name"]) for case in self.cases]

    @staticmethod
    def text(case: dict[str, Any]) -> str:
        """The field text of a case."""
        text = case["text"]
        return "\n".join(text) if isinstance(text, list) else text

    @staticmethod
    def as_json(value: Any) -> Any:
        """A parse result as the corpus writes it."""
        return json.loads(json.dumps(dataclasses.asdict(value)))
