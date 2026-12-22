"""The IELTS Listening templates' own scripts, run in node on the shared fake page.

Each test renders a side with an invented note's fields, as Anki would, builds it under ``#qa``,
runs its scripts, then plays the learner: listening, typing, keys, a flip (the back rendered into
the same page, which keeps what the front left on ``window``). ``{{type:Answer}}`` stands for
Anki's own box on the front and its comparison on the back (:func:`_side`). ``played`` records
what the shared player was asked to play (``Node.prototype.play``); ``calls`` every ``pycmd``;
the timers run only when a test runs them, and ``clock`` is the page's time. Skips without node.
"""

from __future__ import annotations

import re

import pytest

from omnia.core.reviewer.answer_events import QUIZ, AnswerEvent, reports_quiz
from omnia.core.reviewer.web_injector import parse_message
from tests.conftest import REPO_ROOT
from tests.plugins.samples.library.ielts_page import IeltsSample, run_page
from tests.plugins.samples.library.learning_quiz_page import CardTemplate, PageScript

_SAMPLE = IeltsSample("ielts-listening")
_CARD = 4343


def _clips(*names: str) -> str:
    """A field holding ``names`` as Smart Notes writes them (one ``<audio>`` per clip)."""
    return "".join(f'<audio src="{name}" preload="none"></audio>' for name in names)


