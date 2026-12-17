"""Interview Speaking 1.10.0: the Mock card, a timed scenario with a rubric to tick.

A note that fills **MockCard** (the time box in minutes) makes the Mock card and only it; a note
that does not is untouched (the Mock front makes no card for it). The front counts down; the
back lists the rubric (**Back**, split by ``||``) as items to tick, and asks one follow-up per
review. Nothing on either side talks to Omnia: the card works in any Anki.
"""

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

_RUBRIC = ["States the goal", "Names a trade-off", "Ends with a result"]
_FOLLOW_UPS = ["What would you cut?", "Who disagreed?", "How did you measure it?"]
_MOCK = {
    "ID": "IV-MOCK-1",
    "Section": "Scenario",
    "Prompt": "Plan a small study group for a month.",
    "Back": " || ".join(_RUBRIC),
    "FollowUps": " || ".join(_FOLLOW_UPS),
    "MockCard": "5",
}
_ASK = {"Prompt": "Tell me about a deadline.", "Answer": "I planned the week."}


@pytest.fixture(scope="module")
def templates() -> dict[str, dict]:
    sample = SampleDocument.read(
        REPO_ROOT / "docs" / "samples" / "interview-speaking" / DOCUMENT_FILE
    )
    assert sample.note_type is not None
    return {t["name"]: t for t in sample.note_type["templates"]}


class TestWhichNotesMakeIt:
    def test_a_mock_note_makes_the_mock_card_only(self, templates):
        made = [
            n
            for n, t in templates.items()
            if CardTemplate(t["front"]).makes_card(_MOCK)
        ]

        assert made == ["Mock"]

    def test_a_question_note_makes_no_mock_card(self, templates):
        made = [
            n for n, t in templates.items() if CardTemplate(t["front"]).makes_card(_ASK)
        ]

        assert "Mock" not in made and "Ask" in made

    def test_old_one_card_notes_keep_their_card(self, templates):
        run = {**_ASK, "RunCues": "a || b", "RunCard": "x"}

        made = [
            n for n, t in templates.items() if CardTemplate(t["front"]).makes_card(run)
        ]

        assert made == ["Run"]


class TestItWorksWithoutOmnia:
    def test_neither_side_talks_to_omnia(self, templates):
        mock = templates["Mock"]

        assert "pycmd" not in mock["front"]
        assert "omnia:" not in mock["front"] + mock["back"]


#: ``IV``, the template's own helpers on ``window``, is a global as it is in a browser.
_PAGE = """
Object.defineProperty(globalThis, "IV", {get: function () { return window.IV; }});
globalThis.setInterval = function () { return 1; };
globalThis.clearInterval = function () {};
function $(id) { return document.getElementById(id); }
"""


class TestTheFront:
    @pytest.mark.parametrize(
        ("minutes", "shown"), [("5", "5:00"), ("2.5", "2:30"), ("x", "5:00")]
    )
    def test_the_clock_starts_at_the_time_box(
        self, run_in_page, templates, minutes, shown
    ):
        front = CardTemplate(templates["Mock"]["front"]).render(
            {**_MOCK, "MockCard": minutes}
        )

        (time,) = run_in_page(
            PRELUDE,
            _PAGE,
            PageScript.side(front),
            "out.push($('mock-time').textContent);",
        )

        assert time == shown


class TestTheBack:
    def test_the_rubric_is_ticked_and_counted(self, run_in_page, templates):
        back = CardTemplate(templates["Mock"]["back"]).render(_MOCK)

        items, before, after = run_in_page(
            PRELUDE,
            _PAGE,
            "window.omniaCard = {card_id: 9, reps: 2};",
            PageScript.side(back),
            "const items = document.querySelectorAll('.mock-item');"
            "out.push(items.map(function (i) { return i.textContent; }));"
            "out.push($('mock-score').textContent);"
            "items[1].onclick(); out.push($('mock-score').textContent);",
        )

        assert items == _RUBRIC
        assert (before, after) == ("0 of 3 hit", "1 of 3 hit")

    def test_one_follow_up_is_asked_and_the_rest_wait(self, run_in_page, templates):
        back = CardTemplate(templates["Mock"]["back"]).render(_MOCK)

        asked, more = run_in_page(
            PRELUDE,
            _PAGE,
            "window.omniaCard = {card_id: 9, reps: 2};",
            PageScript.side(back),
            "out.push($('mock-fu').children.map(function (li) { return li.textContent; }));"
            "out.push($('mock-more').children.map(function (li) { return li.textContent; }));",
        )

        assert len(asked) == 1 and asked[0] in _FOLLOW_UPS
        assert sorted(asked + more) == sorted(_FOLLOW_UPS)
