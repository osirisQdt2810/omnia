"""The IELTS Listening templates' own scripts, run in node on the shared fake page.

Each test renders a side with an invented note's fields, as Anki would, builds it under ``#qa``,
runs its scripts, then plays the learner: listening, typing, keys, a flip (the back rendered into
the same page, which keeps what the front left on ``window``). ``played`` records
what the shared player was asked to play (``Node.prototype.play``); ``calls`` every ``pycmd``;
the timers run only when a test runs them, and ``clock`` is the page's time. Skips without node.
"""

from __future__ import annotations

import re

import pytest

from omnia.core.reviewer.answer_events import QUIZ, AnswerEvent, reports_quiz
from omnia.core.reviewer.web_injector import parse_message
from tests.conftest import REPO_ROOT
from tests.plugins.samples.library.ielts_page import (
    LESSON_PAGE,
    IeltsSample,
    run_page,
)
from tests.plugins.samples.library.learning_quiz_page import CardTemplate

_SAMPLE = IeltsSample("ielts-listening")
_CARD = 4343


def _clips(*names: str) -> str:
    """A field holding ``names`` as Smart Notes writes them (one ``<audio>`` per clip)."""
    return "".join(f'<audio src="{name}" preload="none"></audio>' for name in names)


#: A lesson note: its Fill in and Dictation cards. Demo text, never shipped.
_LESSON = {
    "ID": "L1-90",
    "Kind": "lesson",
    "Part": "1",
    "Title": "Joining a swimming class",
    "Context": "A woman phones a sports centre to join a class.",
    "Task": "Complete the form. Write ONE WORD AND/OR A NUMBER for each answer.",
    "Speakers": "A = Caller || B = Staff",
    "Topic": "health",
    "Accent": "AU",
    "Ideas": "<br>".join(
        [
            "~ B(m): Bankside Sports Centre, hello.",
            "## Name | Name: Maria ___",
            "answer: Lindqvist",
            "B(m): Your name, please?",
            "A(f): Maria Lindqvist. That&#39;s L-I-N-D-Q-V-I-S-T.",
            "say: Maria Lindqvist.",
            "## Day | Day: ___ evenings",
            "answer: Thursday",
            "also: Thursdays",
            "wrong: Monday || Tuesday",
            "A(f): The class is on Mondays, isn't it?",
            "B(m): It's moved. It's on <i>[[Thursdays]]</i> now.",
            "~ A(f): Thursday suits me better.",
            "trap: Monday was the old day.",
            "say: It's on Thursdays now.",
            "vi: Lớp chuyển sang thứ Năm.",
            "## Cost | Cost per term: £___",
            "answer: 45",
            "B(m): It costs [[forty-five]] pounds a term.",
        ]
    ),
    "Audio": _clips(*(f"ielts-a{n}.mp3" for n in range(5))),
    "Echo audio": _clips("ielts-e0.mp3", "ielts-e1.mp3"),
    "VI": "",
    "Source": "original",
    "Tags": "topic::listening::p1 band::7.5",
}
_SHEET = "<br>".join(
    [
        "## 1-3 | form | Complete the form. Write ONE WORD AND/OR A NUMBER for each answer.",
        "SWIMMING CLASS BOOKING",
        "Name: Maria {1}",
        "Day: {2}",
        "Cost per term: £{3}",
        "## 4 | mcq | Choose the correct letter, A, B or C.",
        "4 What must she bring? | A a towel | B a lock | C a photo",
    ]
)
_SCRIPT = (
    "A(m): Your name, please? || "
    "B(f): Maria [Q1]Lindqvist. That's L-I-N-D-Q-V-I-S-T. || "
    "A(m): The class is on [Q2]Thursdays now, and it costs [Q3]45 pounds a term. || "
    "A(m): Oh, and bring [Q4]a photo for your card, not a lock."
)
#: An exam note: one part, four questions, one Exam audio clip per Script line.
_EXAM = {
    "ID": "LX-90-1",
    "Kind": "exam",
    "Part": "1",
    "Context": "A woman books a swimming class.",
    "Accent": "UK",
    "Script": _SCRIPT,
    "ExamCard": "8",
    "Test": "LX-90",
    "Sheet": _SHEET,
    "Answers": "Lindqvist || Thursday / Thursdays || 45 || C",
    "Exam audio": _clips(*(f"ielts-x{n}x{n}x{n}x{n}x{n}x{n}.mp3" for n in range(4))),
    "Source": "original",
    "Tags": "topic::listening::p1",
}

#: The shared player's media element, made to record what it is asked to play.
_PLAYER = """
var played = [], playing = null;
Node.prototype.play = function () { played.push(this.src); return playing; };
Node.prototype.pause = function () {};
Node.prototype.load = function () {};
function player() { return document.getElementById("dynPlayer"); }
function clipsPlayed() {
  return played.filter(function (src) { return src.indexOf("data:") !== 0; });
}
"""


def _front(template: str, fields: dict[str, str]) -> str:
    return _SAMPLE.side(template, False, fields)


