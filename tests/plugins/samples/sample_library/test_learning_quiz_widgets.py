"""The Learning Quiz templates' own scripts, run in node on the shared fake page.

Each test renders a side with an invented card's fields, as Anki would, builds it under ``#qa``,
runs its scripts, then plays the learner: clicks, keys, a flip (the back rendered into the same
page). ``calls`` records every ``pycmd``; the timers that turn the card over run only when a test
runs them. Skips without node.
"""

from __future__ import annotations

import json
import re

import pytest

from omnia.core.reviewer.answer_events import QUIZ, AnswerEvent, reports_quiz
from omnia.core.reviewer.web_injector import parse_message
from tests.plugins.samples.sample_library.learning_quiz_page import (
    PRELUDE,
    CardTemplate,
    PageScript,
    field_text,
    templates,
)

_CARD_ID = 4242
_QUIZ_FRONT, _QUIZ_BACK = (CardTemplate(s) for s in templates()["Quiz"])
_SELF_FRONT, _SELF_BACK = (CardTemplate(s) for s in templates()["Self"])

_CHOICE = {
    "ID": "PY-01-002",
    "Track": "Python",
    "Module": "01 Basics",
    "Seq": "2/9",
    "Format": "PM",
    "Grading": "choice",
    "Prompt": "What does this print?",
    "Code": "print(7 // 2)",
    # stored order A..D; the importer writes JSON HTML-escaped, so "<" arrives as "&lt;"
    "Options": field_text(["3", "3.5", "4", "<class 'int'>"]),
    "AnswerKey": "A",
    "OptionWhy": field_text(
        [
            "// is floor division: 3.5 rounded down.",
            "That is 7 / 2, true division.",
            "// rounds down, never up.",
            "That is type(7 // 2), not its value.",
        ]
    ),
    "Explanation": "Floor division keeps ints as ints.",
    "QuizCard": "x",
}
_TYPED = {
    "ID": "PY-01-004",
    "Format": "PT",
    "Grading": "typed",
    "Prompt": "Type the value.",
    "Code": "sum([0.1, 0.15])",
    "Answer": "0.25",
    "Accept": field_text({"value": 0.25, "abs_tol": 1e-6, "also": ["1/4"]}),
    "QuizCard": "x",
}
_LINES = ["edit the file", "git add file.py", "git commit -m 'fix'", "git push"]
_ORDER = {
    "ID": "GIT-01-003",
    "Format": "PO",
    "Grading": "order",
    "Prompt": "Put the steps in order.",
    "Options": field_text(_LINES),
    "QuizCard": "x",
}
_SELF = {
    "ID": "PY-01-001",
    "Format": "EW",
    "Grading": "self",
    "Prompt": "Why does `len` of a list not get slower as the list grows?",
    "Answer": "A list stores its length; len reads it.",
    "KeyPoints": "the list keeps a count || len reads the count || no scan of the items",
    "SelfCard": "x",
}


def _mastery(reps: int = 3) -> str:
    return f"window.omniaCard = {{card_id: {_CARD_ID}, reps: {reps}}};"


def _replying(ease: int) -> str:
    """A pycmd that records the call and answers as Memory Stages does when it stages a score.

    A declaration to the voice input goes where the page harness keeps them (``declared``).
    """
    return (
        "pycmd = function (msg, cb) { "
        'if (msg.indexOf(\'"plugin":"voice_input"\') >= 0) { '
        "declared.push(JSON.parse(msg.slice(6)).data); return; } "
        "calls.push(msg); "
        f"if (cb) {{ cb({{ok: true, ease: {ease}}}); }} }};"
    )


_NO_OMNIA = "pycmd = undefined;"


def _side(template: CardTemplate, fields: dict[str, str]) -> str:
    return PageScript.side(template.render(fields))


def _score(message: str) -> AnswerEvent:
    parsed = parse_message(message)
    assert parsed is not None
    assert (parsed.plugin, parsed.op) == ("answer", "quiz")
    score = AnswerEvent.parse(parsed.data, QUIZ)
    assert score is not None, message
    return score


