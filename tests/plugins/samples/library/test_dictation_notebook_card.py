"""The Dictation Notebook card, run in node on the fake page: its note, its tape, the writing.

The sound is a fake element whose time the test sets. Without :func:`_omnia` the page runs by itself:
``phone`` has no ``pycmd`` at all, else it is Anki on a computer with no Omnia.
"""

from __future__ import annotations

import pytest

from omnia.plugins.samples.library.catalog.document import (
    DOCUMENT_FILE,
    SampleDocument,
)
from tests.plugins.samples.library.ielts_page import LESSON_PAGE, SHIPPED, run_page
from tests.plugins.samples.library.learning_quiz_page import CardTemplate, PageScript

_NOTE_TYPE = SampleDocument.read(
    SHIPPED / "dictation-notebook" / DOCUMENT_FILE
).note_type
_CARD = _NOTE_TYPE["templates"][0]
_FIELDS = {
    "ID": "tape-1",
    "Title": "At the harbour",
    "Context": "",
    "Tape": "T1 · Q3",
    "Photo": '<img src="a.jpg">',
    "Audio": '<audio src="a.mp3" preload="none"></audio>',
    "Lines": (
        "0:01.0 - 0:03.0 | The boat's [[leaving the harbour]]. | Thuyền đang rời cảng."
        "<div>0:05.0 - 0:07.0 | Two men are [[on a lamp post]]. | Hai người ở trên cột đèn.</div>"
        "<div>0:09.0 - 0:12.0 | Hats are [[on display]] in a [[shop window]]. | Mũ được trưng bày.</div>"
    ),
    "Answer": "b",
    "Source": "",
    "Notes": "",
}

_PAGE = LESSON_PAGE + r"""
Node.prototype.play = function () { this.paused = false; this.ended = false; fire(this, "play"); };
Node.prototype.pause = function () { if (this.paused === false) { this.paused = true; fire(this, "pause"); } };
Node.prototype.select = function () { this.selected = true; };
Node.prototype.value = "";
function sound() { return document.querySelector("audio"); }
/* The tape plays on to second t; heard(): the line plays to its end. */
function at(t) { sound().currentTime = t; fire(sound(), "timeupdate"); }
function heard() { at(sound().currentTime + 3.2); }
function box() { return document.querySelector(".dn-field"); }
/* Words written with a space after each, as they are typed. */
function write(words) {
  words.split(" ").forEach(function (word) {
    if (!word) return;
    box().value = word;
    fire(box(), "input");
    box().value = word + " ";
    fire(box(), "input");
  });
}
function type(text) { box().value = text; fire(box(), "input"); }
function key(name) {
  var taken = false;
  fire(box(), "keydown", {key: name, preventDefault: function () { taken = true; }});
  return taken;
}
function told() { return text(".dn-told"); }
function line() { var now = document.querySelector(".dn-now .dn-letter"); return now ? now.textContent : null; }
function stamps() { return all(".dn-stamp"); }
/* A line as it stands on the page: a blank is ___, the one at work [ ]. */
function row(n) {
  return document.querySelectorAll(".dn-line")[n].querySelectorAll(".dn-given, .dn-blank").map(function (w) {
    if (w.classList.contains("dn-given")) return w.textContent;
    var ink = w.querySelector(".dn-ink");
    return ink ? "_" + ink.textContent + "_" : w.classList.contains("dn-here") ? "[ ]" : "___";
  }).join(" ");
}
function press(words) {
  fire(document.querySelectorAll("button").filter(function (b) { return b.textContent === words; })[0], "click");
}
function last(op) { var found = sent.filter(function (s) { return s[0] === op; }); return found.length ? found[found.length - 1][1] : null; }
"""
_DESK = "window.omniaCard = undefined; pycmd = function (msg) { sent.push([msg]); };"
_ALL = "leaving the harbour"
_REPLIES = """omnia({
  begin: function () { return {ok: true, voice: VOICE, auto: AUTO, marks: []}; },
  ask: function () { return {ok: true, by: ""}; },
  finish: function () { return {ok: true, card: {grade: "Hard"}}; },
  switch: function (d) { return {ok: true, voice: d.what === "voice" && d.on, auto: d.what === "auto" && d.on}; },
});"""


