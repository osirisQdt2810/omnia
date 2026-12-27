"""What a lesson card keeps when it is drawn again, or left and gone back to, run in node.

Anki draws the card on screen again whenever a note is added or edited, and closes it when the
learner goes to the deck list. What they wrote must be there afterwards: the parts handed in and
the words in the box, with nothing read out a second time. The shared block (``lesson-attempt``,
used by ``lesson-core``) does it for every skill; a card of each is drawn again here, and Movie's,
which has a script of its own and the same Omnia behind it. Skips without node.
"""

from __future__ import annotations

import json

import pytest

import tests.plugins.samples.library.test_movie_listening_card as movie
from tests.plugins.samples.library.ielts_page import (
    LESSON_PAGE,
    IeltsSample,
    run_page,
)
from tests.plugins.samples.library.learning_quiz_page import CardTemplate
from tests.plugins.samples.library.listening_lesson import LESSON
from tests.plugins.samples.library.speaking_lesson import THEME, TOPIC
from tests.plugins.samples.library.writing_lesson import ESSAY, REPORT

#: ``reopen()``: the page was closed meanwhile, and only its session storage is left.
#: ``again(reps)``: the same card in another showing.
_PLAY = """
function words(selector) { var n = document.querySelector(selector); return n ? n.textContent.trim() : ""; }
function box() { return document.querySelector(".lc-field"); }
function fill(text) { box().value = text; fire(box(), "input"); }
function check() { pass(400); click(".lc-go"); pass(10); }
function open() { hear(); pass(3000); hear(); }
function reopen() { delete window.__lessonAttempts; delete window.__lessonLast; played = []; sent = []; }
function again(reps) { window.omniaCard = {card_id: 77, reps: reps}; }
function here() { return {begun: document.querySelector("#lc").classList.contains("lc-begun"), box: box() ? box().value : null,
  heard: clips(), ops: ops(), notice: words(".lc-notice"), question: words(".lc-question")}; }
"""
#: Omnia as it is: the marks are its own, kept for the showing, and told when the page begins.
_OMNIA = """
var kept = {};
omnia({
  begin: function () { return {ok: true, voice: VOICE, auto: false, teacher: true,
    marks: Object.keys(kept).map(function (i) { return kept[i]; })}; },
  answer: function (d) {
    kept[d.index] = {index: d.index, right: d.right, heard: d.text, option: d.option, free: FREE, own: false, pending: false,
      ticks: FREE ? [true, true, true] : [], grade: "Good", percent: 100, note: null};
    return {ok: true, mark: kept[d.index]};
  }
});
"""
_SAMPLES = {
    name: IeltsSample(f"ielts-{name}")
    for name in ("writing", "speaking", "listening", "reading")
}
_NOTES = {
    "Draft 2": ("writing", ESSAY),
    "Draft 1": ("writing", REPORT),
    "Fix 1": ("writing", REPORT),
    "Ask 1": ("speaking", TOPIC),
    "Talk 2": ("speaking", THEME),
    "Fill in": ("listening", LESSON),
    "Dictation": ("listening", LESSON),
}


def _omnia(*, voice: bool = False, free: bool = True) -> str:
    return _OMNIA.replace("VOICE", str(voice).lower()).replace(
        "FREE", str(free).lower()
    )


def _side(card: str, back: bool = False, **fields) -> str:
    name, note = _NOTES[card]
    sample, note = _SAMPLES[name], {**note, **fields}
    if back:
        note["FrontSide"] = CardTemplate(sample.templates[card][0]).render(note)
    return sample.side(card, back, note)


def _run(*chunks: str) -> list:
    return run_page(LESSON_PAGE, _PLAY, *chunks)


