"""The IELTS Reading templates' own scripts, run in node on the shared fake page.

Each test renders a side with an invented note's fields, as Anki would, builds it under ``#qa``,
runs its scripts, then plays the learner: taps, keys, a flip (the back rendered into the same
page, which keeps what the front left on ``window``). ``calls`` records every ``pycmd`` but the
voice declarations (``declared``); the timers that turn a card over run only when a test runs
them, and ``clock`` is the page's time. Skips without node.
"""

from __future__ import annotations

from omnia.core.reviewer.answer_events import QUIZ, AnswerEvent
from omnia.core.reviewer.web_injector import parse_message
from tests.conftest import REPO_ROOT
from tests.plugins.samples.library.ielts_page import (
    LESSON_PAGE,
    IeltsSample,
    run_page,
)
from tests.plugins.samples.library.learning_quiz_page import CardTemplate

_SAMPLE = IeltsSample("ielts-reading")
_CARD = 4242
#: A lesson note: its Main idea, Find the sentence and True or False cards. Demo text, never
#: shipped.
_LESSON = {
    "ID": "RA-90",
    "Kind": "lesson",
    "Title": "The city kestrel",
    "Intro": "A bird of open fields has moved into town.",
    "Topic": "nature",
    "Ideas": "<br>".join(
        [
            "spare: A bird in decline",
            "## A | An old belief",
            "Kestrels were long thought of as birds of open country.",
            "* Surveys counted them on farmland.",
            "key: birds of open country",
            "find: Early studies looked for them near crops.",
            "pairs: near crops = on farmland",
            "judge: Kestrels were once counted mainly on farmland.",
            "answer: TRUE",
            "evidence: counted them on farmland",
            "why: The surveys were made there.",
            "vi: Người ta từng cho rằng chim cắt sống ở đồng trống.",
            "## B | A change in diet and home",
            "Recent work, however, shows a different picture.",
            "* Most urban pairs now nest on tall buildings.",
            "They feed on small birds rather than rodents.",
            "key: shows a different picture",
            "find: The majority of city couples breed high up.",
            "pairs: eat mainly rodents != feed on small birds",
            "judge: Kestrels in cities eat mainly rodents.",
            "answer: FALSE",
            "evidence: small birds rather than rodents",
            "why: It says small birds rather than rodents.",
            "word: urban = of a town or city",
            "## C | Competing explanations",
            "Nobody agrees on the reason.",
            "key: Nobody agrees",
        ]
    ),
    "Source": "original",
    "Tags": "topic::reading::tfng band::7.5",
}
_QUESTIONS = "<br>".join(
    [
        "## 1-3 | headings | Choose the correct heading for each paragraph.",
        "i A change in diet and home | ii An old belief | iii Competing explanations",
        "1 Paragraph A {1}",
        "2 Paragraph B {2}",
        "3 Paragraph C {3}",
        "## 4-5 | tfng | Do the following statements agree with the passage?",
        "4 Kestrels were once counted mainly on farmland. {4}",
        "5 City kestrels raise more young than rural ones. {5}",
        "## 6-7 | mcq2 | Choose TWO letters, A-D.",
        "6 Which TWO places do urban pairs use? | A parks | B ledges | C bridges | D roof spaces",
        "## 8 | sentence | Write ONE WORD ONLY.",
        "Urban kestrels now feed mostly on small {8}.",
    ]
)
#: An exam note: its Exam card, a passage of three paragraphs and eight questions.
_EXAM = {
    "ID": "RX-90-1",
    "Kind": "exam",
    "Title": "The city kestrel",
    "ExamCard": "20",
    "Test": "RX-90",
    "Section": "1",
    "Paragraphs": (
        "For most of the last century, kestrels were thought to avoid large cities. Surveys "
        "counted them on farmland. || Recent work shows that most urban pairs nest on "
        "<b>ledges</b> and feed mostly on small birds. || Why the birds moved is still "
        "debated: some point to food, others to the shelter of roof spaces."
    ),
    "Questions": _QUESTIONS,
    "Answers": "ii || i || iii || TRUE || NOT GIVEN || B,D || birds",
    "Evidence": "Surveys counted them on farmland || || || Surveys counted them on farmland",
    "Why": " || || || || The passage never compares how many young they raise. || || ||",
    "Source": "original",
    "Tags": "topic::reading::headings",
}