def _omnia(voice=False, auto=False, **facts):
    replies = _REPLIES.replace("VOICE", str(voice).lower())
    told = "{" + ", ".join(f"{k}: {v}" for k, v in facts.items()) + "}"
    return (
        replies.replace("AUTO", str(auto).lower()) + f"window.omniaDictation = {told};"
    )


def _side(back=False, **fields):
    values = {**_FIELDS, **fields}
    front = CardTemplate(_CARD["front"]).render(values)
    if not back:
        return PageScript.side(front)
    return PageScript.side(
        CardTemplate(_CARD["back"]).render({**values, "FrontSide": front})
    )


def _run(*chunks, before="", **fields):
    return run_page(_PAGE, before, _side(**fields), *chunks)


class TestTheNote:
    def test_the_key_phrases_are_blank_and_the_rest_stands_there(self):
        rows = _run("out.push(row(0), row(1), row(2), all('.dn-letter'));")

        assert rows[0] == "The boat's [ ] ___ ___"
        assert rows[1] == "Two men are ___ ___ ___ ___"
        assert rows[2] == "Hats are ___ ___ in a ___ ___"
        assert rows[3] == ["A", "B", "C"]

    def test_a_line_with_no_phrase_asks_every_word(self):
        (row,) = _run(
            "out.push(row(0));", Lines="0:01.0 - 0:02.0 | A cat - asleep. | Mèo."
        )

        assert row == "[ ] ___ ___"

    def test_the_title_the_tape_and_what_to_do_stand_on_top(self):
        said = _run(
            "out.push(text('#dn-title'), text('.dn-kind'), text('#dn-task'), text('.dn-label-text'));"
        )

        assert said == [
            "At the harbour",
            "Copy 3 lines · Q3",
            "Three sentences are read about the picture. Write the missing words.",
            "T1 · Q3",
        ]

    def test_the_notes_own_task_wins(self):
        assert _run("out.push(text('#dn-task'));", Context="Two friends talk.") == [
            "Two friends talk."
        ]

    def test_a_line_may_have_a_name_of_its_own(self):
        lines = "0:01.0 - 0:02.0 | Where is it? | Ở đâu? | Q<br>0:03.0 - 0:04.0 | [[Here]]. | Đây."

        assert _run("out.push(all('.dn-letter'));", Lines=lines) == [["Q", "B"]]

    def test_a_row_the_learner_broke_is_shown_and_the_others_work(self):
        bad, count = _run(
            "out.push(text('.dn-badline'), all('.dn-line').length);",
            Lines=_FIELDS["Lines"] + "<div>0:09 no bars</div>",
        )

        assert "0:09 no bars" in bad and count == 3

    def test_an_empty_note_says_how_a_line_is_written(self):
        assert (
            "[[washing a boat]]" in _run("out.push(text('.dn-badline'));", Lines="")[0]
        )

    def test_an_empty_notes_player_stands_still_when_the_window_changes(self):
        """Anki measures the card again as its window settles: there is no line to point at."""
        resized = (
            "var resized = []; window.addEventListener = function (name, run) "
            "{ if (name === 'resize') resized.push(run); };"
        )
        heard, parts = _run(
            "resized.forEach(function (run) { run(); });"
            "out.push(resized.length, all('.dn-part').length);",
            before=resized,
            Lines="",
        )

        assert heard == 1 and parts == 0

    def test_what_stands_in_a_line_is_text_and_never_run(self):
        lines = "0:01.0 - 0:02.0 | A &lt;b&gt;big&lt;/b&gt; [[dog]]. | Chó."

        (row,) = _run("out.push(row(0));", Lines=lines)
        assert "<b>big</b>" in row

    def test_with_no_photo_the_notebook_is_wider(self):
        bare, task = _run(
            "out.push(document.getElementById('dn').classList.contains('dn-bare'), text('#dn-task'));",
            Photo="",
        )

        assert bare is True and "picture" not in task


