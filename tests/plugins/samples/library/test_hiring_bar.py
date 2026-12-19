"""Interview Speaking 1.14.0 and Learning Quiz 1.4.0: the hiring bar, from the note's tags.

A note tagged ``bar::hire`` or ``bar::strong-hire`` shows a "Hire bar" or "Strong-hire bar" chip
in the top row of every card side, in its own colours; the template reads ``{{Tags}}`` itself,
so it works without Omnia (no ``pycmd``, no ``window.omniaCard``). A Mock card's back shows its
rubric's levels (Strong hire / Hire / No hire, the pitfalls under No hire) as coloured rows, read
from Cue as the mock notes write it, else from a Figure without a picture, else from rubric
items that start with a level. Run in node on the shared fake DOM.
"""

from __future__ import annotations

import re

import pytest

from omnia.plugins.samples.library.catalog.document import (
    DOCUMENT_FILE,
    SampleDocument,
)
from tests.conftest import REPO_ROOT
from tests.plugins.samples.library.learning_quiz_page import CardTemplate
from tests.plugins.samples.library.test_templates_without_omnia import (
    _PAGE as BROWSER_WITHOUT_OMNIA,
)
from tests.plugins.samples.library.test_templates_without_omnia import (
    _side as side_without_omnia,
)

SAMPLES = REPO_ROOT / "docs" / "samples"

#: What the chips row shows: each visible bar chip's classes and words.
_CHIPS = """
function chips() {
  return document.querySelectorAll(".bar, .lq-bar").filter(function (c) {
    return !c.classList.contains("hidden") && !c.classList.contains("lq-hide");
  }).map(function (c) { return [c.className, c.textContent]; });
}
"""

_SPEAKING = {
    "ID": "IV-1",
    "Format": "speak",
    "Section": "System design",
    "Prompt": "Why a cache?",
    "Answer": "Reads are cheap. Writes stay correct.",
    "Parts": "Reads are cheap. || Writes stay correct.",
    "KeyPhrases": "cheap || correct",
    "RunCues": "reads || writes",
    "Answer audio": "[sound:a.mp3]",
    "FollowUps": "What breaks? || How big?",
}
_LEVELS = (
    "Score one point a step; 8 of 10 is Good. Strong hire: opens with a plan and backs "
    "each step with a number. Hire: sound steps, but needs a nudge for trade-offs. No hire: "
    "lists terms without numbers. Time yourself; stop at the bell. Pitfalls: skipping the "
    "estimate; one server for everything; no monitoring."
)
_MOCK = {
    "ID": "IV-MOCK-1",
    "Section": "Scenario",
    "Prompt": "Design a feed.",
    "Back": "goal: who uses it || size: rough numbers || close: risks",
    "FollowUps": "What would you cut?",
    "MockCard": "45",
    "Cue": _LEVELS,
}


def _templates(sample_id: str) -> dict[str, dict]:
    sample = SampleDocument.read(SAMPLES / sample_id / DOCUMENT_FILE)
    assert sample.note_type is not None
    return {t["name"]: t for t in sample.note_type["templates"]}


@pytest.fixture(scope="module")
def speaking() -> dict[str, dict]:
    return _templates("interview-speaking")


@pytest.fixture(scope="module")
def quiz() -> dict[str, dict]:
    return _templates("learning-quiz")


def _sides(templates: dict[str, dict]) -> list[tuple[str, str]]:
    return [
        (f"{n} {side}", t[side])
        for n, t in templates.items()
        for side in ("front", "back")
    ]


def _chips(run_in_page, source: str, fields: dict[str, str]) -> list:
    rendered = CardTemplate(source).render(fields)
    errors, shown = run_in_page(
        BROWSER_WITHOUT_OMNIA,
        _CHIPS,
        side_without_omnia("side", rendered),
        "out.push(errors); out.push(chips());",
    )
    assert errors == []
    return shown


