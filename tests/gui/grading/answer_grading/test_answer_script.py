"""Answer Grading's answer-side probe (``web/answer.js``): the typed answer's ratio (node).

Anki marks the typed answer with ``.typeGood`` / ``.typeBad`` / ``.typeMissed`` spans; the
probe reports correct characters over all of them. Spaces, hyphens and apostrophes only join
or split words, so a word typed joined or apart costs nothing.
"""

from __future__ import annotations

import json

import pytest

from omnia.gui.grading import answer_grading
from omnia.gui.shell.kit.assets import read_asset

_SCRIPT = read_asset(answer_grading.__file__, "web", "answer.js")


def _rated(run_in_page, *spans: tuple[str, str]) -> dict:
    """What the probe reports for a ``#typeans`` holding ``spans`` (class, text)."""
    marks = "".join(
        f"make(box, 'span', {{class: {json.dumps(cls)}}}, {json.dumps(text)});"
        for cls, text in spans
    )
    (sent,) = run_in_page(
        "const box = make(document.body, 'code', {id: 'typeans'});",
        marks,
        _SCRIPT,
        "out.push(calls[calls.length - 1]);",
    )
    return json.loads(sent[len("omnia:") :])["data"]


class TestTheRatio:
    def test_a_wrong_letter_costs_its_share_of_the_letters(self, run_in_page):
        # "lobstar pot" for "lobster pot": 9 of its 10 letters right; the space is no letter.
        rated = _rated(
            run_in_page,
            ("typeGood", "lobst"),
            ("typeBad", "a"),
            ("typeGood", "r pot"),
        )

        assert rated["ratio"] == 0.9
        assert (rated["hasGood"], rated["hasBad"], rated["hasMiss"]) == (
            True,
            True,
            False,
        )

    @pytest.mark.parametrize(
        "spans",
        [
            # "pom pom" typed for "pom-pom": the space is marked wrong.
            (("typeGood", "pom"), ("typeBad", " "), ("typeGood", "pom")),
            # "lobsterpot" typed for "lobster pot": the space is marked missing.
            (("typeGood", "lobster"), ("typeMissed", " "), ("typeGood", "pot")),
            # "pompom" typed for "pom-pom": the hyphen is marked missing.
            (("typeGood", "pom"), ("typeMissed", "-"), ("typeGood", "pom")),
            # "well known" typed for "well-known".
            (("typeGood", "well"), ("typeBad", " "), ("typeGood", "known")),
        ],
    )
    def test_a_word_typed_joined_or_apart_is_right(self, run_in_page, spans):
        rated = _rated(run_in_page, *spans)

        assert rated["ratio"] == 1.0
        assert (rated["hasGood"], rated["hasBad"], rated["hasMiss"]) == (
            True,
            False,
            False,
        )