class TestTheTape:
    @pytest.mark.parametrize(
        ("width", "picture", "look"),
        [
            (1300, True, []),
            (1100, True, ["dn-tight"]),
            (800, True, ["dn-phone", "dn-tight"]),
            # Without a picture the room is narrower, and its player with it.
            (1300, False, ["dn-tight"]),
            (1000, False, ["dn-phone", "dn-tight"]),
        ],
    )
    def test_the_player_fits_the_room_it_gets(self, width, picture, look):
        fields = {} if picture else {"Photo": ""}
        said = _run(
            "var c = document.getElementById('dn').classList;"
            "out.push(['dn-phone', 'dn-tight'].filter(function (n) { return c.contains(n); }));",
            before=f"window.innerWidth = globalThis.innerWidth = {width};",
            **fields,
        )
        assert said == [look]

    def test_the_first_line_plays_by_itself_and_stops_at_its_end(self):
        playing = _run(
            """pass(900); out.push(sound().paused === false, sound().currentTime);
               heard(); out.push(sound().paused);"""
        )

        assert playing == [True, 1, True]

    def test_the_big_button_stops_and_goes_on(self):
        said = _run(
            """pass(900); at(2); out.push(text(".dn-go")); click(".dn-go"); out.push(sound().paused, text(".dn-go"));
               click(".dn-go"); out.push(sound().paused, sound().currentTime);"""
        )

        assert said == ["Pause", True, "Play part A", False, 2]

    def test_back_never_leaves_the_line_and_the_speed_goes_round(self):
        said = _run(
            """pass(900); at(2.5); click(".dn-key", 1); out.push(sound().currentTime);
               for (var i = 0; i < 4; i++) { click(".dn-key", 2); out.push(sound().playbackRate); }"""
        )

        assert said == [1, 0.9, 0.75, 0.5, 1]

    def test_the_whole_track_plays_from_its_start_and_marks_the_part(self):
        said = _run(
            """click(".dn-key", 3); out.push(sound().currentTime); at(5.5);
               out.push(document.querySelector(".dn-part.dn-now").textContent); at(3.5); out.push(sound().paused);"""
        )

        assert said == [0, "B", False]

    def test_a_tape_may_open_with_the_whole_track(self):
        said = _run(
            """pass(900); out.push(sound().currentTime); at(8); out.push(sound().paused);
               sound().ended = true; sound().paused = true; fire(sound(), "ended"); out.push(sound().currentTime, line());""",
            before=_DESK + 'window.omniaDictation = {opens: "whole"};',
        )

        assert said == [0, False, 1, "A"]