def _card(reps: int = 3) -> str:
    return f"window.omniaCard = {{card_id: {_CARD}, reps: {reps}}};"


def _replying(ease: int) -> str:
    """A pycmd that records the call and answers as Answer Grading does when it grades.

    A declaration to the voice input goes where the page keeps them (``declared``).
    """
    return (
        "pycmd = function (msg, cb) { "
        'if (msg.indexOf(\'"plugin":"voice_input"\') >= 0) { '
        "declared.push(JSON.parse(msg.slice(6)).data); return; } "
        "calls.push(msg); "
        f"if (cb) {{ cb({{ok: true, ease: {ease}}}); }} }};"
    )


_NO_OMNIA = "pycmd = undefined;"


def _front(template: str, fields: dict[str, str]) -> str:
    return _SAMPLE.side(template, False, fields)


def _back(template: str, fields: dict[str, str]) -> str:
    fields = {
        **fields,
        "FrontSide": CardTemplate(_SAMPLE.templates[template][0]).render(fields),
    }
    return _SAMPLE.side(template, True, fields)


def _score(message: str) -> AnswerEvent:
    parsed = parse_message(message)
    assert parsed is not None
    assert (parsed.plugin, parsed.op) == ("answer", "quiz")
    score = AnswerEvent.parse(parsed.data, QUIZ)
    assert score is not None, message
    return score


_ANSWER = """
function control(n) {
  return document.querySelectorAll("select, input").filter(function (c) {
    return c.getAttribute("aria-label") === "Answer " + n;
  })[0];
}
function answer(n, value) {
  var g = control(n);
  if (g) { g.value = value; fire(g, g.tagName === "SELECT" ? "change" : "input"); return; }
  var row = byClass("ie-qn").filter(function (b) { return b.textContent === String(n); })[0];
  var q = row.parentNode.parentNode;
  fire(q.querySelectorAll(".ie-choice").filter(function (b) {
    return b.textContent.indexOf(value) === 0;
  })[0], "click");
}
"""


