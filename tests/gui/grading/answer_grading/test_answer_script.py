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


def _compared(run_in_page, typed, key) -> dict:
    """What the probe reports for Anki's comparison: the ``typed`` line, the arrow, the
    ``key`` line (each ``(class, text)`` spans), as Anki 25.09 writes them."""
    line = "make(box, 'span', {{class: {cls}}}, {text});"
    marks = [line.format(cls=json.dumps(c), text=json.dumps(t)) for c, t in typed]
    marks += [
        "make(box, 'br', {});",
        "make(box, 'span', {id: 'typearrow'}, '↓');",
        "make(box, 'br', {});",
    ]
    marks += [line.format(cls=json.dumps(c), text=json.dumps(t)) for c, t in key]
    (sent,) = run_in_page(
        "const box = make(document.body, 'code', {id: 'typeans'});",
        *marks,
        _SCRIPT,
        "out.push(calls[calls.length - 1]);",
    )
    return json.loads(sent[len("omnia:") :])["data"]


class TestWhereCaseDoesNotCount:
    """Anki marks a letter in the wrong case wrong; ``caseless`` counts it right."""

    def test_a_capital_typed_small_is_right_caselessly(self, run_in_page):
        # "thursday" typed for "Thursday".
        rated = _compared(
            run_in_page,
            [("typeBad", "t"), ("typeGood", "hursday")],
            [("typeMissed", "T"), ("typeGood", "hursday")],
        )

        assert rated["ratio"] == 14 / 16 and rated["hasBad"]
        assert rated["caseless"] == {
            "ratio": 1.0,
            "hasGood": True,
            "hasBad": False,
            "hasMiss": False,
        }

    def test_a_whole_answer_in_another_case_is_right_caselessly(self, run_in_page):
        # "dna" typed for "DNA": no right stretch on either line.
        rated = _compared(run_in_page, [("typeBad", "dna")], [("typeMissed", "DNA")])

        assert rated["ratio"] == 0.0
        assert rated["caseless"]["ratio"] == 1.0

    def test_a_misspelling_still_counts_beside_a_forgiven_capital(self, run_in_page):
        # "thursdy" typed for "Thursday": the capital is forgiven, the missing "a" is not.
        rated = _compared(
            run_in_page,
            [
                ("typeBad", "t"),
                ("typeGood", "hursd"),
                ("typeMissed", "-"),
                ("typeGood", "y"),
            ],
            [
                ("typeMissed", "T"),
                ("typeGood", "hursd"),
                ("typeMissed", "a"),
                ("typeGood", "y"),
            ],
        )

        assert rated["ratio"] == 12 / 15
        assert rated["caseless"] == {
            "ratio": 14 / 15,
            "hasGood": True,
            "hasBad": False,
            "hasMiss": True,
        }

    def test_each_stretch_is_weighed_on_its_own(self, run_in_page):
        # "north st" typed for "North Street": both capitals forgiven, "reet" still missing.
        rated = _compared(
            run_in_page,
            [
                ("typeBad", "n"),
                ("typeGood", "orth "),
                ("typeBad", "s"),
                ("typeGood", "t"),
                ("typeMissed", "----"),
            ],
            [
                ("typeMissed", "N"),
                ("typeGood", "orth "),
                ("typeMissed", "S"),
                ("typeGood", "t"),
                ("typeMissed", "reet"),
            ],
        )

        assert rated["caseless"]["ratio"] == 14 / 18
        assert rated["caseless"]["hasMiss"] and not rated["caseless"]["hasBad"]

    def test_a_wrong_letter_is_wrong_in_any_case(self, run_in_page):
        # "Thorsday" typed for "Thursday".
        rated = _compared(
            run_in_page,
            [("typeGood", "Th"), ("typeBad", "o"), ("typeGood", "rsday")],
            [("typeGood", "Th"), ("typeMissed", "u"), ("typeGood", "rsday")],
        )

        assert rated["caseless"] == {key: rated[key] for key in rated["caseless"]}
        assert rated["ratio"] == 14 / 16

    def test_a_right_answer_is_one_line_and_the_same_both_ways(self, run_in_page):
        rated = _rated(run_in_page, ("typeGood", "Thursday"))

        assert rated["ratio"] == rated["caseless"]["ratio"] == 1.0