class TestTheChip:
    @pytest.mark.parametrize(
        ("tags", "shown"),
        [
            ("ip bar::hire", [["chip bar bar-hire", "Hire bar"]]),
            ("bar::strong-hire ip", [["chip bar bar-strong-hire", "Strong-hire bar"]]),
            # the stronger of both; Anki's tags have no case; a deeper tag is its level
            ("bar::hire Bar::Strong-Hire::draft", [["chip bar bar-strong-hire", "Strong-hire bar"]]),
            ("ip barbar::hire bar::other verify", []),
            ("", []),
        ],
    )  # fmt: skip
    def test_every_speaking_side_shows_it_from_the_tags_without_omnia(
        self, run_in_page, speaking, tags, shown
    ):
        for name, source in _sides(speaking):
            fields = {**(_MOCK if name.startswith("Mock") else _SPEAKING), "Tags": tags}
            assert _chips(run_in_page, source, fields) == shown, name

    @pytest.mark.parametrize(
        ("tags", "shown"),
        [
            ("bar::hire", [["lq-chip lq-bar lq-bar-hire", "Hire bar"]]),
            ("bar::strong-hire bar::hire", [["lq-chip lq-bar lq-bar-strong-hire", "Strong-hire bar"]]),
            ("verify", []),
        ],
    )  # fmt: skip
    def test_every_quiz_side_shows_it_without_omnia(
        self, run_in_page, quiz, tags, shown
    ):
        fields = {
            "ID": "LQ-1",
            "Format": "CQ",
            "Prompt": "What is a cache?",
            "Options": "A store || A queue",
            "AnswerKey": "A",
            "Answer": "A store",
            "KeyPoints": "fast || small",
            "QuizCard": "1",
            "SelfCard": "1",
            "Tags": tags,
        }
        for name, source in _sides(quiz):
            assert _chips(run_in_page, source, fields) == shown, name

    def test_it_sits_in_every_speaking_top_row_just_before_the_slot(self, speaking):
        chip = '<span class="chip bar hidden" data-iv-bar="1">{{Tags}}</span>'
        slot = '<span class="omnia-slot" data-omnia="thread_view"></span>'
        for name, source in _sides(speaking):
            rows = re.findall(r'<div class="iv-top">(.*?)</div>', source, re.S)
            assert rows and all(
                row.rstrip().endswith(chip + slot) for row in rows
            ), name

    def test_no_script_names_a_field(self, speaking):
        # Anki fills a field reference in even inside a script or its comments.
        for name, source in _sides(speaking):
            for script in re.findall(r"<script>(.*?)</script>", source, re.S):
                assert "{{" not in script, name


#: WCAG AA for normal text.
_AA = 4.5


def _luminance(colour: str) -> float:
    channels = [int(colour[i : i + 2], 16) / 255 for i in (1, 3, 5)]
    linear = [
        c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4 for c in channels
    ]
    return 0.2126 * linear[0] + 0.7152 * linear[1] + 0.0722 * linear[2]


def _contrast(ink: str, ground: str) -> float:
    a, b = sorted((_luminance(ink), _luminance(ground)), reverse=True)
    return (a + 0.05) / (b + 0.05)


class TestTheColours:
    @pytest.mark.parametrize(
        ("sample_id", "prefix"), [("interview-speaking", "iv"), ("learning-quiz", "lq")]
    )
    def test_each_bar_is_aa_and_its_own_colour_in_both_modes(self, sample_id, prefix):
        css = SampleDocument.read(SAMPLES / sample_id / DOCUMENT_FILE).note_type["css"]
        found = re.findall(
            rf"--{prefix}-bar-(hire|strong)(-bg)?: (#[0-9a-f]{{6}})", css
        )
        light, dark = found[:4], found[4:]
        assert len(light) == len(dark) == 4
        for mode in (light, dark):
            colours = {kind + (bg or ""): value for kind, bg, value in mode}
            for kind in ("hire", "strong"):
                assert _contrast(colours[kind], colours[kind + "-bg"]) >= _AA, kind
            assert colours["hire"] != colours["strong"]
            assert colours["hire-bg"] != colours["strong-bg"]


_ROWS = """
out.push(document.querySelectorAll(".mock-level").map(function (r) {
  var pit = r.querySelectorAll("li").map(function (li) { return li.textContent; });
  return [r.className, r.querySelector(".mock-level-name").textContent,
          r.querySelector(".mock-level-text").textContent, pit];
}));
out.push(document.querySelectorAll(".mock-note").map(function (n) { return n.textContent; }));
out.push(document.querySelectorAll(".mock-item").map(function (n) { return n.textContent; }));
out.push(document.getElementById("mock-levels").classList.contains("hidden"));
var fig = document.querySelector(".iv-figure");
out.push(fig ? fig.classList.contains("hidden") : null);
"""