def _back(template: str, fields: dict[str, str]) -> str:
    front = CardTemplate(_SAMPLE.templates[template][0]).render(fields)
    return _SAMPLE.side(template, True, {**fields, "FrontSide": front})


def _card(reps: int = 3) -> str:
    return f"window.omniaCard = {{card_id: {_CARD}, reps: {reps}}};"


def _replying(ease: int) -> str:
    """A pycmd that records the call and answers as Answer Grading does when it grades."""
    return (
        "pycmd = function (msg, cb) { calls.push(msg); "
        f"if (cb) {{ cb({{ok: true, ease: {ease}}}); }} }};"
    )


_NO_OMNIA = "pycmd = undefined;"


def _score(message: str) -> AnswerEvent:
    parsed = parse_message(message)
    assert parsed is not None
    assert (parsed.plugin, parsed.op) == ("answer", "quiz")
    score = AnswerEvent.parse(parsed.data, QUIZ)
    assert score is not None, message
    return score


_ANSWER = """
function control(n) {
  return document.querySelectorAll("input").filter(function (c) {
    return c.getAttribute("aria-label") === "Answer " + n;
  })[0];
}
function answer(n, value) {
  var g = control(n);
  if (g) { g.value = value; fire(g, "input"); return; }
  fire(byClass("ie-choice").filter(function (b) {
    return b.textContent.indexOf(value) === 0;
  })[0], "click");
}
"""


class TestExamFront:
    def test_it_lays_out_the_paper_and_gives_time_to_read(self):
        (state,) = run_page(
            _card(),
            _PLAYER,
            _front("Exam", _EXAM),
            """
            out.push({range: text("#ie-range"), clock: text("#ie-clock"),
                      phase: text("#ie-phase"), groups: all(".ie-group-head"),
                      nav: all(".ie-nav-q"), inputs: document.querySelectorAll("input").length,
                      choices: all(".ie-choice"), finish: text("#ie-finish"),
                      root: document.getElementById("ie-exam").className, played: played,
                      play: text("#ie-play")});
            """,
        )

        assert state["range"] == "Questions 1–4"
        assert state["clock"] == "⏱ 8:00"
        assert state["phase"] == "Read the questions · 0:30"
        assert state["groups"] == ["Questions 1–3", "Question 4"]
        assert state["nav"] == ["1", "2", "3", "4"]
        assert state["inputs"] == 3
        assert state["choices"] == ["Aa towel", "Ba lock", "Ca photo"]
        assert state["finish"] == "Finish"
        # No Figure: the questions alone, no tabs.
        assert "ie-single" in state["root"] and "ie-on-right" in state["root"]
        assert state["played"] == []
        assert state["play"] == "▶ Play now"

    def test_read_then_the_recording_once_then_check_then_it_is_handed_in(self):
        (state,) = run_page(
            _card(),
            _replying(3),
            _PLAYER,
            _front("Exam", _EXAM),
            _ANSWER,
            """
            clock += 30000;
            runTimers();
            var listening = text("#ie-phase");
            for (var i = 0; i < 5; i++) { player().onended(); }
            var check = text("#ie-phase");
            answer(1, "lindqvist"); answer(2, "Thursdays"); answer(3, "54"); answer(4, "C");
            key("r");
            var replayed = clipsPlayed().length;
            clock += 30000;
            runTimers();
            out.push({listening: listening, check: check, clips: clipsPlayed(),
                      replayed: replayed, calls: calls.slice(), result: text("#ie-result"),
                      flips: runTimers(), after: calls.slice(-1)});
            """,
        )

        assert state["listening"] == "Listening: the recording plays once"
        assert state["clips"] == [
            f"ielts-x{n}x{n}x{n}x{n}x{n}x{n}.mp3" for n in range(4)
        ]
        assert state["check"] == "Check your answers · 0:30"
        assert state["replayed"] == 4  # R does nothing: the recording is heard once
        (report,) = state["calls"]
        score = _score(report)
        assert (score.correct, score.total, score.card_id) == (3, 4, _CARD)
        assert state["result"] == "3 / 4 right"
        assert 800 in state["flips"]
        assert state["after"] == ["ans"]

    def test_play_now_starts_the_recording_before_the_reading_time_is_up(self):
        (state,) = run_page(
            _PLAYER,
            _front("Exam", _EXAM),
            """
            clock += 5000;
            fire(document.getElementById("ie-play"), "click");
            player().onended();
            fire(document.getElementById("ie-play"), "click");
            player().onended();
            out.push({phase: text("#ie-phase"), clips: clipsPlayed()});
            """,
        )

        assert state["phase"] == "Listening: the recording plays once"
        # A second press does not start it again.
        assert state["clips"] == [
            "ielts-x0x0x0x0x0x0.mp3",
            "ielts-x1x1x1x1x1x1.mp3",
        ]

    def test_finish_hands_it_in_while_it_plays_and_stops_it(self):
        (state,) = run_page(
            _card(),
            _replying(2),
            _PLAYER,
            _front("Exam", _EXAM),
            _ANSWER,
            """
            var paused = 0;
            Node.prototype.pause = function () { paused += 1; };
            clock += 30000;
            runTimers();
            player().onended();
            answer(1, "Lindqvist");
            var before = paused;
            fire(document.getElementById("ie-finish"), "click");
            out.push({stopped: paused > before, phase: text("#ie-phase"),
                      onended: player().onended, calls: calls.slice(),
                      done: document.getElementById("ie-exam").classList.contains("ie-done")});
            """,
        )

        assert state["stopped"] and state["onended"] is None
        assert state["phase"] == ""
        assert [(s.correct, s.total) for s in map(_score, state["calls"])] == [(1, 4)]
        assert state["done"]

    def test_at_zero_the_paper_is_handed_in(self):
        (state,) = run_page(
            _card(),
            _replying(1),
            _PLAYER,
            _front("Exam", {**_EXAM, "Exam audio": ""}),
            """
            clock += 8 * 60000;
            runTimers();
            out.push({clock: text("#ie-clock"), calls: calls.slice()});
            """,
        )

        assert state["clock"] == "⏱ 0:00"
        assert [(s.correct, s.total) for s in map(_score, state["calls"])] == [(0, 4)]

    def test_with_no_exam_audio_yet_reading_leads_to_checking(self):
        (state,) = run_page(
            _PLAYER,
            _front("Exam", {**_EXAM, "Exam audio": ""}),
            """
            var problem = text("#ie-noaudio");
            clock += 30000;
            runTimers();
            out.push({problem: problem, phase: text("#ie-phase"), played: played,
                      play: document.getElementById("ie-play").className});
            """,
        )

        assert state["problem"].startswith("No Exam audio yet")
        assert state["phase"] == "Check your answers · 0:30"
        assert state["played"] == []
        assert "ie-hide" in state["play"]

    def test_a_figure_sits_beside_the_questions_with_tabs_on_a_phone(self):
        figure = {**_EXAM, "Figure": '<svg viewBox="0 0 10 10"></svg>'}
        (state,) = run_page(
            _front("Exam", figure),
            """
            var root = document.getElementById("ie-exam");
            var right = root.classList.contains("ie-on-right");
            fire(byClass("ie-tab")[0], "click");
            out.push({single: root.classList.contains("ie-single"), right: right,
                      left: root.classList.contains("ie-on-left")});
            """,
        )

        assert state == {"single": False, "right": True, "left": True}

    def test_keys_pick_the_current_questions_choice(self):
        (state,) = run_page(
            _front("Exam", _EXAM),
            """
            fire(byClass("ie-nav-q")[3], "click");
            var picked = key("3");
            out.push({picked: picked, given: window.__ieLast.given});
            """,
        )

        assert state["picked"]
        assert state["given"]["4"] == "C"

    def test_a_markup_error_says_where_and_leaves_the_card_to_grade_by_hand(self):
        broken = {**_EXAM, "Sheet": "## 1-2 | form | Complete.<br>Name: {1}"}
        (state,) = run_page(
            _card(),
            _replying(3),
            _front("Exam", broken),
            """
            fire(document.getElementById("ie-finish"), "click");
            out.push({problem: text("#ie-problem"), calls: (runTimers(), calls.slice())});
            """,
        )

        assert state["problem"] == (
            "This card's Sheet, line 1: group 1-2 never asks question 2. Answer on paper, "
            "then flip and grade yourself."
        )
        assert state["calls"] == ["ans"]