class TestAParagraphHalfWritten:
    _HALF = """open(); fill("My introduction."); check(); check(); fill("Admittedly, a\\n\\nban");"""

    @pytest.mark.parametrize("left", ["played = []; sent = [];", "reopen();"])
    @pytest.mark.parametrize("omnia", [_omnia(), ""], ids=["omnia", "phone"])
    def test_drawn_again_or_gone_back_to_it_goes_on(self, omnia, left):
        now, ready, parts = _run(
            omnia,
            _side("Draft 2"),
            self._HALF,
            left,
            _side("Draft 2"),
            """out.push(here()); out.push(document.querySelector(".lc-go").disabled);
            out.push(all(".lc-so-far"));""",
        )

        assert now["begun"] and now["question"] == "Body 1"
        assert now["box"] == "Admittedly, a\n\nban"
        assert now["heard"] == [] and now["notice"] == ""
        assert ready is False, "Check is there at once"
        assert parts == ["My introduction."]
        if omnia:
            assert now["ops"][0] == "begin" and now["ops"][-1] == "ask"

    def test_it_is_kept_with_every_key_even_before_the_first_check(self):
        (now,) = _run(
            _omnia(),
            _side("Draft 1"),
            'open(); fill("The"); fill("The gr"); reopen();',
            _side("Draft 1"),
            "out.push(here());",
        )

        assert now["box"] == "The gr" and now["heard"] == []

    def test_the_verdict_being_read_stays_on_the_screen(self):
        (seen,) = _run(
            _omnia(),
            _side("Draft 2"),
            'open(); fill("My introduction."); check();',
            _side("Draft 2"),
            'out.push([words(".lc-label"), words(".lc-mine"), ops().slice(-1)]);',
        )

        assert seen == [
            "Paragraph 1 of 4 · Introduction",
            "My introduction.",
            ["shown"],
        ]

    def test_once_the_card_was_turned_over_it_starts_afresh(self):
        (now,) = _run(
            _omnia(),
            _side("Draft 2"),
            self._HALF,
            _side("Draft 2", back=True),
            "kept = {}; played = [];",
            _side("Draft 2"),
            "var first = here(); open(); first.box = box().value; out.push(first);",
        )

        assert now["begun"] is False and now["box"] == ""

    def test_another_showing_starts_afresh(self):
        (begun,) = _run(
            _omnia(),
            _side("Draft 2"),
            self._HALF,
            "kept = {}; again(1); reopen();",
            _side("Draft 2"),
            "out.push(here().begun);",
        )

        assert begun is False

    def test_another_card_meanwhile_costs_nothing(self):
        (now,) = _run(
            _omnia(),
            _side("Draft 2"),
            self._HALF,
            "kept = {}; window.omniaCard = {card_id: 78, reps: 0};",
            _side("Fix 1"),
            "open(); window.omniaCard = {card_id: 77, reps: 0}; kept = {0: {index: 0, right: true,"
            ' heard: "My introduction.", option: null, free: true, ticks: [true, true, true], grade: "Good"}};',
            _side("Draft 2"),
            "out.push(here());",
        )

        assert now["box"] == "Admittedly, a\n\nban"

    def test_with_voice_on_nobody_listens_over_the_words(self):
        asked, empty = _run(
            _omnia(voice=True),
            _side("Draft 2"),
            self._HALF + "sent = [];",
            _side("Draft 2"),
            """var asked = function () { return sent.filter(function (s) { return s[0] === "ask"; }).pop()[1]; };
            out.push(asked()); fill(""); click(".lc-parts .lc-row"); check(); out.push(asked());""",
        )

        assert asked == {"card_id": 77, "index": 1, "typed": True}
        assert empty == {"card_id": 77, "index": 1}


class TestWhenItCannotGoOn:
    def test_an_edited_note_starts_again_with_the_words_kept(self):
        """Its parts ask other things now, so the marks are gone; the learner's text is not."""
        edited = ESSAY["Ideas"].replace(
            "job: The side you do not", "job: The one you do not"
        )
        now, second = _run(
            _omnia(),
            _side("Draft 2"),
            TestAParagraphHalfWritten._HALF + "kept = {};",
            _side("Draft 2", Ideas=edited),
            """var now = here(); out.push(now); check(); check(); out.push([box().value, words(".lc-notice")]);""",
        )

        assert now["notice"] == (
            "This lesson starts again. What you wrote is still in the boxes."
        )
        assert now["question"] == "Introduction" and now["box"] == "My introduction."
        assert second == ["Admittedly, a\n\nban", ""], "said once"

    def test_an_answer_omnia_no_longer_has_goes_back_to_its_box(self):
        (now,) = _run(
            _omnia(),
            _side("Draft 2"),
            TestAParagraphHalfWritten._HALF + "kept = {};",
            _side("Draft 2"),
            "out.push(here());",
        )

        assert now["notice"].startswith("This lesson starts again.")
        assert now["question"] == "Introduction" and now["box"] == "My introduction."


