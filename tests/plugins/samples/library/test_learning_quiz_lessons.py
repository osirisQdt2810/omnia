"""Learning Quiz's lesson card, run in node on the shared fake page.

One note is a round of a lesson, up to six questions of any kind. What every lesson card does is in
``test_lesson_core.py``; here is what the code board adds: the opening, a pick with the reason of
every option, a value, an order, an open answer with its key facts, and what stays on the left.
Skips without node.
"""

from __future__ import annotations

import re

import pytest

from tests.conftest import REPO_ROOT
from tests.plugins.samples.library.ielts_page import (
    LESSON_PAGE,
    IeltsSample,
    run_page,
)
from tests.plugins.samples.library.learning_quiz_page import CardTemplate
from tests.plugins.samples.library.quiz_lesson import ROUND, SECOND

_SAMPLE = IeltsSample("learning-quiz")

#: Play the learner: ``open()`` hears the opening out, ``choose(words)`` picks an option by its
#: words, ``tap(words)`` a line, ``next()`` presses Next; ``words(selector)`` reads the card.
_PLAY = """
function words(selector) { var n = document.querySelector(selector); return n ? n.textContent.trim() : ""; }
function open() { hear(); pass(3000); }
function option(text) {
  return byClass("lc-option").filter(function (b) { return b.textContent.indexOf(text) >= 0; })[0];
}
/* The options' own words, in the order they stand. */
function labels() {
  return byClass("lc-option").map(function (b) { return b.querySelectorAll("span").slice(-1)[0].textContent; });
}
function choose(text) { fire(option(text), "click"); pass(10); }
function next() { pass(400); click(".lc-wide"); pass(10); }
function type(text) {
  var box = document.querySelector(".lc-field");
  box.value = text;
  fire(box, "input");
  pass(400);
  click(".lc-go");
  pass(10);
}
function order(lines) { lines.forEach(function (line) { choose(line); }); }
var RIGHT = ["hash of the key", "points to a slot", "key in that slot", "value is handed back"];
/* To the open question, everything before it right. */
function untilOpen() {
  open(); choose("Works out"); next(); type("0.25"); next(); order(RIGHT); next(); choose("KeyError"); next();
}
"""
_OMNIA = """
omnia({
  begin: function () { return {ok: true, voice: false, auto: false, marks: [], teacher: true}; },
  answer: function (d) {
    var free = d.index === 4;
    return {ok: true, mark: free ? {index: 4, right: false, heard: d.text, free: true, own: false, pending: true,
      ticks: [], grade: "", percent: null, note: null} :
      {index: d.index, right: d.right || d.option !== null && d.option !== undefined && RIGHT_PICK(d), heard: d.text,
        option: d.option, grade: d.right ? "Good" : "Again", percent: null}};
  },
  finish: function () { return {ok: true, line: ""}; }
});
function RIGHT_PICK(d) { return d.right; }
"""


def _side(note: dict[str, str] = ROUND, back: bool = False, **fields) -> str:
    note = {**note, **fields}
    if back:
        note["FrontSide"] = CardTemplate(_SAMPLE.templates["Lesson"][0]).render(note)
    return _SAMPLE.side("Lesson", back, note)


def _run(steps: str, before: str = "", note: dict[str, str] = ROUND, **fields) -> list:
    return run_page(LESSON_PAGE, _PLAY, before, _side(note, **fields), steps)


