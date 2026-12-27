"""A card asked in steps, and Omnia (``docs/samples/shared/steps/steps.js``), on no card's page."""

from __future__ import annotations

from tests.conftest import REPO_ROOT
from tests.plugins.samples.library.ielts_page import LESSON_PAGE, run_page

_SOURCE = (REPO_ROOT / "docs/samples/shared/steps/steps.js").read_text("utf-8")
_CARD = """
var left = [], waits = false, begun = 0;
var steps = SampleSteps({auto: "any.auto", left: function (n) { left.push(n); }, idle: function () { return waits; },
  begun: function () { begun++; }});
"""


def _run(*chunks: str, before: str = "") -> list:
    return run_page(LESSON_PAGE, _SOURCE, before, _CARD, *chunks)


class TestWithoutOmnia:
    def test_nothing_is_said_and_auto_is_this_devices_own(self):
        assert (
            _run(
                """steps.begin({ideas: []}); steps.tell("away"); steps.alone(); out.push(sent.length, steps.auto);
               steps.turn("auto", function () { out.push(steps.auto); });
               steps = SampleSteps({auto: "any.auto"}); steps.alone(); out.push(steps.auto);"""
            )
            == [0, False, True, True]
        )

    def test_it_counts_the_seconds_itself_and_waits_when_asked(self):
        assert (
            _run(
                """steps.turn("auto", function () {}); left = [];
               steps.count(3, function () { out.push("over"); }); pass(1000); waits = true; pass(5000);
               waits = false; pass(2000); out.push(left.filter(function (n) { return n !== null; }));"""
            )
            == ["over", [3, 2, 2, 2, 2, 2, 2, 1]]
        )

    def test_a_count_is_dropped(self):
        assert (
            _run(
                """steps.turn("auto", function () {}); steps.count(2, function () { out.push("over"); });
               steps.left(null); pass(9000); out.push(left.pop());"""
            )
            == [None]
        )


class TestWithOmnia:
    _OMNIA = """omnia({begin: function () { return {ok: true, voice: true, auto: false}; },
      switch: function (d) { return {ok: true, voice: false, auto: d.on}; }});"""

    def test_an_exercise_begins_once_omnia_answers(self):
        assert (
            _run(
                """steps.tell("away"); steps.keyboard(true); steps.begin({exercise: "x"});
               out.push(ops(), told("focus"), steps.voice, begun);
               function told(op) { return sent.filter(function (s) { return s[0] === op; }).map(function (s) { return s[1].held; }); }""",
                before=self._OMNIA,
            )
            == [["begin"], [True], True, 1]
        )

    def test_an_answer_for_an_exercise_just_left_is_dropped(self):
        assert _run(
            "steps.begin({}, function () { return false; }); out.push(steps.omnia, begun);",
            before=self._OMNIA,
        ) == [None, 0]

    def test_a_switch_is_omnias_to_turn(self):
        assert (
            _run(
                """steps.begin({}); steps.turn("auto", function () { out.push(steps.voice, steps.auto); });
               steps.count(1, function () { out.push("never"); }); pass(5000);""",
                before=self._OMNIA,
            )
            == [False, True]
        )

    def test_what_omnia_says_is_heard_until_the_card_goes(self):
        assert _run(
            """steps.hear(function (d) { out.push(d.type); }); tell({type: "tick"}); steps.stop(); tell({type: "next"});""",
            before=self._OMNIA,
        ) == ["tick"]