class TestExamFront:
    def test_it_lays_out_the_passage_and_the_paper(self):
        (state,) = run_page(
            _card(),
            _front("Exam", _EXAM),
            """
            out.push({range: text("#ie-range"), clock: text("#ie-clock"),
                      letters: all("#ie-passage .ie-letter"), bold: all("#ie-passage b"),
                      groups: all(".ie-group-head"), nav: all(".ie-nav-q"),
                      headings: document.querySelectorAll("select")[0].children.map(
                        function (o) { return o.getAttribute("value"); }),
                      inputs: document.querySelectorAll("input").length,
                      finish: text("#ie-finish"),
                      on: document.getElementById("ie-exam").className});
            """,
        )

        assert state["range"] == "Questions 1–8"
        assert state["clock"] == "⏱ 20:00"
        # A headings group names paragraphs by letter: the passage is lettered.
        assert state["letters"] == ["A", "B", "C"]
        assert state["bold"] == ["ledges"]
        assert state["groups"] == [
            "Questions 1–3",
            "Questions 4–5",
            "Questions 6–7",
            "Question 8",
        ]
        assert state["nav"] == [str(n) for n in range(1, 9)]
        assert state["headings"] == ["", "i", "ii", "iii"]
        assert state["inputs"] == 1
        assert state["finish"] == "Finish"
        assert "ie-on-left" in state["on"]

    def test_finish_marks_the_paper_reports_the_share_and_turns_over(self):
        (state,) = run_page(
            _card(),
            _replying(2),
            _front("Exam", _EXAM),
            _ANSWER,
            """
            answer(1, "ii"); answer(2, "iii"); answer(4, "TRUE"); answer(5, "FALSE");
            answer(6, "D"); answer(6, "B"); answer(8, "Birds");
            clock += 18 * 60000 + 5000;
            fire(document.getElementById("ie-finish"), "click");
            out.push({calls: calls.slice(), result: text("#ie-result"),
                      locked: document.querySelectorAll("input")[0].disabled,
                      flips: runTimers(), after: calls.slice(-1)});
            """,
        )

        (report,) = state["calls"]
        score = _score(report)
        # 1, 4, 6, 7 (B and D in either order) and 8 are right; 2, 3, 5 are not.
        assert (score.correct, score.total, score.elapsed_ms, score.card_id) == (
            5,
            8,
            18 * 60000 + 5000,
            _CARD,
        )
        assert state["result"] == "5 / 8 right"
        assert state["locked"]
        assert 800 in state["flips"]
        assert state["after"] == ["ans"]

    def test_the_navigator_shows_answered_flagged_and_current(self):
        (state,) = run_page(
            _front("Exam", _EXAM),
            _ANSWER,
            """
            answer(1, "ii"); answer(4, "TRUE");
            fire(byClass("ie-qn").filter(function (b) { return b.textContent === "5"; })[0],
                 "click");
            function nav(cls) {
              return byClass("ie-nav-q").filter(function (b) {
                return b.classList.contains(cls);
              }).map(function (b) { return b.textContent; });
            }
            out.push({on: nav("ie-nav-on"), flag: nav("ie-nav-flag"), now: nav("ie-nav-now")});
            """,
        )

        assert state == {"on": ["1", "4"], "flag": ["5"], "now": ["4"]}

    def test_a_navigator_number_opens_the_questions_on_that_question(self):
        (state,) = run_page(
            _front("Exam", _EXAM),
            """
            fire(byClass("ie-nav-q")[7], "click");
            out.push({on: document.getElementById("ie-exam").classList.contains("ie-on-right"),
                      focused: document.activeElement.getAttribute("aria-label"),
                      now: byClass("ie-nav-now").map(function (b) { return b.textContent; })});
            """,
        )

        assert state == {"on": True, "focused": "Answer 8", "now": ["8"]}

    def test_keys_pick_the_current_questions_choice_and_move_on(self):
        (state,) = run_page(
            _card(),
            _replying(3),
            _front("Exam", _EXAM),
            """
            fire(byClass("ie-nav-q")[3], "click");
            var picked = key("1");
            var moved = key("ArrowRight");
            key("3");
            fire(document.getElementById("ie-finish"), "click");
            out.push({picked: picked, moved: moved, given: window.__ieLast.given});
            """,
        )

        assert state["picked"] and state["moved"]
        assert state["given"]["4"] == "TRUE"
        assert state["given"]["5"] == "NOT GIVEN"

    def test_enter_in_a_box_moves_to_the_next_question(self):
        form = {
            **_EXAM,
            "Questions": "## 1-2 | form | Complete the form.<br>Name: {1}<br>Phone: {2}",
            "Answers": "Harper || 0161",
        }
        (state,) = run_page(
            _front("Exam", form),
            _ANSWER,
            """
            var box = control(1);
            fire(box, "focus");
            fire(box, "keydown", {key: "Enter", preventDefault: function () {}});
            out.push({now: byClass("ie-nav-now").map(function (b) { return b.textContent; }),
                      focused: document.activeElement.getAttribute("aria-label")});
            """,
        )

        assert state == {"now": ["2"], "focused": "Answer 2"}

    def test_at_zero_the_paper_is_handed_in(self):
        (state,) = run_page(
            _card(),
            _replying(1),
            _front("Exam", _EXAM),
            """
            clock += 15 * 60000;
            runTimers();
            var amber = document.getElementById("ie-clock").classList.contains("ie-amber");
            clock += 5 * 60000;
            runTimers();
            out.push({amber: amber, clock: text("#ie-clock"), calls: calls.slice()});
            """,
        )

        assert state["amber"]
        assert state["clock"] == "⏱ 0:00"
        assert [(s.correct, s.total) for s in map(_score, state["calls"])] == [(0, 8)]

    def test_select_to_highlight_and_tap_to_clear(self):
        (state,) = run_page(
            _front("Exam", _EXAM),
            """
            var para = document.querySelectorAll("#ie-passage .ie-passage")[0];
            var words = para.childNodes[0];
            var selection = {isCollapsed: false, rangeCount: 1, cleared: false,
              removeAllRanges: function () { this.cleared = true; },
              getRangeAt: function () {
                return {startContainer: words, endContainer: words,
                  cloneContents: function () { return document.createElement("div"); },
                  extractContents: function () { para.removeChild(words); return words; },
                  insertNode: function (n) { para.insertBefore(n, para.children[0] || null); }};
              }};
            window.getSelection = function () { return selection; };
            fire(para, "mouseup");
            var marked = all("#ie-left mark.ie-hl");
            fire(document.querySelector("mark.ie-hl").childNodes[0], "click");
            out.push({marked: marked, cleared: selection.cleared,
                      after: all("#ie-left mark.ie-hl"), text: para.textContent});
            """,
        )

        assert state["marked"] == [
            "For most of the last century, kestrels were thought to avoid large cities. "
            "Surveys counted them on farmland."
        ]
        assert state["cleared"]
        assert state["after"] == []
        assert state["text"].startswith("For most of the last century")

    def test_a_markup_error_says_where_and_leaves_the_card_to_grade_by_hand(self):
        broken = {**_EXAM, "Questions": "## 1-2 | form | Complete.<br>Name: {1}"}
        (state,) = run_page(
            _card(),
            _replying(3),
            _front("Exam", broken),
            """
            fire(document.getElementById("ie-finish"), "click");
            var flips = runTimers();
            out.push({problem: text("#ie-problem"), paper: text("#ie-paper"),
                      calls: calls.slice(), flips: flips});
            """,
        )

        assert state["problem"] == (
            "This card's Questions, line 1: group 1-2 never asks question 2. Answer on "
            "paper, then flip and grade yourself."
        )
        assert "Name: {1}" in state["paper"]
        assert state["calls"] == ["ans"]


