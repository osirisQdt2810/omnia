"""The IELTS Writing templates' own scripts, run in node on the shared fake page.

Each test renders a side with an invented note's fields, as Anki would, builds it under ``#qa``,
runs its scripts, then plays the learner: writing in the box, keys, taps, a flip (the back
rendered into the same page, which keeps what the front left on ``window``). ``calls`` records
every ``pycmd``; the timers run only when a test runs them, and ``clock`` is the page's time.
No Writing card grades free text: the backs set the learner's answer beside the model and
report the learner's own ticks (or the paragraphs put in order) as the card's quiz. Skips
without node.
"""

from __future__ import annotations

import re

import pytest

from omnia.core.reviewer.answer_events import QUIZ, AnswerEvent, reports_quiz
from omnia.core.reviewer.web_injector import parse_message
from tests.conftest import REPO_ROOT
from tests.plugins.samples.library.ielts_page import IeltsSample, run_page
from tests.plugins.samples.library.learning_quiz_page import CardTemplate, PageScript

_SAMPLE = IeltsSample("ielts-writing")
_CARD = 4444
_CHART = '<svg viewBox="0 0 100 40"><text x="5" y="20">daily hires</text></svg>'
_TWIN_CHART = (
    '<svg viewBox="0 0 100 40"><text x="5" y="20">ferry passengers</text></svg>'
)
#: A frame note: its Frame and Fix cards. Demo text, never shipped.
_FRAME = {
    "ID": "W1-F-901",
    "Kind": "frame",
    "Task": "1",
    "Type": "line",
    "Frame": "The number of [what] [rose/climbed] [steadily/sharply], from [A] in [year] "
    "to [B] in [year].",
    "Ask": "Mini chart: bicycles hired per day in a town, 2015–2025.<br>Write one sentence "
    "with the trend and both figures.",
    "Figure": _CHART,
    "Model": "The number of bicycles hired each day rose steadily, from about 300 in 2015 "
    "to 900 in 2025.",
    "Points": "a trend verb (rose, climbed) || an adverb of degree || both figures with "
    "their years",
    "Weak": "The bicycles hired is increase from 300 to 900.",
    "Fixed": "The number of bicycles hired each day increased threefold, from 300 to 900.",
    "Fixes": (
        "The bicycles hired → The number of bicycles hired (a figure rises, not the bikes) "
        "|| is increase → increased (past tense: the data is past) "
        "|| from 300 to 900 → threefold, from 300 to 900 (say how big the change is)"
    ),
    "VI": "Gloss",
    "Source": "original; data: illustrative",
    "Tags": "topic::writing::t1::line band::7.5",
}
_OUTLINE = [
    "Intro: paraphrase — daily bicycle hire in two towns, 2015–2025",
    "Overview: both rose; the riverside town stayed ahead",
    "Detail: the riverside town, from 300 to 900",
    "Detail: the hill town, slow until 2020, then faster",
]
_PARTS = [
    "The line graph compares the number of bicycles hired each day in two towns from 2015 "
    "to 2025.",
    "Overall, hiring rose in both towns, and the riverside town stayed well ahead "
    "throughout.",
    "In the riverside town, daily hires climbed steadily from about 300 to 900.",
    "The hill town started from a much lower base and grew slowly until 2020, after which "
    "the pace picked up markedly.",
]
_TWIN = (
    "The graph shows the number of ferry passengers per week on two routes between 2010 and "
    "2020. Write at least 150 words.<br>" + _TWIN_CHART
)
#: A model note: its Plan and Draft cards; its Twin carries the twin's chart.
_MODEL = {
    "ID": "W1-M-91",
    "Kind": "model",
    "Task": "1",
    "Type": "line",
    "Figure": _CHART,
    "Points": "an overview with no figures || start and end figures for each town || past "
    "tenses throughout",
    "Prompt": "The graph shows how many bicycles were hired per day in two towns between "
    "2015 and 2025. Write at least 150 words.",
    "Outline": " || ".join(_OUTLINE),
    "Parts": " || ".join(_PARTS),
    "KeyPhrases": "stayed well ahead throughout || climbed steadily || the pace picked up "
    "markedly",
    "Twin": _TWIN,
    "VI": "Gloss",
    "Source": "original; data: illustrative",
    "Tags": "topic::writing::t1::line band::7.5",
}
_RUBRIC = (
    "Task response :: answers part of the task :: answers all of it, a clear position :: "
    "a fully developed position || Coherence :: some linking :: clear paragraphs :: ideas "
    "flow with ease || Vocabulary :: enough words :: some less common words :: a wide, "
    "precise range || Grammar :: simple and some complex :: many error-free sentences :: "
    "most sentences error-free"
)
#: An exam note: its Exam card, a Task 2 with a short model and the rubric.
_EXAM = {
    "ID": "WX-90-2",
    "Kind": "exam",
    "Task": "2",
    "Type": "opinion",
    "Prompt": "Some people think every town should close its centre to private cars. To what "
    "extent do you agree or disagree? Write at least 250 words.",
    "Parts": "A first paragraph of the model. || A second paragraph of the model.",
    "ExamCard": "40",
    "Test": "WX-90",
    "Words": "250",
    "ModelBand": "8",
    "ModelNote": "A clear position, kept to the end.",
    "Rubric": _RUBRIC,
    "Source": "original",
    "Tags": "topic::writing::t2::opinion",
}


def _note(fields: dict[str, str]) -> dict[str, str]:
    """``fields`` as a whole note of the note type (every other field empty)."""
    return {name: fields.get(name, "") for name in _SAMPLE.note_type["fields"]}


def _words(n: int) -> str:
    return " ".join(f"word{i}" for i in range(n))


def _card(reps: int = 3) -> str:
    return f"window.omniaCard = {{card_id: {_CARD}, reps: {reps}}};"


def _replying(ease: int) -> str:
    """A pycmd that records the call and answers as Answer Grading does when it grades."""
    return (
        "pycmd = function (msg, cb) { calls.push(msg); "
        f"if (cb) {{ cb({{ok: true, ease: {ease}}}); }} }};"
    )


_NO_OMNIA = "pycmd = undefined;"
#: The learner at the writing box: typing into it, and keys pressed in it.
_BOX = """
function box() { return document.getElementById("ie-box"); }
function write(text) { var b = box(); b.value = text; fire(b, "input"); }
function press(k, extra) {
  var prevented = false;
  fire(box(), "keydown", Object.assign({key: k, preventDefault: function () {
    prevented = true; }}, extra || {}));
  return prevented;
}
function hidden(id) { return document.getElementById(id).classList.contains("ie-hide"); }
function reports() { return calls.filter(function (c) { return c !== "ans"; }); }
"""


