"""The Movie Listening card, run in node on the fake page: its lines, its clock, its five tabs.

The film is a fake element whose time the test sets; nothing here needs Omnia (no ``pycmd``).
"""

from __future__ import annotations

import json

import pytest

from omnia.plugins.samples.library.catalog.document import (
    DOCUMENT_FILE,
    SampleDocument,
)
from omnia.plugins.samples.sample.movie_listening.add_film.lines import (
    FilmLine,
    NoteLines,
)
from omnia.plugins.samples.sample.movie_listening.add_film.making.notes import (
    FIELDS,
    FilmNotes,
)
from tests.plugins.samples.library.ielts_page import SHIPPED, run_page
from tests.plugins.samples.library.learning_quiz_page import CardTemplate, PageScript

_NOTE_TYPE = SampleDocument.read(SHIPPED / "movie-listening" / DOCUMENT_FILE).note_type
_CARD = _NOTE_TYPE["templates"][0]

#: Written by the code that writes a film's notes, so the two always agree.
_LINES = NoteLines.of_scene(
    [
        FilmLine(1, 3, "Where are you going?", "Cậu đi đâu vậy?", (1, 1.5, 2, 2.4)),
        FilmLine(4, 6, "Back to my life at the shop.", "Trở về cửa hàng."),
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

_PAGE = r"""
Object.defineProperty(Node.prototype, "lastChild", {
  get: function () { return this.childNodes[this.childNodes.length - 1] || null; },
});
Node.prototype.value = "";
Node.prototype.disabled = false;
var timers = [];
setTimeout = function (fn) { timers.push(fn); return timers.length; };
clearTimeout = function (n) { if (n) { timers[n - 1] = null; } };
function due() { var all = timers; timers = []; all.forEach(function (fn) { if (fn) fn(); }); }
Node.prototype.play = function () { this.paused = false; fire(this, "play"); };
Node.prototype.pause = function () { this.paused = true; };
function fire(node, type, more) {
  node.dispatchEvent(Object.assign({type: type, stopPropagation: function () {},
    preventDefault: function () {}}, more));
}
function film() { return document.querySelector("video"); }
function at(t) { film().currentTime = t; fire(film(), "timeupdate"); }
function click(selector, n) { document.querySelectorAll(selector)[n || 0].dispatchEvent({type: "click", stopPropagation: function () { this.stopped = true; }}); }
function tab(name) { click('[data-tab="' + name + '"]'); }
function enter(selector, value, n) {
  var box = document.querySelectorAll(selector)[n || 0];
  box.value = value;
  fire(box, "keydown", {key: "Enter"});
}
"""


def _side(back=False, **fields):
    values = {**_FIELDS, **fields}
    front = CardTemplate(_CARD["front"]).render(values)
    if not back:
        return PageScript.side(front)
    return PageScript.side(
        CardTemplate(_CARD["back"]).render({**values, "FrontSide": front})
    )


def _run(*chunks, **fields):
    return run_page(_PAGE, _side(**fields), *chunks)


class TestTheNote:
    def test_the_note_type_holds_what_a_film_writes(self):
        assert set(FIELDS) <= set(_NOTE_TYPE["fields"])

    def test_each_line_is_drawn_with_its_time_and_its_vietnamese(self):
        times, english, vietnamese = _run(
            'out.push(all(".mv-time"), all(".mv-en"), all(".mv-vi"));'
        )

        assert times == ["00:01", "00:04", "00:07"]
        assert english[0] == "Where are you going?"
        # Film text is text: a tag in it is shown, not run.
        assert english[2] == "I'm 20 & <b>free</b>."
        assert vietnamese == ["Cậu đi đâu vậy?", "Trở về cửa hàng."]

    def test_a_row_the_learner_broke_is_shown_and_the_others_still_work(self):
        bad, count = _run(
            'out.push(text(".mv-badline"), all(".mv-line").length);',
            Lines=_FIELDS["Lines"] + "<div>0:09 no bars</div>",
        )

        assert "0:09 no bars" in bad and count == 3

    def test_what_the_sound_check_found_is_on_its_line(self):
        assert _run('out.push(all(".mv-check"));')[0] == [
            "⚠ Check this line: listen again"
        ]

    def test_an_empty_note_says_how_a_line_is_written(self):
        assert (
            "English | Vietnamese"
            in _run('out.push(text(".mv-badline"));', Lines="")[0]
        )


class TestFollowingTheFilm:
    def test_the_line_and_the_word_being_said_are_marked(self):
        shown = _run("""[1.1, 2.1, 3.5, 5.9].forEach(function (t) {
                 at(t);
                 out.push([all(".mv-on .mv-time")[0], all(".mv-now")]);
               });""")

        assert shown == [
            ["00:01", ["Where"]],
            ["00:01", ["you"]],
            ["00:01", []],
            ["00:04", ["shop."]],
        ]

    def test_a_line_nobody_timed_is_marked_as_a_guess(self):
        (guesses,) = _run(
            'out.push(document.querySelectorAll(".mv-line").map(function (n) {'
            ' return n.classList.contains("mv-guess"); }));'
        )

        assert guesses == [False, True, True]

    def test_a_line_whose_words_were_edited_falls_back_to_a_guess(self):
        edited = _FIELDS["Lines"].replace("Where are you", "Where on earth are you")

        (guess,) = _run(
            'out.push(document.querySelectorAll(".mv-guess").length);', Lines=edited
        )

        assert guess == 3

    def test_tapping_a_line_goes_there_and_plays_on(self):
        time, paused, after = _run(
            """click(".mv-line", 1); out.push(film().currentTime, film().paused);
               at(6.5); out.push(film().paused);"""
        )

        assert (time, paused, after) == (4, False, False)


class TestShadowing:
    def test_a_line_stops_at_its_end_and_leaves_the_turn_to_the_learner(self):
        turn, paused, marked = _run("""tab("shadow"); at(3.2);
               out.push(text("#mv-turn"), film().paused, all(".mv-on .mv-time")[0]);""")

        assert (turn, paused, marked) == ("Your turn: say it", True, "00:01")

    def test_line_by_line_goes_on_by_itself(self):
        (time,) = _run(
            'tab("shadow"); click(".mv-do"); at(3.2); due(); out.push(film().currentTime);'
        )

        assert time == 4

    def test_the_line_to_say_is_told_to_whoever_listens(self):
        told, turns, off = _run("""var lines = [], turns = 0;
               window.CustomEvent = CustomEvent = function (type, init) {
                 return {type: type, detail: init.detail};
               };
               document.addEventListener("movie:line", function (e) { lines.push(e.detail); });
               document.addEventListener("movie:turn", function () { turns += 1; });
               tab("shadow"); at(3.2);
               out.push(lines[lines.length - 1].text, turns);
               tab("subs"); out.push(lines[lines.length - 1].on);""")

        assert (told, turns, off) == ("Where are you going?", 1, False)


class TestDictation:
    def _check(self, typed, line=0):
        return _run(f"""tab("dict"); click(".mv-line", {line});
                enter(".mv-dict", {json.dumps(typed)});
                out.push(document.querySelectorAll(".mv-line")[{line}]
                  .querySelectorAll(".mv-right").map(function (n) {{ return n.textContent; }}),
                  text(".mv-score"));""")

    def test_the_lines_are_hidden_until_they_are_written(self):
        (first,) = _run('tab("dict"); out.push(all(".mv-en")[0]);')

        assert "Where" not in first

    def test_missed_words_are_told_from_right_ones(self):
        right, score = self._check("where are going")

        assert right == ["Where", "are", "going?"] and score == "3 of 4 words"

    @pytest.mark.parametrize("typed", ["i am twenty & <b>free</b>", "I'm 20 b free b"])
    def test_a_short_form_and_a_number_count_either_way(self, typed):
        right, _score = self._check(typed, line=2)

        assert right[:2] == ["I'm", "20"]

    def test_a_word_a_hint_was_taken_for_does_not_count(self):
        hint, score = _run(
            """tab("dict"); click(".mv-do", 1); out.push(text("#mv-hint"));
               enter(".mv-dict", "where are you going"); out.push(text(".mv-score"));"""
        )

        assert hint.startswith("W____") and score == "3 of 4 words"

    def test_show_it_gives_the_line_and_counts_none(self):
        (score,) = _run('tab("dict"); click(".mv-do", 2); out.push(text(".mv-score"));')

        assert score == "0 of 4 words"


class TestFillIn:
    def test_the_same_words_are_missing_each_time(self):
        count = 'tab("fill"); out.push(all(".mv-en"));'

        assert _run(count) == _run(count)

    def test_a_right_word_and_a_wrong_one(self):
        blanks, right, answer, score = _run("""tab("fill");
               out.push(document.querySelectorAll(".mv-blank").length);
               enter(".mv-blank", "nonsense", 0);
               var answer = text(".mv-answer");
               tab("subs"); tab("fill"); click(".mv-do", 1);
               enter(".mv-blank", answer.toUpperCase(), 0);
               out.push(document.querySelectorAll(".mv-blank.mv-right").length, answer,
                 text(".mv-count"));""")

        assert blanks >= 2 and right == 1 and answer
        assert score == f"1 of {blanks} blanks"

    def test_show_the_answers_fills_every_blank(self):
        left, answers, blanks = _run(
            """tab("fill"); var blanks = document.querySelectorAll(".mv-blank").length;
               click(".mv-do"); out.push(
                 document.querySelectorAll(".mv-blank").filter(function (b) { return !b.disabled; }).length,
                 all(".mv-answer").length, blanks);"""
        )

        assert left == 0 and answers == blanks


class TestListenFirst:
    def test_a_tap_shows_one_line(self):
        before, after = _run(
            """tab("listen"); out.push(all(".mv-en")[1]); click(".mv-line", 1);
               out.push(all(".mv-en"));"""
        )

        assert "Back" not in before
        assert after[1].startswith("Back") and "Where" not in after[0]


class TestTheBack:
    def test_it_shows_how_dictation_went_and_does_not_play(self):
        results, paused, tabs = run_page(
            _PAGE,
            _side(),
            'tab("dict"); enter(".mv-dict", "where are you going");',
            _side(back=True),
            'out.push(text("#mv-results"), film().paused !== false,'
            ' text(".mv-tab.mv-picked"));',
        )

        assert results == "Dictation: 4 of 4 words" and paused
        assert "Subtitles" in tabs

    def test_another_cards_results_are_not_shown(self):
        (results,) = run_page(
            _PAGE,
            _side(),
            'tab("dict"); enter(".mv-dict", "where are you going");',
            _side(back=True, ID="film-00099"),
            'out.push(text("#mv-results"));',
        )

        assert results == ""


class TestTheApp:
    def test_a_clip_the_app_cannot_play_is_said(self):
        (said,) = _run('fire(film(), "error"); out.push(text("#mv-problem"));')

        assert "Sound only" in said

    def test_omnias_language_changes_the_buttons(self):
        (tabs,) = _run(
            """document.dispatchEvent({type: "movie:language", detail: {lang: "vi"}});
               out.push(all(".mv-tab"));"""
        )

        assert "Phụ đề" in tabs[0] and "Chính tả" in tabs[2]

    def test_ankis_replay_plays_the_line_again(self):
        (time,) = _run("at(5); window.omniaReplay(); out.push(film().currentTime);")

        assert time == 4


def test_every_setting_of_the_card_is_used():
    source = _CARD["front"]
    block = source.split("===== end of settings =====")[0]
    defined = {
        row.split(":")[0].strip()
        for row in block.split("var CFG = {")[1].split("}")[0].splitlines()
        if ":" in row
    }

    assert defined and all(f"CFG.{name}" in source for name in defined)
