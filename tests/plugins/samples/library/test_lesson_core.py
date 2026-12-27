"""The lesson cards' shared script (``docs/samples/shared/lesson/lesson.js``), run in node.

What every lesson card does the same way, whichever note type it is on: reading a field of ideas,
finding the words to hide, asking idea after idea by hand, and the contract with Omnia
(``lesson_walk``). Played on Listening's Fill in card, a card with a player and tabs; what each
skill draws is in its own tests. Also the shared blocks themselves: each written once, every copy
up to date, within its size. Skips without node.
"""

from __future__ import annotations

import json
import re

import pytest

from scripts.dev.sample_blocks import SampleBlocks
from tests.plugins.samples.library.ielts_page import (
    LESSON_PAGE,
    IeltsSample,
    run_page,
)
from tests.plugins.samples.library.learning_quiz_page import CardTemplate

_SAMPLE = IeltsSample("ielts-listening")
#: Three ideas, one voiced line each. Demo text, never shipped.
_LESSON = {
    "ID": "L1-91",
    "Title": "A lost umbrella",
    "Context": "A man phones a station.",
    "Task": "Complete the form.",
    "Ideas": "<br>".join(
        [
            "## Colour | Colour: ___",
            "answer: green",
            "A(m): It is dark green.",
            "## Lost on | Lost on: ___",
            "answer: Monday",
            "A(m): I had it on Monday.",
            "## Reward | Reward: £___",
            "answer: 10",
            "A(m): I would give ten pounds, [[10]].",
        ]
    ),
    "Audio": "".join(
        f'<audio src="c{n}.mp3" preload="none"></audio>' for n in range(3)
    ),
}
_FRONT = _SAMPLE.side("Fill in", False, _LESSON)
_BACK = _SAMPLE.side(
    "Fill in",
    True,
    {
        **_LESSON,
        "FrontSide": CardTemplate(_SAMPLE.templates["Fill in"][0]).render(_LESSON),
    },
)


def _pieces(text: str, *needles: str) -> list[list]:
    (found,) = run_page(
        _SAMPLE.block("lesson-text"),
        _SAMPLE.block("lesson-core"),
        f"out.push(window.LessonCard.pieces({json.dumps(text)}, {json.dumps(needles)})"
        ".map(function (p) { return [p.text, p.key]; }));",
    )
    return found


def _hidden(text: str, *needles: str) -> list[str]:
    return [piece for piece, key in _pieces(text, *needles) if key]


class TestReadingTheIdeas:
    def _parse(self, field: str) -> dict:
        (found,) = run_page(
            _SAMPLE.block("lesson-text"),
            _SAMPLE.block("lesson-core"),
            f"""
            var node = make(document.body, "div", {{}});
            node.innerHTML = {json.dumps(field)};
            out.push(window.LessonCard.parse(node, ["answer", "say"]));
            """,
        )
        return found

    @pytest.mark.parametrize("line", ["<br>", "<br />", "</div><div>"])
    def test_blocks_lines_and_values_whatever_the_editor_wrote(self, line):
        found = self._parse(
            line.join(
                [
                    "~ Hello &amp; welcome.",
                    "## Day | Day: ___",
                    "answer:&nbsp;Monday",
                    "say: On Monday.",
                    "* It counts.",
                    "Plain words: kept.",
                    "~ Between.",
                ]
            )
        )

        assert found["before"] == [{"sign": "~", "text": "Hello & welcome."}]
        (idea,) = found["ideas"]
        assert (idea["label"], idea["rest"]) == ("Day", "Day: ___")
        assert idea["values"] == {"answer": ["Monday"], "say": ["On Monday."]}
        assert idea["lines"] == [
            {"sign": "*", "text": "It counts."},
            {"sign": "", "text": "Plain words: kept."},
            {"sign": "~", "text": "Between."},
        ]