class TestExamWithoutOmnia:
    def test_check_marks_the_paper_here_and_reports_nothing(self):
        (state,) = run_page(
            _NO_OMNIA,
            _front("Exam", _EXAM),
            _ANSWER,
            """
            var button = text("#ie-finish");
            answer(1, "ii"); answer(8, "bird");
            fire(document.getElementById("ie-finish"), "click");
            function badge(n) {
              return byClass("ie-qn").filter(function (b) { return b.textContent === n; })[0]
                .className;
            }
            out.push({button: button, ok: badge("1"), bad: badge("8"),
                      shown: all(".ie-key-shown"), how: text("#ie-how"),
                      timers: runTimers()});
            """,
        )

        assert state["button"] == "Check"
        assert "ie-ok" in state["ok"]
        assert "ie-bad" in state["bad"]
        assert "→ birds" in state["shown"]
        assert state["how"] == "Flip for the key and why, then grade yourself"
        assert state["timers"] == [1000]


class TestExamBack:
    def test_the_back_says_what_the_band_omnia_tells_needs(self):
        (line,) = run_page(
            _card(),
            _replying(2),
            "window.omniaIelts = {target: 6.5};",
            _front("Exam", _EXAM),
            _ANSWER,
            'answer(1, "ii"); fire(document.getElementById("ie-finish"), "click");',
            _back("Exam", _EXAM),
            'out.push(text("#ie-bandline"));',
        )

        assert line.endswith("band 6.5 needs about 27/40 (6 of 8 here)")

    def test_the_back_lists_every_question_with_the_key_and_the_time(self):
        (state,) = run_page(
            _card(),
            _replying(2),
            _front("Exam", _EXAM),
            _ANSWER,
            """
            answer(1, "ii"); answer(4, "TRUE"); answer(8, "birds");
            clock += 12 * 60000 + 30000;
            fire(document.getElementById("ie-finish"), "click");
            """,
            _back("Exam", _EXAM),
            """
            out.push({verdict: text("#ie-verdict"), grade: text("#ie-grade"),
                      band: text("#ie-bandline"), check: text("#ie-tocheck"),
                      asked: all(".ie-res-ask"), rows: all(".ie-res-key"),
                      marks: all(".ie-res-mark"), why: all(".ie-res-why"),
                      calls: calls.slice()});
            """,
        )

        assert state["verdict"] == "3 of 8"
        assert state["check"] == "Check 2, 3, 5, 6, 7 · 12:30"
        assert state["asked"][3] == "Kestrels were once counted mainly on farmland."
        assert state["asked"][7] == "Urban kestrels now feed mostly on small _____."
        assert state["grade"] == "Omnia graded this card Hard"
        assert state["band"] == (
            "At this rate a whole test scores about 15/40, band 5 · band 7.5 needs about "
            "33/40 (7 of 8 here)"
        )
        assert state["rows"] == [
            "ii",
            "→ i",
            "→ iii",
            "TRUE",
            "→ NOT GIVEN",
            "→ B,D",
            "→ B,D",
            "birds",
        ]
        assert state["marks"] == ["✓", "✗", "✗", "✓", "✗", "✗", "✗", "✓"]
        assert state["why"] == ["The passage never compares how many young they raise."]
        assert len(state["calls"]) == 1  # reported once, on the front

    def test_the_back_puts_this_time_beside_the_last_one(self):
        second, redrawn = run_page(
            _card(),
            _replying(3),
            _front("Exam", _EXAM),
            "clock += 19 * 60000 + 40000; fire(document.getElementById('ie-finish'), 'click');",
            _back("Exam", _EXAM),
            _front("Exam", _EXAM),
            "clock += 18 * 60000 + 5000; fire(document.getElementById('ie-finish'), 'click');",
            _back("Exam", _EXAM),
            'out.push(text("#ie-tocheck"));',
            _back("Exam", _EXAM),
            'out.push(text("#ie-tocheck"));',
        )

        assert second == "Check 1, 2, 3, 4, 5, 6, 7, 8 · 18:05 (last time 19:40)"
        assert redrawn == second

    def test_a_question_marks_where_the_passage_answers_it(self):
        (state,) = run_page(
            _back("Exam", _EXAM),
            """
            fire(byClass("ie-res")[3], "click");
            var fourth = all("mark.ie-ev"), at = window.scrolledTo.textContent;
            fire(byClass("ie-nav-q")[1], "click");
            out.push({fourth: fourth, scrolled: at, second: all("mark.ie-ev"),
                      row: all(".ie-res.ie-now").length,
                      on: document.getElementById("ie-exam").className});
            """,
        )

        assert state["fourth"] == ["Surveys counted them on farmland"]
        assert state["scrolled"] == "Surveys counted them on farmland"
        # Question 2 names no evidence: nothing is marked, and the questions stay in view.
        assert state["second"] == [] and state["row"] == 1
        assert "ie-on-right" in state["on"]

    def test_a_card_turned_over_before_finish_is_scored_and_reported_on_the_back(self):
        (state,) = run_page(
            _card(),
            _replying(3),
            _front("Exam", _EXAM),
            _ANSWER,
            """
            answer(1, "ii"); answer(2, "i");
            clock += 60000;
            """,
            _back("Exam", _EXAM),
            'out.push({verdict: text("#ie-verdict"), calls: calls.slice()});',
        )

        assert state["verdict"] == "2 of 8"
        assert [(s.correct, s.total) for s in map(_score, state["calls"])] == [(2, 8)]

    def test_a_back_shown_alone_shows_the_key(self):
        (state,) = run_page(
            _back("Exam", _EXAM),
            'out.push({verdict: text("#ie-verdict"), rows: all(".ie-res-key")});',
        )

        assert state["verdict"] == (
            "Not answered here: check your answers against the key, then grade yourself"
        )
        assert state["rows"][:2] == ["ii", "i"]