class TestExamWithoutOmnia:
    def test_check_marks_the_paper_here_and_reports_nothing(self):
        (state,) = run_page(
            _NO_OMNIA,
            _PLAYER,
            _front("Exam", _EXAM),
            _ANSWER,
            """
            var button = text("#ie-finish");
            answer(1, "Lindqvist"); answer(3, "54");
            fire(document.getElementById("ie-finish"), "click");
            out.push({button: button, shown: all(".ie-key-shown"), how: text("#ie-how")});
            """,
        )

        assert state["button"] == "Check"
        assert "→ 45" in state["shown"]
        assert state["how"] == "Flip for the key and the script, then grade yourself"


class TestExamBack:
    def test_each_question_has_its_key_its_line_and_a_play_button(self):
        (state,) = run_page(
            _card(),
            _replying(2),
            _PLAYER,
            _front("Exam", _EXAM),
            _ANSWER,
            """
            answer(1, "Lindqvist"); answer(2, "Thursday"); answer(4, "B");
            fire(document.getElementById("ie-finish"), "click");
            """,
            _back("Exam", _EXAM),
            """
            var plays = document.querySelectorAll("#ie-results .ie-play");
            played = [];
            fire(plays[2], "click");
            player().onended();
            out.push({verdict: text("#ie-verdict"), grade: text("#ie-grade"),
                      band: text("#ie-bandline"), keys: all(".ie-res-key"),
                      marks: all(".ie-res-mark"), asked: all(".ie-res-ask"),
                      check: text("#ie-tocheck"), options: all(".ie-res-opt"),
                      plays: plays.length, third: clipsPlayed(), green: all("mark.ie-ans"),
                      tags: all(".ie-qtag"), calls: calls.slice()});
            """,
        )

        assert state["verdict"] == "2 of 4"
        assert state["grade"] == "Omnia graded this card Hard"
        assert state["band"] == (
            "At this rate a whole test scores about 20/40, band 5.5 · band 7.5 needs about "
            "32/40 (4 of 4 here)"
        )
        assert state["keys"] == ["Lindqvist", "Thursday / Thursdays", "→ 45", "→ C"]
        assert state["marks"] == ["✓", "✓", "✗", "✗"]
        # Each question with its own words, its gap a line.
        assert state["asked"] == [
            "Name: Maria _____",
            "Day: _____",
            "Cost per term: £_____",
            "What must she bring?",
        ]
        assert state["options"] == ["a photo"]
        assert state["check"] == "Check 3, 4"
        assert state["plays"] == 4
        # Question 3 is on the third line: its own clip of the Exam audio.
        assert state["third"] == ["ielts-x2x2x2x2x2x2.mp3"]
        # Written answers are green in the script; the letter answer (C) is not looked for.
        assert state["green"] == ["Lindqvist", "Thursdays", "45"]
        assert state["tags"] == ["1", "2", "3", "4"]
        assert len(state["calls"]) == 1  # reported once, on the front

    def test_a_question_lights_the_line_that_answers_it(self):
        (state,) = run_page(
            _card(),
            _replying(2),
            _PLAYER,
            _front("Exam", _EXAM),
            _ANSWER,
            """
            answer(1, "Lindqvist");
            fire(document.getElementById("ie-finish"), "click");
            """,
            _back("Exam", _EXAM),
            """
            function lit() { return all(".ie-sline.ie-now"); }
            var first = lit(), nav = byClass("ie-nav-q");
            fire(byClass("ie-res")[3], "click");
            var fourth = lit();
            fire(nav[0], "click");
            out.push({first: first, fourth: fourth, last: lit(), row: all(".ie-res.ie-now"),
                      right: nav[0].classList.contains("ie-ok"),
                      wrong: nav[1].classList.contains("ie-bad")});
            """,
        )

        # The first question to look at again (2) is open; then the ones chosen.
        assert "Thursdays now" in state["first"][0]
        assert "a photo for your card" in state["fourth"][0]
        assert "Lindqvist" in state["last"][0] and len(state["row"]) == 1
        assert state["right"] and state["wrong"]

    def test_with_cues_play_runs_a_stretch_of_the_recording(self):
        recording = {
            **_EXAM,
            "Exam audio": _clips("ielts-private-b90-t1-p1.mp3"),
            "Cues": "1@00:12 || 2@00:31 || 3@00:40.5 || 4@01:02",
        }
        (state,) = run_page(
            _PLAYER,
            _back("Exam", recording),
            """
            played = [];
            fire(document.querySelectorAll("#ie-results .ie-play")[2], "click");
            player().onended();
            out.push({clips: clipsPlayed(),
                      ai: document.getElementById("ie-ai").classList.contains("ie-hide")});
            """,
        )

        assert state["clips"] == ["ielts-private-b90-t1-p1.mp3#t=36.5,50.5"]
        assert state["ai"]  # a real recording: no AI voice chip

    def test_a_recording_with_no_cues_has_no_play_buttons(self):
        recording = {**_EXAM, "Exam audio": _clips("ielts-private-b90-t1-p1.mp3")}
        (state,) = run_page(
            _back("Exam", recording),
            'out.push(document.querySelectorAll("#ie-results .ie-play").length);',
        )

        assert state == 0

    def test_a_card_turned_over_before_finish_is_scored_and_reported_on_the_back(self):
        (state,) = run_page(
            _card(),
            _replying(3),
            _PLAYER,
            _front("Exam", _EXAM),
            _ANSWER,
            'answer(1, "Lindqvist"); answer(3, "45"); answer(4, "C");',
            _back("Exam", _EXAM),
            'out.push({verdict: text("#ie-verdict"), calls: calls.slice()});',
        )

        assert state["verdict"] == "3 of 4"
        assert [(s.correct, s.total) for s in map(_score, state["calls"])] == [(3, 4)]

    def test_a_back_shown_alone_shows_the_key(self):
        (state,) = run_page(
            _back("Exam", _EXAM),
            'out.push({verdict: text("#ie-verdict"), keys: all(".ie-res-key")});',
        )

        assert state["verdict"] == (
            "Not answered here: check your answers against the key, then grade yourself"
        )
        assert state["keys"][:2] == ["Lindqvist", "Thursday / Thursdays"]