def _front(template: str, fields: dict[str, str]) -> str:
    return _SAMPLE.side(template, False, fields)


def _back(template: str, fields: dict[str, str]) -> str:
    return _SAMPLE.side(template, True, fields)


def _score(message: str) -> AnswerEvent:
    parsed = parse_message(message)
    assert parsed is not None
    assert (parsed.plugin, parsed.op) == ("answer", "quiz")
    score = AnswerEvent.parse(parsed.data, QUIZ)
    assert score is not None, message
    return score


def _scores(messages: list[str]) -> list[tuple[int, int]]:
    return [(s.correct, s.total) for s in map(_score, messages)]


class TestFrame:
    def test_the_front_asks_for_one_sentence_on_the_frame_without_the_model(self):
        (state,) = run_page(
            _card(),
            _BOX,
            _front("Frame", _FRAME),
            """
            out.push({card: text("#ie-card"), slots: all(".ie-slot"), frame: text("#ie-frame"),
                      type: text("#ie-type"), figure: document.querySelectorAll(
                        ".ie-figure svg").length, band: text("#ie-band"),
                      focused: document.activeElement === box(), how: text("#ie-how")});
            """,
        )

        assert "Write one sentence with the trend" in state["card"]
        assert "rose steadily" not in state["card"]
        assert state["slots"] == [
            "what",
            "rose/climbed",
            "steadily/sharply",
            "A",
            "year",
            "B",
            "year",
        ]
        assert state["frame"] == (
            "The number of what rose/climbed steadily/sharply, from A in year to B in year."
        )
        assert state["type"] == "Line graph"
        assert state["figure"] == 1
        assert state["band"] == "band 7.5"
        assert state["focused"]

    def test_enter_turns_it_over_and_shift_enter_starts_a_new_line(self):
        (state,) = run_page(
            _card(),
            _replying(3),
            _BOX,
            _front("Frame", _FRAME),
            """
            write("Hires rose steadily.");
            var shifted = press("Enter", {shiftKey: true});
            var none = runTimers().length;
            var entered = press("Enter");
            out.push({shifted: shifted, none: none, entered: entered, flips: runTimers(),
                      calls: calls.slice(), kept: window.__ieLast.text});
            """,
        )

        assert not state["shifted"] and state["none"] == 0
        assert state["entered"]
        assert state["flips"] == [0]
        assert state["calls"] == ["ans"]
        assert state["kept"] == "Hires rose steadily."

    def test_the_back_sets_yours_above_the_model_with_every_point_ticked(self):
        (state,) = run_page(
            _card(),
            _replying(3),
            _BOX,
            _front("Frame", _FRAME),
            'write("Hires rose from 300 to 900."); press("Enter");',
            _back("Frame", _FRAME),
            """
            out.push({yours: text("#ie-yours"), mine: hidden("ie-mine"),
                      model: text(".ie-model-line"), slots: all(".ie-slot").length,
                      points: all(".ie-check-text"), on: byClass("ie-on").length,
                      note: text("#ie-note"), reports: reports()});
            """,
        )

        assert state["yours"] == "Hires rose from 300 to 900."
        assert not state["mine"]
        assert state["model"] == _FRAME["Model"]
        assert state["slots"] == 7
        assert state["points"] == [
            "a trend verb (rose, climbed)",
            "an adverb of degree",
            "both figures with their years",
        ]
        assert state["on"] == 3
        assert state["note"] == (
            "All ticked: untick what yours misses, or grade with the buttons"
        )
        assert state["reports"] == []  # untouched: the button pressed grades the card

    def test_unticking_a_point_reports_the_share_kept_on_every_change(self):
        (state,) = run_page(
            _card(),
            _replying(2),
            _BOX,
            _front("Frame", _FRAME),
            'clock += 45000; write("Hires rose from 300 to 900."); press("Enter");',
            _back("Frame", _FRAME),
            """
            fire(byClass("ie-check")[1], "click");
            var first = {note: text("#ie-note"), mark: all(".ie-tick")};
            fire(byClass("ie-check")[1], "click");
            out.push({first: first, reports: reports()});
            """,
        )

        assert state["first"]["note"] == "2 of 3 ticked · Omnia graded this card Hard"
        assert state["first"]["mark"] == ["✓", "✗", "✓"]
        first, second = map(_score, state["reports"])
        assert (first.correct, first.total, first.elapsed_ms, first.card_id) == (
            2,
            3,
            45000,
            _CARD,
        )
        assert (second.correct, second.total) == (3, 3)

    def test_without_omnia_you_flip_and_grade_yourself(self):
        (state,) = run_page(
            _NO_OMNIA,
            _BOX,
            _front("Frame", _FRAME),
            """
            write("Hires rose.");
            fire(document.getElementById("ie-done"), "click");
            var how = text("#ie-how");
            """,
            _back("Frame", _FRAME),
            """
            fire(byClass("ie-check")[0], "click");
            out.push({how: how, note: text("#ie-note"), yours: text("#ie-yours")});
            """,
        )

        assert state["how"] == "Flip the card to compare yours with the model"
        assert state["note"] == "2 of 3 ticked · grade yourself with the buttons"
        assert state["yours"] == "Hires rose."

    def test_a_back_shown_alone_has_the_model_and_the_points_but_no_yours(self):
        (state,) = run_page(
            _back("Frame", _FRAME),
            'out.push({mine: document.getElementById("ie-mine").className, '
            'points: byClass("ie-check").length});',
        )

        assert "ie-hide" in state["mine"]
        assert state["points"] == 3