class TestMainIdea:
    def test_every_heading_is_offered_beside_the_whole_passage(self):
        (state,) = run_page(
            LESSON_PAGE,
            _front("Main idea", _LESSON),
            """
            out.push({kind: text("#lc-kind"), task: text("#lc-task"),
                      questions: all(".lc-head-q"), letters: all(".lc-letter"),
                      headings: all(".lc-option").sort(), shown: all(".lc-heading"),
                      now: all(".lc-paragraph.lc-now").length, marks: all(".lc-evidence")});
            """,
        )

        assert state["kind"] == "Reading: Main idea"
        assert state["task"] == "Choose the heading that fits each paragraph."
        assert state["questions"] == ["1Paragraph A", "2Paragraph B", "3Paragraph C"]
        assert state["letters"] == ["A", "B", "C"]
        # The lesson's own headings and the spare one, numbered for the keys.
        assert [h[1:] for h in state["headings"]] != []
        assert {h.lstrip("0123456789") for h in state["headings"]} == {
            "An old belief",
            "A change in diet and home",
            "Competing explanations",
            "A bird in decline",
        }
        # Nothing says where to look, or what the answer is, before it is given.
        assert state["shown"] == [] and state["now"] == 0 and state["marks"] == []

    def test_a_pick_shows_the_heading_and_marks_the_key_sentence(self):
        (state,) = run_page(
            LESSON_PAGE,
            _front("Main idea", _LESSON),
            """
            pick("Competing explanations");
            out.push({result: all(".lc-result"), heading: all(".lc-heading"),
                      mark: all(".lc-evidence"), letter: all(".lc-now")[0].charAt(0),
                      next: text(".lc-go"), options: all(".lc-option").length});
            click(".lc-go");
            out.push({now: all(".lc-item.lc-now"), used: all(".lc-option.lc-used")});
            """,
        )[:1]

        assert state["result"] == [
            "✗ An old belief",
            "You chose Competing explanations",
        ]
        assert state["heading"] == ["An old belief"]
        assert state["mark"] == [
            "Kestrels were long thought of as birds of open country."
        ]
        assert state["letter"] == "A" and state["next"] == "Next"
        assert state["options"] == 0  # locked: nothing left to pick