class TestTheFirstLook:
    """Rule 1: whoever opens the card knows what it is, what about, and what to do."""

    def test_all_of_it_is_there_at_once(self):
        (seen,) = _run(
            """out.push({kind: words(".lc-kind"), title: words("h1"), where: words(".lc-situation"),
              task: words(".lc-task"), said: words(".lc-said"), todo: all(".lc-todo li").length,
              ahead: all(".lc-known li"), way: all(".lc-path li"), problems: words(".lc-problems")});"""
        )

        assert seen["kind"] == "Learning Quiz · Python · Lesson 3 · Round 1 of 2"
        assert seen["title"].startswith("How a dictionary finds a key")
        assert seen["where"].startswith("A contact list holds 100,000 names")
        assert seen["task"] == "Five questions about Dictionaries. About 5 minutes."
        assert seen["said"].endswith("what it asks of your keys.")
        assert seen["todo"] == 3 and seen["problems"] == ""
        assert seen["ahead"] == [
            "Looking up",
            "Writing twice",
            "Reading a value",
            "A missing key",
            "What can be a key",
        ]
        assert seen["way"] == ["1", "2", "3", "4", "5"]

    def test_no_code_name_is_on_the_card(self):
        (seen,) = _run('out.push(document.getElementById("lc").textContent);')

        assert ROUND["ID"] not in seen

    @pytest.mark.parametrize(
        ("field", "said"),
        [
            ("Title", "The Title field is empty"),
            ("Context", "The Context field is empty"),
            ("Opening", "The Opening field is empty"),
            ("Ideas", "No questions in Ideas"),
        ],
    )
    def test_a_note_without_them_says_what_is_missing(self, field, said):
        value = "Read this first." if field == "Ideas" else ""
        (problems,) = _run('out.push(words(".lc-problems"));', **{field: value})

        assert said in problems

    def test_a_note_with_no_module_or_round_says_neither(self):
        (kind,) = _run('out.push(words(".lc-kind"));', Module="", Round="")

        assert kind == "Learning Quiz · Python"


class TestTheOpening:
    def test_the_teacher_speaks_then_a_silence_then_the_question(self):
        heard, soon, asked = _run(
            """hear(); out.push(clips()); out.push(words(".lc-soon"));
            pass(3000); out.push(words(".lc-question"));"""
        )

        assert heard == ["quiz-o0.mp3", "quiz-o1.mp3", "quiz-o2.mp3"]
        assert soon == "First question in 3"
        assert asked == "You look up one name among 100,000. What does a dictionary do?"

    def test_nothing_is_timed_before_the_question(self):
        early, late = _run(
            "hear(); out.push(ops()); pass(3000); out.push(ops());", _OMNIA
        )

        assert "ask" not in early and late[-1] == "ask"

    def test_enter_skips_it(self):
        (asked,) = _run(
            "pass(500); tell({type: 'enter'}); hear(); out.push(words('.lc-question'));",
            _OMNIA,
        )

        assert asked.startswith("You look up one name")

    def test_with_no_audio_it_stays_as_long_as_reading_takes(self):
        problem, soon, asked = _run(
            """out.push(words(".lc-problems")); pass(5000); out.push(words(".lc-question"));
            pass(30000); out.push(words(".lc-question"));""",
            **{"Opening audio": ""},
        )

        assert problem.startswith("No audio yet")
        assert soon == "" and asked.startswith("You look up one name")

    def test_a_clip_missing_plays_none_of_them(self):
        problem, played = _run(
            """hear(); out.push(words(".lc-problems")); out.push(clips());""",
            **{"Opening audio": '<audio src="quiz-o0.mp3"></audio>'},
        )

        assert "not one clip for each sentence" in problem and played == []


class TestAPick:
    def test_right_every_option_says_why_and_the_board_keeps_it(self):
        verdict, reasons, recap, way = _run(
            """open(); choose("Works out"); out.push(words(".lc-outcome")); out.push(all(".lc-option small").length);
            out.push(words(".lc-known .lc-brief")); out.push(document.querySelectorAll(".lc-path li")[0].className);"""
        )

        assert verdict.startswith("✓ Right") and reasons == 4
        assert recap.startswith("A dictionary goes to the key's place")
        assert way == "lc-t-g"

    def test_wrong_both_are_marked_and_why_is_said(self):
        verdict, wrong, right, why = _run(
            """open(); choose("one by one"); out.push(words(".lc-outcome")); out.push(words(".lc-wrong"));
            out.push(words(".lc-right")); out.push(words(".lc-why"));"""
        )

        assert verdict.startswith("✗ Not this one")
        assert wrong.endswith("That is what a list does.")
        assert "The place comes from the name itself." in right
        assert why == "The work does not grow with the number of names."

    def test_not_knowing_is_an_answer_by_button_and_by_key(self):
        by_button, by_key = _run(
            """open(); click(".lc-unsure"); pass(10); out.push(words(".lc-outcome"));
            next(); type("0.25"); next(); key("0"); pass(10); out.push(words(".lc-outcome"));"""
        )

        assert by_button.startswith("✗ No answer") and by_key.startswith("✗ No answer")

    def test_a_number_key_picks_what_stands_there(self):
        ((shown, picked),) = _run(
            """open(); var first = byClass("lc-option")[0].querySelector("span").textContent; key("1"); pass(10);
            out.push([first, byClass("lc-option")[0].disabled]);"""
        )

        assert shown and picked

    def test_the_options_move_between_reviews_and_not_between_sides(self):
        orders = []
        for reps in (0, 1, 2, 3, 4):
            facts = f"window.omniaCard = {{card_id: 77, reps: {reps}}};"
            show = "out.push(labels());"
            front, back = run_page(
                LESSON_PAGE,
                _PLAY,
                facts,
                _side(),
                f"open(); {show} choose('one by one');",
                _side(back=True),
                f"click('.lc-pairs .lc-row'); {show}",
            )
            assert front == back
            orders.append(tuple(front))

        assert len(set(orders)) > 1