class TestFix:
    def test_the_front_asks_to_rewrite_the_band_5_sentence(self):
        (state,) = run_page(
            _BOX,
            _front("Fix", _FRAME),
            """
            out.push({weak: text(".ie-weak"), ask: text(".ie-ask"), card: text("#ie-card"),
                      task: text(".ie-fold summary")});
            """,
        )

        assert state["weak"] == _FRAME["Weak"]
        assert state["ask"] == "Rewrite it at band 7 or above."
        assert state["task"] == "The task it answers"
        assert "threefold" not in state["card"]

    def test_the_back_strikes_each_fix_in_the_weak_sentence_and_lights_it_in_the_rewrite(
        self,
    ):
        (state,) = run_page(
            _card(),
            _replying(3),
            _BOX,
            _front("Fix", _FRAME),
            'write("The number of hires increased."); press("Enter");',
            _back("Fix", _FRAME),
            """
            out.push({yours: text("#ie-yours"), struck: all("mark.ie-del"),
                      lit: all("mark.ie-ins"), from: all(".ie-fix-from"),
                      to: all(".ie-fix-to"), why: all(".ie-fix-why"),
                      note: text("#ie-note")});
            """,
        )

        assert state["yours"] == "The number of hires increased."
        assert state["struck"] == [
            "The bicycles hired",
            "is increase",
            "from 300 to 900",
        ]
        assert state["lit"] == [
            "The number of bicycles hired",
            "increased",
            "threefold, from 300 to 900",
        ]
        assert state["from"] == state["struck"]
        assert state["to"] == state["lit"]
        assert state["why"] == [
            "a figure rises, not the bikes",
            "past tense: the data is past",
            "say how big the change is",
        ]
        assert state["note"] == (
            "All ticked: untick what yours misses, or grade with the buttons"
        )

    def test_unticking_a_fix_yours_misses_reports_the_share_kept(self):
        (state,) = run_page(
            _card(),
            _replying(2),
            _BOX,
            _front("Fix", _FRAME),
            'write("Hires is increase."); press("Enter");',
            _back("Fix", _FRAME),
            'fire(byClass("ie-check")[1], "click"); out.push(reports());',
        )

        assert _scores(state) == [(2, 3)]

    def test_a_fix_in_two_stretches_is_marked_in_each(self):
        split = {
            **_FRAME,
            "Weak": "Town A hires rose. But town B hires fell.",
            "Fixed": "Hires rose in town A, whereas they fell in town B.",
            "Fixes": "hires rose … But → rose … whereas (one sentence for a contrast) "
            "|| Town A / town B → town A / town B (the place after the verb)",
        }
        (state,) = run_page(
            _back("Fix", split),
            'out.push({struck: all("mark.ie-del"), lit: all("mark.ie-ins")});',
        )

        assert state["struck"] == ["Town A", "hires rose", "But", "town B"]
        assert state["lit"] == ["rose", "town A", "whereas", "town B"]

    def test_a_fix_with_no_arrow_is_kept_as_it_is(self):
        loose = {**_FRAME, "Fixes": "Use the past tense"}
        (state,) = run_page(
            _back("Fix", loose),
            'out.push({to: all(".ie-fix-to"), from: all(".ie-fix-from")});',
        )

        assert state == {"to": ["Use the past tense"], "from": []}


_TAP = """
function tile(text) {
  return byClass("ie-tile").filter(function (t) {
    return t.querySelector(".ie-tile-text").textContent === text;
  })[0];
}
function tap(text) { fire(tile(text), "click"); }
function button(label) {
  return byClass("ie-btn").filter(function (b) { return b.textContent === label; })[0];
}
"""
#: The Outline's lines without their labels (each paragraph's job), and as the tiles show them.
_JOBS = [line.split(": ", 1)[1] for line in _OUTLINE]
_TILES = [job[0].upper() + job[1:] for job in _JOBS]


class TestPlanFront:
    def test_the_paragraphs_are_shuffled_and_never_say_where_they_go(self):
        (state,) = run_page(
            "Math.random = function () { return 0; };",
            _TAP,
            _front("Plan", _MODEL),
            """
            out.push({tiles: all(".ie-tile-text"), keys: all(".ie-tile .ie-key"),
                      status: text("#ie-status"), card: text("#ie-card"),
                      figure: document.querySelectorAll(".ie-figure svg").length});
            """,
        )

        assert state["tiles"] == [_TILES[1], _TILES[2], _TILES[3], _TILES[0]]
        assert state["keys"] == ["A", "B", "C", "D"]
        assert state["status"] == ""
        assert "Overview:" not in state["card"] and "Intro:" not in state["card"]
        assert state["figure"] == 1

    def test_a_shuffle_that_lands_in_order_is_turned_once(self):
        (state,) = run_page(
            # Each draw keeps every line where it is: the order comes out right.
            "Math.random = function () { return 0.9999; };",
            _front("Plan", _MODEL),
            'out.push(all(".ie-tile-text"));',
        )

        assert state == [_TILES[1], _TILES[2], _TILES[3], _TILES[0]]

    def test_placing_them_in_order_reports_all_in_place_and_turns_over(self):
        (state,) = run_page(
            "Math.random = function () { return 0; };",
            _card(),
            _replying(3),
            _BOX,
            _TAP,
            _front("Plan", _MODEL),
            f"""
            clock += 20000;
            {"".join(f"tap({text!r});" for text in _TILES)}
            out.push({{status: text("#ie-status"), ok: byClass("ie-ok").length,
                       keys: all(".ie-tile .ie-key"), reports: reports(),
                       flips: runTimers(), calls: calls.slice(),
                       done: document.getElementById("ie-card").className}});
            """,
        )

        (report,) = state["reports"]
        score = _score(report)
        assert (score.correct, score.total, score.elapsed_ms, score.card_id) == (
            4,
            4,
            20000,
            _CARD,
        )
        assert state["status"] == "4 of 4 in place"
        assert state["ok"] == 4
        # Each tile shows where it was put: the shuffled ones B, C, D, A went 2nd, 3rd, 4th, 1st.
        assert state["keys"] == ["2", "3", "4", "1"]
        assert 1200 in state["flips"]
        assert state["calls"][-1] == "ans"
        assert "ie-done" in state["done"]

    def test_the_score_is_the_paragraphs_in_their_right_place(self):
        (state,) = run_page(
            _card(),
            _replying(2),
            _BOX,
            _TAP,
            _front("Plan", _MODEL),
            f"""
            {"".join(f"tap({_TILES[i]!r});" for i in (0, 1, 3, 2))}
            out.push({{status: text("#ie-status"), bad: byClass("ie-bad").length,
                       reports: reports()}});
            """,
        )

        assert _scores(state["reports"]) == [(2, 4)]
        assert state["status"] == "2 of 4 in place"
        assert state["bad"] == 2

    def test_undo_takes_the_last_paragraph_back(self):
        (state,) = run_page(
            _card(),
            _replying(3),
            _BOX,
            _TAP,
            _front("Plan", _MODEL),
            f"""
            tap({_TILES[1]!r});
            var placed = text("#ie-status");
            fire(button("Undo"), "click");
            var undone = text("#ie-status");
            {"".join(f"tap({text!r});" for text in _TILES)}
            out.push({{placed: placed, undone: undone, reports: reports()}});
            """,
        )

        assert state["placed"] == "1 of 4 placed"
        assert state["undone"] == ""
        assert _scores(state["reports"]) == [(4, 4)]

    def test_zero_gives_up_and_reports_none_in_place(self):
        (state,) = run_page(
            _card(),
            _replying(1),
            _BOX,
            _TAP,
            _front("Plan", _MODEL),
            f"""
            tap({_TILES[0]!r});
            var used = key("0");
            out.push({{used: used, status: text("#ie-status"), reports: reports()}});
            """,
        )

        assert state["used"]
        assert state["status"] == "See the plan on the back"
        assert _scores(state["reports"]) == [(0, 4)]

    def test_without_omnia_the_order_shows_and_you_grade_yourself(self):
        (state,) = run_page(
            _NO_OMNIA,
            _TAP,
            _front("Plan", _MODEL),
            f"""
            {"".join(f"tap({text!r});" for text in _TILES)}
            out.push({{how: text("#ie-how"), calls: calls.slice(),
                       timers: runTimers()}});
            """,
        )

        assert state["how"] == "Flip to see the plan, then grade yourself"
        assert state["calls"] == []
        assert 1200 not in state["timers"]

    def test_an_outline_of_one_line_is_not_asked(self):
        (state,) = run_page(
            _front("Plan", {**_MODEL, "Outline": "Intro: only one"}),
            'out.push({status: text("#ie-status"), tiles: byClass("ie-tile").length});',
        )

        assert state == {
            "status": "This card needs an Outline of two lines or more.",
            "tiles": 0,
        }