class TestTheWordsToHide:
    def test_marked_words_and_the_answer_wherever_it_is_said(self):
        assert _hidden("On [[the bridge]], the Bridge.", "bridge") == [
            "the bridge",
            "Bridge",
        ]

    def test_a_longer_form_is_hidden_whole_and_a_word_inside_another_is_not(self):
        assert _hidden("Saturdays, on Saturday.", "Saturday") == [
            "Saturdays",
            "Saturday",
        ]
        assert _hidden("The cat sat on a cathedral.", "at") == []
        assert _hidden("Room 10 costs 100.", "10") == ["10"]

    @pytest.mark.parametrize(
        ("text", "spelt"),
        [
            ("Helen Marlowe. M, A, R, L, O, W, E.", "M, A, R, L, O, W, E"),
            ("That's M-A-R-L-O-W-E, thanks.", "M-A-R-L-O-W-E"),
            ("So it is a M A R L O W E.", "M A R L O W E"),
        ],
    )
    def test_a_name_spelt_out_is_hidden_too(self, text, spelt):
        assert _hidden(text, "Helen Marlowe")[-1] == spelt

    def test_other_letters_said_alone_are_left(self):
        assert _hidden("Take the A, B or C bus.", "Marlowe") == []

    def test_a_spoken_number_needs_its_mark(self):
        assert _hidden("Thirty-four, actually.", "34") == []
        assert _hidden("[[Thirty-four]], actually.", "34") == ["Thirty-four"]

    def test_the_pieces_say_the_whole_line(self):
        text = "It is [[dark green]], a green one."

        assert "".join(p for p, _key in _pieces(text, "green")) == (
            "It is dark green, a green one."
        )

    def test_a_blurred_word_is_not_in_the_page(self):
        (state,) = run_page(
            _SAMPLE.block("lesson-text"),
            _SAMPLE.block("lesson-core"),
            """
            var box = make(document.body, "p", {});
            window.LessonCard.blur(box, "[[Thứ Bảy]] 34.");
            out.push(box.textContent);
            """,
        )

        assert state == "xxx xxx xx."


class TestCheckingASentence:
    @pytest.mark.parametrize(
        ("said", "got", "of"),
        [
            ("thirty four actually", 3, 3),
            ("Thirty-four - actually!", 3, 3),
            ("Thirty actually", 2, 3),
            ("Thirty four and actually", 3, 4),
            ("", 0, 3),
        ],
    )
    def test_hyphens_and_punctuation_do_not_count_and_extra_words_do(
        self, said, got, of
    ):
        (found,) = run_page(
            _SAMPLE.block("lesson-text"),
            _SAMPLE.block("lesson-core"),
            f'out.push(window.LessonCard.compare("Thirty-four, actually.", {json.dumps(said)}));',
        )

        assert (found["got"], found["of"]) == (got, of)
        assert [word["text"] for word in found["words"]] == [
            "Thirty-",
            "four,",
            "actually.",
        ]


