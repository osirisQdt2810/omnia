"""The IELTS Reading templates' own scripts, run in node on the shared fake page.

Each test renders a side with an invented note's fields, as Anki would, builds it under ``#qa``,
runs its scripts, then plays the learner: taps, keys, a flip (the back rendered into the same
page, which keeps what the front left on ``window``). ``calls`` records every ``pycmd`` but the
voice declarations (``declared``); the timers that turn a card over run only when a test runs
them, and ``clock`` is the page's time. Skips without node.
"""

from __future__ import annotations

from omnia.core.reviewer.answer_events import QUIZ, AnswerEvent, reports_quiz
from omnia.core.reviewer.web_injector import parse_message
from tests.conftest import REPO_ROOT
from tests.plugins.samples.library.ielts_page import IeltsSample, run_page

_SAMPLE = IeltsSample("ielts-reading")
_CARD = 4242
#: A paragraph note: its Gist, Spot and Judge cards. Demo text, never shipped.
_PARAGRAPH = {
    "ID": "RA-90-B",
    "Kind": "paragraph",
    "Passage": "RA-90",
    "Title": "The city kestrel",
    "Para": "B",
    "Text": (
        "Recent work, however, shows a <i>different</i> picture. Ringing records from several "
        "capitals suggest that the majority of urban pairs now nest on tall buildings and "
        "feed mostly on small birds rather than rodents."
    ),
    "Heading": "A change in diet and home",
    "KeySentence": "Recent work, however, shows a different picture.",
    "Paraphrase": "_Most city pairs_ now _breed on high buildings_.",
    "Pairs": (
        "Most city pairs = the majority of urban pairs || "
        "breed on high buildings = nest on tall buildings"
    ),
    "Statement": "Kestrels in cities eat mainly rodents.",
    "Scale": "tfng",
    "Answer": "FALSE",
    "Evidence": "feed mostly on small birds rather than rodents",
    "Why": "It says small birds rather than rodents.",
    "VI": "Gloss",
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
    return _SAMPLE.side(template, True, fields)


def _score(message: str) -> AnswerEvent:
    parsed = parse_message(message)
    assert parsed is not None
    assert (parsed.plugin, parsed.op) == ("answer", "quiz")
    score = AnswerEvent.parse(parsed.data, QUIZ)
    assert score is not None, message
    return score


class TestGist:
    def test_the_front_asks_for_the_paragraphs_heading_without_showing_it(self):
        (state,) = run_page(
            _card(),
            _front("Gist", _PARAGRAPH),
            """
            out.push({card: text("#ie-card"), ask: text(".ie-ask"), clock: text("#ie-clock"),
                      band: text("#ie-band"), verify: all(".ie-verify")});
            """,
        )

        assert "A change in diet and home" not in state["card"]
        assert state["ask"] == "Which heading fits paragraph B?"
        assert state["clock"] == "⏱ 0:45"
        assert state["band"] == "band 7.5"
        assert state["verify"] == ["verify"]

    def test_its_soft_clock_counts_on_in_amber_past_the_time(self):
        (state,) = run_page(
            _front("Gist", _PARAGRAPH),
            """
            clock += 52000;
            runTimers();
            var c = document.getElementById("ie-clock");
            out.push({clock: c.textContent, amber: c.classList.contains("ie-amber")});
            """,
        )

        assert state == {"clock": "⏱ +0:07", "amber": True}

    def test_the_back_marks_the_key_sentence_across_inline_tags(self):
        (state,) = run_page(
            _back("Gist", _PARAGRAPH),
            """
            out.push({answer: text(".ie-answer"), marked: all("mark.ie-keyline"),
                      why: text(".ie-why")});
            """,
        )

        assert state["answer"] == "A change in diet and home"
        # Text holds <i>different</i>: the sentence is marked in three pieces.
        assert "".join(state["marked"]) == _PARAGRAPH["KeySentence"]
        assert len(state["marked"]) == 3
        assert state["why"] == _PARAGRAPH["Why"]

    def test_memory_stages_asks_it_so_the_template_reports_no_quiz(self):
        front, back = _SAMPLE.templates["Gist"]

        assert not reports_quiz(front + back)


class TestSpot:
    def test_the_score_is_pairs_found_of_pairs(self):
        states = run_page(
            _card(),
            _replying(3),
            _front("Spot", _PARAGRAPH),
            """
            var words = byClass("ie-w");
            function tapWord(w) {
              fire(words.filter(function (n) { return n.textContent === w; })[0], "click");
            }
            clock += 9000;
            tapWord("majority");
            var half = text("#ie-status");
            tapWord("tall");
            out.push({half: half, status: text("#ie-status"), calls: calls.slice(),
                      found: all(".ie-w.ie-found"), unders: all(".ie-under.ie-found"),
                      flips: runTimers(), after: calls.slice(-1)});
            """,
        )
        (state,) = states

        assert state["half"] == "1 of 2 found · 2 spare taps"
        assert state["status"] == "2 of 2 found"
        (report,) = state["calls"]
        score = _score(report)
        assert (score.correct, score.total, score.elapsed_ms, score.card_id) == (
            2,
            2,
            9000,
            _CARD,
        )
        assert state["found"] == [
            "the",
            "majority",
            "of",
            "urban",
            "pairs",
            "nest",
            "on",
            "tall",
            "buildings",
        ]
        assert state["unders"] == ["Most city pairs", "breed on high buildings"]
        assert state["flips"][-1] == 1500
        assert state["after"] == ["ans"]

    def test_misses_past_the_spare_taps_end_the_card(self):
        (state,) = run_page(
            _card(),
            _replying(1),
            _front("Spot", _PARAGRAPH),
            """
            var words = byClass("ie-w");
            function tapWord(w) {
              fire(words.filter(function (n) { return n.textContent === w; })[0], "click");
            }
            tapWord("majority");
            tapWord("Ringing");
            tapWord("records");
            var spare = text("#ie-status");
            tapWord("capitals");
            out.push({spare: spare, calls: calls.slice(), missed: all(".ie-w.ie-missed"),
                      misses: all(".ie-w.ie-miss")});
            """,
        )

        assert state["spare"] == "1 of 2 found · no spare tap"
        assert [(s.correct, s.total) for s in map(_score, state["calls"])] == [(1, 2)]
        assert state["missed"] == ["nest", "on", "tall", "buildings"]
        assert state["misses"] == ["Ringing", "records", "capitals"]

    def test_zero_gives_up(self):
        (state,) = run_page(
            _card(),
            _replying(1),
            _front("Spot", _PARAGRAPH),
            """
            var used = key("0");
            out.push({used: used, calls: calls.slice(),
                      done: document.getElementById("ie-card").classList.contains("ie-done")});
            """,
        )

        assert state["used"]
        assert [(s.correct, s.total) for s in map(_score, state["calls"])] == [(0, 2)]
        assert state["done"]

    def test_without_omnia_the_pairs_show_and_you_grade_yourself(self):
        (state,) = run_page(
            _NO_OMNIA,
            _front("Spot", _PARAGRAPH),
            """
            key("0");
            out.push({how: text("#ie-how"), missed: all(".ie-under.ie-missed"),
                      timers: runTimers()});
            """,
        )

        assert state["how"] == "Flip to see the pairs, then grade yourself"
        assert state["missed"] == ["Most city pairs", "breed on high buildings"]
        assert state["timers"] == [1000]  # the clock's tick only: no flip

    def test_a_pair_the_paragraph_does_not_hold_is_not_asked(self):
        note = {
            **_PARAGRAPH,
            "Pairs": "Most city pairs = the majority of urban pairs || x = y z",
        }
        (state,) = run_page(
            _card(),
            _replying(3),
            _front("Spot", note),
            """
            fire(byClass("ie-w").filter(function (n) { return n.textContent === "urban"; })[0],
                 "click");
            out.push({calls: calls.slice()});
            """,
        )

        assert [(s.correct, s.total) for s in map(_score, state["calls"])] == [(1, 1)]

    def test_the_back_lists_each_pair_found_or_missed(self):
        (state,) = run_page(
            _card(),
            _replying(2),
            _front("Spot", _PARAGRAPH),
            """
            fire(byClass("ie-w").filter(function (n) { return n.textContent === "urban"; })[0],
                 "click");
            key("0");
            """,
            _back("Spot", _PARAGRAPH),
            """
            out.push({verdict: text("#ie-verdict"), pairs: all(".ie-pair"),
                      grade: text("#ie-grade"), missed: all(".ie-under.ie-missed")});
            """,
        )

        assert state["verdict"] == "1 / 2 found"
        assert state["pairs"] == [
            "✓Most city pairs⇄the majority of urban pairs",
            "✗breed on high buildings⇄nest on tall buildings",
        ]
        assert state["grade"] == "Omnia graded this card Hard"
        assert state["missed"] == ["breed on high buildings"]


class TestJudge:
    def test_judging_by_key_reports_and_turns_over(self):
        states = run_page(
            _card(),
            _replying(3),
            _front("Judge", _PARAGRAPH),
            """
            out.push({choices: all(".ie-choice"), kind: text("#ie-kind"),
                      declared: declared.slice()});
            clock += 12000;
            var used = key("2");
            out.push({used: used, calls: calls.slice(), result: text("#ie-result"),
                      ok: all(".ie-choice.ie-ok"), flips: runTimers(), after: calls.slice(-1)});
            """,
        )
        before, after = states

        assert before["choices"] == ["1TRUE", "2FALSE", "3NOT GIVEN"]
        assert before["kind"] == "True / False / Not given"
        assert before["declared"] == [
            {
                "kind": "choice",
                "options": ["TRUE", "FALSE", "NOT GIVEN"],
                "card_id": _CARD,
            }
        ]
        assert after["used"]
        (report,) = after["calls"]
        score = _score(report)
        assert (score.correct, score.total, score.elapsed_ms) == (1, 1, 12000)
        assert after["result"] == "✓ Right"
        assert after["ok"] == ["2FALSE"]
        assert after["flips"][-1] == 900
        assert after["after"] == ["ans"]

    def test_a_spoken_answer_picks_as_a_key_would(self):
        (state,) = run_page(
            _card(),
            _replying(1),
            _front("Judge", _PARAGRAPH),
            f"""
            say({{understood: true, index: 2, card_id: {_CARD}}});
            out.push({{calls: calls.slice(), bad: all(".ie-choice.ie-bad"),
                       result: text("#ie-result")}});
            """,
        )

        assert [(s.correct, s.total) for s in map(_score, state["calls"])] == [(0, 1)]
        assert state["bad"] == ["3NOT GIVEN"]
        assert state["result"] == "✗ The answer is FALSE"

    def test_a_yes_no_statement_offers_yes_no_not_given(self):
        note = {**_PARAGRAPH, "Scale": "ynng", "Answer": "NO"}
        (state,) = run_page(
            _front("Judge", note),
            'out.push({c: all(".ie-choice"), k: text("#ie-kind")});',
        )

        assert state == {
            "c": ["1YES", "2NO", "3NOT GIVEN"],
            "k": "Yes / No / Not given",
        }

    def test_an_answer_off_the_scale_asks_for_a_fix_and_reports_nothing(self):
        (state,) = run_page(
            _card(),
            _replying(3),
            _front("Judge", {**_PARAGRAPH, "Answer": "MAYBE"}),
            """
            key("1");
            out.push({result: text("#ie-result"), choices: all(".ie-choice"),
                      calls: calls.slice()});
            """,
        )

        assert state["result"] == "This card needs an Answer of TRUE, FALSE, NOT GIVEN."
        assert state["choices"] == []
        assert state["calls"] == []

    def test_the_back_says_what_you_picked_marks_the_evidence_and_says_why(self):
        (state,) = run_page(
            _card(),
            _replying(1),
            _front("Judge", _PARAGRAPH),
            'key("3");',
            _back("Judge", _PARAGRAPH),
            """
            out.push({verdict: text("#ie-verdict"), marked: all("mark.ie-ev"),
                      rules: all(".ie-rule"), grade: text("#ie-grade")});
            """,
        )

        assert state["verdict"] == "✗ FALSE (you: NOT GIVEN)"
        assert state["marked"] == [_PARAGRAPH["Evidence"]]
        assert state["rules"] == [
            "FALSE: the passage says the opposite.",
            "NOT GIVEN: the passage does not say, either way.",
        ]
        assert state["grade"] == "Omnia graded this card Again"

    def test_a_back_shown_alone_gives_the_answer_and_asks_you_to_grade(self):
        (state,) = run_page(
            _back("Judge", _PARAGRAPH), 'out.push(text("#ie-verdict"));'
        )

        assert state == "The answer: FALSE · grade yourself"


#: Answers to the exam: 1-3 headings, 4-5 TRUE/FALSE/NOT GIVEN, 6-7 TWO letters, 8 a word.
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
        assert state["finish"] == "Finish ▸"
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
                      band: text("#ie-bandline"), rows: all(".ie-res-key"),
                      marks: all(".ie-res-mark"), why: all(".ie-res-why"),
                      calls: calls.slice()});
            """,
        )

        assert state["verdict"] == "3 / 8 · 12:30"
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
            'out.push(text("#ie-verdict"));',
            _back("Exam", _EXAM),
            'out.push(text("#ie-verdict"));',
        )

        assert second == "0 / 8 · 18:05 (last time 19:40)"
        assert redrawn == second

    def test_jump_opens_the_passage_on_the_evidence(self):
        (state,) = run_page(
            _back("Exam", _EXAM),
            """
            var jumps = byClass("ie-jump");
            fire(jumps[0], "click");
            var first = all("mark.ie-ev");
            fire(jumps[1], "click");
            out.push({jumps: jumps.length, first: first, again: all("mark.ie-ev"),
                      open: document.getElementById("ie-passage-fold").open,
                      scrolled: window.scrolledTo.textContent});
            """,
        )

        assert state["jumps"] == 2
        assert state["first"] == ["Surveys counted them on farmland"]
        assert state["again"] == ["Surveys counted them on farmland"]
        assert state["open"]
        assert state["scrolled"] == "Surveys counted them on farmland"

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

        assert state["verdict"] == "2 / 8 · 1:00"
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


class TestWhichNotesGetWhichCards:
    def test_a_paragraph_note_gets_gist_spot_and_judge(self):
        made = [t for t in _SAMPLE.templates if _SAMPLE.makes_card(t, _PARAGRAPH)]

        assert made == ["Gist", "Spot", "Judge"]

    def test_an_exam_note_gets_only_its_exam_card(self):
        made = [t for t in _SAMPLE.templates if _SAMPLE.makes_card(t, _EXAM)]

        assert made == ["Exam"]


class TestTheMemoryStagesEntry:
    """ADR-027: the sample's ``memory_stage`` block is written as raw JSON, so what it sets is
    pinned by reading it back with Memory Stages' own model."""

    def test_gist_asks_a_heading_and_opens_spot_then_judge(self):
        from omnia.plugins.reviewing.memory_stage.config import MemoryStageSettings
        from omnia.plugins.reviewing.memory_stage.relations.chain import UnlockChain
        from omnia.plugins.reviewing.memory_stage.stages.setup_checks import (
            NoteTypeModel,
            SetupChecks,
            TemplateFront,
        )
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
        gist = setup.templates["Gist"]

        assert [t for t, spec in setup.templates.items() if spec.asks] == ["Gist"]
        # The wrong headings are the same passage's other paragraphs' headings.
        assert gist.pool_fields() == ("Heading", "Passage", "Para")
        assert dict(UnlockChain.of(setup.templates).after) == {
            "Spot": "Gist",
            "Judge": "Spot",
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

    _CARDS = ("Gist", "Spot", "Judge", "Exam")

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

    def test_it_presets_answer_grading_and_switches_off_voice_and_flip(self):
        presets = self._sample().manifest.settings.by_section

        assert list(presets) == ["answer_grading", "voice_answer", "auto_flip"]

    def test_each_card_has_its_time_and_the_exam_its_marks(self):
        settings = self._settings("answer_grading")

        slow = {
            card: settings.for_note_type(77, card).choice_slow_seconds
            for card in self._CARDS
        }
        exam = settings.for_note_type(77, "Exam")
        assert slow == {"Gist": 45, "Spot": 30, "Judge": 60, "Exam": 0}
        assert (exam.choice_good_from, exam.choice_hard_from) == (0.8, 0.65)
        assert all(settings.enabled_for(77, card) for card in self._CARDS)

    def test_voice_answer_and_auto_flip_run_on_no_card(self):
        for section in ("voice_answer", "auto_flip"):
            settings = self._settings(section)
            assert not any(settings.enabled_for(77, card) for card in self._CARDS)