class TestChoice:
    def test_a_right_pick_scores_one_and_turns_the_card_over(self, run_in_page):
        (state,) = run_in_page(
            PRELUDE,
            _mastery(),
            _side(_QUIZ_FRONT, _CHOICE),
            """
            clock += 4000;
            fire(optionIs("3"), "click");
            var right = optionIs("3");
            out.push({calls: calls.slice(), ok: right.classList.contains("lq-ok"),
                      why: right.querySelector(".lq-why").textContent,
                      result: byClass("lq-result")[0].textContent,
                      flips: runTimers(), after: calls.slice()});
            """,
        )

        assert state["calls"] == [f"omnia:answer:quiz:1:1:4000:{_CARD_ID}"]
        assert state["ok"]
        assert state["why"] == "// is floor division: 3.5 rounded down."
        assert state["result"] == "✓ Right"
        assert state["flips"] == [900]
        assert state["after"][-1] == "ans"

    def test_a_wrong_pick_scores_zero_marks_the_right_one_and_explains_the_pick(
        self, run_in_page
    ):
        (state,) = run_in_page(
            PRELUDE,
            _mastery(),
            _side(_QUIZ_FRONT, _CHOICE),
            """
            fire(optionIs("4"), "click");
            var picked = optionIs("4"), right = optionIs("3");
            out.push({calls: calls.slice(), picked: picked.className, right: right.className,
                      why: byClass("lq-why").map(function (w) { return w.textContent; }),
                      disabled: byClass("lq-opt").every(function (b) { return b.disabled; }),
                      flips: runTimers()});
            """,
        )

        assert _score(state["calls"][0]).correct == 0
        assert "lq-bad" in state["picked"] and "lq-picked" in state["picked"]
        assert "lq-ok" in state["right"]
        assert state["why"] == ["// rounds down, never up."]
        assert state["disabled"]
        assert state["flips"] == [2200]

    def test_zero_is_i_dont_know_and_explains_the_answer(self, run_in_page):
        (state,) = run_in_page(
            PRELUDE,
            _mastery(),
            _side(_QUIZ_FRONT, _CHOICE),
            """
            var prevented = key("0");
            out.push({prevented: prevented, calls: calls.slice(),
                      why: byClass("lq-why").map(function (w) { return w.textContent; })});
            """,
        )

        assert state["prevented"]
        assert _score(state["calls"][0]).correct == 0
        assert state["why"] == ["// is floor division: 3.5 rounded down."]

    def test_keys_pick_by_the_number_shown(self, run_in_page):
        (state,) = run_in_page(
            PRELUDE,
            _mastery(),
            _side(_QUIZ_FRONT, _CHOICE),
            """
            var order = shown();
            key("2");
            out.push({order: order,
                      picked: shown()[byClass("lq-opt").findIndex(function (b) {
                        return b.classList.contains("lq-picked"); })]});
            """,
        )

        assert state["picked"] == state["order"][1]

    def test_html_escaped_json_options_read_as_text(self, run_in_page):
        (state,) = run_in_page(
            PRELUDE, _mastery(), _side(_QUIZ_FRONT, _CHOICE), "out.push(shown());"
        )

        assert sorted(state) == sorted(["3", "3.5", "4", "<class 'int'>"])

    def test_a_missing_answer_key_asks_for_one_and_reports_nothing(self, run_in_page):
        fields = {**_CHOICE, "AnswerKey": ""}
        (state,) = run_in_page(
            PRELUDE,
            _mastery(),
            _side(_QUIZ_FRONT, fields),
            'out.push({problem: textOf("lq-widget"), options: byClass("lq-opt").length});',
        )

        assert "AnswerKey" in state["problem"]
        assert state["options"] == 0


class TestShuffling:
    def _orders(self, run_in_page, preludes: list[str]) -> list[list[str]]:
        chunks = [PRELUDE]
        for prelude in preludes:
            chunks += [prelude, _side(_QUIZ_FRONT, _CHOICE), "out.push(shown());"]
        return run_in_page(*chunks)

    def test_the_same_showing_draws_the_same_order(self, run_in_page):
        first, again = self._orders(run_in_page, [_mastery(5), _mastery(5)])

        assert first == again

    def test_each_review_draws_a_new_order(self, run_in_page):
        orders = self._orders(run_in_page, [_mastery(reps) for reps in range(8)])

        assert len({tuple(o) for o in orders}) > 1

    def test_without_omnia_the_options_keep_their_stored_order(self, run_in_page):
        (order,) = self._orders(run_in_page, ["delete window.omniaCard;"])

        assert order == ["3", "3.5", "4", "<class 'int'>"]


