"""The Movie Listening card, run in node on the fake page: its lines, its film, its five modes.

The film is a fake element whose time the test sets. Without :func:`omnia` there is no ``pycmd``:
the page runs by itself, as on a phone.
"""

from __future__ import annotations

import json
import re

import pytest

from omnia.plugins.samples.library.catalog.document import (
    DOCUMENT_FILE,
    SampleDocument,
)
from omnia.plugins.samples.sample.movie_listening.add_film.making.notes import (
    FIELDS,
    FilmNotes,
)
from omnia.plugins.samples.sample.movie_listening.scene.fields import (
    FilmLine,
    NoteLines,
)
from tests.plugins.samples.library.ielts_page import LESSON_PAGE, SHIPPED, run_page
from tests.plugins.samples.library.learning_quiz_page import CardTemplate, PageScript

_NOTE_TYPE = SampleDocument.read(SHIPPED / "movie-listening" / DOCUMENT_FILE).note_type
_CARD = _NOTE_TYPE["templates"][0]

#: Written by the code that writes a film's notes, so the two always agree.
_LINES = NoteLines.of_scene(
    [
        FilmLine(
            1, 3, "When is lunch served?", "Mấy giờ dọn bữa trưa?", (1, 1.5, 2, 2.4)
        ),
        FilmLine(
            4, 6, "The boat leaves at noon on Sundays.", "Thuyền đi vào trưa Chủ nhật."
        ),
        FilmLine(7, 8, "I'm 20 & <b>free</b>."),
    ],
    0,
    {1: "listen again"},
)
_FIELDS = {
    "ID": "film-00001",
    "Film": "Film",
    "Scene": "1 / 2",
    "Starts at": "0:01",
    "Clip": FilmNotes.clip_html("a.webm"),
    "Lines": _LINES.lines_field,
    "Words": _LINES.words_field,
    "Check": _LINES.check_field,
    "Source": "Subtitle",
    "Notes": "",
}

_PAGE = LESSON_PAGE + r"""
Node.prototype.value = "";
Node.prototype.play = function () { this.paused = false; this.ended = false; fire(this, "play"); };
Node.prototype.pause = function () { if (this.paused === false) { this.paused = true; fire(this, "pause"); } };
clock = 100000;
function film() { return document.querySelector("video, audio"); }
/* The film plays on to second t. */
function at(t) { film().currentTime = t; fire(film(), "timeupdate"); }
function mode(name) { pass(500); click('[data-mode="' + name + '"]'); }
/* To line n: by its row, or by its piece of the strip where it has the panel. */
function line(n) {
  var row = document.querySelectorAll(".mv-line")[n];
  click(row.classList.contains("mv-panel") ? ".mv-cut" : ".mv-line", n);
}
/* The current line's start, and what it came to: "00:04 \u2713". */
function lit() {
  var cuts = document.querySelectorAll(".mv-cut"), here = document.querySelector(".mv-cut.mv-here");
  var start = document.getElementById("mv-d-lines").innerHTML.split("<br>")[cuts.indexOf(here)].split(".")[0];
  return (start.length < 5 ? "0" : "") + start + (here.classList.contains("mv-ok") ? " \u2713" : here.classList.contains("mv-no") ? " \u2717" : "");
}
function advised() {
  var button = document.querySelector(".mv-advice b");
  return button ? "Suggested button: " + button.textContent : null;
}
/* The rows of the result that were worked on. */
function results() {
  return document.querySelectorAll(".mv-result").filter(function (n) { return !n.classList.contains("mv-none"); })
    .map(function (n) { return n.querySelector(".mv-name").textContent + " " + n.querySelector(".mv-told").textContent; });
}
/* A key on the page, or in the answer box when it is there and ``box``; whether the card took it. */
function key(name, box, more) {
  var taken = false, target = box ? document.querySelector(".mv-field") : document.body;
  fire(target, "keydown", Object.assign({key: name, preventDefault: function () { taken = true; }}, more));
  return taken;
}
function type(words) {
  var box = document.querySelector(".mv-field");
  box.value = words;
  fire(box, "input");
}
function enter(words) {
  if (words !== undefined) type(words);
  pass(500);
  key("Enter", !!document.querySelector(".mv-field"));
}
/* Words in the boxes of the missing words, then Check. */
function fill() {
  var words = arguments;
  document.querySelectorAll(".mv-field").forEach(function (box, k) { box.value = words[k] || words[0]; fire(box, "input"); });
  pass(500);
  click(".mv-go");
}
/* The current line plays to its end. */
function heard() { at(film().currentTime + 90); }
function told(op) { return sent.filter(function (s) { return s[0] === op; }).map(function (s) { return s[1]; }); }
function last(op) { var all = told(op); return all[all.length - 1]; }
"""
#: Omnia's reply to ``begin`` and ``ask`` with the two switches as given.
_BOTH = """omnia({
  begin: function () { return {ok: true, voice: VOICE, auto: AUTO, marks: []}; },
  ask: function () { return {ok: true, by: VOICE ? "voice" : AUTO ? "timer" : ""}; },
  switch: function (d) { return {ok: true, voice: d.what === "voice" && d.on, auto: d.what === "auto" && d.on}; },
});"""


def _omnia(voice=False, auto=False):
    return _BOTH.replace("VOICE", str(voice).lower()).replace("AUTO", str(auto).lower())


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
    def test_the_note_type_holds_what_a_film_writes(self):
        assert set(FIELDS) <= set(_NOTE_TYPE["fields"])

    def test_the_scene_and_the_film_are_on_top(self):
        assert _run('out.push(text("#mv-scene"), text("#mv-film"));') == [
            "Scene 1 of 2",
            "Film",
        ]

    def test_a_named_scene_says_where_we_are_and_what_to_do(self):
        assert _run(
            'mode("dict"); out.push(text("#mv-scene"), text("#mv-film"), text("#mv-about"), text("#mv-task"));',
            Scene="1 / 2 | On the bridge | Two friends say goodbye.",
        ) == [
            "On the bridge",
            "Film, scene 1 of 2",
            "Two friends say goodbye.",
            "Write each line you hear.",
        ]

    def test_each_line_is_drawn_with_its_time_and_its_vietnamese(self):
        times, english, vietnamese = _run(
            'mode("subs"); out.push(all(".mv-time"), all(".mv-en"), all(".mv-vi"));'
        )

        assert times == ["00:01", "00:04", "00:07"]
        assert english[0] == "When is lunch served?"
        # Film text is text: a tag in it is shown, not run.
        assert english[2] == "I'm 20 & <b>free</b>."
        assert vietnamese == ["Mấy giờ dọn bữa trưa?", "Thuyền đi vào trưa Chủ nhật."]

    def test_a_row_the_learner_broke_is_shown_and_the_others_still_work(self):
        bad, count = _run(
            'out.push(text(".mv-badline"), all(".mv-line").length);',
            Lines=_FIELDS["Lines"] + "<div>0:09 no bars</div>",
        )

        assert "0:09 no bars" in bad and count == 3

    def test_what_the_sound_check_found_is_on_its_line(self):
        assert _run('mode("subs"); out.push(all(".mv-check"));')[0] == [
            "⚠ Check this line: listen again"
        ]

    def test_an_empty_note_says_how_a_line_is_written(self):
        said = _run('mode("dict"); out.push(text(".mv-badline"));', Lines="")[0]

        assert "English | Vietnamese" in said

    @pytest.mark.parametrize("rows", ["", "<div>0:09 no bars</div>"])
    @pytest.mark.parametrize(
        "name", ["listen", "subs", "shadow", "dict", "fill", "quiz", "chat"]
    )
    def test_with_no_readable_line_every_button_still_works(self, name, rows):
        # Repeat and the Quiz each took the first line for granted.
        said, broken = _run(
            f'mode("{name}"); out.push(text("#mv-list")); var broken = [];'
            """document.querySelectorAll("button").forEach(function (b) {
                 try { fire(b, "click"); pass(3000); } catch (e) { broken.push(b.className + ": " + e.message); }
               });
               key("r"); key("ArrowRight"); window.omniaReplay(); out.push(broken);""",
            Lines=rows,
            Words="",
            Check="",
            Quiz=TestTheQuiz._QUIZ,
        )

        assert broken == [] and "This note has no readable lines" in said


class TestAPodcast:
    _CLIP = FilmNotes.clip_html("a.mp3", talk=True)

    def test_a_wave_stands_for_the_picture_and_fills_as_it_plays(self):
        before, half, on = _run(
            """var over = document.querySelector(".mv-heard");
            out.push(over.style.clipPath || "");
            film().duration = 8; film().currentTime = 4; fire(film(), "timeupdate");
            out.push(over.style.clipPath);
            film().paused = true; fire(document.querySelector(".mv-wave"), "click");
            out.push(film().paused);""",
            Clip=self._CLIP,
        )

        assert "50" not in before and half == "inset(0 50% 0 0)" and on is False

    def test_it_has_parts_and_nothing_to_watch(self):
        scene, task = _run(
            'mode("subs"); out.push(text("#mv-scene"), text("#mv-task"));',
            Clip=self._CLIP,
        )

        assert (scene, task) == ("Part 1 of 2", "Listen and read along.")

    def test_a_films_sound_alone_is_still_a_film(self):
        scene, waves = _run(
            'out.push(text("#mv-scene"), all(".mv-wave").length);',
            Clip=FilmNotes.clip_html("a.mp3"),
        )

        assert (scene, waves) == ("Scene 1 of 2", 0)