class TestPlanBack:
    def test_the_plan_in_order_says_where_you_put_each_paragraph(self):
        (state,) = run_page(
            _card(),
            _replying(2),
            _TAP,
            _front("Plan", _MODEL),
            "".join(f"tap({_TILES[i]!r});" for i in (0, 1, 3, 2)),
            _back("Plan", _MODEL),
            """
            out.push({verdict: text("#ie-verdict"), grade: text("#ie-grade"),
                      labels: all(".ie-out-label"), jobs: all(".ie-out-text"),
                      marks: all(".ie-out-mark"), points: all("#ie-points li"),
                      model: document.querySelectorAll("#ie-model .ie-par").length});
            """,
        )

        assert state["verdict"] == "2 / 4 in place"
        assert state["grade"] == "Omnia graded this card Hard"
        assert state["labels"] == ["Intro", "Overview", "Detail", "Detail"]
        assert state["jobs"] == _JOBS
        assert state["marks"] == ["✓", "✓", "✗ you: 4", "✗ you: 3"]
        assert state["points"] == [
            "an overview with no figures",
            "start and end figures for each town",
            "past tenses throughout",
        ]
        assert state["model"] == 4

    def test_a_back_shown_alone_gives_the_plan_and_asks_you_to_grade(self):
        (state,) = run_page(
            _back("Plan", _MODEL),
            'out.push({verdict: text("#ie-verdict"), marks: all(".ie-out-mark"), '
            'labels: all(".ie-out-label").length});',
        )

        assert state == {
            "verdict": "Not answered here: grade yourself",
            "marks": [],
            "labels": 4,
        }


#: The model note with the Twin in the Prompt's place, as Memory Stages renders a swapped front.
_SWAPPED = {**_MODEL, "Prompt": _TWIN}


class TestDraftFront:
    def test_it_asks_for_the_whole_answer_on_the_tests_clock_with_a_word_count(self):
        (state,) = run_page(
            _card(),
            _BOX,
            _front("Draft", _MODEL),
            f"""
            var before = {{words: text("#ie-words"),
                           short: document.getElementById("ie-words").className}};
            write({_words(160)!r});
            out.push({{before: before, after: text("#ie-words"),
                       short: document.getElementById("ie-words").className,
                       clock: text("#ie-clock"), hint: text("#ie-hint"),
                       figure: hidden("ie-figure"), fresh: hidden("ie-new"),
                       card: text("#ie-card")}});
            """,
        )

        assert state["before"]["words"] == "0 words · at least 150"
        assert "ie-short" in state["before"]["short"]
        assert state["after"] == "160 words · at least 150"
        assert "ie-short" not in state["short"]
        assert state["clock"] == "⏱ 20:00"
        assert state["hint"] == "Paragraphs: Intro · Overview · Detail · Detail"
        assert not state["figure"]
        assert state["fresh"]
        assert "climbed steadily" not in state["card"]

    def test_task_2_asks_250_words_in_40_minutes(self):
        (state,) = run_page(
            _front("Draft", {**_MODEL, "Task": "2", "Figure": ""}),
            'out.push({words: text("#ie-words"), clock: text("#ie-clock")});',
        )

        assert state == {"words": "0 words · at least 250", "clock": "⏱ 40:00"}

    def test_its_clock_counts_on_in_amber_past_the_time(self):
        (state,) = run_page(
            _front("Draft", _MODEL),
            """
            clock += 20 * 60000 + 7000;
            runTimers();
            var c = document.getElementById("ie-clock");
            out.push({clock: c.textContent, amber: c.classList.contains("ie-amber")});
            """,
        )

        assert state == {"clock": "⏱ +0:07", "amber": True}

    def test_enter_starts_a_new_paragraph_and_ctrl_enter_turns_it_over(self):
        (state,) = run_page(
            _card(),
            _replying(3),
            _BOX,
            _front("Draft", _MODEL),
            """
            write("First paragraph.");
            var plain = press("Enter");
            var none = runTimers().filter(function (ms) { return ms === 0; }).length;
            var ctrl = press("Enter", {ctrlKey: true});
            runTimers();
            out.push({plain: plain, none: none, ctrl: ctrl, calls: calls.slice()});
            """,
        )

        assert not state["plain"] and state["none"] == 0
        assert state["ctrl"]
        assert state["calls"] == ["ans"]

    def test_with_the_twin_in_the_prompts_place_the_models_figure_hides(self):
        (state,) = run_page(
            _card(),
            _BOX,
            _front("Draft", _SWAPPED),
            """
            out.push({figure: hidden("ie-figure"), fresh: hidden("ie-new"),
                      prompt: text(".ie-prompt"), charts: all(".ie-card svg"),
                      swapped: window.__ieLast.swapped});
            """,
        )

        assert state["figure"]
        assert not state["fresh"]
        assert state["prompt"].startswith(
            "The graph shows the number of ferry passengers"
        )
        assert "ferry passengers" in state["prompt"]
        assert state["swapped"] is True

    def test_its_own_prompt_is_never_taken_for_the_twin(self):
        (state,) = run_page(
            _BOX,
            _front("Draft", {**_MODEL, "Twin": ""}),
            'out.push({figure: hidden("ie-figure"), swapped: window.__ieLast.swapped});',
        )

        assert state == {"figure": False, "swapped": False}