class TestByHand:
    """No ``pycmd`` at all: a phone."""

    def test_next_goes_to_the_first_idea_left_and_ends_on_the_result(self):
        (state,) = run_page(
            LESSON_PAGE,
            _FRONT,
            """
            click(".lc-tab", 1);
            write("Monday");
            var labels = [text(".lc-go")];
            pass(400); click(".lc-go");
            labels.push(text(".lc-tab.lc-no") || document.querySelectorAll(".lc-tab")
              .findIndex(function (b) { return b.hasAttribute("aria-current"); }));
            write("red"); pass(400); click(".lc-go");
            write("10"); labels.push(text(".lc-go"));
            pass(400); click(".lc-go");
            out.push({labels: labels, score: text(".lc-score"), whole: !!text(".lc-whole")});
            """,
        )

        assert state["labels"] == ["Next", 0, "See result"]
        assert state["score"] == "2 of 3Missed: ColourLowest result: press Again"
        assert state["whole"]

    def test_all_right_says_good(self):
        (score,) = run_page(
            LESSON_PAGE,
            _FRONT,
            """
            ["green", "Monday", "10"].forEach(function (words) {
              write(words); pass(400); click(".lc-go");
            });
            out.push(text(".lc-score"));
            """,
        )

        assert score == "3 of 3All correctEvery answer is right: press Good"

    def test_an_empty_box_asks_once_more_before_it_counts_as_missed(self):
        (state,) = run_page(
            LESSON_PAGE,
            _FRONT,
            """
            click(".lc-go");
            var first = {go: text(".lc-go"),
                         hint: document.querySelector(".lc-field").placeholder,
                         tab: all(".lc-tab span")[0]};
            click(".lc-go");
            var bounced = all(".lc-tab span")[0];
            pass(400);
            click(".lc-go");
            out.push({first: first, bounced: bounced, last: all(".lc-tab span")[0],
                      verdict: text(".lc-verdict")});
            """,
        )

        assert state["first"] == {"go": "Skip", "hint": "No answer yet", "tab": "To do"}
        assert (
            state["bounced"] == "To do"
        )  # a second press within 0.4 s is the same one
        assert state["last"] == "✗ Missed"
        assert state["verdict"] == "✗ greenNo answer."

    def test_an_answered_idea_is_looked_at_and_heard_again_never_answered(self):
        (state,) = run_page(
            LESSON_PAGE,
            _FRONT,
            """
            write("red");
            click(".lc-tab", 1);
            played = [];
            click(".lc-tab", 0);
            hear();
            out.push({box: document.querySelector(".lc-field"), clips: clips(),
                      tab: all(".lc-tab span")[0]});
            """,
        )

        assert state == {"box": None, "clips": ["c0.mp3"], "tab": "✗ Missed"}

    def test_keys_move_replay_and_answer_but_not_from_the_box(self):
        (state,) = run_page(
            LESSON_PAGE,
            _FRONT,
            """
            function at() {
              return document.querySelectorAll(".lc-tab").findIndex(function (b) {
                return b.hasAttribute("aria-current");
              });
            }
            key("ArrowRight");
            var right = at();
            played = []; clock += 1000;
            key("r"); hear();
            var replay = clips(), box = document.querySelector(".lc-field");
            var kept = [key("ArrowRight", box), key(" ", box), key("r", box)];
            box.value = "Monday"; key("Enter", box);
            var done = all(".lc-tab span")[1];
            key("ArrowRight"); key("ArrowRight");
            var full = at();
            key("ArrowRight");
            out.push({right: right, replay: replay, kept: kept, done: done, full: full,
                      end: at()});
            """,
        )

        assert state["right"] == 1 and state["replay"] == ["c1.mp3"]
        assert state["kept"] == [False, False, False]
        assert state["done"] == "✓ Correct"
        assert state["full"] == 3 and state["end"] == 3

    def test_a_new_showing_starts_from_the_first_idea(self):
        (state,) = run_page(
            LESSON_PAGE,
            _FRONT,
            'write("green");',
            _BACK,
            _FRONT,
            'out.push(all(".lc-tab span"));',
        )

        assert state == ["To do", "To do", "To do"]

    def test_a_back_shown_alone_shows_every_answer_and_asks_you_to_grade(self):
        (state,) = run_page(
            LESSON_PAGE,
            _BACK,
            'out.push({score: text(".lc-score"), marks: all(".lc-whole mark")});',
        )

        assert state["score"] == "Not answered here: grade yourself."
        assert state["marks"] == ["green", "Monday", "10"]


class TestPickingWithTheKeyboard:
    """The core alone: a lesson of one pick, drawn as the smallest card there can be."""

    _CARD = """
    var root = make(document.body, "div", {id: "lc"});
    make(root, "div", {class: "lc-body"});
    window.LessonCard.start({root: root, id: "x", look: "", readSeconds: 0, questionSeconds: 9, answerSeconds: 9,
      keyed: KEYED, tabs: "", ideas: [{label: "A", answer: "no", options: ["yes", "no"]}],
      draw: {whole: null, stage: function (box, lesson) {
        ["yes", "no"].forEach(function (word, i) {
          window.LessonCard.button(box, "lc-choose", word, function () { lesson.pick(i); });
        });
        out.push(lesson.mark(0) ? lesson.mark(0).text : "");
      }}});
    """

    def _picked(self, keyed: str, key: str, on: str) -> str:
        return run_page(
            LESSON_PAGE,
            _SAMPLE.block("lesson-text"),
            _SAMPLE.block("lesson-attempt"),
            _SAMPLE.block("lesson-keys"),
            _SAMPLE.block("lesson-core"),
            self._CARD.replace("KEYED", keyed),
            f"""pass(10); fire({on}, "keydown", {{key: {json.dumps(key)}}}); pass(10);""",
        )[-1]

    @pytest.mark.parametrize(("keyed", "text"), [("undefined", "no"), ("false", "")])
    def test_a_number_picks_unless_the_lesson_takes_no_numbers(self, keyed, text):
        assert self._picked(keyed, "2", "document.body") == text

    @pytest.mark.parametrize("key", ["Enter", " "])
    def test_enter_and_space_pick_the_choice_that_has_the_keyboard(self, key):
        # A sentence to click is no button of the card's own: the key is passed on to it.
        choice = 'make(root.querySelector(".lc-stage"), "span", {class: "lc-choose"})'
        clicked = run_page(
            LESSON_PAGE,
            _SAMPLE.block("lesson-text"),
            _SAMPLE.block("lesson-attempt"),
            _SAMPLE.block("lesson-keys"),
            _SAMPLE.block("lesson-core"),
            self._CARD.replace("KEYED", "false"),
            f"""pass(10); var one = {choice}; one.click = function () {{ out.push("clicked"); }};
            fire(one, "keydown", {{key: {json.dumps(key)}}});""",
        )[-1]

        assert clicked == "clicked"