class TestOpening:
    _MODE = "out.push(text('.mv-mode[aria-pressed=\"true\"]'));"

    def test_the_modes_in_their_order_and_a_new_scene_is_listened_to_first(self):
        modes, picked, playing = _run(
            'out.push(all(".mv-mode"));'
            + self._MODE
            + "pass(2000); out.push(film().paused === false);"
        )

        assert modes == [
            "Listen first",
            "Subtitles",
            "Shadowing",
            "Dictation",
            "Fill in",
            "Quiz",
            "Chat",
        ]
        assert (picked, playing) == ("Listen first", True)

    def test_the_film_waits_a_moment_so_the_situation_can_be_read(self):
        assert (
            _run("""var started = function () { return film().paused === false; };
               pass(1900); out.push(started()); pass(100); out.push(started());""")
            == [
                False,
                True,
            ]
        )

    def test_play_pressed_in_that_moment_starts_it_once(self):
        assert (
            _run("""click(".mv-ctl", 1); out.push(film().paused); at(1.5); pass(3000);
               out.push(film().currentTime);""") == [False, 1.5]
        )

    def test_something_opened_over_it_in_that_moment_holds_it(self):
        assert (
            _run(
                """tell({type: "pause", on: true}); pass(5000); out.push(film().paused === false);
               tell({type: "pause", on: false}); out.push(film().paused === false);""",
                before=_omnia(),
            )
            == [False, True]
        )

    def test_a_scene_met_before_opens_on_the_mode_used_last(self):
        (picked,) = run_page(_PAGE, _side(), 'mode("dict");', _side(), self._MODE)

        assert picked == "Dictation"

    def test_another_new_scene_is_still_listened_to_first(self):
        (picked,) = run_page(
            _PAGE, _side(), 'mode("dict");', _side(ID="film-00002"), self._MODE
        )

        assert picked == "Listen first"

    def test_everything_on_it_is_in_english(self):
        assert "TEXT[" not in _CARD["front"] and "tiếng" not in _CARD["front"]


class TestFollowingTheFilm:
    def test_the_line_and_the_word_being_said_are_marked(self):
        shown = _run("""mode("subs"); [1.1, 2.1, 3.5, 5.9].forEach(function (t) {
                 at(t);
                 out.push([lit(), all(".mv-now")]);
               });""")

        assert shown == [
            ["00:01", ["When"]],
            ["00:01", ["lunch"]],
            ["00:01", []],
            ["00:04", ["Sundays."]],
        ]

    def test_the_current_line_is_kept_in_the_middle(self):
        (top,) = _run("""mode("subs"); pass(3000);
               var list = document.getElementById("mv-list"), row = document.querySelectorAll(".mv-line")[1];
               list.clientHeight = 200; row.offsetTop = 500; row._height = 40;
               at(4.5); out.push(list.scrollTop);""")

        assert top == 420

    def test_a_line_nobody_timed_is_marked_as_a_guess(self):
        (guesses,) = _run(
            'out.push(document.querySelectorAll(".mv-line").map(function (n) {'
            ' return n.classList.contains("mv-guess"); }));'
        )

        assert guesses == [False, True, True]

    def test_a_line_whose_words_were_edited_falls_back_to_a_guess(self):
        edited = _FIELDS["Lines"].replace("When is lunch", "When is the lunch")

        (guess,) = _run(
            'out.push(document.querySelectorAll(".mv-guess").length);', Lines=edited
        )

        assert guess == 3

    def test_a_line_is_gone_to_by_a_click_the_buttons_and_the_arrows(self):
        assert (
            _run("""mode("subs");
               line(1); out.push(film().currentTime, film().paused);
               click(".mv-ctl", 2); out.push(film().currentTime, text(".mv-count"));
               click(".mv-ctl", 0); out.push(film().currentTime);
               key("ArrowDown"); out.push(film().currentTime);
               key("ArrowLeft"); out.push(film().currentTime);
               at(6.5); out.push(film().paused);""")
            == [
                *(4, False),
                *(7, "Line 3 of 3"),
                *(4, 7, 4),
                False,
            ]
        )

    def test_the_vietnamese_can_be_put_away(self):
        shown, hidden = _run(
            'mode("subs"); out.push(all(".mv-vi").length); click(".mv-viet");'
            ' out.push(all(".mv-vi").length);'
        )

        assert (shown, hidden) == (2, 0)

    def test_ankis_replay_plays_the_line_again(self):
        (time,) = _run(
            'mode("subs"); at(5); window.omniaReplay(); out.push(film().currentTime);'
        )

        assert time == 4

    def test_r_held_down_repeats_the_line_until_it_is_let_go(self):
        assert _run("""document.hasFocus = function () { return true; };
               mode("subs"); at(5); key("r"); at(6.3); out.push(film().currentTime);
               key("r", false, {repeat: true}); at(6.3); out.push(film().currentTime);
               fire(document.body, "keyup", {key: "r"}); at(6.3);
               out.push(film().currentTime);""") == [4, 4, 6.3]

    def test_a_sound_only_clip_works_the_same(self):
        sound, time = _run(
            """mode("subs"); line(1);
               out.push(document.getElementById("mv").classList.contains("mv-sound"), film().currentTime);""",
            Clip='<audio src="a.mp3" preload="metadata"></audio>',
        )

        assert sound and time == 4


class TestListenFirst:
    def test_a_click_shows_one_line_and_goes_there(self):
        before, after, time = _run("""out.push(all(".mv-en")[1]); line(1);
               out.push(all(".mv-en"), film().currentTime);""")

        assert before is None
        assert len(after) == 1 and "boat" in after[0]
        assert time == 4

    def test_nothing_is_asked_and_enter_is_ankis(self):
        asked, taken = _run('heard(); out.push(all(".mv-field").length, key("Enter"));')

        assert asked == 0 and taken is False


class TestDictation:
    def _write(self, typed, line=0):
        return _run(f"""mode("dict"); line({line}); heard(); enter({json.dumps(typed)});
                out.push(document.querySelectorAll(".mv-line")[{line}]
                  .querySelectorAll(".mv-right").map(function (n) {{ return n.textContent; }}),
                  text(".mv-say"), text(".mv-given"));""")

    def test_the_lines_are_hidden_and_the_box_is_in_the_current_one(self):
        lines, boxes, vietnamese = _run(
            """mode("dict"); line(1); out.push(all(".mv-line"),
                 document.querySelectorAll(".mv-on .mv-field").length, all(".mv-vi"));"""
        )

        assert not any("When" in shown or "boat" in shown for shown in lines)
        assert boxes == 1 and vietnamese == []

    def test_the_film_stops_for_the_answer_at_the_end_of_the_line(self):
        assert _run(
            'mode("dict"); at(3); out.push(film().paused); at(3.2);'
            " out.push(film().paused);"
        ) == [False, True]

    def test_missed_words_are_told_from_right_ones(self):
        right, said, given = self._write("when is served")

        assert right == ["When", "is", "served?"]
        assert said == "✗ 3 of 4 words" and given == "You wrote: when is served"

    @pytest.mark.parametrize("typed", ["i am twenty & <b>free</b>", "I'm 20 b free b"])
    def test_a_short_form_and_a_number_count_either_way(self, typed):
        right, _said, _given = self._write(typed, line=2)

        assert right[:2] == ["I'm", "20"]

    def test_the_vietnamese_comes_with_the_answer(self):
        assert _run(
            'mode("dict"); enter("when is lunch served");' ' out.push(all(".mv-vi"));'
        ) == [["Mấy giờ dọn bữa trưa?"]]

    def test_an_answered_line_is_locked_and_can_be_heard_again(self):
        boxes, time, said = _run(
            """mode("dict"); enter("when is lunch"); enter(); line(0);
               out.push(document.querySelectorAll(".mv-on .mv-field").length, film().currentTime);
               heard(); out.push(text(".mv-say"));"""
        )

        assert (boxes, time, said) == (0, 1, "✗ 3 of 4 words")

    def test_enter_checks_then_goes_on_to_the_next_line(self):
        first, second = _run(
            """mode("dict"); enter("when is lunch served"); out.push(lit());
               enter(); out.push(lit());"""
        )

        assert (first, second) == ("00:01 ✓", "00:04")

    def test_an_empty_box_asks_once_more_before_it_is_missed(self):
        button, said = _run("""mode("dict"); enter(); out.push(text(".mv-go")); enter();
               out.push(text(".mv-given"));""")

        assert (button, said) == ("Skip", "No answer")

    def test_what_is_typed_stays_when_the_line_is_heard_again(self):
        assert _run(
            'mode("dict"); type("when"); line(0);'
            ' out.push(document.querySelector(".mv-field").value);'
        ) == ["when"]

    def test_from_the_box_up_and_down_change_the_line_and_letters_do_not(self):
        assert (
            _run(
                """mode("dict"); type("we"); out.push(key("r", true), key("ArrowLeft", true));
               key("ArrowDown", true); out.push(lit());"""
            )
            == [False, False, "00:04"]
        )

    def test_the_lines_left_out_come_after_the_last_one(self):
        (after,) = _run(
            """mode("dict"); line(2); enter("no"); enter(); out.push(lit());"""
        )

        assert after == "00:01"