class TestDraftBack:
    _ESSAY = (
        "Hiring grew in both towns. In the riverside town it climbed steadily.\n\n"
        "In the hill town the pace picked up markedly after 2020."
    )

    def test_yours_beside_the_model_with_its_key_phrases_marked(self):
        (state,) = run_page(
            _card(),
            _replying(3),
            _BOX,
            _front("Draft", _MODEL),
            f'clock += 18 * 60000 + 40000; write({self._ESSAY!r}); press("Enter", '
            "{ctrlKey: true});",
            _back("Draft", _MODEL),
            """
            out.push({verdict: text("#ie-verdict"),
                      tone: document.getElementById("ie-verdict").className,
                      two: document.getElementById("ie-compare").className,
                      yours: text("#ie-yours"), label: text("#ie-model-label"),
                      paragraphs: all("#ie-model .ie-par").length,
                      marked: all("mark.ie-keyphrase"), phrases: all(".ie-phrase"),
                      points: all(".ie-check-text").length, fresh: hidden("ie-new"),
                      twin: hidden("ie-twin-fold"), reports: reports()});
            """,
        )

        words = len(self._ESSAY.split())
        model_words = len(" ".join(_PARTS).split())
        assert state["verdict"] == f"Yours: {words} words (at least 150) · 18:40"
        assert "ie-wrong" in state["tone"]  # under the task's 150
        assert "ie-two" in state["two"]
        assert state["yours"] == self._ESSAY
        assert state["label"] == f"Model · {model_words} words"
        assert state["paragraphs"] == 4
        assert state["marked"] == [
            "stayed well ahead throughout",
            "climbed steadily",
            "the pace picked up markedly",
        ]
        assert state["phrases"] == [
            "stayed well ahead throughout",
            "✓ climbed steadily",
            "✓ the pace picked up markedly",
        ]
        assert state["points"] == 3
        assert state["fresh"] and state["twin"]
        assert state["reports"] == []

    def test_unticking_a_point_reports_the_share_kept(self):
        (state,) = run_page(
            _card(),
            _replying(2),
            _BOX,
            _front("Draft", _MODEL),
            f'write({_words(170)!r}); press("Enter", {{ctrlKey: true}});',
            _back("Draft", _MODEL),
            """
            fire(byClass("ie-check")[0], "click");
            out.push({note: text("#ie-note"), reports: reports(),
                      tone: document.getElementById("ie-verdict").className});
            """,
        )

        assert _scores(state["reports"]) == [(2, 3)]
        assert state["note"] == "2 of 3 ticked · Omnia graded this card Hard"
        assert "ie-good" in state["tone"]

    def test_written_to_the_twin_the_back_says_the_model_answers_the_other_task(self):
        (state,) = run_page(
            _card(),
            _BOX,
            _front("Draft", _SWAPPED),
            'write("A ferry answer."); press("Enter", {ctrlKey: true});',
            _back("Draft", _MODEL),
            """
            out.push({fresh: hidden("ie-new"), note: hidden("ie-twin-note"),
                      twin: hidden("ie-twin-fold"),
                      asked: text("#ie-twin-fold .ie-fold-body")});
            """,
        )

        assert not state["fresh"] and not state["note"] and not state["twin"]
        assert "ferry passengers" in state["asked"]

    def test_a_back_shown_alone_shows_the_model_whole(self):
        (state,) = run_page(
            _BOX,
            _back("Draft", _MODEL),
            """
            out.push({verdict: text("#ie-verdict"),
                      two: document.getElementById("ie-compare").className,
                      phrases: all(".ie-phrase"), twin: hidden("ie-twin-fold")});
            """,
        )

        assert state["verdict"] == (
            "Not written here: compare the model with your answer, then grade yourself"
        )
        assert "ie-two" not in state["two"]
        assert state["phrases"] == [
            "stayed well ahead throughout",
            "climbed steadily",
            "the pace picked up markedly",
        ]
        assert state["twin"]


def _setup():
    from omnia.plugins.reviewing.memory_stage.config import MemoryStageSettings
    from omnia.plugins.samples.library.install.ledger import NoteTypeEntryLink
    from tests.plugins.samples.library.library_fakes import FakeRepo

    sample = _sample()
    repo = FakeRepo()
    assert NoteTypeEntryLink(repo, "memory_stage").write(
        sample.note_type.name, sample.manifest.memory_stage
    )
    return (
        MemoryStageSettings(**repo.raw_section("memory_stage"))
        .note_type_map()
        .setup(sample.note_type.name, [t.name for t in sample.note_type.templates], [])
    )


def _sample():
    from omnia.plugins.samples.library.catalog import SampleCatalog

    return SampleCatalog(REPO_ROOT / "docs" / "samples").get("ielts-writing")