class TestAValue:
    @pytest.mark.parametrize(
        "typed",
        [
            "0.25",
            ".25",
            "0,25",
            ",25",
            "1/4",
            "Fraction(1, 4)",
            "25%",
            "One quarter",
            "≈ 0.25 of it",
        ],
    )
    def test_it_counts_however_it_is_written(self, typed):
        (verdict,) = _run(
            f"""open(); choose("Works out"); next(); type({typed!r}); out.push(words(".lc-outcome"));"""
        )

        assert verdict.startswith("✓ Right")

    @pytest.mark.parametrize("typed", ["0.26", "25", "a lot", "-0.25", "1,4", "2,500"])
    def test_another_does_not_and_the_answer_is_said(self, typed):
        verdict, mine, answer = _run(
            f"""open(); choose("Works out"); next(); type({typed!r}); out.push(words(".lc-outcome"));
            out.push(words(".lc-right-side .lc-mine")); out.push(words(".lc-right-side .lc-strong"));"""
        )

        assert verdict.startswith("✗ Not this value")
        assert mine == typed and answer == "0.25 of a dictionary"

    @pytest.mark.parametrize(
        ("typed", "right"),
        [
            ("1,500", True),
            ("1500", True),
            ("1,5", False),
            ("1.500", False),
            ("1,500,000", False),
        ],
    )
    def test_a_comma_parts_thousands_only_where_three_figures_follow(
        self, typed, right
    ):
        (verdict,) = _run(
            f"""open(); type({typed!r}); out.push(words(".lc-outcome"));""",
            Ideas="## A | How many?<br>answer: 1500",
        )

        assert verdict.startswith("✓ Right") is right

    @pytest.mark.parametrize(
        ("lines", "words", "numbers"),
        [
            (["a = 1", "b = 2"], "What does line 2 do?", ["1", "2"]),
            (["a = 1", "b = 2"], "What does it print?", []),
            (["a = 1", "b = 2  # line 8"], "What does line 7 do?", ["7", "8"]),
            # Numbers that would not be the ones meant are not shown.
            (["a = 1", "b = 2"], "What does line 7 do?", []),
            (["a = 1  # line 3", "b = 2  # line 9"], "And line 3?", []),
        ],
    )
    def test_its_lines_have_their_numbers_when_a_line_is_spoken_of(
        self, lines, words, numbers
    ):
        code = "<br>".join(["```", *lines, "```"])
        for ideas in (
            f"## A | {words}<br>{code}<br>* It adds<br>- It ends",
            f"## A | Which one?<br>{code}<br>* It adds<br>- {words}",
        ):
            seen, text = _run(
                """open(); var pre = document.querySelector(".lc-code");
                out.push(pre.querySelectorAll(".lc-code-line").map(function (n) { return n.getAttribute("data-n"); }));
                out.push(pre.textContent);""",
                Ideas=ideas,
            )

            assert seen == numbers
            assert text == "\n".join(lines), "the numbers are no part of the code"

    def test_the_sheet_keeps_the_spaces_of_numbered_code(self):
        """The classes of its lines are nobody else's: another rule could fold its spaces."""
        css = _SAMPLE.note_type["css"]

        for name in ("lc-numbered", "lc-code-line"):
            rules = re.findall(rf"\.{name}\b[^{{]*{{([^}}]*)}}", css)
            assert rules and not any("white-space" in rule for rule in rules)

    def test_a_colour_over_two_lines_stays_on_both(self):
        (seen,) = _run(
            """open(); out.push(document.querySelectorAll(".lc-code-line").map(function (n) { return n.innerHTML; }));""",
            Ideas='## A | And line 2?<br>```<br>s = <span class="s2">one<br>two</span> + s<br>```'
            "<br>* So<br>- No",
        )

        assert seen == [
            's = <span class="s2">one</span>\n',
            '<span class="s2">two</span> + s',
        ]

    def test_not_knowing_is_a_button_here_too(self):
        (verdict,) = _run(
            """open(); choose("Works out"); next(); click(".lc-unsure"); pass(10); out.push(words(".lc-outcome"));"""
        )

        assert verdict.startswith("✗ No answer")

    def test_its_code_keeps_its_lines_and_its_colours(self):
        (code,) = _run(
            """open(); choose("Works out"); next(); out.push(document.querySelector(".lc-code").innerHTML);"""
        )

        assert code.split("\n")[2:] == ["if ages:", "    print(len(ages) / 4)"]
        assert '<span class="s2">' in code

    def test_code_with_long_lines_leaves_the_left_column_its_width(self):
        """It scrolls in its own column, and opens large."""
        css = (REPO_ROOT / "docs/samples/shared/lesson/quiz/quiz.css").read_text()
        columns = re.findall(r"lc-stage[^{]*{ grid-template-columns: ([^;]+);", css)
        pre = re.search(r"\.lc-quiz \.lc-code { ([^}]+)}", css)

        assert columns[0] == "minmax(0, .72fr) minmax(0, 1.28fr)"
        assert "lc-long-lines" not in css and "overflow-x: auto" in pre[1]

    def test_omnia_is_told_what_counts(self):
        (idea,) = _run(
            "out.push(sent[0][1].ideas[1]);",
            _OMNIA,
        )

        assert (idea["kind"], idea["answer"]) == ("number", "0.25")
        assert idea["accepts"] == ["one quarter", "0.25 of a dictionary"]
        assert idea["near"] == pytest.approx(0.0025)
        assert "print(len(ages) / 4)" in idea["question"]