class TestWordByWord:
    def test_a_right_word_stands_there_and_the_next_box_opens(self):
        said = _run("""write("leaving"); out.push(row(0), told(), box().value);""")

        assert said == ["The boat's _leaving_ [ ] ___", "Box 1 is right.", ""]

    def test_british_or_american_two_boxes_and_a_short_form(self):
        said = _run("""write("Leaving the harbor"); pass(1300); out.push(line());
               write("on a lamppost"); out.push(stamps());""")

        assert said == ["B", ["Correct", "Correct"]]

    def test_a_short_form_may_be_written_long(self):
        said = _run(
            """type("he "); out.push(told(), box().value); type("he is"); type("he is "); out.push(row(0));""",
            Lines="0:01.0 - 0:02.0 | [[He's here]]. | Anh ấy ở đây.",
        )

        assert said[0] == "Go on: this box holds two words in one."
        assert said[1] == "he " and said[2] == "_He's_ [ ]"

    @pytest.mark.parametrize(
        ("wrong", "said"),
        [
            ("leavin", "One letter is off."),
            ("leave", "Not this word. Listen again."),
            ("harbour", "That word comes later. One is missing before it."),
        ],
    )
    def test_a_wrong_word_says_something_useful(self, wrong, said):
        assert _run(f'write("{wrong}"); out.push(told(), row(0));') == [
            said,
            "The boat's [ ] ___ ___",
        ]

    @pytest.mark.parametrize(
        ("asked", "given", "said"),
        [
            ("chairs", "chair", "The start is right. Listen to how it ends."),
            ("their", "there", "It sounds like that, but it is another word."),
            ("waiting", "wetting", "Close: two letters are off."),
        ],
    )
    def test_and_never_the_word_itself(self, asked, given, said):
        assert _run(
            f'write("{given}"); out.push(told());',
            Lines=f"0:01.0 - 0:02.0 | See [[{asked}]]. | Nhìn.",
        ) == [said]

    def test_a_finished_line_shows_its_phrase_and_the_vietnamese_then_the_next_plays(
        self,
    ):
        said = _run(
            f"""write("{_ALL}"); out.push(stamps(), text(".dn-said"), text(".dn-said mark"), text(".dn-vi"));
               pass(1300); out.push(line(), sound().currentTime);"""
        )

        assert said == [
            ["Correct"],
            "The boat's leaving the harbour.",
            "leaving the harbour",
            "Thuyền đang rời cảng.",
            "B",
            5,
        ]

    def test_two_phrases_of_a_line_are_marked_apart(self):
        said = _run("""click(".dn-letter", 2); write("on display shop window");
               out.push(all(".dn-said mark"), text(".dn-said"));""")

        assert said == [
            ["on display", "shop window"],
            "Hats are on display in a shop window.",
        ]

    def test_space_in_an_empty_box_and_the_arrows_play_the_line(self):
        said = _run(
            """at(2.8); type(" "); out.push(sound().currentTime); at(2.8); key("ArrowUp"); out.push(sound().currentTime);
               at(2.8); key("ArrowLeft"); out.push(sound().currentTime);"""
        )

        assert said == [1, 1, 1]


class TestAVietnameseKeyboard:
    def test_it_is_said_once_and_costs_no_try(self):
        said = _run(
            """write("lén"); out.push(text(".dn-sticky"));
               write("leaving"); out.push(all(".dn-sticky").length, JSON.parse(window.sessionStorage.getItem("dictation.last")).marks[0][2].tries);"""
        )

        assert said[0].startswith("Vietnamese keyboard on? Switch to")
        assert said[1:] == [0, 0]

    def test_a_word_that_has_the_sign_itself_is_right(self):
        assert _run(
            """write("café"); out.push(all(".dn-sticky").length, stamps());""",
            Lines="0:01.0 - 0:02.0 | A [[cafe]]. | Quán.",
        ) == [0, ["Correct"]]


class TestWhatCounts:
    def test_the_second_try_is_the_learners_own_the_third_is_not(self):
        said = _run(
            """write("livin leaving"); write("this thy the"); write("harbour"); out.push(stamps());"""
        )

        assert said == [["2 of 3 words"]]

    def test_a_hint_comes_after_two_plays_and_the_word_is_not_ones_own(self):
        said = _run(
            """pass(900); out.push(text(".dn-soon"), key("?"), told()); key("ArrowUp"); click(".dn-link"); out.push(told());
               write("leaving the harbour"); out.push(stamps(), all(".dn-said u"));"""
        )

        assert said == [
            "Hint after 1 more play",
            True,
            "",
            "It starts with “l” and has 7 letters.",
            ["2 of 3 words"],
            ["leaving"],
        ]

    def test_a_second_hint_shows_the_word_and_goes_on(self):
        said = _run(
            """key("ArrowUp"); key("ArrowUp"); key("?"); key("?"); out.push(told(), row(0));"""
        )

        assert said == ["Box 1 was “leaving”.", "The boat's _leaving_ [ ] ___"]

    def test_only_the_blank_words_count(self):
        said = _run(
            f"""write("{_ALL}"); pass(1300); write("on a lamp post"); pass(1300); write("on display shop window");
               press("See your tape"); out.push(text(".dn-slip h2"), text(".dn-slip p"));"""
        )

        assert said == [
            "11 of 11 words on your own",
            "Suggested button: Good, 100% of the words.",
        ]