#: A clip note: its Catch and Echo cards. Demo text, never shipped.
_CLIP = {
    "ID": "L1-90-2",
    "Kind": "clip",
    "Part": "1",
    "Context": "A woman phones a sports centre to join a swimming class.",
    "Accent": "AU",
    "Script": (
        "A(f): The beginners' class is on Mondays, isn't it? || "
        "B(m): It was, but it's moved. It's on <i>Thursdays</i> now, at half past six."
    ),
    "Gap": "Day of the class: ___ evenings",
    "Answer": "Thursday",
    "Accept": "Thursdays",
    "Options": "Monday || Tuesday || Thursdays",
    "Trap": "Monday was the old day; the class has moved.",
    "Instruction": "ONE WORD ONLY",
    "Echo": "It's on Thursdays now, at half past six.",
    "Audio": _clips("ielts-a1a1a1a1a1a1.mp3", "ielts-a1b2b2b2b2b2.mp3"),
    "Audio 2": _clips("ielts-a2a2a2a2a2a2.mp3", "ielts-a2b2b2b2b2b2.mp3"),
    "Audio 3": _clips("ielts-a3a3a3a3a3a3.mp3", "ielts-a3b3b3b3b3b3.mp3"),
    "Echo audio": _clips("ielts-e1e1e1e1e1e1.mp3"),
    "VI": "Gloss",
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


def _comparison(typed: str, expected: str = "Thursday") -> str:
    """Anki's comparison of a typed answer with the key, as the reviewer writes it."""
    if not typed:
        return f"<code id=typeans>{expected}</code>"
    if typed == expected:
        return f'<code id="typeans"><span class="typeGood">{typed}</span></code>'
    return (
        f'<code id="typeans"><span class="typeBad">{typed}</span><br>'
        f'<span id="typearrow">↓</span><br>'
        f'<span class="typeMissed">{expected}</span></code>'
    )


def _side(
    template: str, back: bool, fields: dict[str, str], typed: str | None = None
) -> str:
    """Statements that render one side, Anki's type box (or comparison) in ``{{type:}}``'s place.

    ``typed``: on the back, what was typed (None: a back with no comparison, as a preview).
    """
    source = _SAMPLE.templates[template][1 if back else 0]
    if back:
        box = "" if typed is None else _comparison(typed)
    else:
        box = '<input type="text" id="typeans">'
    source = source.replace("{{type:Answer}}", box)
    return PageScript.side(CardTemplate(source).render(fields))


def _front(template: str, fields: dict[str, str]) -> str:
    return _side(template, False, fields)


def _back(template: str, fields: dict[str, str], typed: str | None = None) -> str:
    return _side(template, True, fields, typed)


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


class TestCatchFront:
    def test_the_context_shows_then_the_gap_line_then_the_clip_plays(self):
        before, gap, after = run_page(
            _card(),
            _PLAYER,
            _front("Catch", _CLIP),
            """
            var g = document.getElementById("ie-gap");
            out.push({later: g.classList.contains("ie-later"), played: played.length,
                      card: text("#ie-card"), box: !!document.getElementById("typeans")});
            var first = runTimers();
            out.push({later: g.classList.contains("ie-later"), first: first,
                      played: played.length});
            var second = runTimers();
            player().onended();
            player().onended();
            out.push({second: second, lead: played[0].slice(0, 22), clips: clipsPlayed(),
                      accent: text("#ie-accent"), band: text("#ie-band"),
                      ai: !document.getElementById("ie-ai").classList.contains("ie-hide"),
                      verify: all(".ie-verify")});
            """,
        )

        assert before["later"] and before["played"] == 0 and before["box"]
        assert "Thursday" not in before["card"].replace("Thursdays", "")
        assert gap == {"later": False, "first": [2000], "played": 0}
        assert after["second"] == [2000]
        # A short silence wakes the headphones, then the two lines play in order.
        assert after["lead"] == "data:audio/wav;base64,"
        assert after["clips"] == ["ielts-a1a1a1a1a1a1.mp3", "ielts-a1b2b2b2b2b2.mp3"]
        assert after["accent"] == "AU"
        assert after["band"] == "band 7.5"
        assert after["ai"]
        assert after["verify"] == ["verify"]

    def test_r_and_play_hear_it_again(self):
        (state,) = run_page(
            _PLAYER,
            _front("Catch", _CLIP),
            """
            key("r");
            player().onended();
            var first = played.slice();
            played = [];
            clock += 1000;
            fire(document.getElementById("ie-play"), "click");
            out.push({first: first, again: played});
            """,
        )

        # After a quiet spell a short silence wakes the headphones first; soon after, not.
        assert state["first"][0].startswith("data:audio/wav")
        assert state["first"][1:] == ["ielts-a1a1a1a1a1a1.mp3"]
        assert state["again"] == ["ielts-a1a1a1a1a1a1.mp3"]

    def test_a_front_memory_stages_swapped_to_audio_3_names_that_accent(self):
        # Memory Stages puts Audio 3 in Audio's place: the front holds the same clips twice.
        swapped = {**_CLIP, "Audio": _CLIP["Audio 3"]}
        (state,) = run_page(
            _card(),
            _PLAYER,
            _front("Catch", swapped),
            """
            runTimers(); runTimers(); player().onended();
            out.push({accent: text("#ie-accent"), clip: clipsPlayed()[0],
                      kept: window.__ieLast.slot});
            """,
            _back("Catch", _CLIP, typed="Thursday"),
            """
            out.push(Object.assign(out.pop(), {
              buttons: all("#ie-accents .ie-play"), heard: all(".ie-play.ie-heard")}));
            """,
        )

        # AU, then the next accents of UK, AU, US, CA, NZ: Audio 2 is US, Audio 3 CA.
        assert state["accent"] == "CA"
        assert state["clip"] == "ielts-a3a3a3a3a3a3.mp3"
        assert state["kept"] == 3
        assert state["buttons"] == ["▶ AU", "▶ US", "▶ CA"]
        assert state["heard"] == ["▶ CA"]

    def test_a_note_without_audio_yet_says_to_make_it(self):
        silent = {**_CLIP, "Audio": "", "Audio 2": "", "Audio 3": ""}
        (state,) = run_page(
            _PLAYER,
            _front("Catch", silent),
            """
            runTimers(); runTimers();
            out.push({problem: text("#ie-problem"), played: played,
                      play: document.getElementById("ie-play").className,
                      gap: document.getElementById("ie-gap").className});
            """,
        )

        assert state["problem"] == (
            "No audio yet: make Audio with Smart Notes, or read the script on the back."
        )
        assert state["played"] == []
        assert "ie-hide" in state["play"]
        assert "ie-later" not in state["gap"]

    def test_memory_stages_asks_it_so_the_template_reports_no_quiz(self):
        front, back = _SAMPLE.templates["Catch"]

        assert not reports_quiz(front + back)
        # Anki's own box: what Memory Stages and Answer Grading fill and grade.
        assert "{{type:Answer}}" in front and "{{type:Answer}}" in back


class TestCatchBack:
    def _back_state(self, typed: str | None) -> dict:
        (state,) = run_page(
            _PLAYER,
            _back("Catch", _CLIP, typed=typed),
            """
            out.push({verdict: text("#ie-verdict"),
                      tone: document.getElementById("ie-verdict").className,
                      compare: document.getElementById("ie-compare").className,
                      gap: text("#ie-gap"), fill: all(".ie-fill"),
                      answer: all("mark.ie-ans"), traps: all("mark.ie-trap"),
                      who: all(".ie-who"), accept: text("#ie-accept"),
                      trap: text(".ie-trapline")});
            """,
        )
        return state

    def test_a_right_answer_fills_the_gap_and_marks_where_it_is_said(self):
        state = self._back_state("Thursday")

        assert state["verdict"] == "✓ Thursday"
        assert "ie-good" in state["tone"]
        assert "ie-hide" in state["compare"]
        assert state["gap"] == "Day of the class: Thursday evenings"
        assert state["fill"] == ["Thursday"]
        # The key is said inside an <i>: marked all the same; the trap said is amber, the one
        # only a letter away from the key ("Thursdays") is not marked as a trap.
        assert state["answer"] == ["Thursday"]
        assert state["traps"] == ["Monday"]
        assert state["who"] == ["A", "B"]
        assert state["accept"] == "Thursdays"
        assert state["trap"] == "⚠ Trap: Monday was the old day; the class has moved."

    def test_case_and_spacing_never_count(self):
        assert self._back_state(" thursday ")["verdict"] == "✓ Thursday"

    def test_a_wrong_answer_says_what_was_written_and_shows_anki_s_comparison(self):
        state = self._back_state("Tuesday")

        assert state["verdict"] == "✗ you wrote Tuesday · the answer is Thursday"
        assert "ie-wrong" in state["tone"]
        assert "ie-hide" not in state["compare"]

    def test_a_form_the_test_accepts_too_is_said_so(self):
        state = self._back_state("Thursdays")

        assert state["verdict"] == (
            "≈ Thursdays is accepted in the test too · the key reads Thursday"
        )
        assert "ie-none" in state["tone"]

    def test_nothing_written_is_wrong(self):
        state = self._back_state("")

        assert state["verdict"] == "✗ nothing written · the answer is Thursday"
        assert "ie-hide" in state["compare"]

    def test_a_back_shown_alone_gives_the_answer_and_asks_you_to_grade(self):
        assert self._back_state(None)["verdict"] == (
            "The answer: Thursday · grade yourself"
        )

    def test_each_accent_plays_its_clips_and_r_the_one_heard(self):
        (state,) = run_page(
            _PLAYER,
            _back("Catch", _CLIP, typed="Thursday"),
            """
            var buttons = byClass("ie-play");
            clock += 1000;
            fire(buttons[1], "click");
            player().onended(); player().onended();
            var us = clipsPlayed();
            played = [];
            clock += 1000;
            key("r");
            player().onended();
            out.push({buttons: buttons.map(function (b) { return b.textContent; }),
                      heard: all(".ie-heard"), us: us, again: clipsPlayed()});
            """,
        )

        assert state["buttons"] == ["▶ AU", "▶ US", "▶ CA"]
        # Seen alone, the back takes Audio for the one heard.
        assert state["heard"] == ["▶ AU"]
        assert state["us"] == ["ielts-a2a2a2a2a2a2.mp3", "ielts-a2b2b2b2b2b2.mp3"]
        assert state["again"] == ["ielts-a1a1a1a1a1a1.mp3", "ielts-a1b2b2b2b2b2.mp3"]


class TestEcho:
    def test_the_front_plays_the_sentence_with_its_text_blurred(self):
        (state,) = run_page(
            _PLAYER,
            _front("Echo", _CLIP),
            """
            var echo = document.getElementById("ie-echo");
            var timers = runTimers();
            player().onended();
            out.push({blurred: echo.classList.contains("ie-blur"), text: echo.textContent,
                      ask: text(".ie-ask"), timers: timers, clips: clipsPlayed(),
                      accent: text("#ie-accent")});
            """,
        )

        assert state["blurred"]
        assert state["text"] == _CLIP["Echo"]
        assert state["ask"] == "Say it back, word for word."
        assert state["timers"] == [300]
        assert state["clips"] == ["ielts-e1e1e1e1e1e1.mp3"]
        assert state["accent"] == "AU"

    def test_with_no_echo_audio_yet_the_sentence_is_there_to_read(self):
        (state,) = run_page(
            _PLAYER,
            _front("Echo", {**_CLIP, "Echo audio": ""}),
            """
            out.push({blurred: document.getElementById("ie-echo").classList.contains("ie-blur"),
                      problem: text("#ie-problem"), timers: runTimers(), played: played});
            """,
        )

        assert not state["blurred"]
        assert state["problem"].startswith("No Echo audio yet")
        assert state["timers"] == [] and state["played"] == []

    def test_the_back_shows_the_sentence_in_its_conversation_and_plays_it_again(self):
        (state,) = run_page(
            _PLAYER,
            _back("Echo", _CLIP),
            """
            fire(document.getElementById("ie-play"), "click");
            player().onended();
            out.push({said: text(".ie-answer"), marked: all("mark.ie-ans"),
                      clips: clipsPlayed()});
            """,
        )

        assert state["said"] == _CLIP["Echo"]
        # The script holds the sentence with an <i> inside: it is marked across it.
        assert "".join(state["marked"]) == _CLIP["Echo"]
        assert state["clips"] == ["ielts-e1e1e1e1e1e1.mp3"]

    def test_voice_answer_hears_it_so_the_template_reports_no_quiz(self):
        front, back = _SAMPLE.templates["Echo"]

        assert not reports_quiz(front + back)


#: Answers to the exam: boxes by their aria label, the mcq by its letter.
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
        assert state["finish"] == "I'm done ▸"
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

    def test_im_done_hands_it_in_while_it_plays_and_stops_it(self):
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
                      marks: all(".ie-res-mark"), lines: all(".ie-res-why"),
                      plays: plays.length, third: clipsPlayed(), green: all("mark.ie-ans"),
                      tags: all(".ie-qtag"), calls: calls.slice()});
            """,
        )

        assert state["verdict"] == "2 / 4 right"
        assert state["grade"] == "Omnia graded this card Hard"
        assert state["band"] == (
            "At this rate a whole test scores about 20/40, band 5.5 · band 7.5 needs about "
            "32/40 (4 of 4 here)"
        )
        assert state["keys"] == ["Lindqvist", "Thursday / Thursdays", "→ 45", "→ C"]
        assert state["marks"] == ["✓", "✓", "✗", "✗"]
        assert state["lines"] == [
            "“Maria Lindqvist. That's L-I-N-D-Q-V-I-S-T.”",
            "“The class is on Thursdays now, and it costs 45 pounds a term.”",
            "“The class is on Thursdays now, and it costs 45 pounds a term.”",
            "“Oh, and bring a photo for your card, not a lock.”",
        ]
        assert state["plays"] == 4
        # Question 3 is on the third line: its own clip of the Exam audio.
        assert state["third"] == ["ielts-x2x2x2x2x2x2.mp3"]
        # Written answers are green in the script; the letter answer (C) is not looked for.
        assert state["green"] == ["Lindqvist", "Thursdays", "45"]
        assert state["tags"] == ["1", "2", "3", "4"]
        assert len(state["calls"]) == 1  # reported once, on the front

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

    def test_a_card_turned_over_before_im_done_is_scored_and_reported_on_the_back(self):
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

        assert state["verdict"] == "3 / 4 right"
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
        assert len(_SAMPLE.copies("ielts-listening")) == 6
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
            for side in (front, back):
                assert '<audio id="dynPlayer" preload="auto"></audio>' in side, name
                assert '<div id="avAud" hidden>' in side, name


class TestWhichNotesGetWhichCards:
    def test_a_clip_note_gets_catch_and_echo(self):
        made = [t for t in _SAMPLE.templates if _SAMPLE.makes_card(t, _CLIP)]

        assert made == ["Catch", "Echo"]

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

    def test_catch_asks_from_the_traps_and_swaps_its_accent_then_opens_echo(self):
        from omnia.plugins.reviewing.memory_stage.quiz.hints import HintStyle
        from omnia.plugins.reviewing.memory_stage.relations.chain import UnlockChain

        _sample, setup = self._setup()
        catch = setup.templates["Catch"]

        assert [t for t, spec in setup.templates.items() if spec.asks] == ["Catch"]
        assert catch.answer_field == "Answer"
        assert catch.choices_field == "Options"
        assert catch.cue_style == HintStyle.FIRST_LAST.value
        # Written out with no linked pairs: nothing named after Audio swaps with it.
        assert [
            (p.source, p.target, p.links, p.implied) for p in catch.front_swaps
        ] == [
            ("Audio", "Audio 2", (), ""),
            ("Audio", "Audio 3", (), ""),
        ]
        assert catch.swap_share == 0.7
        assert dict(UnlockChain.of(setup.templates).after) == {"Echo": "Catch"}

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
        notes = [{name: _CLIP.get(name, "") for name in sample.note_type.fields}]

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

    _CARDS = ("Catch", "Echo", "Exam")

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

    def test_catch_passes_only_when_exact_and_the_exam_has_its_bands(self):
        settings = self._settings("answer_grading")

        exam, catch = (settings.for_note_type(77, c) for c in ("Exam", "Catch"))
        assert (catch.threshold, catch.again_threshold) == (1.0, 0.97)
        assert not catch.case_sensitive and exam.case_sensitive
        assert (exam.choice_good_from, exam.choice_hard_from) == (0.8, 0.65)
        assert exam.choice_slow_seconds == 0
        assert all(settings.enabled_for(77, card) for card in self._CARDS)

    @pytest.mark.parametrize(
        ("typed", "key", "cued", "grade"),
        [
            ("Thursday", "Thursday", False, "Good"),
            ("thursday", "Thursday", False, "Good"),  # case does not count
            ("Thursday", "Thursday", True, "Hard"),  # right, with letters shown
            ("Thursdy", "Thursday", False, "Again"),  # the test marks it wrong
            ("amphitheatre", "amphitheater", False, "Again"),
            ("Thursdy", "Thursday", True, "Again"),
        ],
    )
    def test_a_misspelling_is_again_and_a_cued_right_answer_hard(
        self, typed, key, cued, grade
    ):
        # The Again mark sits at 1 − the first-and-last cue's help deduction: a right answer
        # typed from Catch's cue (0.97) is Hard; one letter wrong in an answer of up to 16
        # letters falls under it.
        import difflib

        from omnia.core.reviewer.ease_pipeline import EASE_NAMES
        from omnia.plugins.grading.answer_grading.scoring.comparison import (
            GradingBands,
        )
        from omnia.plugins.reviewing.memory_stage.quiz.hints import (
            DEFAULT_PENALTIES,
            HintStyle,
        )

        catch = self._settings("answer_grading").for_note_type(77, "Catch")
        penalty = DEFAULT_PENALTIES[HintStyle.FIRST_LAST]
        assert _sample().manifest.memory_stage.templates["Catch"]["cue_style"] == (
            HintStyle.FIRST_LAST.value
        )
        assert catch.again_threshold == round(1 - penalty, 4)
        # Anki's two lines, scored caselessly: what both share counts twice.
        same = difflib.SequenceMatcher(None, typed.lower(), key.lower())
        right = sum(block.size for block in same.get_matching_blocks())
        ratio = 2 * right / (len(typed) + len(key))
        score = ratio * (1 - penalty) if cued else ratio

        ease = GradingBands.from_settings(catch).ease_for(score)

        assert str(EASE_NAMES[ease]) == grade

    def test_voice_answer_listens_on_echo_only_hands_free(self):
        settings = self._settings("voice_answer")

        echo = settings.for_note_type(77, "Echo")
        assert [c for c in self._CARDS if settings.enabled_for(77, c)] == ["Echo"]
        assert (echo.answer_fields, echo.key_phrases_field) == ("Echo", "")
        assert echo.say_verdict and echo.say_again_when_wrong
        assert echo.say_again_tries == 3
        assert echo.move_on_when_right

    def test_auto_flip_moves_on_by_itself_but_never_from_an_exam(self):
        settings = self._settings("auto_flip")

        assert [c for c in self._CARDS if settings.enabled_for(77, c)] == [
            "Catch",
            "Echo",
        ]
        assert settings.for_note_type(77, "Catch").mode == "semi_auto"

    def test_audio_speed_leaves_the_exam_at_the_tests_speed(self):
        settings = self._settings("audio_speed")

        assert [c for c in self._CARDS if settings.enabled_for(77, c)] == [
            "Catch",
            "Echo",
        ]