class TestTheMockLevels:
    def _back(self, run_in_page, speaking, **fields) -> list:
        source = speaking["Mock"]["back"]
        rendered = CardTemplate(source).render({**_MOCK, **fields})
        errors, *shown = run_in_page(
            BROWSER_WITHOUT_OMNIA,
            side_without_omnia("back", rendered),
            "out.push(errors);" + _ROWS,
        )
        assert errors == []
        return shown

    def test_cue_gives_three_coloured_rows_with_the_pitfalls_under_no_hire(
        self, run_in_page, speaking
    ):
        rows, notes, ticks, hidden, _ = self._back(run_in_page, speaking)

        assert rows == [
            [
                "mock-level strong",
                "Strong hire",
                "opens with a plan and backs each step with a number.",
                [],
            ],
            [
                "mock-level hire",
                "Hire",
                "sound steps, but needs a nudge for trade-offs.",
                [],
            ],
            [
                "mock-level no",
                "No hire",
                "lists terms without numbers.",
                ["skipping the estimate", "one server for everything", "no monitoring"],
            ],
        ]
        assert notes == [
            "Score one point a step; 8 of 10 is Good.",
            "Time yourself; stop at the bell.",
        ]
        assert ticks == ["goal: who uses it", "size: rough numbers", "close: risks"]
        assert hidden is False

    def test_pitfalls_split_by_commas_when_they_have_no_semicolon(
        self, run_in_page, speaking
    ):
        cue = (
            "Strong hire: sizes each part. Hire: most numbers. No hire: guesses the "
            "load. Pitfalls: no cache, no retries."
        )
        rows, notes, *_ = self._back(run_in_page, speaking, Cue=cue)

        assert rows[2][3] == ["no cache", "no retries"]
        assert notes == []

    def test_a_figure_repeating_the_levels_is_shown_once(self, run_in_page, speaking):
        figure = f'<div class="why"><b>How to grade</b> · {_LEVELS}</div>'
        *_, hidden, figure_hidden = self._back(run_in_page, speaking, Figure=figure)

        assert (hidden, figure_hidden) == (False, True)

    def test_without_cue_the_levels_come_from_the_figure(self, run_in_page, speaking):
        figure = f'<div class="why"><b>How to grade</b> · {_LEVELS}</div>'
        rows, notes, *_ = self._back(run_in_page, speaking, Cue="", Figure=figure)

        assert [r[1] for r in rows] == ["Strong hire", "Hire", "No hire"]
        assert notes[0] == "How to grade · Score one point a step; 8 of 10 is Good."

    def test_a_figure_with_a_picture_stays(self, run_in_page, speaking):
        figure = f'<img src="flow.png"><div class="why">{_LEVELS}</div>'
        *_, figure_hidden = self._back(run_in_page, speaking, Figure=figure)

        assert figure_hidden is False

    def test_rubric_items_that_start_with_a_level_become_rows_not_ticks(
        self, run_in_page, speaking
    ):
        back = (
            "goal: who uses it || No hire: no numbers. || Strong hire: numbers first. "
            "|| Hire: most numbers. || Pitfalls: skipping the estimate"
        )
        rows, _, ticks, *_ = self._back(run_in_page, speaking, Cue="", Back=back)

        assert [(r[1], r[2]) for r in rows] == [
            ("Strong hire", "numbers first."),
            ("Hire", "most numbers."),
            ("No hire", "no numbers."),
        ]
        assert rows[2][3] == ["skipping the estimate"]
        assert ticks == ["goal: who uses it"]

    def test_a_rubric_without_levels_is_as_before(self, run_in_page, speaking):
        rows, notes, ticks, hidden, _ = self._back(
            run_in_page, speaking, Cue="They're checking: all nine steps in time."
        )

        assert (rows, notes, hidden) == ([], [], True)
        assert ticks == ["goal: who uses it", "size: rough numbers", "close: risks"]