class TestFillIn:
    _GAPS = 'mode("fill"); out.push(all(".mv-en"));'

    def test_the_same_word_is_missing_each_time(self):
        assert _run(self._GAPS) == _run(self._GAPS)

    def test_the_box_is_in_the_current_line_and_the_others_are_hidden(self):
        gaps, boxes = _run(
            'mode("fill"); out.push(all(".mv-slot").length, all(".mv-bars").length);'
        )

        assert (gaps, boxes) == (1, 2)

    def test_a_right_word_and_a_wrong_one(self):
        first, wrong, second = _run("""mode("fill"); enter("nonsense");
               out.push(text(".mv-wrong"), text(".mv-given")); enter();
               out.push(all(".mv-vi"));""")

        assert first and wrong == "You wrote: nonsense"
        assert second == [
            "Mấy giờ dọn bữa trưa?"
        ]  # not the next line's before its answer

    def test_a_line_too_short_to_miss_a_word_plays_through(self):
        lit, asked = _run(
            """mode("fill"); enter("x"); enter(); out.push(lit()); heard();
               out.push(lit());""",
            Lines="0:01.0 - 0:02.0 | Look over there | <br>0:03.0 - 0:04.0 | I do | "
            "<br>0:05.0 - 0:06.0 | Whatever happens |",
        )

        assert (lit, asked) == ("00:03", "00:05")

    def test_the_rest_of_the_scene_plays_before_the_card_turns(self):
        before, playing, after = _run(
            """function turned() { return ops().indexOf("ans") >= 0; }
               mode("fill"); enter("x"); enter(); out.push(turned(), film().currentTime);
               heard(); out.push(turned());""",
            before=_omnia(),
            Lines="0:01.0 - 0:02.0 | Look over there | <br>0:03.0 - 0:04.0 | I do |",
        )

        assert (before, playing, after) == (False, 3, True)


class TestSeveralMissingWords:
    """A longer line misses two or three words: each has its box, and counts for itself."""

    _LONG = (
        "0:01.0 - 0:06.0 | Theo, the boat takes two bags, and you've already filled three. | "
        "Theo ơi<br>0:07.0 - 0:08.0 | Come home soon | "
    )

    def _run(self, *chunks, **more):
        return _run('mode("fill");', *chunks, Lines=self._LONG, Words="", **more)

    def test_the_longer_the_line_the_more_it_misses_and_never_two_together(self):
        boxes, places = self._run(
            """out.push(all(".mv-field").length);
               out.push(document.querySelector(".mv-gaps").children.filter(function (n) { return n.tagName === "SPAN"; })
                 .map(function (n) { return n.classList.contains("mv-slot") ? "_" : "w"; }).join(""));"""
        )

        assert boxes == 3
        assert len(places) == 11 and "__" not in places

    def test_enter_goes_to_the_next_empty_box_then_checks(self):
        focused, answered, given = self._run(
            """function box(k) { return document.querySelectorAll(".mv-field")[k]; }
               function into(k, word) { box(k).value = word; fire(box(k), "input"); pass(500);
                 fire(box(k), "keydown", {key: "Enter", preventDefault: function () {}}); }
               into(0, "x"); out.push(document.activeElement === box(1), all(".mv-given").length);
               into(1, "y"); into(2, "z"); out.push(all(".mv-given"));"""
        )

        assert (focused, answered) == (True, 0)
        assert given == ["You wrote: x, y, z"]

    def test_each_missing_word_counts_for_itself(self):
        said, words = self._run(
            """var there = document.querySelectorAll(".mv-panel .mv-w").map(function (n) { return n.textContent; });
               var line = "Theo, the boat takes two bags, and you've already filled three.".split(" ");
               var first = line.filter(function (w) { return there.indexOf(w) < 0; })[0].replace(/[.,]/g, "");
               fill(first, "nonsense", "nonsense");
               out.push(text(".mv-say"), document.querySelectorAll(".mv-right, .mv-wrong").length);"""
        )

        assert (said, words) == ("✗ 1 of 3 words", 3)

    def test_omnia_hears_the_missing_words_together(self):
        asked, right = self._run(
            """var idea = last("begin").ideas[0]; out.push([idea.answer.split(" ").length, idea.context.split("___").length - 1]);
               heard(); tell({type: "mark", index: 0, right: true, heard: idea.answer, percent: 100});
               out.push(all(".mv-panel .mv-right").length);""",
            before=_omnia(voice=True),
        )

        assert asked == [3, 3] and right == 3

    def test_one_a_line_is_the_learners_to_choose(self):
        (boxes,) = self._run(
            'out.push(all(".mv-field").length);',
            before='window.omniaMovie = {player: {gaps: "one"}};',
        )

        assert boxes == 1


class TestThePanel:
    """The line at work: its tools, the count of its words, the eye."""

    def test_the_words_written_are_counted(self):
        assert _run(
            'mode("dict"); out.push(text(".mv-words")); type("when is  lunch,"); out.push(text(".mv-words"));'
        ) == ["0 / 4 words", "3 / 4 words"]

    def test_the_eye_shows_the_line_and_it_counts_as_missed(self):
        said, given, told, locked = _run(
            """mode("dict"); type("when is lunch served"); click(".mv-acts .mv-tool");
               out.push(text(".mv-say"), text(".mv-given"), last("answer").right, all(".mv-field").length);""",
            before=_omnia(),
        )

        assert (said, given) == ("✗ Shown: counts as missed", "You asked to see it")
        assert (told, locked) == (False, 0)

    def test_next_leaves_a_line_for_later(self):
        assert (
            _run(
                """mode("dict"); click(".mv-link"); out.push(lit()); enter("x"); enter(); enter("x"); enter();
               out.push(lit(), all(".mv-link").length);"""
            )
            == ["00:04", "00:01", 0]
        )

    def test_the_lines_that_wait_say_nothing(self):
        (shown,) = _run(
            'mode("dict"); out.push(all(".mv-line").slice(1).map(function (t) { return t.replace(/[0-9:]/g, ""); }));'
        )

        assert shown == ["", ""]


class TestTheStrip:
    def test_a_piece_for_each_line_where_it_is_in_the_scene(self):
        lefts, widths = _run("""film().duration = 10; fire(film(), "loadedmetadata");
               var cuts = document.querySelectorAll(".mv-cut");
               out.push(cuts.map(function (c) { return parseFloat(c.style.left); }),
                 cuts.map(function (c) { return parseFloat(c.style.width); }));""")

        assert lefts == [10, 40, 70] and widths == [20, 20, 10]

    def test_it_goes_to_a_line_and_shows_what_each_came_to(self):
        time, marks = _run(
            """mode("dict"); enter("when is lunch served"); click(".mv-cut", 1);
               out.push(film().currentTime); enter("x");
               out.push(document.querySelectorAll(".mv-cut").map(function (c) {
                 return c.classList.contains("mv-ok") ? "ok" : c.classList.contains("mv-no") ? "no" : ""; }));"""
        )

        assert time == 4 and marks == ["ok", "no", ""]


class TestSpeedAndRepeat:
    def test_the_speed_is_the_cards_and_each_card_opens_as_it_is_set(self):
        rates = run_page(
            _PAGE,
            "window.omniaMovie = {player: {speed: 0.75}};",
            _side(),
            """pass(2000); out.push(film().playbackRate, text(".mv-rate"));
               click(".mv-rate"); out.push(all(".mv-menu button"));
               click(".mv-menu button", 4); out.push(film().playbackRate, text(".mv-rate"), all(".mv-menu").length);""",
            _side(ID="film-00002"),
            'out.push(text(".mv-rate"));',
        )

        assert rates[:2] == [0.75, "0.75×"]
        assert rates[2] == ["0.5×", "0.75×", "0.9×", "1×", "1.25×"]
        assert rates[3:] == [1.25, "1.25×", 0, "0.75×"]

    def test_repeat_plays_the_line_so_many_times_then_asks(self):
        times, asked = _run(
            """mode("dict"); click(".mv-loop"); var played = 1;
               for (var n = 0; n < 9 && !told("ask").length; n++) {
                 at(3.2); pass(450); if (film().paused === false && film().currentTime === 1) played++;
               }
               out.push(played, told("ask").length);""",
            before=_omnia(),
        )

        assert (times, asked) == (3, 1)

    def test_pressed_again_it_stops_after_this_time(self):
        pressed, let_go, paused = _run(
            """function on() { return document.querySelector(".mv-loop").getAttribute("aria-pressed"); }
               mode("subs"); click(".mv-loop"); out.push(on()); click(".mv-loop"); out.push(on());
               at(3.2); pass(900); out.push(film().paused);"""
        )

        assert (pressed, let_go, paused) == ("true", "false", True)