class TestSkippingAndGivingUp:
    def test_a_skipped_line_comes_back_then_it_is_shown(self):
        said = _run(
            """key("ArrowDown"); out.push(line(), stamps()); key("ArrowDown"); key("ArrowDown");
               out.push(line(), text(".dn-foot .dn-button", 0)); key("ArrowDown"); out.push(stamps());"""
        )

        assert said[:3] == ["B", [], "A"]
        assert said[4] == ["0 of 3 words"]

    def test_next_tape_too_early_asks_first(self):
        said = _run(
            f"""write("{_ALL}"); press("Next tape"); out.push(text(".dn-sure p")); press("Keep writing");
               out.push(all(".dn-sure").length); press("Next tape");
               fire(document.querySelector(".dn-sure .dn-main"), "click"); out.push(text(".dn-slip h2"));"""
        )

        assert said == [
            "2 lines are still open. What is not written counts as missed.",
            0,
            "3 of 11 words on your own",
        ]

    def test_a_finished_line_is_only_heard_again(self):
        said = _run(
            f"""write("{_ALL}"); click(".dn-letter", 0); out.push(sound().currentTime, stamps(), all(".dn-blank.dn-here").length);"""
        )

        assert said == [1, ["Correct"], 0]


class TestTheWholeLine:
    _LINE = _DESK + 'window.omniaDictation = {check: "line"};'

    def test_is_checked_at_enter_and_the_wrong_words_are_corrected(self):
        said = _run(
            """write("leaving a harbor"); out.push(row(0)); key("Enter"); out.push(told(), row(0), box().value);
               type("the"); key("Enter"); out.push(stamps());""",
            before=self._LINE,
        )

        assert said[0] == "The boat's _leaving_ _a_ [ ]"
        assert said[1:4] == [
            "2 of 3 are right. Correct the rest.",
            "The boat's _leaving_ [ ] _harbour_",
            "a",
        ]
        assert said[4] == ["Correct"]

    def test_enter_before_the_line_is_full_costs_the_empty_boxes_no_try(self):
        said = _run(
            """type("leaving"); key("Enter"); out.push(told(), all(".dn-bad").length);
               type("the"); key("Enter"); type("harbour"); key("Enter"); out.push(stamps());""",
            before=self._LINE,
        )

        assert said == ["1 of 3 are right. Write the rest.", 0, ["Correct"]]

    def test_a_word_too_many_in_a_box_is_wrong_as_it_is_word_by_word(self):
        said = _run(
            """write("leaving the"); type("the harbour"); key("Enter"); out.push(told());""",
            before=self._LINE,
        )

        assert said == ["2 of 3 are right. Correct the rest."]

    def test_a_word_shown_leaves_what_stands_in_the_other_boxes(self):
        said = _run(
            f"""write("{_ALL}"); key("?"); key("?"); out.push(box().value);
               key("Enter"); out.push(stamps());""",
            before=_DESK + 'window.omniaDictation = {check: "line", hint: 0};',
        )

        assert said == ["leaving", ["2 of 3 words"]]

    @pytest.mark.parametrize("name", ["Tab", "Backspace"])
    def test_a_finished_line_has_no_box_to_leave(self, name):
        said = _run(
            f"""write("{_ALL}"); key("Enter"); out.push(key("{name}"), stamps(), line());""",
            before=self._LINE,
        )

        assert said == [True, ["Correct"], "A"]

    def test_backspace_in_an_empty_box_goes_back(self):
        assert _run(
            """write("leaving"); key("Backspace"); out.push(row(0), box().value);""",
            before=self._LINE,
        ) == ["The boat's [ ] ___ ___", "leaving"]