class TestTheOtherSkills:
    @pytest.mark.parametrize("card", ["Fill in", "Dictation"])
    def test_listening_keeps_the_word_and_asks_at_once(self, card):
        (now,) = _run(
            _omnia(free=False),
            _side(card),
            'pass(3000); hear(); write("wrong"); check(); hear(); fill("half a"); reopen();',
            _side(card),
            "out.push(here());",
        )

        assert now["box"] == "half a" and now["heard"] == []
        assert now["ops"][0] == "begin" and now["ops"][-1] == "ask"

    def test_listening_interrupted_plays_that_part_again(self):
        """Not heard out, it has not been asked: its audio, never the narrator's words."""
        (now,) = _run(
            _omnia(free=False),
            _side("Fill in"),
            'pass(3000); hear(); write("wrong"); check(); reopen();',
            _side("Fill in"),
            "hear(); out.push(here());",
        )

        assert now["heard"] and now["ops"][-1] == "ask"
        assert not any("n0" in clip for clip in now["heard"])

    def test_reading_goes_on_at_the_question_it_was_at(self):
        ideas = "<br>".join(
            [
                "## A | One",
                "First sentence.",
                "* The one that counts.",
                "find: What matters.",
                "## B | Two",
                "* It rains.",
                "Another one.",
                "find: The weather.",
            ]
        )
        side = _SAMPLES["reading"].side(
            "Find the sentence", False, {"ID": "RA-92", "Ideas": ideas}
        )
        before, after = _run(
            _omnia(free=False),
            side,
            """fire(document.querySelectorAll(".lc-choose")[0], "click"); check();
            var state = function () { return [all(".lc-result"), document.querySelectorAll(".lc-item").findIndex(
              function (n) { return n.classList.contains("lc-now"); }), words(".lc-notice")]; };
            out.push(state()); reopen();""",
            side,
            "out.push(state());",
        )

        assert before == after and before[1] == 1

    def test_speaking_does_not_repeat_the_examiner(self):
        (now,) = _run(
            _omnia(),
            _side("Ask 1"),
            'open(); fill("I like jazz."); check(); check(); hear(); fill("Every"); reopen();',
            _side("Ask 1"),
            "out.push(here());",
        )

        assert now["box"] == "Every" and now["heard"] == [] and now["begun"]

    def test_a_talk_keeps_its_notes_and_says_why_it_starts_over(self):
        prepare, talk = _run(
            _omnia(),
            _side("Talk 2"),
            """hear(); pass(3000); var notes = document.querySelector(".lc-notes");
            notes.value = "lamp"; fire(notes, "input"); reopen();""",
            _side("Talk 2"),
            """var now = function () { return [document.querySelector(".lc-notes").value, words(".lc-big-time"),
              words(".lc-right-side").indexOf("starts over") >= 0, clips()]; };
            out.push(now()); click(".lc-wide"); pass(30000); reopen();""",
            _side("Talk 2"),
            "out.push(now());",
        )

        assert prepare == ["lamp", "1:00", False, []]
        assert talk == ["lamp", "1:00", True, []]

    def test_movies_lines_come_back_from_omnia_as_before(self):
        mark = {"index": 0, "right": True, "heard": "When is lunch served?"}
        begun = json.dumps({"ok": True, "voice": False, "auto": False, "marks": [mark]})
        first, again = run_page(
            movie._PAGE,
            f"omnia({{begin: function (d) {{ return d.exercise === 'dict' ? {begun} : {{ok: true, marks: []}}; }}}});",
            movie._side(),
            'mode("dict"); out.push([lit(), text(".mv-line .mv-en")]);',
            "delete window.__mvLast;",
            movie._side(),
            'mode("dict"); out.push(all(".mv-line")[0]);',
        )

        assert first == ["00:01 ✓", "When is lunch served?"]
        # Answered before: the card goes on to the next line, and this one is a row again.
        assert again.startswith("00:01 ✓When is lunch served?")