class TestHowToStudy:
    def test_it_opens_over_the_card_and_everything_waits(self):
        title, paused, asked, playing, closed = _run(
            """mode("subs"); click(".mv-i"); out.push(text(".mv-sheet h2"), film().paused, last("reading").on);
               key("Escape"); out.push(film().paused === false, all(".mv-sheet").length);""",
            before=_omnia(),
        )

        assert title == "How to study: Subtitles"
        assert paused and asked and playing and closed == 0

    def test_without_omnia_the_count_waits_too(self):
        assert (
            _run(
                """mode("dict"); click(".mv-switch", 1); heard(); pass(3000); click(".mv-i"); pass(9000);
               out.push(text(".mv-left")); key("Escape"); pass(1000); out.push(text(".mv-left"));"""
            )
            == ["12 s", "11 s"]
        )

    @pytest.mark.parametrize("name", ["listen", "subs", "shadow", "dict", "fill"])
    def test_every_mode_says_how(self, name):
        (parts,) = _run(
            f'mode("{name}"); click(".mv-i"); out.push(all(".mv-sheet h3").length);'
        )

        assert parts == 4


class TestAWordLookedUp:
    """Subtitles: a click on a word, or a drag over several."""

    _LOOK = """
    function word(i, n) { return document.querySelectorAll(".mv-line")[i].querySelectorAll(".mv-w")[n]; }
    function look(i, n) { fire(word(i, n), "click"); }
    function shown() { return document.querySelector(".mv-pop") && [text(".mv-pop b"), all(".mv-meaning p"), text(".mv-from-where")]; }
    """

    def _words(self, *chunks, before="", **fields):
        return _run(self._LOOK, 'mode("subs");', *chunks, before=before, **fields)

    def test_without_omnia_the_whole_line_is_there(self):
        shown, paused, said = self._words(
            """start_(); look(0, 2); out.push(shown(), film().paused, all(".mv-pop-top .mv-tool").length);
               function start_() { film().play(); }"""
        )

        assert shown == ["lunch", ["Mấy giờ dọn bữa trưa?"], "The whole line"]
        assert paused and said == 1, "no sound to ask for: only Close"

    @pytest.mark.parametrize(
        ("reply", "shown"),
        [
            (
                "{ok: true, mine: {word: 'lunch', meaning: 'bữa trưa', source: 'Words'}}",
                ["lunch", ["bữa trưa"], "In your cards: Words"],
            ),
            ("{ok: true, asking: true}", ["lunch", [], "Looking it up…"]),
            (
                "{ok: true, error: 'no key'}",
                ["lunch", ["Mấy giờ dọn bữa trưa?"], "The whole line. no key"],
            ),
            ("{ok: false}", ["lunch", ["Mấy giờ dọn bữa trưa?"], "The whole line"]),
        ],
    )
    def test_omnia_answers(self, reply, shown):
        assert self._words(
            "look(0, 2); out.push(shown());",
            before=f"omnia({{look: function () {{ return {reply}; }}}});",
        ) == [shown]

    def test_the_models_answer_comes_later_and_only_for_the_word_asked(self):
        waiting, later = self._words(
            """look(0, 2); look(0, 3); var ask = last("look").ask;
               window.omniaScene.take({type: "meaning", ask: "1", vi: "cũ"}); out.push(shown()[1]);
               window.omniaScene.take({type: "meaning", ask: ask, vi: "dọn", en: "put on the table"}); out.push(shown());""",
            before="omnia({look: function () { return {ok: true, asking: true}; }});",
        )

        assert waiting == []
        assert later == ["served", ["dọn", "put on the table"], "From your text model"]

    def test_a_click_beside_it_or_escape_closes_it_and_one_inside_does_not(self):
        assert (
            self._words(
                """look(0, 2); click(".mv-meaning"); out.push(!!shown()); key("Escape"); out.push(!!shown());
               look(0, 2); click("#mv-about"); out.push(!!shown());"""
            )
            == [True, False, False]
        )

    def test_a_click_beside_the_words_still_plays_the_line(self):
        time, shown = self._words("line(1); out.push(film().currentTime, shown());")

        assert (time, shown) == (4, None)

    @pytest.mark.parametrize("name", ["listen", "shadow", "dict", "fill"])
    def test_only_in_subtitles(self, name):
        assert _run(f'mode("{name}"); out.push(all(".mv-tapped").length);') == [0]

    def test_switched_off_a_click_on_a_word_plays_the_line(self):
        assert _run(
            'mode("subs"); out.push(all(".mv-tapped").length, all(".mv-tip").length);',
            before="window.omniaMovie = {player: {tap: false}};",
        ) == [0, 0]

    def test_it_is_said_once_that_words_can_be_clicked(self):
        assert (
            self._words(
                """out.push(all(".mv-tip").length); click(".mv-tip button"); mode("dict"); mode("subs");
               out.push(all(".mv-tip").length);"""
            )
            == [1, 0]
        )


class TestWhereASceneOpens:
    def test_always_on_the_mode_that_was_chosen(self):
        here = '.mv-mode[aria-pressed="true"], .mv-mode.mv-on'
        chosen, own = (
            _run(f"out.push(text('{here}'));", before=before)[0]
            for before in ('window.omniaMovie = {player: {opens_on: "fill"}};', "")
        )

        assert (chosen, own) == ("Fill in", "Listen first")


class TestHowALineIsSaid:
    _IPA = "0:01.0 = wɛn ɪz lʌntʃ sɝvd<br>0:04.0 = ðə boʊt"

    def test_each_word_stands_over_the_way_it_is_said(self):
        words, off = _run(
            """mode("shadow"); out.push(all(".mv-word"));
               document.querySelectorAll(".mv-tools .mv-tool").filter(function (b) { return b.textContent === "IPA"; })
                 .forEach(function (b) { fire(b, "click"); }); out.push(all(".mv-word"));""",
            IPA=self._IPA,
        )

        assert words == ["Whenwɛn", "isɪz", "lunchlʌntʃ", "served?sɝvd"]
        assert off == ["When", "is", "lunch", "served?"]

    @pytest.mark.parametrize("ipa", ["", _IPA])
    def test_a_line_without_or_with_other_words_since_has_none(self, ipa):
        words, switches = _run(
            """mode("shadow"); line(1); out.push(all(".mv-word i").length,
                 all(".mv-tools .mv-tool").filter(function (t) { return t === "IPA"; }).length);""",
            IPA=ipa,
        )

        assert (words, switches) == (0, 0)


class TestShadowing:
    def test_a_line_stops_at_its_end_and_leaves_the_turn_to_the_learner(self):
        said, paused, marked = _run(
            'mode("shadow"); at(3.2); out.push(text(".mv-say"), film().paused, lit());'
        )

        assert (said, paused, marked) == ("Your turn: say it", True, "00:01")

    def test_after_a_pause_as_long_as_the_line_asks_for_the_next_one_plays(self):
        before, after = _run("""mode("shadow"); at(3.2); pass(2700); out.push(lit());
               pass(200); out.push(lit());""")

        assert (before, after) == ("00:01", "00:04")

    def test_the_last_line_said_the_film_stays_there(self):
        said, sent = _run(
            """mode("shadow"); line(2); at(8.5); line(0); at(3.2); pass(5000);
               at(6.2); pass(5000); at(8.5); pass(9000); out.push(lit(), ops());""",
            before=_omnia(),
        )

        assert said == "00:07" and "ans" not in sent