class TestEveryWord:
    def test_as_the_learner_set_it(self):
        said = _run(
            "out.push(row(0), text('#dn-task'));",
            before=_DESK + 'window.omniaDictation = {write: "every"};',
        )

        assert said[0] == "[ ] ___ ___ ___ ___"
        assert said[1].endswith("Write each one word for word.")

    def test_or_because_the_card_was_good_last_time(self):
        said = _run(
            "out.push(row(0), text('#dn-task'));",
            before=_DESK + 'window.omniaDictation = {write: "phrases", known: true};',
        )

        assert said == [
            "[ ] ___ ___ ___ ___",
            "You knew the phrases last time: now write every word.",
        ]


class TestTheSettings:
    def test_what_a_blank_shows(self):
        widths = """out.push(document.querySelectorAll(".dn-blank").slice(0, 3).map(function (b) { return b.style["--dn-b"] || b.style.getPropertyValue("--dn-b"); }));"""
        by_length = _run(widths)[0]
        same = _run(widths, before=_DESK + 'window.omniaDictation = {blanks: "same"};')

        assert len(set(by_length)) > 1 and len(set(same[0])) == 1

    def test_the_first_letter(self):
        assert _run(
            "out.push(all('.dn-ghost').slice(0, 3));",
            before=_DESK + 'window.omniaDictation = {blanks: "first"};',
        ) == [["t", "h", "o"]]

    def test_no_phrase_marked_no_vietnamese_no_next_line(self):
        said = _run(
            f"""write("{_ALL}"); out.push(all(".dn-said mark").length, all(".dn-vi").length); pass(5000); out.push(line());""",
            before=_DESK
            + 'window.omniaDictation = {key: false, vi: "none", next: false};',
        )

        assert said == [0, 0, "A"]

    def test_the_line_that_fits_the_picture_may_be_asked(self):
        said = _run(
            f"""write("{_ALL}"); pass(1300); write("on a lamp post"); pass(1300); write("on display shop window");
               out.push(text(".dn-under h2")); fire(document.body, "keydown", {{key: "a", preventDefault: function () {{}}}});
               out.push(text(".dn-slip p"));""",
            before='window.omniaDictation = {fit: "ask"};',
        )

        assert said[0] == "Which line fits the picture?"
        assert said[1].endswith("The picture: you chose A, it is B.")

    def test_always_day(self):
        assert _run(
            "out.push(document.getElementById('dn').classList.contains('dn-day'));",
            before='window.omniaDictation = {look: "day"};',
        ) == [True]


class TestTheBack:
    _WRITTEN = f'write("{_ALL}"); pass(1300); write("on a lamp post"); pass(1300); key("ArrowUp"); key("?"); key("?"); write("display shop window");'

    def test_the_card_turns_and_shows_how_it_went(self):
        said = run_page(
            _PAGE,
            _DESK,
            _side(),
            self._WRITTEN + 'key("Enter"); out.push(sent[sent.length - 1][0]);',
            _side(back=True),
            """out.push(text(".dn-slip h2"), text(".dn-slip p"), all(".dn-chip"), all(".dn-fits").length, stamps());
               press("Next tape"); out.push(sent[sent.length - 1][0]);""",
        )

        assert said == [
            "ans",
            "10 of 11 words on your own",
            "Suggested button: Good, 91% of the words.",
            ["on"],
            1,
            ["Correct", "Correct", "3 of 4 words"],
            "ease3",
        ]

    def test_another_note_starts_afresh(self):
        said = run_page(
            _PAGE,
            _DESK,
            _side(),
            self._WRITTEN,
            _side(ID="tape-2"),
            "out.push(row(0));",
        )

        assert said == ["The boat's [ ] ___ ___"]

    def test_a_line_edited_between_the_sides_starts_afresh(self):
        longer = _FIELDS["Lines"].replace("The boat's", "The big boat's")
        said = run_page(
            _PAGE,
            _DESK,
            _side(),
            self._WRITTEN,
            _side(back=True, Lines=longer),
            "out.push(row(0), all('.dn-slip').length);",
        )

        assert said[0].startswith("The big boat's")
        assert said[1] == 1

    def test_a_word_to_hear_again_plays_its_line(self):
        said = run_page(
            _PAGE,
            _DESK,
            _side(),
            self._WRITTEN,
            _side(back=True),
            'click(".dn-chip"); out.push(sound().currentTime);',
        )

        assert said == [9]