class TestFindTheSentence:
    def test_the_sentence_is_clicked_in_the_passage_whichever_paragraph_holds_it(self):
        (state,) = run_page(
            LESSON_PAGE,
            _front("Find the sentence", _LESSON),
            """
            var asked = all(".lc-head-q"), choose = document.querySelectorAll(".lc-choose");
            var first = asked[0].indexOf("near crops") >= 0;
            fire(choose[first ? 1 : 3], "click");
            out.push({asked: asked, choices: choose.length, result: all(".lc-result"),
                      mark: all(".lc-evidence"), first: first,
                      left: document.querySelectorAll(".lc-choose").length});
            """,
        )

        # Paragraph C has no find: line; every sentence of the passage can still be picked.
        assert len(state["asked"]) == 2 and state["choices"] == 6
        assert state["result"] == [
            "✓ Sentence A2" if state["first"] else "✓ Sentence B2"
        ]
        assert state["mark"][0].endswith(
            "Surveys counted them on farmland."
            if state["first"]
            else "Most urban pairs now nest on tall buildings."
        )
        assert state["left"] == 0

    def test_a_number_picks_nothing_and_a_focused_sentence_takes_enter(self):
        # No number is shown beside a sentence: a stray digit would lock a wrong answer.
        (state,) = run_page(
            LESSON_PAGE,
            _front("Find the sentence", _LESSON),
            """
            key("1");
            var stray = all(".lc-result").length;
            var part = document.querySelectorAll(".lc-choose")[0];
            var reached = [part.getAttribute("tabindex"), part.getAttribute("role")];
            key("Enter", part);
            out.push({stray: stray, reached: reached, picked: all(".lc-result").length});
            """,
        )

        assert state == {"stray": 0, "reached": ["0", "button"], "picked": 2}

    def test_a_missed_sentence_is_underlined_beside_the_right_one(self):
        (state,) = run_page(
            LESSON_PAGE,
            _front("Find the sentence", _LESSON),
            """
            var choose = document.querySelectorAll(".lc-choose");
            fire(choose[5], "click");
            out.push({result: all(".lc-result"), more: all(".lc-pair")});
            """,
        )

        assert state["result"][0][0] == "✗"
        assert state["result"][1] == "You chose C1"