class TestMemoryStagesAsksTheTwin:
    """Draft has no answer field: Memory Stages asks nothing on it, yet still swaps Prompt →
    Twin once the card is strong (plan risk 3), and the template hides the model's Figure.
    """

    @staticmethod
    def _plan(memory, card_id: int):
        from omnia.plugins.reviewing.memory_stage.asking.plan import ShowPlanner
        from omnia.plugins.reviewing.memory_stage.quiz import HintMaker

        setup = _setup()
        return ShowPlanner(setup.policy, HintMaker()).plan(
            card_id=card_id,
            reps=5,
            spec=setup.templates["Draft"],
            memory=memory,
            fields=_note(_MODEL),
        )

    def test_a_strong_draft_asks_the_twin_about_seven_times_in_ten(self):
        from tests.plugins.reviewing.memory_stage.asking.recall_fakes import memory_at

        plans = [self._plan(memory_at(30, 0.95), card) for card in range(300)]
        swapped = [p for p in plans if p.front_swap is not None]

        assert 0.6 < len(swapped) / len(plans) < 0.8
        assert {(p.front_swap.source, p.front_swap.target) for p in swapped} == {
            ("Prompt", "Twin")
        }
        assert not any(p.asks for p in plans)

    def test_a_new_draft_asks_its_own_prompt(self):
        from omnia.plugins.reviewing.memory_stage.asking.recall import CardState
        from tests.plugins.reviewing.memory_stage.asking.recall_fakes import (
            card_memory,
        )

        plans = [
            self._plan(card_memory(0, 0, state=CardState.NEW), card)
            for card in range(50)
        ]

        assert all(p.front_swap is None for p in plans)

    def test_the_swapped_front_asks_the_twin_and_hides_the_models_figure(self):
        from omnia.plugins.reviewing.memory_stage.rendering import CardRenderer
        from tests.plugins.reviewing.memory_stage.asking.recall_fakes import memory_at

        plan = next(
            p
            for p in (self._plan(memory_at(30, 0.95), card) for card in range(50))
            if p.front_swap is not None
        )
        front, back = _SAMPLE.templates["Draft"]
        question, answer, boxed = CardRenderer(lambda _card: plan).rewrite(
            plan, front, back, _note(_MODEL)
        )

        assert not boxed and answer == back
        assert "Prompt}}" not in question
        (state,) = run_page(
            _card(),
            PageScript.side(CardTemplate(question).render(_MODEL)),
            """
            out.push({figure: document.getElementById("ie-figure").className,
                      fresh: document.getElementById("ie-new").className,
                      prompt: text(".ie-prompt"), swapped: window.__ieLast.swapped});
            """,
        )
        assert "ie-hide" in state["figure"]
        assert "ie-hide" not in state["fresh"]
        assert "ferry passengers" in state["prompt"]
        assert state["swapped"] is True


class TestExamFront:
    def test_it_lays_out_the_task_and_the_answer_box_on_the_clock(self):
        (state,) = run_page(
            _card(),
            _front("Exam", _EXAM),
            """
            out.push({clock: text("#ie-clock"), words: text("#ie-words"),
                      finish: text("#ie-finish"), tabs: all(".ie-tab"),
                      on: document.getElementById("ie-exam").className,
                      left: text("#ie-left"), right: !!document.querySelector(
                        "#ie-right textarea"), card: text("#ie-exam"),
                      type: text("#ie-type")});
            """,
        )

        assert state["clock"] == "⏱ 40:00"
        assert state["words"] == "0 words · at least 250"
        assert state["finish"] == "Hand in ▸"
        assert state["tabs"] == ["Task", "Answer"]
        assert "ie-on-left" in state["on"]
        assert "close its centre to private cars" in state["left"]
        assert state["right"]
        assert "A first paragraph of the model" not in state["card"]
        assert state["type"] == "Opinion"

    def test_a_task_1_shows_its_chart_beside_the_box_with_its_own_numbers(self):
        task1 = {
            **_EXAM,
            "Task": "1",
            "Type": "bar",
            "ExamCard": "20",
            "Words": "150",
            "Figure": _CHART,
        }
        (state,) = run_page(
            _front("Exam", task1),
            """
            out.push({chart: document.querySelectorAll("#ie-left svg").length,
                      clock: text("#ie-clock"), words: text("#ie-words")});
            """,
        )

        assert state == {
            "chart": 1,
            "clock": "⏱ 20:00",
            "words": "0 words · at least 150",
        }

    def test_hand_in_keeps_the_answer_scores_nothing_and_turns_over(self):
        (state,) = run_page(
            _card(),
            _replying(3),
            _BOX,
            _front("Exam", _EXAM),
            f"""
            write({_words(260)!r});
            clock += 37 * 60000 + 12000;
            fire(document.getElementById("ie-finish"), "click");
            out.push({{before: calls.slice(), result: text("#ie-result"),
                       locked: box().readOnly, kept: window.__ieLast.given.text.length,
                       flips: runTimers(), after: calls.slice()}});
            """,
        )

        assert state["before"] == []
        assert state["result"] == "260 words · handed in"
        assert state["locked"]
        assert state["kept"] == len(_words(260))
        assert 800 in state["flips"]
        assert state["after"] == ["ans"]

    def test_at_zero_the_answer_is_handed_in(self):
        (state,) = run_page(
            _card(),
            _replying(3),
            _BOX,
            _front("Exam", _EXAM),
            """
            write("Too short.");
            clock += 40 * 60000;
            runTimers();
            out.push({result: text("#ie-result"), why: window.__ieLast.why,
                      flips: runTimers(), calls: calls.slice()});
            """,
        )

        assert state["result"] == "2 words · handed in"
        assert state["why"] == "time"
        assert state["calls"] == ["ans"]

    def test_without_omnia_you_hand_in_and_flip_yourself(self):
        (state,) = run_page(
            _NO_OMNIA,
            _BOX,
            _front("Exam", _EXAM),
            """
            var label = text("#ie-finish");
            write("An answer.");
            fire(document.getElementById("ie-finish"), "click");
            out.push({label: label, how: text("#ie-how"), timers: runTimers(),
                      calls: calls.slice()});
            """,
        )

        assert state["label"] == "Hand in"
        assert (
            state["how"]
            == "Flip for the model and the band rubric, then grade yourself"
        )
        assert 800 not in state["timers"]
        assert state["calls"] == []


#: Tap the band ``band`` of the rubric's row ``row``.
_RATE = """
function rate(row, band) {
  var cells = byClass("ie-crit")[row].querySelectorAll(".ie-cell");
  fire(cells.filter(function (c) { return c.querySelector("b").textContent === String(band);
  })[0], "click");
}
"""


class TestTheEstimatesPlace:
    def test_only_the_exams_back_has_one_under_the_learners_own_grade(self):
        slot = 'class="omnia-slot" data-omnia="band_estimate"'
        sides = [side for pair in _SAMPLE.templates.values() for side in pair]
        back = _SAMPLE.templates["Exam"][1]
        assert sum(side.count(slot) for side in sides) == back.count(slot) == 1
        assert back.index('id="ie-grade"') < back.index(slot)