class TestTyped:
    _CASES = [
        ({"value": 0.25, "abs_tol": 1e-6, "also": ["1/4"]}, "0.25", True),
        ({"value": 0.25, "abs_tol": 1e-6, "also": ["1/4"]}, " 0.25 ", True),
        ({"value": 0.25, "abs_tol": 1e-6, "also": ["1/4"]}, "Fraction(1, 4)", True),
        ({"value": 0.25, "abs_tol": 1e-6, "also": ["1/4"]}, "2.5e-1", True),
        ({"value": 0.25, "abs_tol": 1e-6, "also": ["1/4"]}, "1 / 4", True),
        ({"value": 0.25, "abs_tol": 1e-6, "also": ["1/4"]}, "0.2501", False),
        ({"value": 0.25, "abs_tol": 1e-6, "also": ["1/4"]}, "a quarter", False),
        ({"value": 1000, "rel_tol": 0.05}, "1040", True),
        ({"value": 1000, "rel_tol": 0.05}, "950", True),
        ({"value": 1000, "rel_tol": 0.05}, "1.06e3", False),
        ({"value": 3}, "3.", True),
        ({"value": 3}, "Fraction(3, 1)", True),
        ({"value": 3}, "3.0000001", False),
        ({"value": 0.1}, "1/10", True),
        ({"value": -1}, "1", False),
        ({"value": 2}, "4/0", False),
        ({"value": True}, "True", True),
        ({"value": 1}, "Fraction(1, 4)", False),
        ({"value": True}, "1", False),
        ({"value": False}, "false", True),
        ({"value": "inf", "also": ["inf", "math.inf"]}, "math.inf", None),
    ]

    def test_the_value_is_read_and_compared_like_python(self, run_in_page):
        checks = "\n".join(
            'document.getElementById("lq-d-accept").textContent = '
            + json.dumps(json.dumps(accept))
            + "; out.push(window.LQ.accept() ? window.LQ.matches("
            + json.dumps(typed)
            + ", window.LQ.accept()) : null);"
            for accept, typed, _ in self._CASES
        )
        results = run_in_page(PRELUDE, _mastery(), _side(_QUIZ_FRONT, _TYPED), checks)

        # "inf" is no number: such a card has no value to compare against at all.
        assert results == [expected for _, _, expected in self._CASES]

    def test_without_accept_the_answer_field_is_the_value(self, run_in_page):
        fields = {**_TYPED, "Accept": "", "Answer": "0.5"}
        right, wrong = run_in_page(
            PRELUDE,
            _mastery(),
            _side(_QUIZ_FRONT, fields),
            'out.push(window.LQ.matches("1/2", window.LQ.accept()));'
            'out.push(window.LQ.matches("0.55", window.LQ.accept()));',
        )

        assert (right, wrong) == (True, False)

    def test_enter_checks_reports_and_turns_over(self, run_in_page):
        (state,) = run_in_page(
            PRELUDE,
            _mastery(),
            _side(_QUIZ_FRONT, _TYPED),
            """
            var input = byClass("lq-input")[0];
            input.value = "Fraction(1, 4)";
            clock += 2500;
            var stopped = false;
            fire(input, "keydown", {key: "Enter", stopPropagation: function () { stopped = true; }});
            out.push({calls: calls.slice(), stopped: stopped, input: input.className,
                      flips: runTimers()});
            """,
        )

        assert state["calls"] == [f"omnia:answer:quiz:1:1:2500:{_CARD_ID}"]
        assert state["stopped"]
        assert "lq-ok" in state["input"]
        assert state["flips"] == [900]

    @pytest.mark.parametrize(
        ("typed", "result"),
        [("0.3", "✗ The answer is 0.25"), ("", "The answer is 0.25")],
    )
    def test_a_wrong_value_or_an_empty_enter_scores_zero(
        self, run_in_page, typed, result
    ):
        (state,) = run_in_page(
            PRELUDE,
            _mastery(),
            _side(_QUIZ_FRONT, _TYPED),
            f"var typed = {json.dumps(typed)};",
            """
            var input = byClass("lq-input")[0];
            input.value = typed;
            fire(input, "keydown", {key: "Enter"});
            out.push({calls: calls.slice(), result: byClass("lq-result")[0].textContent,
                      flips: runTimers()});
            """,
        )

        assert _score(state["calls"][0]).correct == 0
        assert state["result"] == result
        assert state["flips"] == [2200]

    def test_the_back_shows_what_was_typed_and_what_is_accepted(self, run_in_page):
        (state,) = run_in_page(
            PRELUDE,
            _mastery(),
            _side(_QUIZ_FRONT, _TYPED),
            """
            var input = byClass("lq-input")[0];
            input.value = "0.3";
            fire(input, "keydown", {key: "Enter"});
            """,
            _side(_QUIZ_BACK, _TYPED),
            """
            out.push({result: textOf("lq-result"), value: byClass("lq-value-main")[0].textContent,
                      rule: byClass("lq-value-rule")[0].textContent,
                      model: document.getElementById("lq-model").className});
            """,
        )

        assert state["result"] == "You typed 0.3 · the answer is 0.25"
        assert state["value"] == "0.25"
        assert state["rule"] == "within ±0.000001 · also 1/4"
        assert "lq-hide" in state["model"]