class TestTrueOrFalse:
    def test_a_missed_statement_gives_the_reason_and_the_opposite_words(self):
        (state,) = run_page(
            LESSON_PAGE,
            _front("True or False", _LESSON),
            """
            var before = {options: all(".lc-option"), marks: all(".lc-evidence")};
            key("1");
            pass(400);
            key("Enter");
            key("1");
            out.push({before: before, results: all(".lc-result"), why: all(".lc-why"),
                      pair: all(".lc-pair"), marks: all(".lc-evidence"),
                      other: all(".lc-other"), next: text(".lc-go")});
            """,
        )

        assert state["before"] == {
            "options": ["1True", "2False", "3Not given"],
            "marks": [],
        }
        assert state["results"] == ["✓ TRUE", "✗ FALSE", "You chose TRUE"]
        assert state["why"] == ["It says small birds rather than rodents."]
        assert state["pair"] == [
            "eat mainly rodentsbut the text saysfeed on small birds"
        ]
        # Both evidence sentences stay marked, the earlier one faintly.
        assert state["marks"] == [
            "Surveys counted them on farmland.",
            "They feed on small birds rather than rodents.",
        ]
        assert state["other"] == ["Surveys counted them on farmland."]
        assert state["next"] == "See result"

    def test_a_pair_shows_only_where_the_question_says_its_words(self):
        (state,) = run_page(
            LESSON_PAGE,
            _front("True or False", _LESSON),
            'key("1"); out.push(all(".lc-pair"));',
        )

        # "near crops" is in Find the sentence's question, not in this statement.
        assert state == []

    def test_a_yes_no_lesson_asks_about_the_writers_views(self):
        ideas = _LESSON["Ideas"].replace("TRUE", "YES").replace("FALSE", "NO")
        (state,) = run_page(
            LESSON_PAGE,
            _front("True or False", {**_LESSON, "Ideas": ideas}),
            """
            out.push({kind: text("#lc-kind"), task: text("#lc-task"),
                      options: all(".lc-option span")});
            """,
        )

        assert state["kind"] == "Reading: Yes, No, Not Given"
        assert state["task"] == "Do the statements agree with the writer's views?"
        assert state["options"] == ["Yes", "No", "Not given"]

    def test_words_worth_knowing_and_the_translation_open_on_hover(self):
        (state,) = run_page(
            LESSON_PAGE,
            _front("True or False", _LESSON),
            """
            var word = document.querySelector(".lc-word");
            fire(word, "pointerenter", {pointerType: "mouse"});
            var meaning = text(".lc-peek");
            fire(word, "pointerleave", {pointerType: "mouse"});
            function hover(letter) {
              fire(document.querySelectorAll(".lc-letter")[0], "pointerenter",
                   {pointerType: "mouse"});
              return text(".lc-peek");
            }
            var closed = text(".lc-peek"), before = hover();
            key("1");
            out.push({word: word.textContent, meaning: meaning, closed: closed,
                      before: before, after: hover()});
            """,
        )

        assert (state["word"], state["meaning"]) == ("urban", "urban of a town or city")
        assert state["closed"] is None
        # The translation gives the paragraph away: only once its question is answered.
        assert state["before"] is None
        assert state["after"].startswith("Người ta")

    def test_the_back_is_the_same_two_columns_with_every_answer(self):
        (state,) = run_page(
            LESSON_PAGE,
            _front("True or False", _LESSON),
            'key("1"); pass(400); key("Enter"); key("1");',
            _back("True or False", _LESSON),
            """
            out.push({score: text(".lc-score"), results: all(".lc-result"),
                      now: all(".lc-item.lc-now b")[0], next: text(".lc-go"),
                      marks: all(".lc-evidence").length});
            """,
        )

        assert state["score"] == "1 of 2Missed: question 2Lowest result: press Again"
        assert state["results"] == ["✓ TRUE", "✗ FALSE", "You chose TRUE"]
        assert state["now"] == "2"  # the first one missed is open
        assert state["next"] is None and state["marks"] == 2

    def test_an_answer_off_the_scale_is_told(self):
        ideas = _LESSON["Ideas"].replace("answer: TRUE", "answer: RIGHT")
        (state,) = run_page(
            LESSON_PAGE,
            _front("True or False", {**_LESSON, "Ideas": ideas}),
            'out.push(text(".lc-problems"));',
        )

        assert state == "Paragraph A: answer: should be TRUE, FALSE, NOT GIVEN"


class TestWhichNotesGetWhichCards:
    def test_a_lesson_note_gets_its_three_cards(self):
        made = [t for t in _SAMPLE.templates if _SAMPLE.makes_card(t, _LESSON)]

        assert made == ["Main idea", "Find the sentence", "True or False"]

    def test_an_exam_note_gets_only_its_exam_card(self):
        made = [t for t in _SAMPLE.templates if _SAMPLE.makes_card(t, _EXAM)]

        assert made == ["Exam"]