class TestTheListeningBlocks:
    """Listening's own blocks, copied byte for byte like the shared ones."""

    def test_every_side_reads_the_script_the_same_way(self):
        assert _SAMPLE.block("ielts-listening")
        assert set(_SAMPLE.copies("ielts-listening")) == {"Exam front", "Exam back"}
        assert set(_SAMPLE.copies("ielts-listening-exam")) == {
            "Exam front",
            "Exam back",
        }
        assert _SAMPLE.block("ielts-listening-exam")

    def test_no_script_holds_a_field_reference(self):
        # Anki fills in {{Field}} anywhere, a script's comments included.
        for side, source in _SAMPLE.sides().items():
            for body in re.findall(r"<script\b[^>]*>(.*?)</script>", source, re.S):
                assert "{{" not in body, side

    def test_every_side_that_plays_audio_has_the_player(self):
        for name, (front, back) in _SAMPLE.templates.items():
            for side in (front, back) if name == "Exam" else (front,):
                assert '<audio id="dynPlayer" preload="auto"></audio>' in side, name
                assert '<div id="avAud" hidden>' in side, name


class TestFillIn:
    def test_the_title_and_the_sheet_show_then_the_first_idea_plays(self):
        (state,) = run_page(
            LESSON_PAGE,
            _front("Fill in", _LESSON),
            """
            var first = {title: text("h1"), task: text("#lc-task"), tabs: all(".lc-tab b"),
                         sheet: all(".lc-sheet li"), asks: text(".lc-question"),
                         line: text(".lc-who"), played: played.length};
            pass(3000);
            var who = text(".lc-who");
            hear();
            out.push({first: first, clips: clips(), who: who, after: text(".lc-who"),
                      problems: text(".lc-problems")});
            """,
        )

        first = state["first"]
        assert first["title"] == "Joining a swimming class"
        assert first["task"].startswith("Complete the form.")
        assert first["tabs"] == ["Name", "Day", "Cost"]
        assert first["sheet"][1] == "Day\u00a0 evenings"
        assert first["asks"] == "Name: Maria ?"
        assert first["line"] == "Starts in 3" and first["played"] == 0
        # One clip per voiced line: the first idea has two, said by the staff, then the caller.
        assert state["clips"] == ["ielts-a0.mp3", "ielts-a1.mp3"]
        assert state["after"] == "Replay" and state["problems"] == ""

    def test_a_miss_shows_the_key_beside_what_was_written_and_locks(self):
        (state,) = run_page(
            LESSON_PAGE,
            _front("Fill in", _LESSON),
            """
            click(".lc-tab", 1);
            write("Monday");
            out.push({verdict: text(".lc-verdict"), gap: all(".lc-gap")[1],
                      trap: text(".lc-why"), box: document.querySelector(".lc-field"),
                      tab: all(".lc-tab span"), next: text(".lc-go")});
            """,
        )

        assert state["verdict"] == "✗ ThursdayYou wrote Monday"
        assert state["gap"] == "Thursday ✗"
        assert state["trap"] == "Monday was the old day."
        assert state["box"] is None and state["next"] == "Next"
        assert state["tab"] == ["To do", "✗ Missed", "To do"]

    @pytest.mark.parametrize(
        ("typed", "right"),
        [
            ("Thursday", True),
            ("  thursday ", True),
            ("Thursdays", True),
            ("Thursdy", False),
            ("Thursday evenings", False),
        ],
    )
    def test_case_and_spacing_never_count_and_spelling_does(self, typed, right):
        (tab,) = run_page(
            LESSON_PAGE,
            _front("Fill in", _LESSON),
            f'click(".lc-tab", 1); write("{typed}"); out.push(all(".lc-tab span")[1]);',
        )

        assert tab == ("✓ Correct" if right else "✗ Missed")

    def test_a_tab_shows_its_lines_once_heard_and_never_the_answer_before_it_is_given(
        self,
    ):
        (state,) = run_page(
            LESSON_PAGE,
            _front("Fill in", _LESSON),
            """
            function hover(n) {
              var tab = document.querySelectorAll(".lc-tab")[n];
              fire(tab, "pointerenter", {pointerType: "mouse"});
              var shown = {text: text(".lc-peek"), blurred: all(".lc-peek .lc-blur").length,
                           marks: all(".lc-peek mark"), vi: text(".lc-peek .lc-vi")};
              fire(tab, "pointerleave", {pointerType: "mouse"});
              return shown;
            }
            var unheard = hover(1);
            click(".lc-tab", 1);
            hear();
            var heard = hover(1);
            write("Thursday");
            out.push({unheard: unheard, heard: heard, done: hover(1)});
            """,
        )

        assert state["unheard"]["text"] == "Listen once first."
        # The line that says it is blurred, its letters gone from the page too.
        assert state["heard"]["blurred"] == 1
        assert "Thursday" not in state["heard"]["text"]
        assert "Mondays, isn't it?" in state["heard"]["text"]
        assert state["heard"]["vi"] is None
        assert state["done"]["blurred"] == 0
        assert state["done"]["marks"] == ["Thursdays"]
        assert state["done"]["vi"] == "Lớp chuyển sang thứ Năm."

    def test_the_whole_conversation_hides_what_is_not_answered_yet(self):
        before, after = run_page(
            LESSON_PAGE,
            _front("Fill in", _LESSON),
            """
            click(".lc-tab", 0); hear();
            click(".lc-tab", 1); hear();
            click(".lc-full");
            out.push(text(".lc-whole"));
            click(".lc-tab", 0); write("Lindqvist");
            click(".lc-tab", 1); write("Friday");
            click(".lc-full");
            out.push(text(".lc-whole"));
            """,
        )

        # The spelt name, and the day said again between two ideas, give answers away too.
        assert "Lindqvist" not in before and "L-I-N-D" not in before
        assert "Thursday" not in before
        assert "Bankside Sports Centre" in before
        assert "Listen once first." in before  # Cost was not heard yet
        assert "Lindqvist. That's L-I-N-D-Q-V-I-S-T." in after
        assert "Thursday suits me better." in after and "You wrote Friday" in after
        assert "forty-five" not in after

    def test_the_back_opens_on_the_whole_conversation_with_the_score(self):
        (state,) = run_page(
            LESSON_PAGE,
            _front("Fill in", _LESSON),
            'write("Lindqvist"); click(".lc-tab", 1); write("Monday");',
            _back("Fill in", _LESSON),
            """
            out.push({score: text(".lc-score"), tabs: all(".lc-tab span"),
                      whole: text(".lc-whole"), marks: all(".lc-whole mark"),
                      box: document.querySelector(".lc-field"), switches: byClass("lc-switch")
                        .filter(function (b) { return !b.classList.contains("lc-hide"); }).length});
            click(".lc-tab", 2);
            out.push({verdict: text(".lc-verdict"), next: text(".lc-go")});
            """,
        )[:1]

        assert state["score"] == (
            "1 of 3Missed: Day · Not answered: CostLowest result: press Again"
        )
        assert state["tabs"] == ["✓ Correct", "✗ Missed", "Not answered"]
        assert state["marks"] == [
            "Lindqvist",
            "L-I-N-D-Q-V-I-S-T",
            "Thursdays",
            "Thursday",
            "forty-five",
        ]
        assert state["box"] is None and state["switches"] == 0

    def test_nothing_on_the_card_but_the_panel_is_vietnamese(self):
        (state,) = run_page(
            LESSON_PAGE,
            _front("Fill in", _LESSON),
            'click(".lc-tab", 1); write("Thursday"); click(".lc-full");'
            'out.push(text("#lc"));',
        )

        assert "thứ Năm" not in state