class TestOrder:
    def _tap(self, lines: list[str]) -> str:
        return "".join(
            f"fire(optionIs({json.dumps(line)}), 'click');" for line in lines
        )

    def test_all_in_place_is_right(self, run_in_page):
        (state,) = run_in_page(
            PRELUDE,
            _mastery(),
            _side(_QUIZ_FRONT, _ORDER),
            self._tap(_LINES),
            """
            out.push({calls: calls.slice(), result: byClass("lq-result")[0].textContent,
                      ok: byClass("lq-ok").length, flips: runTimers()});
            """,
        )

        assert _score(state["calls"][0]) == AnswerEvent(_CARD_ID, QUIZ, 1, 1, 0)
        assert state["result"] == "✓ Right order"
        assert state["ok"] == len(_LINES)
        assert state["flips"] == [900]

    def test_any_line_out_of_place_is_wrong(self, run_in_page):
        swapped = [_LINES[1], _LINES[0], *_LINES[2:]]
        front, back = run_in_page(
            PRELUDE,
            _mastery(),
            _side(_QUIZ_FRONT, _ORDER),
            self._tap(swapped),
            """
            out.push({calls: calls.slice(), result: byClass("lq-result")[0].textContent,
                      flips: runTimers()});
            """,
            _side(_QUIZ_BACK, _ORDER),
            'out.push(textOf("lq-result"));',
        )

        assert _score(front["calls"][0]).correct == 0
        assert front["result"] == "✗ 2 of 4 in place"
        assert front["flips"] == [2200]
        assert back == "Your order: 2 of 4 in place"

    # two lines come out of a shuffle in the right order half the time
    @pytest.mark.parametrize("lines", [_LINES, _LINES[:2]])
    def test_the_lines_are_never_shown_in_the_right_order(self, run_in_page, lines):
        fields = {**_ORDER, "Options": field_text(lines)}
        chunks = [PRELUDE]
        for prelude in [_mastery(reps) for reps in range(25)] + [
            "delete window.omniaCard;"
        ]:
            chunks += [prelude, _side(_QUIZ_FRONT, fields), "out.push(shown());"]
        orders = run_in_page(*chunks)

        assert all(sorted(o) == sorted(lines) for o in orders)
        assert lines not in orders

    def test_reset_clears_the_taps_and_keys_tap_by_position(self, run_in_page):
        (state,) = run_in_page(
            PRELUDE,
            _mastery(),
            _side(_QUIZ_FRONT, _ORDER),
            """
            key("1"); key("2");
            var before = byClass("lq-tapped").length;
            fire(byClass("lq-btn").find(function (b) { return b.textContent === "Reset"; }), "click");
            out.push({before: before, after: byClass("lq-tapped").length, calls: calls.length});
            """,
        )

        assert state == {"before": 2, "after": 0, "calls": 0}


class TestSelfChecklist:
    def _page(self, *chunks: str) -> list[str]:
        return [
            PRELUDE,
            _mastery(),
            _side(_SELF_FRONT, _SELF),
            "clock += 7000;",
            _side(_SELF_BACK, _SELF),
            *chunks,
        ]

    def test_nothing_is_reported_until_a_point_is_touched(self, run_in_page):
        (state,) = run_in_page(*self._page("""
                out.push({calls: calls.length, ticked: byClass("lq-on").length,
                          note: textOf("lq-check-note")});
                """))

        assert state["calls"] == 0
        assert state["ticked"] == 3
        assert state["note"].startswith("All ticked")

    def test_every_change_reports_ticked_out_of_total_in_the_json_form(
        self, run_in_page
    ):
        (state,) = run_in_page(*self._page("""
                var points = byClass("lq-point");
                fire(points[0], "click");
                fire(points[1], "click");
                fire(points[1], "click");
                out.push({calls: calls.slice(), note: textOf("lq-check-note")});
                """))

        scores = [_score(call) for call in state["calls"]]
        assert scores == [
            AnswerEvent(_CARD_ID, QUIZ, 2, 3, 7000),
            AnswerEvent(_CARD_ID, QUIZ, 1, 3, 7000),
            AnswerEvent(_CARD_ID, QUIZ, 2, 3, 7000),
        ]
        assert all(not reports_quiz(call) for call in state["calls"])
        assert state["note"] == "2 of 3 recalled · grade yourself with the buttons"

    def test_the_note_names_the_grade_omnia_staged(self, run_in_page):
        (note,) = run_in_page(
            *self._page(
                _replying(2),
                'fire(byClass("lq-point")[2], "click"); out.push(textOf("lq-check-note"));',
            )
        )

        assert note == "2 of 3 recalled · Omnia grades this card Hard"

    def test_the_self_front_shows_worked_steps_with_blanks(self, run_in_page):
        steps = [
            {"label": "Add", "text": "sum the items: 12"},
            {"label": "Count", "text": "?", "blank": True},
        ]
        fields = {**_SELF, "Steps": field_text(steps)}
        (state,) = run_in_page(
            PRELUDE,
            _side(_SELF_FRONT, fields),
            """
            out.push(byClass("lq-step").map(function (s) {
              return [s.className, s.textContent]; }));
            """,
        )

        assert state == [
            ["lq-step", "Addsum the items: 12"],
            ["lq-step lq-blank", "Count?"],
        ]