class TestByItself:
    """Auto with no Omnia: the page counts, 15 s to answer and 5 s to read the answer."""

    _AUTO = 'mode("dict"); click(".mv-switch", 1);'

    def test_voice_is_not_offered_and_auto_is_off_at_first(self):
        hidden, auto = _run(
            """var s = document.querySelectorAll(".mv-switch");
               out.push(s[0].classList.contains("mv-hide"), s[1].getAttribute("aria-pressed"));"""
        )

        assert hidden and auto == "false"

    def test_the_time_up_what_is_in_the_box_is_judged_then_the_next_line(self):
        left, given, lit = _run(
            self._AUTO
            + """heard(); type("when is"); out.push(text(".mv-left")); pass(15000);
               out.push(text(".mv-given")); pass(5000); out.push(lit());"""
        )

        assert left == "15 s" and given == "You wrote: when is" and lit == "00:04"

    def test_after_the_last_line_the_result_is_shown_here(self):
        score, advice = _run("""mode("dict"); enter("when is lunch served"); enter();
               enter("the boat leaves at noon on sundays"); enter(); enter("no"); enter();
               out.push(results()[0], text(".mv-advice"));""")

        assert score == "Dictation 79%11 of 14 words"
        assert advice.startswith("Suggested button: Hard, from Dictation.")

    @pytest.mark.parametrize("name", ["listen", "subs"])
    def test_on_a_phone_a_scene_played_says_how_to_grade_it(self, name):
        off, on, again = _run(
            f"""mode("{name}"); film().ended = true; at(9); out.push(text("#mv-score"));
               click(".mv-switch", 1); out.push(text("#mv-score"), text(".mv-left"));
               line(0); out.pop(); out.push(text("#mv-score"));"""
        )

        assert (off, again) == ("", "")
        assert on.endswith(
            "No line was checked: grade how well you followed the scene."
        )

    def test_a_scene_that_only_plays_turns_over_in_time(self):
        assert (
            _run(
                """click(".mv-switch", 1); film().ended = true; at(9); out.push(text(".mv-left"));
               pass(14000); out.push(ops().indexOf("ans") >= 0); pass(1000);
               out.push(ops().indexOf("ans") >= 0);""",
                # Anki alone: it turns cards, and knows nothing of Omnia.
                before="omnia({}); window.omniaCard = null;",
            )
            == ["15 s", False, True]
        )


class TestWithOmnia:
    def test_each_mode_says_what_it_asks_and_who_grades(self):
        opened, dictation, filled = _run(
            """out.push(last("begin")); mode("dict"); out.push(last("begin"));
               mode("fill"); out.push(last("begin"));""",
            before=_omnia(),
        )

        assert opened == {
            "grade": "learner",
            "exercise": "listen",
            "ideas": [],
            "card_id": 77,
        }
        assert (dictation["exercise"], filled["exercise"]) == ("dict", "fill")
        assert [i["answer"] for i in dictation["ideas"]] == [
            "When is lunch served?",
            "The boat leaves at noon on Sundays.",
            "I'm 20 & <b>free</b>.",
        ]
        assert dictation["ideas"][0]["label"] == "Line 1"
        assert all("___" in idea["context"] for idea in filled["ideas"])

    def test_a_line_is_announced_asked_and_shown(self):
        (steps,) = _run(
            """mode("dict"); heard(); enter("when"); enter(); heard();
               out.push(sent.slice(1).map(function (s) { return s[0] + (s[1].index === undefined ? "" : s[1].index); })
                 .filter(function (op, i, all) { return !/focus|typing/.test(op) && op !== all[i - 1]; }));""",
            before=_omnia(auto=True),
        )

        assert steps == ["begin", "away0", "ask0", "answer0", "shown0", "away1", "ask1"]

    def test_the_time_up_what_is_in_the_box_is_handed_in(self):
        answer, lit = _run(
            """mode("dict"); heard(); type("when"); tell({type: "tick", seconds: 7});
               tell({type: "expire", index: 0}); out.push(last("answer")); pass(1500);
               tell({type: "next", index: 0}); pass(0); out.push(lit());""",
            before=_omnia(auto=True),
        )

        assert answer["text"] == "when" and answer["expired"] and not answer["right"]
        assert lit == "00:04"

    def test_the_seconds_left_stand_in_the_auto_switch(self):
        assert _run(
            'mode("dict"); heard(); tell({type: "tick", seconds: 7}); out.push(text(".mv-left"));'
            ' tell({type: "tick", seconds: 0}); out.push(text(".mv-left"));',
            before=_omnia(auto=True),
        ) == ["7 s", ""]

    def test_the_line_said_shows_which_words_were_heard_and_goes_on(self):
        listening, wrong, lit, said, after = _run(
            """mode("shadow"); heard(); tell({type: "listening", index: 0});
               out.push(text(".mv-say"));
               tell({type: "mark", index: 0, right: true, heard: "when is lunch", percent: 75});
               out.push(all(".mv-wrong"), lit(), last("shown"));
               tell({type: "next", index: 0}); pass(1500); out.push(lit());""",
            before=_omnia(voice=True),
        )

        assert listening == "Listening" and wrong == ["served?"]
        assert lit == "00:01 ✓" and said["index"] == 0 and after == "00:04"

    def test_your_turn_is_said_once_the_microphone_hears(self):
        waiting, hears = _run(
            """mode("shadow"); heard(); pass(900); out.push(text(".mv-say"));
               tell({type: "listening", index: 0}); out.push(text(".mv-say"));""",
            before=_omnia(voice=True),
        )

        assert (waiting, hears) == ("", "Listening")

    @pytest.mark.parametrize("name", ["listen", "subs"])
    def test_a_scene_played_to_its_end_is_timed_and_turned_over(self, name):
        asked, left, turned = _run(
            f"""mode("{name}"); film().ended = true; at(9); out.push(last("ask"));
               tell({{type: "tick", seconds: 7}}); out.push(text(".mv-left"));
               tell({{type: "expire", index: null}}); out.push(ops().indexOf("ans") >= 0);""",
            before=_omnia(auto=True),
        )

        assert asked == {"card_id": 77} and (left, turned) == ("7 s", True)

    def test_playing_it_again_stops_that_time(self):
        after, playing = _run(
            """mode("subs"); film().ended = true; at(9); line(1);
               out.push(ops().slice(-1)[0], film().paused);""",
            before=_omnia(auto=True),
        )

        assert (after, playing) == ("away", False)

    def test_an_answer_said_in_the_mode_just_left_is_not_this_ones(self):
        (marks,) = _run(
            """mode("shadow"); heard(); mode("dict");
               tell({type: "mark", index: 0, exercise: "shadow", right: true, heard: "when"});
               out.push(all(".mv-sign").length);""",
            before=_omnia(voice=True),
        )

        assert marks == 0

    def test_a_box_focused_before_omnia_answered_still_has_the_keyboard(self):
        before, after = run_page(
            _PAGE,
            _side(),
            'mode("dict");',  # so the next scene met opens on Dictation, its box focused
            _omnia(),
            """window.omniaCard.reps = 1;
               var answer = null, now = pycmd;
               pycmd = function (msg, cb) {
                 now(msg, function (r) {
                   if (!answer && /"op":"begin"/.test(msg)) answer = function () { cb(r); };
                   else if (cb) cb(r);
                 });
               };""",
            _side(),
            """pass(2000); fire(document.querySelector(".mv-field"), "focus");
               out.push(told("focus")); answer(); out.push(told("focus"));""",
        )

        assert before == []
        assert after == [{"held": True, "card_id": 77}]

    def test_the_cue_follows_the_voice_switch(self):
        said = _run(
            """mode("shadow"); heard(); out.push(text(".mv-say"));
               click(".mv-switch", 0); out.push(text(".mv-say"));
               click(".mv-switch", 0); out.push(text(".mv-say"));""",
            before=_omnia(auto=True),
        )

        assert said == ["Your turn: say it", "", "Your turn: say it"]

    def test_heard_by_nobody_a_line_is_not_waited_for_long(self):
        (lit,) = _run(
            'mode("shadow"); at(3.2); pass(3000); out.push(lit());',
            before=_omnia(voice=False),
        )

        assert lit == "00:04"

    @pytest.mark.parametrize("voice", [True, False])
    def test_the_page_leaves_the_pause_to_whoever_listens_or_counts(self, voice):
        (lit,) = _run(
            'mode("shadow"); at(3.2); pass(9000); out.push(lit());',
            before=_omnia(voice=voice, auto=not voice),
        )

        assert lit == "00:01"

    def test_a_shadowed_lines_time_up_goes_on_at_once(self):
        lit, answers = _run(
            """mode("shadow"); heard(); tell({type: "expire", index: 0});
               out.push(lit(), told("answer").length);""",
            before=_omnia(auto=True),
        )

        assert (lit, answers) == ("00:04", 0)

    def test_the_record_key_during_the_line_stops_the_film(self):
        paused, said = _run(
            'mode("dict"); tell({type: "listening", index: 0});'
            ' out.push(film().paused, text(".mv-say"));',
            before=_omnia(voice=True),
        )

        assert paused and said == "Listening"

    def test_a_late_next_does_not_skip_a_line(self):
        (lit,) = _run(
            """mode("dict"); enter("a"); enter(); tell({type: "next", index: 0}); pass(2000);
               out.push(lit());""",
            before=_omnia(auto=True),
        )

        assert lit == "00:04"

    def test_the_switches_are_voice_answers_and_auto_flips(self):
        before, asked, after = _run(
            """function on() { return document.querySelectorAll(".mv-switch").map(function (b) {
                 return b.getAttribute("aria-pressed"); }); }
               out.push(on()); click(".mv-switch", 0); out.push(last("switch"), on());""",
            before=_omnia(),
        )

        assert before == ["false", "false"] and after == ["true", "false"]
        assert asked == {"what": "voice", "on": True, "card_id": 77}

    def test_enter_from_omnia_is_check_and_then_next(self):
        assert (
            _run(
                """mode("dict"); type("when"); pass(500); tell({type: "enter"});
               out.push(text(".mv-given")); pass(500); tell({type: "enter"}); out.push(lit());""",
                before=_omnia(),
            )
            == ["You wrote: when", "00:04"]
        )

    def test_the_assistant_open_the_film_waits(self):
        assert (
            _run(
                """mode("subs"); tell({type: "pause", on: true}); out.push(film().paused);
               tell({type: "pause", on: false}); out.push(film().paused);""",
                before=_omnia(),
            )
            == [True, False]
        )

    def test_after_the_last_line_the_card_turns_over_once(self):
        (turned,) = _run(
            """mode("dict"); line(2); enter("no"); enter(); enter("no"); enter(); enter("no");
               enter(); enter(); out.push(ops().filter(function (op) { return op === "ans"; }).length);""",
            before=_omnia(),
        )

        assert turned == 1

    def test_drawn_again_in_the_same_showing_its_lines_are_still_answered(self):
        (shown,) = _run(
            'mode("dict"); out.push(all(".mv-right"));',
            before="""omnia({begin: function (d) { return {ok: true, voice: false, auto: false,
              marks: d.ideas.length ? [{index: 0, right: false, heard: "when is"}] : []}; }});""",
        )

        assert shown == ["When", "is"]