class TestDictation:
    def test_only_the_ideas_with_a_sentence_are_asked(self):
        (state,) = run_page(
            LESSON_PAGE,
            _front("Dictation", _LESSON),
            """
            var rows = all(".lc-sentence"), tabs = byClass("lc-tab").length;
            pass(3000);
            hear();
            click(".lc-sentence", 1);
            hear();
            out.push({rows: rows, tabs: tabs, clips: clips(), asks: text(".lc-question")});
            """,
        )

        assert state["rows"] == ["1••• •••", "2••• ••• ••• •••"]
        assert state["tabs"] == 0  # the sentences are the way around
        assert state["clips"] == ["ielts-e0.mp3", "ielts-e1.mp3"]
        assert state["asks"] == "Write sentence 2"

    @pytest.mark.parametrize(
        ("typed", "verdict", "lost"),
        [
            ("its on thursdays now", "✓ 4 of 4 words", []),
            ("it's on Thursday now", "✗ 3 of 4 words", ["Thursdays"]),
            ("it's on Thursdays, now", "✓ 4 of 4 words", []),
            ("It's Thursdays", "✗ 2 of 4 words", ["on", "now."]),
            ("It's now on Thursdays now", "✗ 4 of 5 words", []),
        ],
    )
    def test_a_sentence_is_checked_word_by_word(self, typed, verdict, lost):
        (state,) = run_page(
            LESSON_PAGE,
            _front("Dictation", _LESSON),
            f"""
            click(".lc-sentence", 1);
            write("{typed}");
            out.push({{verdict: text(".lc-verdict b"), lost: all(".lc-lost")}});
            """,
        )

        assert (state["verdict"], state["lost"]) == (verdict, lost)

    def test_the_back_is_the_whole_conversation(self):
        (state,) = run_page(
            LESSON_PAGE,
            _front("Dictation", _LESSON),
            'write("Maria Lindqvist"); click(".lc-sentence", 1); write("");',
            'pass(400); click(".lc-go");',
            _back("Dictation", _LESSON),
            'out.push({score: text(".lc-score"), whole: text(".lc-whole")});',
        )

        assert state["score"] == "1 of 2Missed: sentence 2Lowest result: press Again"
        assert "✓ Sentence 1" in state["whole"] and "No answer." in state["whole"]