class TestTheBack:
    def test_after_a_pick_every_option_shows_its_mark_and_why(self, run_in_page):
        (state,) = run_in_page(
            PRELUDE,
            _mastery(),
            _replying(3),
            _side(_QUIZ_FRONT, _CHOICE),
            'fire(optionIs("3"), "click");',
            _side(_QUIZ_BACK, _CHOICE),
            """
            out.push({result: textOf("lq-result"), grade: textOf("lq-grade"),
                      marks: byClass("lq-mark").map(function (m) { return m.textContent; }),
                      whys: byClass("lq-why").length});
            """,
        )

        assert state["result"].startswith("You picked ")
        assert state["result"].endswith(" · right")
        assert state["grade"] == "Omnia grades this card Good from your answer"
        assert sorted(state["marks"]) == ["✓", "✗", "✗", "✗"]
        assert state["whys"] == 4

    def test_a_card_turned_over_unanswered_asks_for_a_grade(self, run_in_page):
        (state,) = run_in_page(
            PRELUDE,
            _mastery(),
            _side(_QUIZ_FRONT, _CHOICE),
            _side(_QUIZ_BACK, _CHOICE),
            """
            var prevented = key("1");
            out.push({result: textOf("lq-result"), prevented: prevented, calls: calls.length});
            """,
        )

        assert state["result"] == "Not answered: grade yourself"
        # the answer buttons' keys reach Anki again on the back
        assert not state["prevented"]
        assert state["calls"] == 0

    def test_a_late_timer_never_turns_over_the_next_side(self, run_in_page):
        (flips,) = run_in_page(
            PRELUDE,
            _mastery(),
            _side(_QUIZ_FRONT, _CHOICE),
            'fire(optionIs("3"), "click");',
            _side(_QUIZ_BACK, _CHOICE),
            "runTimers(); out.push(calls.filter(function (c) { return c === 'ans'; }));",
        )

        assert flips == []


class TestWithoutOmnia:
    """AnkiMobile, AnkiDroid, a preview: no ``pycmd`` and no ``window.omniaCard``."""

    def test_the_quiz_still_runs_and_says_to_grade_yourself(self, run_in_page):
        front, back = run_in_page(
            PRELUDE,
            _NO_OMNIA,
            _side(_QUIZ_FRONT, _CHOICE),
            """
            var order = shown();
            fire(optionIs("4"), "click");
            out.push({order: order, right: optionIs("3").className, timers: timers.length,
                      how: textOf("lq-how"), calls: calls.length});
            """,
            _side(_QUIZ_BACK, _CHOICE),
            'out.push({result: textOf("lq-result"), grade: textOf("lq-grade")});',
        )

        assert front["order"] == ["3", "3.5", "4", "<class 'int'>"]
        assert "lq-ok" in front["right"]
        assert front["timers"] == 0 and front["calls"] == 0
        assert front["how"] == "Flip to see why, then grade yourself"
        assert back == {
            "result": "You picked 3 · the answer is 1",
            "grade": "Grade yourself with the buttons",
        }

    def test_the_checklist_counts_without_reporting(self, run_in_page):
        (note,) = run_in_page(
            PRELUDE,
            _NO_OMNIA,
            _side(_SELF_FRONT, _SELF),
            _side(_SELF_BACK, _SELF),
            'fire(byClass("lq-point")[0], "click"); out.push(textOf("lq-check-note"));',
        )

        assert note == "2 of 3 recalled · grade yourself with the buttons"


#: How the guide's format table says each format is answered (CQ and FE may also be Self).
_USUAL_WAY = {
    "CQ": "choice",
    "PM": "choice",
    "PT": "typed",
    "KC": "choice",
    "PO": "order",
    "SB": "choice",
    "WE": "self",
    "FE": "choice",
    "EW": "self",
    "CC": "choice",
    "DL": "choice",
    "SC": "choice",
    "NE": "typed",
}
_BY_WAY = {"choice": _CHOICE, "typed": _TYPED, "order": _ORDER, "self": _SELF}
_PM_KEY_STEP = "Predict the exact output in your head, before you look at the options."
_GRADES_ITSELF = "The card turns over and grades itself."
_GRADE_YOURSELF = "On the back, grade yourself with the buttons."
_READ_BOX = """
var box = byClass("lq-todo-box")[0];
out.push(box ? {open: box.open, hint: byClass("lq-todo-hint")[0].textContent,
  steps: byClass("lq-todo-steps")[0].children.map(function (li) { return li.textContent; })}
  : null);
"""
#: The browser's focus, which the fake page lacks: ``focus()`` moves it, and a press on the
#: folded line moves it to the line (a <summary> is focusable) unless a listener prevents the
#: press's default; the click then toggles the box.
_FOCUS = """
Node.prototype.focus = function () { document.activeElement = this; };
function clickTheLine() {
  var head = byClass("lq-todo-head")[0], hint = byClass("lq-todo-hint")[0], kept = false;
  fire(hint, "mousedown", {preventDefault: function () { kept = true; }});
  if (!kept) head.focus();
  fire(hint, "click");
  head.parentNode.open = !head.parentNode.open;
}
"""