class TestTheBack:
    _DICTATE = 'mode("dict"); enter("when is lunch served");'

    def _back(self, before, **fields):
        return run_page(
            _PAGE,
            _side(),
            before,
            _side(back=True, **fields),
            """out.push(results().concat(all("p.mv-none")), advised(), film().paused !== false,
                 all(".mv-vi").length, all(".mv-mode").length);""",
        )

    def test_the_share_right_and_the_button_it_suggests(self):
        results, advice, paused, vietnamese, modes = self._back(self._DICTATE)

        assert results == ["Dictation 29%4 of 14 words, 2 lines not answered"]
        assert advice == "Suggested button: Again" and paused
        assert vietnamese == 2 and modes == 0

    def test_it_opens_on_the_first_line_missed(self):
        (lit,) = run_page(
            _PAGE,
            _side(),
            self._DICTATE + 'line(2); enter("no");',
            _side(back=True),
            "out.push(lit());",
        )

        assert lit == "00:07 ✗"

    def test_every_line_answered_right_is_good(self):
        results, advice, *_ = self._back(
            """mode("dict"); enter("when is lunch served"); enter();
               enter("the boat leaves at noon on sundays"); enter(); enter("i am 20 b free b");"""
        )

        assert results == ["Dictation 100%14 of 14 words"]
        assert advice == "Suggested button: Good"

    @pytest.mark.parametrize(
        ("tuning", "advice"),
        [
            ("{}", "Again"),
            ("{good: 0.9, hard: 0.2}", "Hard"),
            ("{good: 0.25, hard: 0.2}", "Good"),
        ],
    )
    def test_from_which_share_is_the_note_types_to_say(self, tuning, advice):
        (told,) = run_page(
            _PAGE,
            _side(),
            self._DICTATE,
            "omnia({begin: function () { return {ok: true, voice: false, auto: false,"
            f" marks: [], tuning: {tuning}}}; }}}});",
            _side(back=True),
            "out.push(advised());",
        )

        assert told == f"Suggested button: {advice}"

    def test_lines_said_with_nobody_to_judge_them_are_no_exercise(self):
        (said,), advice, *_ = self._back('mode("shadow"); at(3.2); pass(3000);')

        assert said.startswith("No line was checked") and advice is None

    _DICTATED = """mode("dict"); enter("when is lunch served"); enter();
        enter("the boat leaves at noon on sundays"); enter(); enter("i am 20 b free b");"""
    _FILLED = """mode("fill"); fill("x"); enter(); fill("x"); enter(); fill("x");"""

    def test_one_wrong_line_elsewhere_does_not_spoil_a_finished_exercise(self):
        results, advice, *_ = self._back(
            self._DICTATED + 'mode("fill"); line(0); enter("nonsense");'
        )

        assert results == [
            "Dictation 100%14 of 14 words",
            "Fill in 0%0 of 4 words, 2 lines not answered",
        ]
        assert advice == "Suggested button: Good"

    def test_of_two_finished_the_weakest_decides(self):
        _results, advice, *_ = self._back(self._DICTATED + self._FILLED)

        assert advice == "Suggested button: Again"

    def test_of_none_finished_the_weakest_started_decides(self):
        _results, advice, *_ = self._back(
            """mode("dict"); enter("when is lunch served"); enter();
               enter("the boat leaves at noon on sundays"); mode("fill"); line(0); enter("x");"""
        )

        assert advice == "Suggested button: Again"

    @pytest.mark.parametrize(
        ("besides", "advice"),
        [(_DICTATED, "Suggested button: Good"), ("", "Suggested button: Again")],
    )
    def test_shadowing_decides_only_when_it_is_the_only_one_finished(
        self, besides, advice
    ):
        spoken = """mode("shadow"); [0, 1, 2].forEach(function (i) {
            line(i); heard();
            tell({type: "mark", index: i, right: false, heard: "x"}); });"""
        results, advised = run_page(
            _PAGE,
            _omnia(voice=True),
            _side(),
            besides + spoken,
            _side(back=True),
            "out.push(results(), advised());",
        )

        assert "Shadowing 0%0 of 14 words" in results
        assert advised == advice

    def test_nothing_answered_nothing_is_suggested(self):
        (said,), advice, *_ = self._back('mode("subs");')

        assert said.startswith("No line was checked") and advice is None

    def test_another_cards_results_are_not_shown(self):
        (said,), *_ = self._back(self._DICTATE, ID="film-00099")

        assert said.startswith("No line was checked")

    def test_it_grades_nothing(self):
        assert _run('out.push(ops().indexOf("grade"));', before=_omnia()) == [-1]
        assert "ease" not in _CARD["front"].split("(function () {", 1)[1]


class TestTheApp:
    def test_a_clip_the_app_cannot_play_is_said_and_the_lines_still_work(self):
        said, right = _run(
            """fire(film(), "error"); out.push(text("#mv-problem"));
               mode("dict"); enter("when is lunch served"); out.push(all(".mv-right").length);"""
        )

        assert "Sound only" in said and right == 4