class TestExamBack:
    def _sat(self, *after: str, ease: int = 2, words: int = 260) -> dict:
        (state,) = run_page(
            _card(),
            _replying(ease),
            _BOX,
            _RATE,
            _front("Exam", _EXAM),
            f"""
            write({_words(words)!r});
            clock += 37 * 60000 + 12000;
            fire(document.getElementById("ie-finish"), "click");
            calls = [];
            """,
            _back("Exam", _EXAM),
            *after,
        )
        return state

    def test_it_shows_your_answer_and_the_rubric_to_rate_it_by(self):
        state = self._sat("""
            out.push({verdict: text("#ie-verdict"),
                      tone: document.getElementById("ie-verdict").className,
                      yours: text("#ie-yours"), names: all(".ie-crit-name"),
                      bands: byClass("ie-crit")[0].querySelectorAll(".ie-cell b").map(
                        function (b) { return b.textContent; }),
                      says: byClass("ie-crit")[0].querySelectorAll(".ie-cell span").map(
                        function (s) { return s.textContent; }),
                      folds: all(".ie-fold summary"),
                      paragraphs: all("#ie-model .ie-par"), mean: text("#ie-mean"),
                      calls: calls.slice()});
            """)

        assert state["verdict"] == "260 words · 37:12"
        assert "ie-good" in state["tone"]
        assert state["yours"] == _words(260)
        assert state["names"] == ["Task response", "Coherence", "Vocabulary", "Grammar"]
        assert state["bands"] == ["6", "7", "8"]
        assert state["says"] == [
            "answers part of the task",
            "answers all of it, a clear position",
            "a fully developed position",
        ]
        assert state["folds"] == ["Your answer", "Model · band 8", "Task", "Source"]
        assert state["paragraphs"] == [
            "A first paragraph of the model.",
            "A second paragraph of the model.",
        ]
        assert state["mean"] == ""
        assert (
            state["calls"] == []
        )  # nothing is scored until every criterion has a band

    @pytest.mark.parametrize(
        ("bands", "mean", "share"),
        [
            ((8, 8, 8, 8), "8.0", 100),
            ((7, 8, 7, 8), "7.5", 100),
            ((7, 7, 8, 7), "7.25", 90),
            ((7, 7, 7, 7), "7.0", 80),
            ((6, 7, 7, 7), "6.75", 70),
            ((6, 6, 6, 6), "6.0", 40),
        ],
    )
    def test_the_mean_against_the_target_is_reported_in_hundredths(
        self, bands, mean, share
    ):
        state = self._sat(
            "".join(f"rate({row}, {band});" for row, band in enumerate(bands)),
            'out.push({mean: text("#ie-mean"), grade: text("#ie-grade"), '
            "calls: calls.slice()});",
        )

        (report,) = state["calls"]
        score = _score(report)
        assert (score.correct, score.total, score.card_id) == (share, 100, _CARD)
        assert score.elapsed_ms == 37 * 60000 + 12000
        assert state["mean"] == f"Mean band {mean} · your target 7.5"
        assert state["grade"] == "Omnia graded this card Hard"

    def test_a_change_is_reported_again_and_a_band_tapped_twice_is_taken_back(self):
        state = self._sat("""
            rate(0, 7); rate(1, 7); rate(2, 7); rate(3, 7);
            rate(3, 8);
            rate(3, 8);
            out.push({mean: text("#ie-mean"), calls: calls.slice(),
                      picked: byClass("ie-picked").length});
            """)

        assert _scores(state["calls"]) == [(80, 100), (90, 100)]
        assert state["mean"] == ""
        assert state["picked"] == 3

    def test_an_answer_under_the_minimum_is_said(self):
        state = self._sat(
            'out.push({verdict: text("#ie-verdict"), '
            'tone: document.getElementById("ie-verdict").className});',
            words=200,
        )

        assert state["verdict"] == "200 words, under 250 · 37:12"
        assert "ie-wrong" in state["tone"]

    def test_turned_over_before_hand_in_it_keeps_what_was_written(self):
        (state,) = run_page(
            _card(),
            _replying(3),
            _BOX,
            _front("Exam", _EXAM),
            'write("Half an answer."); clock += 60000;',
            _back("Exam", _EXAM),
            'out.push({verdict: text("#ie-verdict"), yours: text("#ie-yours"), '
            "calls: calls.slice()});",
        )

        assert state["verdict"] == "3 words, under 250 · 1:00"
        assert state["yours"] == "Half an answer."
        assert state["calls"] == []

    def test_a_back_shown_alone_still_rates_your_answer(self):
        (state,) = run_page(
            _card(),
            _replying(3),
            _RATE,
            _back("Exam", _EXAM),
            """
            rate(0, 8); rate(1, 7); rate(2, 8); rate(3, 7);
            out.push({verdict: text("#ie-verdict"),
                      fold: document.getElementById("ie-yours-fold").className,
                      calls: calls.slice(), grade: text("#ie-grade")});
            """,
        )

        assert (
            state["verdict"]
            == "Not written here: rate your own answer against the rubric"
        )
        assert "ie-hide" in state["fold"]
        assert _scores(state["calls"]) == [(100, 100)]
        assert state["grade"] == "Omnia graded this card Good"

    def test_with_no_rubric_it_rates_the_four_criteria(self):
        (state,) = run_page(
            _back("Exam", {**_EXAM, "Rubric": ""}),
            'out.push({names: all(".ie-crit-name"), cells: byClass("ie-cell").length});',
        )

        assert state == {
            "names": ["Task", "Coherence and cohesion", "Vocabulary", "Grammar"],
            "cells": 12,
        }

    def test_without_omnia_it_says_how_to_grade_yourself(self):
        (state,) = run_page(
            _NO_OMNIA,
            _RATE,
            _back("Exam", _EXAM),
            """
            rate(0, 7); rate(1, 7); rate(2, 7); rate(3, 7);
            out.push({grade: text("#ie-grade"), calls: calls.slice()});
            """,
        )

        assert state["grade"] == (
            "Grade yourself: Good at your target, Hard half a band under it, else Again"
        )
        assert state["calls"] == []


class TestTheWritingBlocks:
    """Writing's own block, copied byte for byte like the shared ones."""

    def test_every_side_reads_the_fields_the_same_way(self):
        assert _SAMPLE.block("ielts-writing")
        assert len(_SAMPLE.copies("ielts-writing")) == 10

    def test_the_block_names_no_quiz_of_its_own(self):
        # A template names the quiz it reports (the kit's rule), never a shared block.
        assert "omnia:answer:quiz" not in _SAMPLE.block("ielts-writing")

    def test_no_card_reads_a_question_paper_or_plays_audio(self):
        for name in ("ielts-markup", "ielts-paper", "ielts-audio", "ielts-paper-css"):
            assert _SAMPLE.copies(name) == {}, name
        assert "dynPlayer" not in "".join(_SAMPLE.sides().values())

    def test_no_script_holds_a_field_reference(self):
        # Anki fills in {{Field}} anywhere, a script's comments included.
        for side, source in _SAMPLE.sides().items():
            for body in re.findall(r"<script\b[^>]*>(.*?)</script>", source, re.S):
                assert "{{" not in body, side

    @pytest.mark.parametrize("template", ["Frame", "Fix", "Plan", "Draft", "Exam"])
    def test_every_card_reports_its_own_score(self, template):
        front, back = _SAMPLE.templates[template]

        assert reports_quiz(front + back)