def _card(fmt: str, way: str) -> tuple[CardTemplate, dict[str, str]]:
    """The front of a card of format ``fmt`` answered ``way`` ("self": a Self card)."""
    return (_SELF_FRONT if way == "self" else _QUIZ_FRONT), {
        **_BY_WAY[way],
        "Format": fmt,
    }


class TestWhatToDo:
    """The box under the question: the format's own steps, then how to answer; in full until
    the card is familiar."""

    def test_the_usual_ways_cover_every_format_the_cards_name(self):
        # the first script after the Settings block: the shared helpers
        core = templates()["Quiz"][0].split("<script>")[2]
        formats = re.search(r"var FORMATS = \{(.*?)\};", core, re.S)

        assert formats is not None
        assert set(re.findall(r"\b([A-Z]{2}):", formats[1])) == set(_USUAL_WAY)

    def test_every_format_has_its_own_two_to_four_steps(self, run_in_page):
        # a card without a format shows only how to answer
        cases = [*_USUAL_WAY.items(), *(("", way) for way in _BY_WAY)]
        chunks = [PRELUDE, _mastery(0)]
        for fmt, way in cases:
            chunks += [_side(*_card(fmt, way)), _READ_BOX]
        steps = [box["steps"] for box in run_in_page(*chunks)]
        formats = steps[: len(_USUAL_WAY)]
        bare = dict(zip(_BY_WAY, steps[len(_USUAL_WAY) :], strict=True))

        for (fmt, way), shown in zip(_USUAL_WAY.items(), formats, strict=True):
            assert 2 <= len(shown) <= 4, fmt
            # the format's own steps come first, then how to answer
            assert len(shown) > len(bare[way]), fmt
            assert shown[-len(bare[way]) :] == bare[way], fmt
        assert len({tuple(shown) for shown in formats}) == len(_USUAL_WAY)

    @pytest.mark.parametrize(("fmt", "way"), [("CQ", "self"), ("FE", "self")])
    def test_a_format_answered_on_a_self_card_ends_with_the_checklist(
        self, run_in_page, fmt, way
    ):
        (box,) = run_in_page(PRELUDE, _mastery(0), _side(*_card(fmt, way)), _READ_BOX)

        assert box["steps"][-2:] == [
            "Flip the card.",
            "Untick each key point you missed: that is your grade.",
        ]

    @pytest.mark.parametrize(
        ("reps", "full"), [(0, True), (1, True), (2, False), (9, False)]
    )
    def test_it_folds_to_its_key_step_once_the_card_is_familiar(
        self, run_in_page, reps, full
    ):
        (box,) = run_in_page(
            PRELUDE, _mastery(reps), _side(_QUIZ_FRONT, _CHOICE), _READ_BOX
        )

        assert box["open"] is full
        assert box["hint"] == _PM_KEY_STEP
        assert box["steps"][1] == _PM_KEY_STEP
        assert box["steps"][-1] == _GRADES_ITSELF

    def test_in_another_app_it_shows_in_full_and_you_grade(self, run_in_page):
        quiz, self_card = run_in_page(
            PRELUDE,
            _NO_OMNIA,
            _side(_QUIZ_FRONT, _CHOICE),
            _READ_BOX,
            _side(_SELF_FRONT, _SELF),
            _READ_BOX,
        )

        assert quiz["open"] is True and self_card["open"] is True
        assert quiz["steps"][-1] == _GRADE_YOURSELF
        assert self_card["steps"][-1] == (
            "Untick each key point you missed, then grade yourself with the buttons."
        )

    @pytest.mark.parametrize(
        ("handler", "grade"),
        [
            # Answer Grading on: it takes the score, and its grade comes back
            (_replying(3), "Omnia grades this card Good from your answer"),
            # Answer Grading off: nothing takes the score (the fake pycmd replies null)
            ("", "Grade yourself with the buttons"),
        ],
        ids=["card-info-hidden", "answer-grading-off"],
    )
    def test_with_pycmd_but_no_card_info_it_shows_in_full_and_names_both_graders(
        self, run_in_page, handler, grade
    ):
        # Without window.omniaCard the template cannot tell these two apart, so the box
        # says both; the card reports its score and turns over in either.
        quiz, self_card, calls, back = run_in_page(
            PRELUDE,
            handler,
            _side(_QUIZ_FRONT, _CHOICE),
            _READ_BOX,
            _side(_SELF_FRONT, _SELF),
            _READ_BOX,
            _side(_QUIZ_FRONT, _CHOICE),
            'fire(optionIs("3"), "click"); runTimers(); out.push(calls);',
            _side(_QUIZ_BACK, _CHOICE),
            'out.push(textOf("lq-grade"));',
        )

        assert quiz["open"] is True and self_card["open"] is True
        assert quiz["steps"][-1] == (
            "The card turns over and, with Answer Grading on, grades itself; "
            "otherwise grade yourself with the buttons."
        )
        assert self_card["steps"][-1] == (
            "Untick each key point you missed: with Answer Grading on, that is your "
            "grade; otherwise grade yourself with the buttons."
        )
        assert _score(calls[0]) == AnswerEvent(0, QUIZ, 1, 1, 0)
        assert calls[1:] == ["ans"]
        assert back == grade

    def test_a_self_card_without_key_points_says_to_grade_with_the_buttons(
        self, run_in_page
    ):
        fields = {k: v for k, v in _SELF.items() if k != "KeyPoints"}
        box, checklist = run_in_page(
            PRELUDE,
            _mastery(0),
            _side(_SELF_FRONT, fields),
            _READ_BOX,
            _side(_SELF_BACK, fields),
            'out.push(textOf("lq-check"));',
        )

        assert box["steps"][-2:] == [
            "Flip the card and compare with the answer.",
            "Grade yourself with the buttons.",
        ]
        # the back it promises: no checklist to untick
        assert checklist is None

    def test_opening_the_folded_line_leaves_the_keyboard_in_the_typed_input(
        self, run_in_page
    ):
        (state,) = run_in_page(
            PRELUDE,
            _FOCUS,
            _mastery(9),
            _side(_QUIZ_FRONT, _TYPED),
            """
            var input = byClass("lq-input")[0], box = byClass("lq-todo-box")[0];
            var before = {open: box.open, focused: document.activeElement === input};
            clickTheLine();
            out.push({before: before, open: box.open, focused: document.activeElement === input});
            """,
        )

        assert state == {
            "before": {"open": False, "focused": True},
            "open": True,
            "focused": True,
        }

    @pytest.mark.parametrize(
        ("front", "back", "fields"),
        [
            (_QUIZ_FRONT, _QUIZ_BACK, _CHOICE),
            (_SELF_FRONT, _SELF_BACK, _SELF),
        ],
    )
    def test_it_is_drawn_on_the_front_only(self, run_in_page, front, back, fields):
        shown, flipped = run_in_page(
            PRELUDE,
            _mastery(0),
            _side(front, fields),
            'out.push(byClass("lq-todo-box").length);',
            _side(back, fields),
            'out.push([textOf("lq-todo"), byClass("lq-todo-box").length]);',
        )

        assert shown == 1
        assert flipped == [None, 0]