class TestALineRecorded:
    """Shadowing with Omnia: Record, the result, the last take, and going on."""

    _RECORD = """
    var results_ = {
      good: {heard: "When is lunch served", ok: [true, true, true, true], overall: 0.95, completeness: {share: 1, got: 4, of: 4},
        sounds: {share: 0.9, got: 9, of: 10, slips: [[1, "\u026a", "i\u02d0"]]}, pace: {share: 0.95, mine: 1.4, theirs: 1.3, pauses: []},
        said: [[1, 1.2], [1.4, 1.6], [1.8, 2], [2.2, 2.6]], advice: "Nothing to fix.", part: ""},
      weak: {heard: "When lunch served", ok: [true, false, true, true], overall: 0.6, completeness: {share: 0.75, got: 3, of: 4},
        sounds: null, pace: {share: 0.6, mine: 2, theirs: 1.3, pauses: [[2, 0.8]]},
        said: [[1, 1.2], null, [2.6, 2.8], [3, 3.4]], advice: "Say it in one go.", part: "pace"}};
    function news(state, more) { window.omniaScene.take(Object.assign({type: "take", index: 0, state: state}, more)); }
    function result(name, more) { news("result", Object.assign({right: name === "good", pending: false, result: results_[name]}, more)); }
    function say(name, more) { click(".mv-mike, .mv-again, .mv-acts .mv-go"); news("listening"); news("recording"); news("measuring"); result(name, more); }
    function parts_() { return all(".mv-part").map(function (n, k) { return n + " " + all(".mv-part-says")[k]; }); }
    """

    def _said(self, *chunks, voice=False, auto=False, shadow="", **fields):
        before = (
            "window.omniaMovie = {shadow: {records: true, measures: true, well: 0.85, "
            + shadow
            + "}};"
            + _omnia(voice=voice, auto=auto).replace(
                "begin:",
                "record: function () { return {ok: true}; }, play: function () { return {ok: true}; }, "
                "stop: function () { return {ok: true}; }, drop: function () { return {ok: true}; }, "
                "line: function () { return {ok: true}; }, begin:",
            )
        )
        return _run(self._RECORD, 'mode("shadow");', *chunks, before=before, **fields)

    def test_the_button_records_then_stops_and_says_what_it_does(self):
        assert (
            self._said(
                """heard(); pass(9000); out.push(lit(), text(".mv-say")); click(".mv-mike"); news("listening"); out.push(text(".mv-say"));
               news("recording"); out.push(text(".mv-say")); click(".mv-mike"); out.push(told("stop").length);
               news("measuring"); out.push(text(".mv-say"), document.querySelector(".mv-mike").disabled);"""
            )
            == [
                "00:01",
                "Your turn: press and say it",
                "Listening: say the line",
                "Press to stop",
                1,
                "Checking your line…",
                True,
            ]
        )

    def test_the_film_stops_and_omnia_gets_the_line_as_it_was_heard(self):
        paused, sent = self._said(
            'click(".mv-rate"); click(".mv-menu button", 0); film().play(); click(".mv-mike"); '
            'out.push(film().paused, last("record"));'
        )

        assert paused
        assert sent["index"] == 0
        assert sent["line"] == {
            "words": ["When", "is", "lunch", "served?"],
            "starts": [0, 0.5, 1, 1.4],
            "start": 0,
            "end": 2,
            "speed": 0.5,
        }

    def test_the_result_stands_in_numbers_words_and_lanes(self):
        overall, parts, fix, words, pause, main = self._said(
            """say("weak"); out.push(text(".mv-all"), parts_(), text(".mv-fix"),
                 document.querySelectorAll(".mv-word").map(function (n) { return n.className.split(" ")[1]; }),
                 all(".mv-lane s"), text(".mv-acts .mv-go"));"""
        )

        assert overall == "60%Not there yet"
        assert parts == ["Completeness 3 of 4 words", "Pace 1 extra pause"]
        assert fix == "Improve this first. Say it in one go."
        assert words == ["mv-right", "mv-wrong", "mv-right", "mv-right"]
        assert (pause, main) == (["0.8"], "Record again")

    def test_a_sound_heard_as_another_is_under_its_word(self):
        parts, ipa, slips = self._said(
            """say("good"); out.push(parts_(), all(".mv-word i"), all(".mv-slip").length);""",
            IPA="0:01.0 = wɛn ɪz lʌntʃ sɝvd",
        )

        assert parts[1] == "Sounds ~9 of 10"
        assert ipa == ["wɛn", "ɪ → iː", "lʌntʃ", "sɝvd"]
        assert slips == 2, "the word, and its block in the lane"

    def test_the_sounds_may_come_later_or_not_at_all(self):
        waiting, none = self._said(
            """say("weak", {pending: true}); out.push(parts_()[1]);
               result("weak", {no_sounds: "too old"}); out.push(parts_()[1]);"""
        )

        assert (waiting, none) == ("Sounds checking…", "Sounds no answer")

    def test_the_last_take_counts_and_is_told_once_the_line_is_left(self):
        before, told_, right, done = self._said(
            """say("weak"); say("good"); out.push(told("answer").length); pass(500); click(".mv-acts .mv-go", 1);
               out.push(told("answer").length, last("answer").right);
               click(".mv-cut", 0); out.push(all(".mv-acts .mv-go").length === 1 && text(".mv-acts .mv-note"));"""
        )

        assert (before, told_, right) == (0, 1, True)
        assert done == "This line is done."

    @pytest.mark.parametrize(
        ("name", "records", "line_"), [("weak", 2, "00:01"), ("good", 1, "00:04")]
    )
    def test_enter_is_the_button_that_stands_out(self, name, records, line_):
        assert self._said(
            f"""say("{name}"); pass(500); key("Enter"); out.push(told("record").length, lit());"""
        ) == [records, line_]

    def test_nothing_heard_and_a_failure_keep_what_was_there(self):
        nothing, failed, kept = self._said(
            """click(".mv-mike"); news("nothing"); out.push(text(".mv-say"));
               click(".mv-mike"); news("failed", {error: "busy"}); out.push(text(".mv-say"));
               say("good"); click(".mv-acts .mv-go"); news("nothing"); out.push(text(".mv-all"));"""
        )

        assert nothing == "Nothing was heard. Say it again, closer to the microphone."
        assert (failed, kept) == ("Not measured: busy", "95%Said well")

    def test_a_line_left_while_it_is_recorded_is_forgotten(self):
        assert self._said(
            """click(".mv-mike"); news("recording"); line(1); out.push(told("drop").length, told("answer").length, lit());"""
        ) == [1, 0, "00:04"]

    def test_ones_own_recording_is_played_and_lights_its_words(self):
        played, lit_, over = self._said(
            """say("good"); click(".mv-hear", 1); pass(1450); out.push(told("play").length, all(".mv-lit").length);
               click(".mv-hear", 0); out.push(all(".mv-lit").length);"""
        )

        assert (played, lit_, over) == (1, 1, 0)

    def test_with_auto_the_line_is_told_at_once_so_it_goes_on(self):
        assert (
            self._said(
                """say("good"); out.push(told("answer").length, told("shown").length);
               tell({type: "next", index: 0}); pass(4500); out.push(lit());""",
                auto=True,
            )
            == [1, 1, "00:04"]
        )

    def test_said_while_voice_answer_listens_its_mark_stays_and_the_measure_joins_it(
        self,
    ):
        shown, right, told_ = self._said(
            """heard(); tell({type: "mark", index: 0, right: true, heard: "when lunch served", percent: 80});
               news("measuring"); result("weak"); out.push(text(".mv-all"), lit(), told("answer").length);""",
            voice=True,
        )

        assert (shown, right, told_) == ("60%Not there yet", "00:01", 0)

    def test_omnia_goes_on_only_once_the_result_was_seen(self):
        measuring, seen, on = self._said(
            """heard(); tell({type: "mark", index: 0, right: true, heard: "when is lunch served", percent: 100});
               news("measuring"); tell({type: "next", index: 0}); pass(6000); out.push(lit());
               result("good"); pass(3000); out.push(lit()); pass(1500); out.push(lit());""",
            voice=True,
        )

        assert (measuring, seen, on) == ("00:01", "00:01 ✓", "00:04")

    @pytest.mark.parametrize(
        ("name", "got", "colour"),
        [("good", 4, "mv-ok"), ("weak", 3, "mv-near"), ("weak", 1, "mv-no")],
    )
    def test_a_line_that_came_close_is_not_a_line_missed(self, name, got, colour):
        (classes,) = self._said(
            f"""results_.{name}.completeness.share = {got} / 4; say("{name}");
               out.push(document.querySelector(".mv-cut").className);"""
        )

        found = {c for c in classes.split() if c in ("mv-ok", "mv-near", "mv-no")}
        assert found == {colour}

    def test_only_to_hear_oneself_there_is_no_number(self):
        numbers, lanes, main = self._said(
            """click(".mv-mike"); news("kept"); out.push(all(".mv-all, .mv-parts").length, all(".mv-hear").length, text(".mv-acts"));""",
            shadow="measures: false",
        )

        assert (numbers, lanes) == (0, 2) and "Record again" in main

    def test_the_result_is_on_the_back(self):
        front = _side()
        back = _side(back=True)
        shown = run_page(
            _PAGE,
            "window.omniaMovie = {shadow: {records: true}};"
            + _omnia().replace(
                "begin:", "record: function () { return {ok: true}; }, begin:"
            ),
            front,
            self._RECORD,
            'mode("shadow"); say("weak");',
            back,
            "out.push(results());",
        )

        assert shown == [["Shadowing 21%3 of 14 words, 2 lines not answered"]]

    def test_with_voice_answer_off_it_says_so_and_goes_on_by_itself(self):
        note, mikes = _run(
            'mode("shadow"); out.push(text(".mv-note"), all(".mv-mike").length);',
            before="window.omniaMovie = {shadow: {records: false}};" + _omnia(),
        )

        assert "turn on Voice Answer" in note and mikes == 0

    def test_on_a_phone_it_says_where_recording_is(self):
        (note,) = _run('mode("shadow"); out.push(text(".mv-note"));')

        assert "needs Omnia, on a computer" in note