class TestAutoWithoutOmnia:
    """The page times each idea itself; off until switched on, kept on the device."""

    def test_it_is_off_at_first_and_voice_is_not_offered(self):
        (state,) = run_page(
            LESSON_PAGE,
            _FRONT,
            """
            pass(3000); hear(); pass(60000);
            out.push({tab: all(".lc-tab span")[0], shown: byClass("lc-switch")
              .filter(function (b) { return !b.classList.contains("lc-hide"); })
              .map(function (b) { return b.textContent; })});
            """,
        )

        assert state == {"tab": "To do", "shown": ["Auto"]}

    def test_time_up_judges_what_is_in_the_box_then_the_next_idea_comes(self):
        (state,) = run_page(
            LESSON_PAGE,
            _FRONT,
            """
            pass(3000); hear();
            click(".lc-switch", 1);
            var left = text(".lc-left");
            document.querySelector(".lc-field").value = "green";
            pass(14000);
            var before = all(".lc-tab span")[0];
            pass(1000);
            var after = all(".lc-tab span")[0];
            played = [];
            pass(5000);
            out.push({left: left, before: before, after: after, next: text(".lc-question"),
                      kept: window.localStorage.items});
            hear(); pass(15000 + 5000); hear(); pass(15000 + 5000);
            out.push(text(".lc-score"));
            """,
        )[:1]

        assert state["left"] == "15 s"
        assert (state["before"], state["after"]) == ("To do", "✓ Correct")
        assert state["next"] == "Lost on: ?"
        assert list(state["kept"].values()) == ["1"]

    def test_a_whole_lesson_runs_to_its_result_by_itself(self):
        (score,) = run_page(
            LESSON_PAGE,
            'window.localStorage.setItem("omnia-lesson-auto", "1");',
            _FRONT,
            """
            pass(3000);
            for (var i = 0; i < 3; i++) { hear(); pass(20000); }
            out.push(text(".lc-score"));
            """,
        )

        assert score.startswith("0 of 3Missed: Colour, Lost on, Reward")

    def test_switching_it_off_stops_the_clock(self):
        (state,) = run_page(
            LESSON_PAGE,
            _FRONT,
            """
            pass(3000); hear();
            click(".lc-switch", 1); pass(5000); click(".lc-switch", 1); pass(60000);
            out.push({tab: all(".lc-tab span")[0], left: text(".lc-left")});
            """,
        )

        assert state == {"tab": "To do", "left": ""}