#: Statements that push the clips each idea of the lesson plays.
_EACH_CLIPS = """
var heard = [];
for (var n = 0; n < 3; n++) {
  played = [];
  click(".lc-tab", n);
  hear();
  heard.push(clips());
}
out.push({heard: heard, problems: text(".lc-problems")});
"""


class TestTheAudioForms:
    """A field holds clips, or one recording whose Cues time the ideas."""

    def _heard(self, fields: dict[str, str], reps: int = 0) -> dict:
        (state,) = run_page(
            LESSON_PAGE,
            _card(reps),
            _front("Fill in", {**_LESSON, **fields}),
            _EACH_CLIPS,
        )
        return state

    def test_one_recording_is_played_in_the_stretches_its_cues_time(self):
        state = self._heard(
            {
                "Audio": _clips("part1.mp3"),
                "Cues": "1@00:03-00:08.5 || 1s@00:05-00:07 || 2@00:09-00:15 || 3@1:01-1:06",
            }
        )

        assert state["heard"] == [
            ["part1.mp3#t=3,8.5"],
            ["part1.mp3#t=9,15"],
            ["part1.mp3#t=61,66"],
        ]

    def test_dictation_takes_the_sentences_times_from_the_recording(self):
        fields = {
            **_LESSON,
            "Audio": _clips("part1.mp3"),
            "Cues": "1@3-8 || 1s@5-7 || 2@9-15 || 2s@11-14 || 3@61-66",
        }
        (state,) = run_page(
            LESSON_PAGE,
            _front("Dictation", fields),
            'pass(3000); hear(); click(".lc-sentence", 1); hear(); out.push(clips());',
        )

        assert state == ["part1.mp3#t=5,7", "part1.mp3#t=11,14"]

    def test_one_clip_per_idea_reads_too(self):
        state = self._heard({"Audio": _clips("i0.mp3", "i1.mp3", "i2.mp3")})

        assert state["heard"] == [["i0.mp3"], ["i1.mp3"], ["i2.mp3"]]

    def test_a_count_that_fits_neither_is_told_and_nothing_plays(self):
        state = self._heard({"Audio": _clips("i0.mp3", "i1.mp3")})

        assert state["heard"] == [[], [], []]
        assert "2 clips for 3 ideas and 5 lines" in state["problems"]

    def test_a_note_with_no_audio_says_to_make_it(self):
        state = self._heard({"Audio": ""})

        assert state["problems"] == "No audio yet: make it with Smart Notes."

    @pytest.mark.parametrize(
        ("reps", "first"),
        [(0, "a"), (2, "a"), (3, "a"), (4, "b"), (5, "c"), (6, "a")],
    )
    def test_after_three_showings_the_accents_take_turns(self, reps, first):
        fields = {
            f"Audio{suffix}": _clips(*(f"{letter}{n}.mp3" for n in range(3)))
            for suffix, letter in (("", "a"), (" 2", "b"), (" 3", "c"))
        }

        assert self._heard(fields, reps)["heard"][0] == [f"{first}0.mp3"]

    def test_a_file_that_cannot_be_played_does_not_hold_the_idea_back(self):
        (state,) = run_page(
            LESSON_PAGE,
            "omnia();",
            _front("Fill in", _LESSON),
            """
            pass(3000);
            var media = document.getElementById("dynPlayer");
            media.onended();              // the silence that wakes the headphones
            media.error = {code: 4};
            fire(media, "error");
            var before = ops();
            pass(1500);
            out.push({before: before, after: ops(), says: text(".lc-problems")});
            """,
        )

        assert state["before"] == ["begin"] and state["after"] == ["begin", "ask"]
        assert state["says"] == "This audio cannot be played: ielts-a0.mp3"

    def test_a_sound_blocked_until_a_tap_starts_with_it_and_plays_on(self):
        (state,) = run_page(
            LESSON_PAGE,
            _front("Fill in", _LESSON),
            """
            pass(3000);
            function icon() { return document.querySelector(".lc-disc").classList.contains("lc-on"); }
            var waiting = icon(), media = document.getElementById("dynPlayer");
            media.onended();
            fire(media, "playing");       // the tap let it sound
            var sounds = icon();
            click(".lc-disc");            // the same tap reaches the button
            var still = icon();
            pass(1000);
            click(".lc-disc");
            out.push([waiting, sounds, still, icon()]);
            """,
        )

        assert state == [False, True, True, False]

    def test_an_accent_not_made_yet_leaves_the_first(self):
        assert self._heard({}, reps=4)["heard"][0] == ["ielts-a0.mp3", "ielts-a1.mp3"]