class TestWhichNotesGetWhichCards:
    def test_a_frame_note_gets_frame_and_fix(self):
        made = [t for t in _SAMPLE.templates if _SAMPLE.makes_card(t, _FRAME)]

        assert made == ["Frame", "Fix"]

    def test_a_model_note_gets_plan_and_draft(self):
        made = [t for t in _SAMPLE.templates if _SAMPLE.makes_card(t, _MODEL)]

        assert made == ["Plan", "Draft"]

    def test_an_exam_note_gets_only_its_exam_card(self):
        made = [t for t in _SAMPLE.templates if _SAMPLE.makes_card(t, _EXAM)]

        assert made == ["Exam"]

    def test_the_fields_are_the_frozen_twenty_six(self):
        assert _SAMPLE.note_type["fields"] == [
            "ID",
            "Kind",
            "Task",
            "Type",
            "Frame",
            "Ask",
            "Figure",
            "Model",
            "Points",
            "Weak",
            "Fixed",
            "Fixes",
            "Prompt",
            "Outline",
            "Parts",
            "KeyPhrases",
            "Twin",
            "ExamCard",
            "Test",
            "Words",
            "ModelBand",
            "ModelNote",
            "Rubric",
            "VI",
            "Source",
            "Verified",
        ]


class TestTheMemoryStagesEntry:
    """ADR-027: the sample's ``memory_stage`` block is written as raw JSON, so what it sets is
    pinned by reading it back with Memory Stages' own model."""

    def test_fix_opens_after_frame_and_draft_after_plan(self):
        from omnia.plugins.reviewing.memory_stage.relations.chain import UnlockChain

        setup = _setup()

        assert dict(UnlockChain.of(setup.templates).after) == {
            "Fix": "Frame",
            "Draft": "Plan",
        }
        assert not any(spec.asks for spec in setup.templates.values())

    def test_a_strong_draft_may_ask_the_twin_in_the_prompts_place(self):
        draft = _setup().templates["Draft"]

        assert [
            (p.source, p.target, p.links, p.implied) for p in draft.front_swaps
        ] == [("Prompt", "Twin", (), "")]
        assert draft.swap_share == 0.7
        assert draft.swap_by_type
        assert draft.plans and not draft.asks

    def _checks(self, notes):
        from omnia.plugins.reviewing.memory_stage.asking.setup_checks import (
            NoteTypeModel,
            SetupChecks,
            TemplateFront,
        )

        sample = _sample()
        model = NoteTypeModel(
            sample.note_type.name,
            tuple(sample.note_type.fields),
            tuple(
                TemplateFront(t.name, t.front, t.back)
                for t in sample.note_type.templates
            ),
        )
        return SetupChecks(model, _setup(), notes).run()

    def test_memory_stages_own_check_finds_nothing_wrong(self):
        assert self._checks([]) == []
        assert self._checks([_note(_MODEL), _note(_MODEL)]) == []

    def test_a_frame_note_with_no_twin_is_only_said_never_blocks(self):
        found = self._checks([_note(_FRAME), _note(_MODEL)])

        assert [(w.code, dict(w.params)["field"]) for w in found] == [
            ("field_empty_some", "Twin")
        ]
        assert not any(w.blocks for w in found)

    def test_its_cards_open_at_ten_days_and_85_percent_ten_notes_a_day(self):
        setup = _setup()

        assert setup.policy.secure_stability_days == 10
        assert setup.policy.secure_retrievability == 0.85
        assert setup.daily_unlock_cap == 10


class TestTheFeaturePresets:
    """ADR-129: what Install presets for the note type and its cards, read back with each
    feature's own model."""

    _CARDS = ("Frame", "Fix", "Plan", "Draft", "Exam")

    @staticmethod
    def _settings(section):
        import omnia.plugins  # noqa: F401  (registers every feature)
        from omnia.core.components.config.note_types import NoteTypeSettings
        from omnia.core.registry import get_registered
        from omnia.plugins.samples.library.install.ledger import NoteTypeScopeLink
        from tests.plugins.samples.library.library_fakes import FakeRepo

        sample = _sample()
        repo = FakeRepo()
        assert NoteTypeScopeLink(repo, section, lambda _name: 77).write(
            sample.note_type.name, sample.manifest.settings.by_section[section]
        )
        model = get_registered()[section].config_model
        return NoteTypeSettings(model, repo.sections[section])

    def test_it_presets_answer_grading_and_switches_off_voice_and_flip(self):
        presets = _sample().manifest.settings.by_section

        assert list(presets) == ["answer_grading", "voice_answer", "auto_flip"]

    def test_no_writing_card_is_ever_slow_and_the_exam_has_its_marks(self):
        settings = self._settings("answer_grading")

        slow = {
            card: settings.for_note_type(77, card).choice_slow_seconds
            for card in self._CARDS
        }
        exam = settings.for_note_type(77, "Exam")
        assert slow == dict.fromkeys(self._CARDS, 0)
        assert (exam.choice_good_from, exam.choice_hard_from) == (0.95, 0.79)
        assert all(settings.enabled_for(77, card) for card in self._CARDS)

    @pytest.mark.parametrize(
        ("mean", "share", "grade"),
        [
            ("8.0", 100, "Good"),
            ("7.5", 100, "Good"),
            ("7.25", 90, "Hard"),
            ("7.0", 80, "Hard"),
            ("6.75", 70, "Again"),
        ],
    )
    def test_at_the_target_good_half_a_band_under_hard_lower_again(
        self, mean, share, grade
    ):
        from omnia.core.reviewer.ease_pipeline import EASE_NAMES
        from omnia.plugins.grading.answer_grading.scoring.choice import ChoiceBands

        bands = ChoiceBands.from_settings(
            self._settings("answer_grading").for_note_type(77, "Exam")
        )

        assert str(EASE_NAMES[bands.ease_for(share / 100)]) == grade, mean

    def test_voice_answer_and_auto_flip_run_on_no_card(self):
        for section in ("voice_answer", "auto_flip"):
            settings = self._settings(section)
            assert not any(settings.enabled_for(77, card) for card in self._CARDS)