class TestWithOmnia:
    """The contract with ``lesson_walk``: what the page says, and what it does when told."""

    def test_it_begins_asks_once_heard_and_says_when_the_answer_is_shown(self):
        (state,) = run_page(
            LESSON_PAGE,
            "omnia();",
            _FRONT,
            """
            pass(3000);
            var early = ops();
            hear();
            write("green");
            out.push({early: early, ops: ops(), begin: sent[0][1], given: sent
              .filter(function (s) { return s[0] === "answer"; })[0][1], ask: sent
              .filter(function (s) { return s[0] === "ask"; })[0][1]});
            """,
        )

        assert state["early"] == ["begin"]
        assert state["ops"] == ["begin", "ask", "typing", "answer", "shown"]
        assert state["ask"] == {"card_id": 77, "index": 0}
        assert state["begin"]["ideas"][2] == {
            "label": "Reward",
            "answer": "10",
            "accepts": [],
            "options": [],
            "loose": False,
            "context": "Reward: £___",
            "words": False,
            "free": False,
            "question": "",
            "role": "",
            "checks": [],
            "facts": False,
            "full": "",
            "kind": "",
            "near": 0,
        }
        given = state["given"]
        assert given.pop("elapsed_ms") >= 0
        assert given == {
            "card_id": 77,
            "index": 0,
            "text": "green",
            "option": None,
            "right": True,
            "expired": False,
            "aloud": False,
            "short": False,
            "unmet": [],
        }

    def test_the_grade_it_gives_stands_beside_the_verdict(self):
        (state,) = run_page(
            LESSON_PAGE,
            """omnia({answer: function (d) {
              return {ok: true, mark: {index: d.index, right: true, heard: "green",
                      option: null, ease: 3, grade: "Good", percent: 100}};
            }});""",
            _FRONT,
            'write("green"); out.push(text(".lc-verdict"));',
        )

        assert state == "✓ greenGood · 100%"

    def test_a_sentence_is_as_right_as_its_grade(self):
        # A letter wrong in a long sentence: a word lost here, next to nothing where it is graded.
        fields = {
            **_LESSON,
            "Ideas": _LESSON["Ideas"] + "<br>say: I would give ten pounds.",
        }
        (state,) = run_page(
            LESSON_PAGE,
            """omnia({answer: function (d) {
              return {ok: true, mark: {index: d.index, right: d.right, heard: d.text,
                      option: null, ease: 3, grade: "Good", percent: 97}};
            }});""",
            _SAMPLE.side("Dictation", False, fields),
            """
            write("I would give ten pound");
            out.push({verdict: text(".lc-verdict"), lost: all(".lc-lost")});
            """,
        )

        assert state["verdict"].startswith("✓ 4 of 5 wordsGood · 97%")
        assert state["lost"] == ["pounds."]

    def test_time_up_submits_the_box_and_next_goes_on_only_for_the_idea_shown(self):
        (state,) = run_page(
            LESSON_PAGE,
            "omnia();",
            _FRONT,
            """
            pass(3000); hear();
            document.querySelector(".lc-field").value = "gre";
            tell({type: "tick", seconds: 4});
            var left = text(".lc-left");
            tell({type: "expire", index: 1});
            var kept = all(".lc-tab span")[0];
            tell({type: "expire", index: 0});
            var given = sent.filter(function (s) { return s[0] === "answer"; })[0][1];
            tell({type: "next", index: 1});
            var stays = text(".lc-verdict");
            tell({type: "next", index: 0});
            var held = text(".lc-verdict");
            pass(1500);
            out.push({left: left, kept: kept, given: given, stays: stays, held: held,
                      asks: text(".lc-question"), after: text(".lc-left")});
            """,
        )

        assert state["left"] == "4 s" and state["kept"] == "To do"
        assert (state["given"]["text"], state["given"]["expired"]) == ("gre", True)
        assert state["stays"] == "✗ greenYou wrote gre"
        assert state["held"] == state["stays"]  # read for a moment before it goes on
        assert state["asks"] == "Lost on: ?" and state["after"] == ""

    def test_a_spoken_answer_locks_the_idea_with_omnias_verdict(self):
        (state,) = run_page(
            LESSON_PAGE,
            "omnia({begin: function () { return {ok: true, voice: true, auto: false, marks: []}; }});",
            _FRONT,
            """
            var hint = document.querySelector(".lc-field").placeholder;
            pass(3000); hear();
            tell({type: "listening", index: 0});
            var mic = text(".lc-say");
            tell({type: "deaf", index: 0});
            var shut = text(".lc-say");
            tell({type: "listening", index: 0});
            tell({type: "mark", index: 0, right: false, heard: "grey", option: null,
                  ease: 1, grade: "Again", percent: 40});
            var verdict = text(".lc-verdict");
            tell({type: "again", index: 0});
            out.push({hint: hint, mic: mic, shut: shut, verdict: verdict, again: text(".lc-say"),
                      ops: ops(), box: document.querySelector(".lc-field")});
            """,
        )

        assert state["hint"] == "Say it, or type" and state["mic"] == "Listening"
        assert state["shut"] == ""  # it closed with no answer: nothing says it hears
        assert state["verdict"] == "✗ greenAgain · 40%You said grey"
        assert state["again"] == "Say it again: green"
        assert state["ops"][-1] == "shown" and "answer" not in state["ops"]
        assert state["box"] is None

    def test_a_replay_and_a_look_elsewhere_say_away_and_ask_again(self):
        (state,) = run_page(
            LESSON_PAGE,
            "omnia();",
            _FRONT,
            """
            pass(3000); hear();
            click(".lc-disc"); hear();
            click(".lc-full");
            out.push(ops());
            """,
        )

        assert state == ["begin", "ask", "away", "ask", "away"]

    def test_the_switches_are_omnias(self):
        (state,) = run_page(
            LESSON_PAGE,
            """omnia({
              begin: function () { return {ok: true, voice: true, auto: false, marks: []}; },
              "switch": function (d) { return {ok: true, voice: d.what !== "voice", auto: true}; }
            });""",
            _FRONT,
            """
            function on() {
              return byClass("lc-switch").map(function (b) { return b.getAttribute("aria-pressed"); });
            }
            var first = on();
            click(".lc-switch", 1);
            var second = on();
            click(".lc-switch", 0);
            out.push({first: first, second: second, third: on(),
                      last: sent[sent.length - 1], store: window.localStorage.items});
            """,
        )

        assert state["first"] == ["true", "false"]
        assert state["second"] == ["true", "true"]
        assert state["third"] == ["false", "true"]
        assert state["last"] == [
            "switch",
            {"card_id": 77, "what": "voice", "on": False},
        ]
        assert state["store"] == {}  # the page's own Auto is not used

    def test_the_last_idea_finishes_then_the_card_turns(self):
        (state,) = run_page(
            LESSON_PAGE,
            """omnia({finish: function () {
              return {ok: true, line: "Colour Good · Lost on Again → Again"};
            }});""",
            _FRONT,
            """
            ["green", "Friday", "10"].forEach(function (words) {
              write(words); pass(400); click(".lc-go");
            });
            var end = ops().slice(-3);
            """,
            _BACK,
            'out.push({end: end, line: text(".lc-score small"), back: ops().slice(-1)});',
        )

        assert state["end"] == ["away", "finish", "ans"]
        assert state["line"] == "Colour Good · Lost on Again → Again"
        # The back asks only what the ideas came to.
        assert state["back"] == ["begin"]

    def test_marks_let_a_page_drawn_again_go_on(self):
        (state,) = run_page(
            LESSON_PAGE,
            """omnia({begin: function () {
              return {ok: true, voice: false, auto: false, marks: [
                {index: 1, right: true, heard: "Monday", option: null, ease: 3,
                 grade: "Good", percent: 100}]};
            }});""",
            _FRONT,
            """
            var tabs = all(".lc-tab span");
            write("green"); pass(400); click(".lc-go");
            out.push({tabs: tabs, asks: text(".lc-question")});
            """,
        )

        assert state["tabs"] == ["To do", "✓ Correct", "To do"]
        assert state["asks"] == "Reward: £?"

    @pytest.mark.parametrize(("spoken", "verb"), [("false", "wrote"), ("true", "said")])
    def test_the_back_says_whether_an_answer_was_typed_or_said(self, spoken, verb):
        (state,) = run_page(
            LESSON_PAGE,
            f"""omnia({{begin: function () {{
              return {{ok: true, voice: true, auto: false, marks: [
                {{index: 1, right: false, heard: "Friday", option: null, ease: 1,
                 grade: "Again", percent: 20, spoken: {spoken}}}]}};
            }}}});""",
            _BACK,
            'click(".lc-tab", 1); out.push(text(".lc-verdict small"));',
        )

        assert state == f"You {verb} Friday"

    def test_reading_something_over_the_card_holds_its_start(self):
        (state,) = run_page(
            LESSON_PAGE,
            "omnia();",
            _FRONT,
            """
            tell({type: "pause", on: true});
            pass(10000);
            var held = played.length;
            tell({type: "pause", on: false});
            pass(1000);
            out.push({held: held, goes: played.length > 0});
            """,
        )

        assert state == {"held": 0, "goes": True}

    def test_enter_from_anki_checks_once_even_when_the_page_hears_the_key_too(self):
        (state,) = run_page(
            LESSON_PAGE,
            "omnia();",
            _FRONT,
            """
            document.querySelector(".lc-field").value = "green";
            tell({type: "enter"});
            key("Enter");
            out.push({tabs: all(".lc-tab span"), verdict: text(".lc-verdict")});
            """,
        )

        assert state["tabs"][0] == "✓ Correct" and state["verdict"].startswith(
            "✓ green"
        )

    def test_with_the_feature_off_the_card_works_by_hand_and_still_turns(self):
        (state,) = run_page(
            LESSON_PAGE,
            "omnia({begin: function () { return null; }});",
            _FRONT,
            """
            ["green", "Monday", "10"].forEach(function (words) {
              write(words); pass(400); click(".lc-go");
            });
            out.push(ops());
            """,
        )

        assert state == ["begin", "ans"]

    def test_a_card_with_many_options_tells_omnia_a_few_and_still_reads_the_pick(self):
        rows = [f"Sentence number {n}." for n in range(29)]
        rows.append("* The one that counts.")
        ideas = ["## A | One", *rows, "find: What matters."]
        reading = IeltsSample("ielts-reading")
        (state,) = run_page(
            LESSON_PAGE,
            "omnia();",
            reading.side(
                "Find the sentence", False, {"ID": "RA-91", "Ideas": "<br>".join(ideas)}
            ),
            """
            fire(document.querySelectorAll(".lc-choose")[29], "click");
            var given = sent.filter(function (s) { return s[0] === "answer"; })[0][1];
            out.push({options: sent[0][1].ideas[0].options, given: given});
            """,
        )

        assert len(state["options"]) == 24
        assert state["options"][state["given"]["option"]] == "A30"
        assert state["given"]["right"] is True