class TestALessonThatDoesNotRead:
    @pytest.mark.parametrize(
        ("ideas", "says"),
        [
            ("Just some words", "Ideas has no idea"),
            ("## Day | Day: ___<br>A(f): On Monday.", "Day: it has no answer: line"),
            ("## Day<br>answer: x<br>On Monday.", "Day: this line needs its speaker"),
        ],
    )
    def test_it_says_what_to_fix_and_never_throws(self, ideas, says):
        (state,) = run_page(
            LESSON_PAGE,
            _front("Fill in", {**_LESSON, "Ideas": ideas}),
            'out.push(text(".lc-problems"));',
        )

        assert says in state

    def test_a_lesson_with_no_sentence_says_so_on_dictation(self):
        (state,) = run_page(
            LESSON_PAGE,
            _front("Dictation", {**_LESSON, "Ideas": "## Day<br>answer: x<br>A(f): x"}),
            'out.push(text(".lc-problems"));',
        )

        assert "No idea has a say: line" in state


class TestWhichNotesGetWhichCards:
    def test_a_lesson_note_gets_fill_in_and_dictation(self):
        made = [t for t in _SAMPLE.templates if _SAMPLE.makes_card(t, _LESSON)]

        assert made == ["Fill in", "Dictation"]

    def test_an_exam_note_gets_only_its_exam_card(self):
        made = [t for t in _SAMPLE.templates if _SAMPLE.makes_card(t, _EXAM)]

        assert made == ["Exam"]

    def test_the_exam_card_reports_its_own_score(self):
        front, back = _SAMPLE.templates["Exam"]

        assert reports_quiz(front + back)