class TestOnAPhone:
    def test_the_result_stands_on_the_front_and_nothing_waits_for_omnia(self):
        said = _run(
            """for (var i = 0; i < 9; i++) { key("ArrowDown"); pass(1300); } press("See your tape");
               out.push(text(".dn-slip p"), text(".dn-turn"), document.querySelectorAll(".dn-switch").map(function (b) { return b.classList.contains("dn-hide"); }));"""
        )

        assert said == [
            "Suggested button: Again, 0% of the words.",
            "Turn the card over to grade it.",
            [True, False],
        ]

    def test_auto_counts_by_itself_and_waits_while_one_writes(self):
        said = _run(
            """click(".dn-switch", 1); heard(); pass(20000); out.push(text(".dn-left")); type("lea"); pass(9000); out.push(stamps());
               type("leav"); pass(9000); out.push(stamps()); pass(45000); out.push(stamps());"""
        )

        assert said[0] == "10 s"
        assert said[1:] == [[], [], ["0 of 3 words"]]


class TestWithOmnia:
    def test_it_is_told_each_line_with_the_words_it_asks(self):
        (ideas,) = _run('out.push(last("begin").ideas);', before=_omnia())

        assert ideas[0] == {
            "label": "A",
            "answer": "The boat's leaving the harbour",
            "words": True,
            "loose": True,
            "of": 3,
            "context": "The boat's ___ ___ ___",
        }
        assert [idea["of"] for idea in ideas] == [3, 4, 4]

    def test_a_line_written_says_how_many_words_were_ones_own(self):
        said = _run(
            """pass(900); heard(); write("livin living leaving the harbour"); out.push(last("answer").got, last("answer").right, last("answer").text, ops());""",
            before=_omnia(),
        )

        assert said[:3] == [2, False, "The boat's leaving the harbour"]
        assert said[3][-2:] == ["answer", "shown"]

    def test_the_timer_waits_while_one_writes_and_ten_seconds_more(self):
        said = _run(
            """pass(900); heard(); sent = []; type("l"); out.push(ops()); pass(9000); type("le"); pass(9000); out.push(ops());
               pass(2000); out.push(ops(), last("ask").typed);""",
            before=_omnia(auto=True),
        )

        assert said == [["away"], ["away"], ["away", "ask"], True]

    def test_with_auto_omnia_goes_on_and_not_the_page(self):
        said = _run(
            f"""write("{_ALL}"); pass(5000); out.push(line()); tell({{type: "next", index: 0}}); out.push(line());
               tell({{type: "expire", index: 1}}); out.push(stamps(), last("answer").expired);""",
            before=_omnia(auto=True),
        )

        assert said == ["A", "B", ["Correct", "0 of 4 words"], True]

    def test_a_line_said_is_written_in_and_counted(self):
        said = _run(
            """pass(900); heard(); tell({type: "listening", index: 0}); out.push(told());
               tell({type: "mark", index: 0, heard: "the boat is leaving the harbor", right: true});
               out.push(stamps(), last("count"));
               tell({type: "next", index: 0}); tell({type: "mark", index: 1, heard: "two men are on a post", right: false});
               out.push(stamps()[1], last("count"), all(".dn-said u"));""",
            before=_omnia(voice=True),
        )

        assert said[0] == "Listening. Say the line."
        assert said[1] == ["Correct"] and said[2] == {
            "card_id": 77,
            "index": 0,
            "got": 3,
        }
        assert said[3] == "3 of 4 words" and said[4]["got"] == 3
        assert said[5] == ["lamp"]

    def test_the_last_line_turns_the_card_and_the_back_says_the_grade(self):
        said = run_page(
            _PAGE,
            _omnia(),
            _side(),
            'press("Next tape"); fire(document.querySelector(".dn-sure .dn-main"), "click"); out.push(sent.slice(-2).map(function (s) { return s[0]; }));',
            _side(back=True),
            'out.push(text(".dn-slip p"), all(".dn-switch").length);',
        )

        assert said[0] == ["finish", "ans"]
        assert said[1] == "This card is graded Hard, 0% of the words."
        assert said[2] == 0

    def test_something_read_over_the_card_holds_the_tape(self):
        said = _run(
            """pass(900); click(".dn-pill"); out.push(sound().paused, last("reading").on, all(".dn-guide").length);
               fire(document.body, "keydown", {key: "Escape", preventDefault: function () {}}); out.push(sound().paused, all(".dn-guide").length);""",
            before=_omnia(),
        )

        assert said == [True, True, 1, False, 0]

    def test_a_card_drawn_again_in_the_same_showing_keeps_what_was_said(self):
        replies = _omnia().replace(
            "marks: []",
            'marks: [{index: 0, heard: "the boat is leaving the harbour"}]',
        )

        assert _run("out.push(stamps());", before=replies) == [["Correct"]]