class TestTheSharedBlocks:
    """Written once under ``docs/samples/shared``; the samples carry copies."""

    #: The most each block may weigh (characters): a side holds several, and every card is sent
    #: to the page whole.
    _BUDGETS = {
        "lesson-text": 7_500,
        "ielts-audio": 8_500,
        "lesson-attempt": 3_500,
        "lesson-keys": 5_500,
        "lesson-core": 44_500,
        "lesson-playlist": 8_500,
        "lesson-sound": 9_000,
        "lesson-recording": 13_000,
        "lesson-listening": 17_000,
        "lesson-reading": 16_000,
        "lesson-css": 19_500,
        "lesson-exam-css": 10_000,
        "lesson-scenes": 36_000,
        "lesson-desk": 5_500,
        "lesson-free": 16_500,
        "lesson-quiz": 29_500,
        "lesson-study": 3_000,
        "lesson-speaking": 21_000,
        "lesson-figure": 4_000,
        "lesson-writing": 28_000,
        "lesson-interview": 28_000,
        "lesson-talk": 7_000,
        "lesson-free-css": 5_500,
        "lesson-study-css": 2_000,
        "lesson-desk-css": 7_500,
        "lesson-speaking-css": 6_000,
        "lesson-writing-css": 8_500,
        "lesson-interview-css": 7_500,
        "lesson-figure-css": 1_000,
        "lesson-places": 12_000,
        "lesson-quiz-css": 8_000,
        "sample-words": 8_000,
        "sample-stretch": 3_500,
        "sample-steps": 4_000,
    }
    #: The cards cut into many small parts: the most one part, and all of them, may weigh.
    _PARTS = {"movie-": (9_500, 130_000), "notebook-": (9_500, 95_000)}
    #: Fonts are no script: two of them, each cut to the letters of English.
    _FONTS = 46_000

    def test_every_copy_is_what_its_source_says(self):
        assert SampleBlocks().stale() == [], "run python -m scripts.dev.sample_blocks"

    def test_each_keeps_to_its_size(self):
        sizes = {name: len(text) for name, text in SampleBlocks().blocks().items()}

        assert sizes.pop("notebook-fonts") <= self._FONTS
        for card, (most, whole) in self._PARTS.items():
            parts = {n: sizes.pop(n) for n in [*sizes] if n.startswith(card)}
            assert {n: s for n, s in parts.items() if s > most} == {}
            assert sum(parts.values()) <= whole

        assert set(sizes) == set(self._BUDGETS)
        assert {n: s for n, s in sizes.items() if s > self._BUDGETS[n]} == {}

    def test_there_is_a_scene_for_each_topic(self):
        scenes = SampleBlocks().blocks()["lesson-scenes"]

        assert re.findall(r'data-topic~="(\w+)" i', scenes) == [
            "arts",
            "booking",
            "campus",
            "city",
            "health",
            "history",
            "home",
            "nature",
            "science",
            "technology",
            "travel",
            "work",
        ]

    def test_the_card_never_says_omnia_or_anki_or_a_bridge_op_it_does_not_check(self):
        for name in ("lesson-recording", "lesson-listening", "lesson-reading"):
            assert "pycmd" not in SampleBlocks().blocks()[name], name