class TestAnsweredAloud:
    """Each widget declares what answers it to Omnia's voice input, and applies a spoken
    answer (the ``omnia-voice`` event) exactly as the tap or the key."""

    def test_a_choice_declares_its_options_in_the_order_shown(self, run_in_page):
        (state,) = run_in_page(
            PRELUDE,
            _mastery(),
            _side(_QUIZ_FRONT, _CHOICE),
            "out.push({declared: declared, shown: shown()});",
        )

        assert state["declared"] == [
            {"kind": "choice", "options": state["shown"], "card_id": _CARD_ID}
        ]

    def test_a_spoken_pick_is_scored_as_a_tap_on_the_option_shown_there(
        self, run_in_page
    ):
        (state,) = run_in_page(
            PRELUDE,
            _mastery(),
            _side(_QUIZ_FRONT, _CHOICE),
            """
            var order = shown();
            say({card_id: 4242, understood: true, dont_know: false, index: 1});
            out.push({order: order, calls: calls.slice(),
                      picked: shown()[byClass("lq-opt").findIndex(function (b) {
                        return b.classList.contains("lq-picked"); })]});
            """,
        )

        assert state["picked"] == state["order"][1]
        assert len(state["calls"]) == 1  # one score, as for a tap

    def test_i_dont_know_said_is_zero(self, run_in_page):
        (state,) = run_in_page(
            PRELUDE,
            _mastery(),
            _side(_QUIZ_FRONT, _CHOICE),
            "say({understood: true, dont_know: true, index: null});"
            "out.push({calls: calls.slice(), picked: byClass('lq-picked').length});",
        )

        assert _score(state["calls"][0]).correct == 0 and state["picked"] == 0

    def test_an_answer_not_understood_changes_nothing(self, run_in_page):
        (state,) = run_in_page(
            PRELUDE,
            _mastery(),
            _side(_QUIZ_FRONT, _CHOICE),
            "say({understood: false, index: null, text: 'banana'});"
            "out.push(calls.slice());",
        )

        assert state == []

    def test_a_typed_value_said_as_a_number_is_checked(self, run_in_page):
        (state,) = run_in_page(
            PRELUDE,
            _mastery(),
            _side(_QUIZ_FRONT, _TYPED),
            "say({understood: true, dont_know: false, value: 0.25, "
            "text: 'zero point two five'});"
            "out.push({declared: declared, calls: calls.slice(), "
            "value: byClass('lq-input')[0].value});",
        )

        # Accept's other spelling answers it too, besides a number.
        assert state["declared"] == [
            {"kind": "number", "options": ["1/4"], "card_id": _CARD_ID}
        ]
        assert state["value"] == "0.25"
        assert _score(state["calls"][0]).correct == 1

    def test_a_typed_value_that_is_words_is_checked_as_words(self, run_in_page):
        (state,) = run_in_page(
            PRELUDE,
            _mastery(),
            _side(_QUIZ_FRONT, _TYPED),
            "say({understood: true, dont_know: false, value: null, text: '1/4'});"
            "out.push(calls.slice());",
        )

        assert _score(state[0]).correct == 1  # "1/4" is in Accept's "also"

    def test_a_sentence_that_is_no_value_is_never_checked(self, run_in_page):
        # Checked, "the answer is forty-two" would fail at once; left armed, the box waits for
        # a key or the answer asked for again.
        (state,) = run_in_page(
            PRELUDE,
            _mastery(),
            _side(_QUIZ_FRONT, _TYPED),
            "say({card_id: 4242, understood: true, dont_know: false, value: null, "
            "text: 'the answer is banana'});"
            "var box = byClass('lq-input')[0];"
            "out.push({calls: calls.slice(), value: box.value || '', disabled: !!box.disabled});",
        )

        assert state == {"calls": [], "value": "", "disabled": False}

    def test_a_wrong_true_or_false_said_is_checked_and_wrong(self, run_in_page):
        card = {**_TYPED, "Answer": "True", "Accept": field_text({"value": True})}
        (state,) = run_in_page(
            PRELUDE,
            _mastery(),
            _side(_QUIZ_FRONT, card),
            "say({card_id: 4242, understood: true, dont_know: false, value: null, "
            "text: 'false'});"
            "out.push({declared: declared, calls: calls.slice()});",
        )

        assert state["declared"][0]["options"] == ["true", "false"]
        assert _score(state["calls"][0]).correct == 0

    def test_an_answer_said_to_another_card_changes_nothing(self, run_in_page):
        (state,) = run_in_page(
            PRELUDE,
            _mastery(),
            _side(_QUIZ_FRONT, _CHOICE),
            "say({card_id: 4241, understood: true, dont_know: false, index: 0});"
            "out.push({calls: calls.slice(), picked: byClass('lq-picked').length});",
        )

        assert state == {"calls": [], "picked": 0}

    def test_an_order_said_taps_the_lines_in_that_order(self, run_in_page):
        (state,) = run_in_page(
            PRELUDE,
            _mastery(),
            _side(_QUIZ_FRONT, _ORDER),
            f"var right_lines = {json.dumps(_LINES)};",
            """
            var lines = shown();
            var right = right_lines.map(function (line) { return lines.indexOf(line); });
            say({understood: true, dont_know: false, sequence: right});
            out.push({declared: declared, lines: lines, calls: calls.slice()});
            """,
        )

        assert state["declared"] == [
            {"kind": "order", "options": state["lines"], "card_id": _CARD_ID}
        ]
        score = _score(state["calls"][0])
        assert (score.correct, score.total) == (1, 1)

    def test_a_flipped_card_hears_nothing(self, run_in_page):
        (state,) = run_in_page(
            PRELUDE,
            _mastery(),
            _side(_QUIZ_FRONT, _CHOICE),
            "fire(optionIs('3'), 'click'); calls.length = 0;"
            "say({understood: true, dont_know: false, index: 1});"
            "out.push(calls.slice());",
        )

        assert state == []

    def test_without_omnia_nothing_is_declared(self, run_in_page):
        (state,) = run_in_page(
            PRELUDE, _NO_OMNIA, _side(_QUIZ_FRONT, _CHOICE), "out.push(declared);"
        )

        assert state == []