class TestAnOrder:
    _THERE = 'open(); choose("Works out"); next(); type("0.25"); next();'

    def test_tapped_right(self):
        (verdict,) = _run(self._THERE + 'order(RIGHT); out.push(words(".lc-outcome"));')

        assert verdict.startswith("✓ Right")

    def test_tapped_wrong_shows_the_learners_order_beside_the_right_one(self):
        verdict, signs, right = _run(
            self._THERE
            + """order([RIGHT[0], RIGHT[2], RIGHT[1], RIGHT[3]]); out.push(words(".lc-outcome"));
            out.push(all(".lc-right-side .lc-mine .lc-sign")); out.push(all(".lc-right-side .lc-ordered li").slice(4));"""
        )

        assert verdict.startswith("✗ Not this order") and signs == ["✓", "✗", "✗", "✓"]
        assert right[1] == "The hash points to a slot"

    def test_a_line_says_its_place_and_start_over_clears_them(self):
        place, cleared = _run(
            self._THERE
            + """choose(RIGHT[0]); out.push(words(".lc-tapped .lc-nth")); click(".lc-unsure"); pass(10);
            out.push(byClass("lc-tapped").length);"""
        )

        assert place == "1" and cleared == 0

    def test_it_never_stands_in_the_right_order(self):
        for reps in range(6):
            (idea,) = _run(
                "out.push(sent[0][1].ideas[2]);",
                f"{_OMNIA} window.omniaCard = {{card_id: 77, reps: {reps}}};",
            )
            lines = [idea["options"][int(at) - 1] for at in idea["answer"].split()]

            assert idea["kind"] == "order" and idea["answer"] != "1 2 3 4"
            assert lines[0].startswith("The hash of the key") and lines[3].endswith(
                "back"
            )


