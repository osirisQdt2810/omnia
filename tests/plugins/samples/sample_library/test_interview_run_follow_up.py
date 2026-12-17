"""Interview Speaking's Run back: one follow-up per review, drawn evenly, and the ⓘ that says so."""

from __future__ import annotations

import pytest

from omnia.plugins.samples.sample_library.catalog.document import (
    DOCUMENT_FILE,
    SampleDocument,
)
from tests.conftest import REPO_ROOT
from tests.plugins.samples.sample_library.learning_quiz_page import (
    PRELUDE,
    CardTemplate,
    PageScript,
)

_FOLLOW_UPS = ["What would you change?", "Who disagreed?", "How did you measure it?"]
_FIELDS = {
    "ID": "IV-RUN-1",
    "Section": "Behavioural",
    "Prompt": "Tell me about a hard deadline.",
    "RunCues": "situation || action || result",
    "FollowUps": " || ".join(_FOLLOW_UPS),
    "RunCard": "x",
}
#: ``IV``, the template's own helpers on ``window``, is a global as it is in a browser; and
#: ``asked()`` reads the follow-up the back shows and its ⓘ.
_PAGE = """
Object.defineProperty(globalThis, "IV", {get: function () { return window.IV; }});
function asked() {
  var tip = document.getElementById("iv-fu-label").querySelector(".oddsI");
  return {
    shown: document.getElementById("iv-fu").querySelector("li").textContent,
    rows: tip ? tip.querySelectorAll(".oddsW").map(function (c) { return c.textContent; }) : null,
    drawn: tip ? tip.querySelectorAll(".oddsW.drawn").map(function (c) { return c.textContent; }) : null,
    counts: tip ? tip.querySelectorAll(".oddsS").map(function (c) { return c.textContent; }) : null,
  };
}
"""


@pytest.fixture(scope="module")
def run_back() -> CardTemplate:
    sample = SampleDocument.read(
        REPO_ROOT / "docs" / "samples" / "interview-speaking" / DOCUMENT_FILE
    )
    assert sample.note_type is not None
    (template,) = [t for t in sample.note_type["templates"] if t["name"] == "Run"]
    return CardTemplate(template["back"])


def _asked(run_in_page, run_back: CardTemplate, reps: list[int]) -> list[dict]:
    """``asked()`` on a fresh page for each review count in ``reps``."""
    chunks = []
    for r in reps:
        chunks += [
            f"window.omniaCard = {{card_id: 9, reps: {r}}};",
            PageScript.side(run_back.render(_FIELDS)),
            "out.push(asked());",
        ]
    return run_in_page(PRELUDE, _PAGE, *chunks)


class TestTheRunFollowUp:
    def test_a_redraw_of_the_same_review_asks_the_same(self, run_in_page, run_back):
        first, again = _asked(run_in_page, run_back, [4, 4])

        assert first["shown"] == again["shown"]

    def test_the_tip_lists_every_follow_up_and_marks_the_one_asked(
        self, run_in_page, run_back
    ):
        (asked,) = _asked(run_in_page, run_back, [5])

        assert asked["rows"] == _FOLLOW_UPS
        assert asked["drawn"] == [asked["shown"]]
        # five earlier reviews asked one each
        assert sum(int(c.split()[-1].rstrip("×")) for c in asked["counts"]) == 5

    def test_each_follow_up_comes_up_about_as_often_over_2000_reviews(
        self, run_in_page, run_back
    ):
        page = PageScript.side(run_back.render(_FIELDS))
        (share,) = run_in_page(
            PRELUDE,
            _PAGE,
            "window.omniaCard = {card_id: 9, reps: 0};",
            page,
            f"""
            var follow = {_FOLLOW_UPS!r}, n = 2000, tally = [0, 0, 0];
            for (var r = 1; r <= n; r++) {{
              window.omniaCard.reps = r;
            """
            + page
            + """
              tally[follow.indexOf(asked().shown)]++;
            }
            out.push(tally.map(function (c) { return c / n; }));
            """,
        )

        print("Run follow-up over 2000 reviews:", share)
        assert all(abs(s - 1 / 3) < 0.03 for s in share), share