class TestTheQuiz:
    """What the scene means: watched, asked, answered, and shown on the back."""

    _QUIZ = (
        "0:01.0 | Why does she ask? | She is hungry. | She is late. | She is ill. | She is new. | Lunch is on her mind.<br>"
        "0:04.0 | When is the boat? | On Sunday. | On Monday. | At night. | Never. | At noon on Sundays."
    )
    _ON = """
    function answers() { return all(".mv-opt span"); }
    function choose(text) { click(".mv-opt", answers().indexOf(text)); }
    function check() { pass(500); click(".mv-acts .mv-go:last-child, .mv-acts .mv-wide"); }
    function question() { return text(".mv-steps span") + " " + text(".mv-quiz h2"); }
    """

    def _quiz(self, *chunks, before="", quiz=_QUIZ, **fields):
        return _run(
            self._ON, 'mode("quiz");', *chunks, before=before, Quiz=quiz, **fields
        )

    def test_the_scene_plays_with_no_line_in_sight_then_the_answers_are_checked(self):
        paused, lines_, asked, wrong, why, next_ = self._quiz(
            """out.push(film().paused, all(".mv-line").length, question()); choose("She is ill."); check();
               out.push(all(".mv-opt em"), text(".mv-hint div"), text(".mv-wide"));"""
        )

        assert not paused and lines_ == 0
        assert asked == "Question 1 of 2 Why does she ask?"
        assert sorted(wrong) == ["", "", "Right", "Your answer"]
        assert (why, next_) == ("Lunch is on her mind.", "Next question")

    def test_the_answers_are_mixed_the_same_way_each_time(self):
        first, again = (
            self._quiz("out.push(answers());", ID=ID)[0]
            for ID in ("film-00001", "film-00001")
        )

        assert first == again
        assert sorted(first) == [
            "She is hungry.",
            "She is ill.",
            "She is late.",
            "She is new.",
        ]

    def test_a_hint_plays_and_shows_the_line_and_is_told_at_the_end(self):
        shown, played, result_ = self._quiz(
            """click(".mv-quiet"); out.push(text(".mv-hint div"), film().currentTime); choose("She is hungry."); check(); check();
               choose("Never."); check(); check(); out.push(text(".mv-quiz h2"));"""
        )

        assert (shown, played) == ("“When is lunch served?”", 1)
        assert result_ == "1 of 2 right, 1 with a hint"

    def test_letters_choose_and_enter_checks_and_goes_on(self):
        assert (
            self._quiz(
                """key("b"); out.push(document.querySelectorAll(".mv-opt")[1].getAttribute("aria-pressed"));
               pass(500); key("Enter"); out.push(all(".mv-hint").length); pass(500); key("Enter"); out.push(question());"""
            )
            == ["true", 1, "Question 2 of 2 When is the boat?"]
        )

    def test_check_waits_for_a_choice(self):
        assert self._quiz(
            """pass(500); key("Enter"); out.push(all(".mv-hint").length, document.querySelector(".mv-wide").disabled);"""
        ) == [0, True]

    def test_omnia_asks_each_question_with_its_answers_and_hears_one(self):
        ideas, asked, marked, again = self._quiz(
            """out.push(last("begin").ideas.map(function (i) { return [i.answer, i.options.length, i.context]; }));
               film().ended = true; fire(film(), "timeupdate"); out.push(last("ask"));
               var n = last("begin").ideas[0].options.indexOf("She is hungry.");
               tell({type: "mark", index: 0, right: true, option: n, heard: "She is hungry.", exercise: "quiz"});
               out.push([text(".mv-hint small"), told("answer").length, last("shown").index]);
               tell({type: "next", index: 0}); pass(2000); out.push(last("ask").index);""",
            before="window.omniaMovie = {quiz: {count: 3, hint: true, counts: 'shown'}};"
            + _omnia(voice=True),
        )

        assert ideas[0] == ["She is hungry.", 4, "Why does she ask?"]
        assert asked["index"] == 0
        assert marked == ["Why", 0, 0] and again == 1

    def test_time_that_runs_out_is_a_wrong_answer(self):
        right, option = self._quiz(
            """tell({type: "expire", index: 0}); out.push(last("answer").right, last("answer").option);""",
            before="window.omniaMovie = {quiz: {}};" + _omnia(auto=True),
        )

        assert (right, option) == (False, None)

    @pytest.mark.parametrize(
        ("counts", "row", "advice"),
        [
            ("shown", "Quiz 0%0 of 2 questions, shown only", None),
            ("same", "Quiz 0%0 of 2 questions", "Suggested button: Again"),
        ],
    )
    def test_on_the_back_it_counts_only_when_it_is_to(self, counts, row, advice):
        front, back = (_side(back=b, Quiz=self._QUIZ) for b in (False, True))
        rows_, advised = run_page(
            _PAGE,
            f"window.omniaMovie = {{quiz: {{counts: '{counts}'}}}};" + _omnia(),
            front,
            self._ON,
            'mode("quiz"); choose("She is ill."); check(); check(); choose("Never."); check();',
            back,
            "out.push(results(), advised());",
        )

        assert rows_ == [row] and advised == advice

    def test_a_scene_with_no_questions_says_how_it_gets_them(self):
        (said,) = self._quiz('out.push(text(".mv-quiz"));', quiz="")

        assert "No questions yet" in said and "Complete older scenes" in said

    def test_rows_the_learner_broke_are_left_out(self):
        (asked,) = self._quiz(
            "out.push(question());", quiz="0:01.0 | half a row<br>" + self._QUIZ
        )

        assert asked.startswith("Question 1 of 2")

    def test_switched_off_there_is_no_quiz(self):
        (modes,) = _run('out.push(all(".mv-mode"));', before=_omnia(), Quiz=self._QUIZ)

        assert "Quiz" not in modes


class TestTheChat:
    """Talking about the scene: the Assistant's panel beside the lines, or a question alone."""

    _TALK = "Why is she early? | I think she …"
    _ON = """
    function chat(d) { window.omniaScene.take(Object.assign({type: "chat"}, d)); }
    function asked_() { return sent.map(function (s) { return s[0]; }).filter(function (op) { return op === "open" || op === "close"; }); }
    """
    _WITH = "window.omniaMovie = {chat: {starts: 'assistant'}};" + _omnia().replace(
        "begin:",
        "open: function () { return {ok: false, error: 'Restart Anki.'}; }, "
        "close: function () { return {ok: true}; }, begin:",
    )

    def _chat(self, *chunks, before="", talk=_TALK, **fields):
        return _run(
            self._ON, 'mode("chat");', *chunks, before=before, Talk=talk, **fields
        )

    def test_alone_the_card_asks_and_helps_to_begin(self):
        asked, task, lines_, help_, playing = self._chat(
            """out.push(text(".mv-chat h2"), text("#mv-task"), all(".mv-line").length); click(".mv-chat button");
               out.push(text(".mv-chat p"), film().paused === false);"""
        )

        assert asked == "Why is she early?" and lines_ == 3
        assert task == "Answer aloud, in two or three sentences."
        assert help_ == "You can begin: “I think she …”" and playing is False

    def test_with_omnia_the_panel_opens_and_the_question_is_in_it(self):
        said, before_, after, closed = self._chat(
            """out.push(asked_(), all(".mv-chat").length);
               chat({on: true}); out.push([all(".mv-chat").length, all(".mv-line").length]);
               chat({on: false}); out.push(all(".mv-chat button"));""",
            before=self._WITH,
        )

        assert said == ["open"] and before_ == 1 and after == [0, 3]
        assert closed == ["How to begin", "Open the chat"]

    def test_the_panels_button_plays_the_line_and_another_mode_closes_it(self):
        assert (
            self._chat(
                """chat({on: true}); line(1); film().pause();
               chat({on: true, act: "line"}); out.push(!film().paused, lit()); mode("subs"); out.push(asked_());""",
                before=self._WITH,
            )
            == [True, "00:04", ["open", "close"]]
        )

    def test_a_reason_is_shown_when_there_is_no_panel(self):
        (said,) = self._chat(
            'out.push(text(".mv-chat p"));',
            before=self._WITH,
        )

        assert said == "Restart Anki."

    def test_the_next_scene_is_seen_first(self):
        chat, subs = self._chat(
            """out.push(window.localStorage.getItem("movie.mode") || ""); mode("subs"); out.push(window.localStorage.getItem("movie.mode"));"""
        )

        assert chat != "chat" and subs == "subs"

    def test_a_scene_with_no_question_or_a_learner_who_starts(self):
        own = "window.omniaMovie = {chat: {starts: 'learner'}};" + _omnia()
        said = 'out.push(text(".mv-chat h2"));'

        open_ = ["What happens in this scene? Tell it in your own words."]
        assert self._chat(said, talk="") == open_
        assert self._chat(said, before=own) == open_

    def test_switched_off_there_is_no_chat(self):
        assert "Chat" not in _run('out.push(all(".mv-mode"));', before=_omnia())[0]


def test_no_two_parts_of_the_script_define_the_same_name():
    """They share one scope: the later one would quietly take the place of the earlier."""
    scripts = re.findall(r"<script>(.*?)</script>", _CARD["front"], re.S)
    film = next(text for text in scripts if "mv-work" in text)
    names = re.findall(r"^function (\w+)", film, re.M)
    names += re.findall(r"^var (\w+)", film, re.M)

    assert sorted({n for n in names if names.count(n) > 1}) == []


def test_every_setting_of_the_card_is_used():
    source = _CARD["front"]
    block = source.split("===== end of settings =====")[0]
    defined = {
        row.split(":")[0].strip()
        for row in block.split("var CFG = {")[1].split("}")[0].splitlines()
        if ":" in row
    }

    assert defined and all(f"CFG.{name}" in source for name in defined)