class TestAnOpenQuestion:
    def test_not_knowing_and_saying_it_aloud_are_two_answers(self):
        """An empty box claims neither."""
        empty, unknown = _run(
            """untilOpen(); pass(400); click(".lc-go"); pass(10); out.push(words(".lc-outcome"));
            click(".lc-instead .lc-unsure", 1); pass(10); out.push(words(".lc-outcome"));"""
        )
        (aloud,) = _run(
            """untilOpen(); click(".lc-instead .lc-unsure", 0); pass(10); out.push(words(".lc-outcome"));"""
        )

        assert empty == "" and unknown.startswith("✗ No answer")
        assert aloud.startswith("○ Compare, then tick what yours does")

    def test_with_voice_on_nobody_has_to_say_that_they_spoke(self):
        (hidden,) = _run(
            """untilOpen(); out.push(document.querySelectorAll(".lc-instead .lc-unsure")[0].classList.contains("lc-hide"));""",
            _OMNIA.replace("voice: false", "voice: true"),
        )

        assert hidden is True

    def test_by_hand_the_learner_ticks_the_facts(self):
        before, full, checks, after = _run(
            """untilOpen(); type("Because it can change."); out.push(words(".lc-outcome"));
            out.push(words(".lc-model .lc-strong")); out.push(all(".lc-check").length);
            click(".lc-check", 1); pass(10); out.push(words(".lc-outcome"));"""
        )

        assert before.startswith("○ Compare, then tick what yours does")
        assert full.startswith("A key's place comes from its hash.")
        assert checks == 3 and after.startswith("✗ Not yet")

    def test_omnia_is_told_they_are_facts(self):
        (idea,) = _run("out.push(sent[0][1].ideas[4]);", _OMNIA)

        assert idea["free"] and idea["facts"] and len(idea["checks"]) == 3
        assert idea["role"] == "Learning Quiz: Python"
        assert idea["full"].startswith("A key's place comes from its hash.")

    def test_the_teachers_note_ticks_it(self):
        waiting, noted, better = _run(
            """untilOpen(); type("Because it can change."); out.push(words(".lc-outcome"));
            tell({type: "note", index: 4, heard: "Because it can change.", free: true, own: false, pending: false,
              right: false, ticks: [false, true, false], grade: "Again", percent: 33,
              note: {good: "Yes, it can.", fix: "Say what the hash is for.", better: "It can change, **so its hash would too**.", error: ""}});
            pass(10); out.push(words(".lc-outcome")); out.push(words(".lc-better"));""",
            _OMNIA,
        )

        # It was typed: nobody heard it.
        assert waiting.startswith("✓ Handed in") or waiting.startswith("○ Handed in")
        assert "Your teacher is reading it" in waiting
        assert noted.startswith("✗ Not yet") and "1 of 3" in noted
        assert better == "It can change, so its hash would too."