def _sample():
    from omnia.plugins.samples.library.catalog import SampleCatalog

    return SampleCatalog(REPO_ROOT / "docs" / "samples").get("ielts-listening")


class TestTheMemoryStagesEntry:
    """ADR-027: the sample's ``memory_stage`` block is written as raw JSON, so what it sets is
    pinned by reading it back with Memory Stages' own model."""

    @staticmethod
    def _setup():
        from omnia.plugins.reviewing.memory_stage.config import MemoryStageSettings
        from omnia.plugins.samples.library.install.ledger import NoteTypeEntryLink
        from tests.plugins.samples.library.library_fakes import FakeRepo

        sample = _sample()
        repo = FakeRepo()
        assert NoteTypeEntryLink(repo, "memory_stage").write(
            sample.note_type.name, sample.manifest.memory_stage
        )
        return sample, (
            MemoryStageSettings(**repo.raw_section("memory_stage"))
            .note_type_map()
            .setup(
                sample.note_type.name, [t.name for t in sample.note_type.templates], []
            )
        )

    def test_dictation_opens_after_fill_in_and_both_ask_by_themselves(self):
        from omnia.plugins.reviewing.memory_stage.relations.chain import UnlockChain

        _sample, setup = self._setup()

        assert [t for t, spec in setup.templates.items() if spec.asks] == []
        assert dict(UnlockChain.of(setup.templates).after) == {"Dictation": "Fill in"}

    def test_memory_stages_own_check_finds_nothing_wrong(self):
        from omnia.plugins.reviewing.memory_stage.asking.setup_checks import (
            NoteTypeModel,
            SetupChecks,
            TemplateFront,
        )

        sample, setup = self._setup()
        model = NoteTypeModel(
            sample.note_type.name,
            tuple(sample.note_type.fields),
            tuple(
                TemplateFront(t.name, t.front, t.back)
                for t in sample.note_type.templates
            ),
        )
        notes = [{name: _LESSON.get(name, "") for name in sample.note_type.fields}]

        assert SetupChecks(model, setup).run() == []
        assert SetupChecks(model, setup, notes).run() == []

    def test_its_cards_open_at_ten_days_and_85_percent_ten_notes_a_day(self):
        _sample, setup = self._setup()

        assert setup.policy.secure_stability_days == 10
        assert setup.policy.secure_retrievability == 0.85
        assert setup.daily_unlock_cap == 10


class TestTheFeaturePresets:
    """ADR-129: what Install presets for the note type and its cards, read back with each
    feature's own model."""

    _CARDS = ("Fill in", "Dictation", "Exam")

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

    def test_it_presets_four_features(self):
        presets = _sample().manifest.settings.by_section

        assert list(presets) == [
            "answer_grading",
            "voice_answer",
            "auto_flip",
            "audio_speed",
        ]

    def test_fill_in_passes_only_when_exact_and_dictation_by_its_share(self):
        settings = self._settings("answer_grading")

        exam, fill, write = (
            settings.for_note_type(77, c) for c in ("Exam", "Fill in", "Dictation")
        )
        assert (fill.threshold, fill.again_threshold) == (1.0, 0.97)
        # Typing is measured on letters: about nine words in ten, and seven in ten.
        assert (write.threshold, write.again_threshold) == (0.96, 0.86)
        assert not fill.case_sensitive and not write.case_sensitive
        assert (exam.choice_good_from, exam.choice_hard_from) == (0.8, 0.65)
        assert exam.choice_slow_seconds == 0
        assert all(settings.enabled_for(77, card) for card in self._CARDS)

    def test_voice_answer_hears_the_lesson_cards_hands_free_and_grades_them(self):
        settings = self._settings("voice_answer")

        assert [c for c in self._CARDS if settings.enabled_for(77, c)] == [
            "Fill in",
            "Dictation",
        ]
        for card in ("Fill in", "Dictation"):
            heard = settings.for_note_type(77, card)
            assert heard.mode == "auto" and heard.grade_from_coverage
            assert heard.say_verdict and heard.say_again_when_wrong
            assert heard.say_again_tries == 3 and heard.move_on_when_right

    def test_auto_flip_is_set_up_but_waits_for_its_switch(self):
        settings = self._settings("auto_flip")

        assert not any(settings.enabled_for(77, card) for card in self._CARDS)
        times = {
            card: (flip.delay_question_seconds, flip.delay_answer_seconds)
            for card in ("Fill in", "Dictation")
            for flip in [settings.for_note_type(77, card)]
        }
        assert times == {"Fill in": (15, 5), "Dictation": (30, 8)}

    def test_audio_speed_leaves_the_exam_at_the_tests_speed(self):
        settings = self._settings("audio_speed")

        assert [c for c in self._CARDS if settings.enabled_for(77, c)] == [
            "Fill in",
            "Dictation",
        ]