class TestTheMemoryStagesEntry:
    """ADR-027: the sample's ``memory_stage`` block is written as raw JSON, so what it sets is
    pinned by reading it back with Memory Stages' own model."""

    def test_each_exercise_opens_the_next(self):
        from omnia.plugins.reviewing.memory_stage.asking.setup_checks import (
            NoteTypeModel,
            SetupChecks,
            TemplateFront,
        )
        from omnia.plugins.reviewing.memory_stage.config import MemoryStageSettings
        from omnia.plugins.reviewing.memory_stage.relations.chain import UnlockChain
        from omnia.plugins.samples.library.catalog import SampleCatalog
        from omnia.plugins.samples.library.install.ledger import NoteTypeEntryLink
        from tests.plugins.samples.library.library_fakes import FakeRepo

        sample = SampleCatalog(REPO_ROOT / "docs" / "samples").get("ielts-reading")
        name = sample.note_type.name
        repo = FakeRepo()
        assert NoteTypeEntryLink(repo, "memory_stage").write(
            name, sample.manifest.memory_stage
        )
        templates = [t.name for t in sample.note_type.templates]
        setup = (
            MemoryStageSettings(**repo.raw_section("memory_stage"))
            .note_type_map()
            .setup(name, templates, [])
        )

        # The cards ask by themselves: Memory Stages only keeps their order.
        assert [t for t, spec in setup.templates.items() if spec.asks] == []
        assert dict(UnlockChain.of(setup.templates).after) == {
            "Find the sentence": "Main idea",
            "True or False": "Find the sentence",
        }
        model = NoteTypeModel(
            name,
            tuple(sample.note_type.fields),
            tuple(
                TemplateFront(t.name, t.front, t.back)
                for t in sample.note_type.templates
            ),
        )
        assert SetupChecks(model, setup).run() == []

    def test_its_cards_open_at_ten_days_and_85_percent_ten_notes_a_day(self):
        from omnia.plugins.reviewing.memory_stage.config import MemoryStageSettings
        from omnia.plugins.samples.library.catalog import SampleCatalog
        from omnia.plugins.samples.library.install.ledger import NoteTypeEntryLink
        from tests.plugins.samples.library.library_fakes import FakeRepo

        sample = SampleCatalog(REPO_ROOT / "docs" / "samples").get("ielts-reading")
        repo = FakeRepo()
        NoteTypeEntryLink(repo, "memory_stage").write(
            sample.note_type.name, sample.manifest.memory_stage
        )
        setup = (
            MemoryStageSettings(**repo.raw_section("memory_stage"))
            .note_type_map()
            .setup(
                sample.note_type.name, [t.name for t in sample.note_type.templates], []
            )
        )

        assert setup.policy.secure_stability_days == 10
        assert setup.policy.secure_retrievability == 0.85
        assert setup.daily_unlock_cap == 10


class TestTheFeaturePresets:
    """ADR-129: what Install presets for the note type and its cards, read back with each
    feature's own model."""

    _CARDS = ("Main idea", "Find the sentence", "True or False", "Exam")

    @staticmethod
    def _sample():
        from omnia.plugins.samples.library.catalog import SampleCatalog

        return SampleCatalog(REPO_ROOT / "docs" / "samples").get("ielts-reading")

    def _settings(self, section):
        import omnia.plugins  # noqa: F401  (registers every feature)
        from omnia.core.components.config.note_types import NoteTypeSettings
        from omnia.core.registry import get_registered
        from omnia.plugins.samples.library.install.ledger import NoteTypeScopeLink
        from tests.plugins.samples.library.library_fakes import FakeRepo

        sample = self._sample()
        repo = FakeRepo()
        assert NoteTypeScopeLink(repo, section, lambda _name: 77).write(
            sample.note_type.name, sample.manifest.settings.by_section[section]
        )
        model = get_registered()[section].config_model
        return NoteTypeSettings(model, repo.sections[section])

    def test_it_presets_three_features(self):
        presets = self._sample().manifest.settings.by_section

        assert list(presets) == ["answer_grading", "voice_answer", "auto_flip"]

    def test_each_card_has_its_time_and_the_exam_its_marks(self):
        settings = self._settings("answer_grading")

        slow = {
            card: settings.for_note_type(77, card).choice_slow_seconds
            for card in self._CARDS
        }
        exam = settings.for_note_type(77, "Exam")
        assert slow == {**dict.fromkeys(self._CARDS, 90), "Exam": 0}
        assert (exam.choice_good_from, exam.choice_hard_from) == (0.8, 0.65)
        assert all(settings.enabled_for(77, card) for card in self._CARDS)

    def test_voice_answer_is_off_and_auto_flip_waits_for_its_switch(self):
        for section in ("voice_answer", "auto_flip"):
            settings = self._settings(section)
            assert not any(settings.enabled_for(77, card) for card in self._CARDS)

        flip = self._settings("auto_flip").for_note_type(77, "True or False")
        assert (flip.mode, flip.delay_question_seconds, flip.delay_answer_seconds) == (
            "auto",
            45,
            8,
        )