class TestTheRound:
    def test_one_wrong_answer_brings_it_all_back(self):
        """The lowest question grades the card."""
        (score,) = _run(
            """open(); choose("one by one"); next(); type("0.25"); next(); order(RIGHT); next(); choose("KeyError"); next();
            type("It can change."); click(".lc-check", 0); click(".lc-check", 1); click(".lc-check", 2); next();
            out.push(words(".lc-score"));"""
        )

        assert score.startswith("Again:1 not yet (Looking up) · 4 good")
        assert score.endswith("Press Again")

    def test_a_wrong_pick_keeps_its_reason_on_the_back(self):
        (row,) = run_page(
            LESSON_PAGE,
            _PLAY,
            _side(),
            'open(); choose("one by one");',
            _side(back=True),
            """out.push(all(".lc-pairs")[1]);""",
        )

        assert "That is what a list does." in row

    def test_the_whole_lesson_has_each_answer_beside_the_right_one(self):
        rows, code, last = _run(
            """untilOpen(); type("It can change."); [0, 1, 2].forEach(function (n) { click(".lc-check", n); }); next();
            out.push(all(".lc-pairs").length); out.push(all(".lc-pairs")[2]); out.push(all(".lc-pairs")[5]);"""
        )

        assert rows == 6  # the opening, then the five questions
        # The code the question is about stands with it, and the answer has its name.
        assert "print(len(ages) / 4)" in code
        assert "The answer0.25 of a dictionary" in code
        assert "It can change." in last and "Python gives lists no hash" in last

    def test_looked_at_half_way_what_is_open_stays_hidden(self):
        (whole,) = _run(
            """open(); choose("Works out"); click(".lc-fullb"); pass(10); out.push(words(".lc-whole"));"""
        )

        assert "What you have not answered yet stays hidden." in whole
        assert "Question 2: Writing twice" in whole
        assert "0.25" not in whole and "What does this print" not in whole

    def test_an_answered_question_is_looked_at_and_never_answered_again(self):
        options, asked = _run(
            """open(); choose("Works out"); next(); click(".lc-known .lc-row"); pass(10);
            out.push(byClass("lc-option").every(function (b) { return b.disabled; }));
            next(); out.push(words(".lc-label").length > 0 && words(".lc-question"));"""
        )

        assert options is True and asked == "What does this print?"

    def test_the_back_shows_the_attempt_of_the_front(self):
        score, titles = run_page(
            LESSON_PAGE,
            _PLAY,
            _side(),
            'open(); choose("one by one");',
            _side(back=True),
            """out.push(words(".lc-score")); out.push(all(".lc-pairs .lc-row").length);""",
        )

        assert "1 not yet (Looking up)" in score and titles == 5


class TestDrawnAgain:
    """A note is added or edited, or the learner looks at the deck list: nothing done is lost."""

    def test_the_lines_tapped_so_far_and_the_words_in_the_box(self):
        facts = "window.omniaCard = {card_id: 77, reps: 0};"
        tapped, asked, box = run_page(
            LESSON_PAGE,
            _PLAY,
            facts,
            _side(),
            'open(); choose("Works out"); next(); type("0.25"); next(); choose(RIGHT[0]); choose(RIGHT[1]);',
            _side(),
            """out.push(all(".lc-nth").sort()); out.push(words(".lc-question"));
            choose(RIGHT[2]); choose(RIGHT[3]); next(); choose("KeyError"); next();
            var f = document.querySelector(".lc-field"); f.value = "A list can"; fire(f, "input");""",
            _side(),
            'out.push(document.querySelector(".lc-field").value);',
        )

        assert tapped == ["1", "2"] and asked.startswith("What happens when you read")
        assert box == "A list can"


class TestWhatOmniaIsToldOfAQuestion:
    def test_its_steps_and_what_its_picture_shows(self):
        (idea,) = _run("out.push(sent[0][1].ideas[0]);", _OMNIA, note=SECOND)

        assert "Step 2: Then: ?" in idea["question"]
        assert "Picture: Eight slots, six taken" in idea["question"]
        assert "Sixteen" not in idea["question"]  # the answer's picture gives it away


class TestLarger:
    def test_a_picture_opens_over_the_card_and_escape_closes_only_that(self):
        shown, closed, asked = _run(
            """open(); fire(document.querySelector(".lc-figure"), "click"); pass(10);
            out.push(document.querySelector(".lc-large").innerHTML.indexOf("slots.png") > 0);
            key("Escape"); pass(10); out.push(document.querySelectorAll(".lc-large").length);
            out.push(words(".lc-question").indexOf("A lookup is") === 0);""",
            note=SECOND,
        )

        assert shown is True and closed == 0 and asked is True

    def test_code_cut_at_its_edge_has_the_button_and_code_that_fits_has_none(self):
        script = """
        Object.defineProperty(Node.prototype, "clientWidth", {get: function () { return 100; }});
        Object.defineProperty(Node.prototype, "scrollWidth", {get: function () { return %d; }});
        """
        look = """open(); choose("Works out"); next(); pass(10);
        out.push(document.querySelector(".lc-larger").classList.contains("lc-hide"));"""

        assert _run(look, script % 300) == [False]
        assert _run(look, script % 100) == [True]

    @pytest.mark.parametrize(
        ("lesson", "said"),
        [
            ("03. The hash table: why, how big, how fast", "the hash table"),
            ("03. A key's place", "a key's place"),
            ("03. Theory of hashing", "Theory of hashing"),
            ("03. The ratio 1:2", "the ratio 1:2"),
        ],
    )
    def test_the_lesson_s_name_reads_as_part_of_the_sentence(self, lesson, said):
        (task,) = _run('out.push(words(".lc-task"));', Module=lesson)

        assert task == f"Five questions about {said}. About 5 minutes."