class TestTheCardAsAWhole:
    @pytest.mark.parametrize("check", ["word", "line"])
    def test_no_order_of_keys_and_buttons_breaks_it(self, check):
        """Whatever is pressed when: 40 showings of 60 steps, always the same ones."""
        steps = """var seed = 7, WORDS = ["leaving", "the ", "harbour", "lamp", "x", "on ", "a ", "", "\u1edf "];
            var KEYS = ["Enter", "Enter", "Tab", "Backspace", "ArrowUp", "ArrowDown", "ArrowLeft", "?", "Escape", "b"];
            function any(from) { seed = (seed * 48271) % 2147483647; return from[seed % from.length]; }
            function walk() {
              for (var i = 0; i < 60; i++) {
                var how = any([0, 0, 1, 1, 2, 3, 4]);
                if (how === 0) type(any(WORDS));
                else if (how === 1) key(any(KEYS));
                else if (how === 2) fire(any(document.querySelectorAll("button")), "click");
                else if (how === 3) heard();
                else pass(any([10, 1300, 11000]));
              }
              out.push(all(".dn-line").length);
            }"""
        showings = [
            chunk for n in range(40) for chunk in (_side(ID=f"tape-{n}"), "walk();")
        ]

        said = run_page(
            _PAGE + steps,
            _DESK + f'window.omniaDictation = {{check: "{check}", hint: 0}};',
            *showings,
        )

        assert said == [3] * 40

    def test_everything_on_it_is_in_english(self):
        assert "TEXT[" not in _CARD["front"] and "tiếng" not in _CARD["front"]

    def test_it_loads_nothing_from_the_network(self):
        both = _CARD["front"] + _CARD["back"] + _NOTE_TYPE["css"]

        assert "http://" not in both and "https://" not in both

    def test_a_card_left_behind_says_nothing_more(self):
        said = run_page(
            _PAGE,
            _DESK,
            _side(),
            "pass(900);",
            _side(ID="tape-2"),
            'heard(); out.push(all(".dn-line").length, line());',
        )

        assert said == [3, "A"]