class TestTheRoundAfterIt:
    def test_each_built_on_the_last_is_said_only_when_the_note_says_so(self):
        (plain,) = _run('out.push(words(".lc-task"));', note=SECOND)
        (linked,) = _run(
            'out.push(words(".lc-task"));', Ideas="linked: yes<br>" + SECOND["Ideas"]
        )

        assert plain.startswith("Two questions about Dictionaries.")
        assert linked.startswith("Two questions, each built on the last.")

    def test_what_the_earlier_one_taught_stands_at_the_top_left(self):
        taught, kind = _run(
            'out.push(all(".lc-before li")); out.push(words(".lc-kind"));', note=SECOND
        )

        assert taught[1] == "Hash, slot, compare, value."
        assert kind.endswith("Lesson 3 · Round 2 of 2")

    def test_steps_and_pictures(self):
        steps, asked, after = _run(
            """open(); out.push(all(".lc-worked li"));
            function pictures() { return document.querySelectorAll(".lc-figure img").map(function (i) { return [i.getAttribute("src"), i.getAttribute("alt")]; }); }
            out.push(pictures()); choose("larger table"); out.push(pictures());""",
            note=SECOND,
        )

        assert steps == [
            "Before two thirds of the slots are taken",
            "Then ?",
            "Last every key is put in its new slot",
        ]
        assert asked == [["slots.png", "Eight slots, six taken"]]
        assert after == [*asked, ["grown.png", "Sixteen slots, six taken"]]

    def test_true_or_false_is_picked(self):
        shown, verdict = _run(
            """open(); choose("larger table"); next(); out.push(labels());
            choose("True"); out.push(words(".lc-outcome"));""",
            note=SECOND,
        )

        assert shown == ["True", "False"] and verdict.startswith("✓ Right")

    def test_maths_is_set_once_it_is_drawn(self):
        (boxes,) = _run(
            "open(); out.push(set.length);",
            "var set = []; window.MathJax = {typesetPromise: function (b) { set.push(b[0]); return Promise.resolve(); }};"
            " Promise.resolve = function () { return {then: function (f) { f(); return this; }, catch: function () { return this; }}; };",
            note=SECOND,
        )

        assert boxes >= 1


class TestANoteThatCannotBeAsked:
    @pytest.mark.parametrize(
        ("ideas", "said"),
        [
            ("## A | One?<br>- a<br>- b", "needs one right option"),
            ("## A | One?<br>* a<br>- A", "two options that read the same"),
            ("## A | One?", "has nothing to answer"),
            ("## A | One?<br>check: a fact", "has no say: line"),
            ("Hello<br>## A | One?<br>answer: 1", "stands before the first ##"),
        ],
    )
    def test_says_what_is_wrong_in_plain_words(self, ideas, said):
        (problems,) = _run('out.push(words(".lc-problems"));', Ideas=ideas)

        assert said in problems


def test_lines_from_the_editor_read_the_same():
    """Anki's editor writes a new line as a div, and spaces as &nbsp;."""
    lines = ROUND["Ideas"].split("<br>")
    edited = "".join(f"<div>{line}</div>" for line in lines)
    script = "out.push(sent[0][1].ideas);"

    assert _run(script, _OMNIA, Ideas=edited) == _run(script, _OMNIA)


def test_a_word_in_bold_or_an_option_that_is_code_keeps_its_look():
    (html,) = _run(
        """open(); out.push(document.querySelector(".lc-right-side").innerHTML);""",
        Ideas="## A | Which is <b>one</b> statement?<br>* `a = 1 ↵b = 2`<br>- `x &lt; y`",
    )

    assert "<b>one</b>" in html
    assert "<code>a = 1\nb = 2</code>" in html and "<code>x &lt; y</code>" in html
