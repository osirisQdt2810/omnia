"""The keyboard of a lesson card, and what is read over it, run in node.

The (i) and a figure open over the card (``lesson-study``). Closing them, however it is done, must
let the learner go on typing where they were: the first Space of what they type next would
otherwise reach the page, which used to hand the half-written part in. So must a Space typed after
a press beside the box, on every skill's cards. In Anki the reviewer's own shortcuts take the key
first: those are off while a question is asked or something is open over the card (``focus``). The
keyboard is the shared block ``lesson-keys``. Skips without node.
"""

from __future__ import annotations

import pytest

from tests.plugins.samples.library.ielts_page import (
    LESSON_PAGE,
    IeltsSample,
    run_page,
)
from tests.plugins.samples.library.interview_lesson import CALL
from tests.plugins.samples.library.learning_quiz_page import CardTemplate
from tests.plugins.samples.library.listening_lesson import LESSON
from tests.plugins.samples.library.quiz_lesson import ROUND
from tests.plugins.samples.library.speaking_lesson import THEME, TOPIC
from tests.plugins.samples.library.writing_lesson import ESSAY, REPORT

#: A browser's focus: one element has it, and both hear of the change. ``at()`` says who has it,
#: ``type(text)`` types where the keyboard is, as the page and then the browser take each key.
_KEYBOARD = """
Node.prototype.focus = function () {
  var had = document.activeElement;
  if (had === this) return;
  document.activeElement = this;
  if (had && had !== document.body) fire(had, "blur");
  fire(this, "focus");
};
function leaveBox() { var had = document.activeElement; document.activeElement = document.body; if (had) fire(had, "blur"); }
function box() { return document.querySelector(".lc-field"); }
function at() { return document.activeElement === box() ? "box" : document.activeElement.className || "page"; }
function press(name) {
  var on = document.activeElement || document.body, taken = false;
  fire(on, "keydown", {key: name, preventDefault: function () { taken = true; }});
  if (taken) return;
  on = document.activeElement;
  if (on.tagName === "BUTTON" && (name === "Enter" || name === " ")) { document.activeElement = document.body; fire(on, "click"); }
  else if (on === box() && name.length === 1) { on.value += name; fire(on, "input"); }
}
function type(text) { text.split("").forEach(function (letter) { pass(20); press(letter); }); }
function given() { return sent.filter(function (s) { return s[0] === "answer"; }).length; }
function holds() { return sent.filter(function (s) { return s[0] === "focus"; }).pop()[1].held; }
function open() { if (document.getElementById("dynPlayer")) { hear(); pass(3000); hear(); } pass(500); }
"""
_CARDS = {
    "Draft 1": ("writing", REPORT),
    "Fix 1": ("writing", REPORT),
    "Frame 2": ("writing", ESSAY),
    "Ask 1": ("speaking", TOPIC),
    "Talk 2": ("speaking", THEME),
    "Fill in": ("listening", LESSON),
    "Dictation": ("listening", LESSON),
    "Question 2": ("interview", CALL),
}
_SAMPLES = {name: IeltsSample(f"ielts-{name}") for name in ("writing", "speaking")}
_SAMPLES["listening"] = IeltsSample("ielts-listening")
_SAMPLES["interview"] = IeltsSample("interview-speaking")
_SAMPLES["reading"] = IeltsSample("ielts-reading")
_SAMPLES["quiz"] = IeltsSample("learning-quiz")
_CARDS["Lesson"] = ("quiz", ROUND)
#: A round with a box from its first question.
_CARDS["Open lesson"] = (
    "quiz",
    {
        **ROUND,
        "Ideas": "## A | Why?<br>say: So.<br>check: So<br>## B | And?<br>answer: 2",
    },
)
_CARDS["Main idea"] = (
    "reading",
    {
        "ID": "RA-93",
        "Ideas": "<br>".join(
            [
                "## A | Paragraph A",
                "Rain has nowhere to go.",
                "heading: Nowhere to go",
                "## B | Paragraph B",
                "A garden drinks it.",
                "heading: A thirsty garden",
            ]
        ),
    },
)


def _run(card: str, steps: str, back: bool = False) -> list:
    name, note = _CARDS[card]
    sample = _SAMPLES[name]
    card = card.removeprefix("Open ").capitalize() if name == "quiz" else card
    if back:
        front = CardTemplate(sample.templates[card][0]).render(note)
        note = {**note, "FrontSide": front}
    side = sample.side(card, back, note)
    return run_page(LESSON_PAGE, _KEYBOARD, "omnia();", side, steps)


class TestTypingGoesOn:
    #: Opened with a press of the mouse (nothing has the keyboard then), or its button's Enter.
    _OPENED = {
        "mouse": "leaveBox(); click('{opener}');",
        "keyboard": "document.querySelector('{opener}').focus(); press('Enter');",
        "anki": "document.querySelector('{opener}').focus(); tell({{type: 'enter'}});",
    }
    _CLOSED = {
        "Esc": "press('Escape');",
        "its button": "press('Enter');",
        "beside it": "fire(document.querySelector('.lc-veil'), 'click');",
    }

    @pytest.mark.parametrize("closed", _CLOSED)
    @pytest.mark.parametrize("opened", _OPENED)
    @pytest.mark.parametrize(
        ("card", "opener"),
        [
            ("Draft 1", ".lc-larger"),
            ("Draft 1", ".lc-info"),
            ("Ask 1", ".lc-info"),
            ("Question 2", ".lc-larger"),
            ("Open lesson", ".lc-info"),
        ],
    )
    def test_after_the_figure_or_the_i_is_closed(self, card, opener, opened, closed):
        over, seen = _run(
            card,
            "open(); box().focus(); type('The graph');"
            + self._OPENED[opened].format(opener=opener)
            + "out.push(all('.lc-veil').length);"
            + self._CLOSED[closed]
            + "pass(500); type(' compares three'); pass(500);"
            "out.push([all('.lc-veil').length, at(), box() && box().value, given(), holds()]);",
        )

        assert over == 1
        assert seen == [0, "box", "The graph compares three", 0, True]

    def test_the_notes_of_a_talk_too(self):
        (seen,) = _run(
            "Talk 2",
            """hear(); pass(3000); box().focus(); type("lamp"); leaveBox(); click(".lc-info"); press("Escape");
            pass(500); type(" old"); out.push([at(), box().value, given()]);""",
        )

        assert seen == ["box", "lamp old", 0]

    def test_with_no_box_it_is_the_next_button_again(self):
        (seen,) = _run(
            "Ask 1",
            """open(); box().focus(); type("Jazz"); press("Enter"); pass(500); leaveBox();
            click(".lc-info"); press("Escape"); out.push(at());""",
        )

        assert "lc-wide" in seen


class TestSpaceNeverHandsIn:
    @pytest.mark.parametrize(
        "card",
        [
            "Draft 1",
            "Frame 2",
            "Ask 1",
            "Fill in",
            "Dictation",
            "Question 2",
            "Open lesson",
        ],
    )
    def test_beside_the_box_it_goes_on_with_the_words(self, card):
        held, seen, handed = _run(
            card,
            """open(); box().focus(); type("one"); leaveBox(); out.push(holds()); pass(500);
            type(" two"); pass(500); out.push([at(), box() && box().value, given()]);
            leaveBox(); pass(500); press("Enter"); out.push(given());""",
        )

        assert held is True, "Anki's own Space and letters stay off"
        assert seen == ["box", "one two", 0]
        assert handed == 1, "Enter still does"

    @pytest.mark.parametrize("card", ["Question 2", "Open lesson"])
    def test_words_in_the_box_are_never_thrown_away(self, card):
        """A 0 is typed like any sign, and "I said it aloud" hands in what is written."""
        nought, aloud = _run(
            card,
            """open(); box().focus(); type("one"); leaveBox(); pass(500); press("0");
            out.push([box().value, given(), all(".lc-instead kbd").length]);
            click(".lc-instead .lc-unsure", 0); out.push(sent.filter(function (s) { return s[0] === "answer"; })[0][1].text);""",
        )

        assert nought == [
            "one0",
            0,
            0,
        ], "typed, and no key is printed that does not work"
        assert aloud == "one0"

    def test_the_sentence_to_correct_is_words_too(self):
        (seen,) = _run(
            "Fix 1",
            """open(); leaveBox(); pass(500); press(" "); pass(500); press(" ");
            out.push([at(), given(), document.querySelector(".lc-turn .lc-go").textContent]);""",
        )

        assert seen == ["box", 0, "Check"]

    def test_with_nothing_written_it_is_enter_as_before(self):
        (asked,) = _run(
            "Ask 1",
            """open(); box().focus(); leaveBox(); pass(500); press(" "); out.push(given());""",
        )

        assert asked == 1

    def test_once_handed_in_ankis_keys_are_its_own_again(self):
        (held,) = _run(
            "Draft 1",
            """open(); box().focus(); type("The graph"); leaveBox(); pass(500); click(".lc-turn .lc-go"); out.push(holds());""",
        )

        assert held is False


class TestAnkisOwnKeys:
    """They are off while a question is asked, and on again once it is answered."""

    @pytest.mark.parametrize("card", [*_CARDS])
    def test_held_with_the_box_out_of_focus_until_it_is_answered(self, card):
        held, still, after = _run(
            card,
            """open(); leaveBox(); out.push(holds()); pass(500); click(".lc-body");
            out.push(holds());
            if (document.querySelector(".lc-option")) click(".lc-option");
            else if (box()) { box().focus(); type("one"); press("Enter"); pass(500); click(".lc-turn .lc-go"); }
            out.push(holds());""",
        )

        assert held is True and still is True
        # The talk is not over with its notes, and these answers close the question.
        assert after is (card == "Talk 2")

    def test_nor_while_the_keyboard_is_in_ankis_bars(self):
        (seen,) = _run(
            "Main idea",
            """open(); var seen = [holds()], here = false; document.hasFocus = function () { return here; };
            window.__lessonKeys.hold(); seen.push(holds()); here = true; window.__lessonKeys.hold(); seen.push(holds()); out.push(seen);""",
        )

        assert seen == [True, False, True]

    def test_not_while_the_opening_is_said(self):
        (ops,) = _run("Draft 1", "pass(400); out.push(sent.length);")

        assert ops == 1, "begin alone: Space and Enter skip it as Anki's own"

    def test_on_the_back_they_are_ankis_but_for_what_is_open_over_it(self):
        before, over, after, opener, opened = _run(
            "Draft 1",
            """var held = function () { var all = sent.filter(function (s) { return s[0] === "focus"; }); return all.length ? all.pop()[1].held : false; };
            out.push(held()); leaveBox(); click(".lc-info"); out.push(held()); press("Escape"); out.push(held());
            var n = document.querySelector(".lc-info"); n.focus(); fire(document.getElementById("lc"), "focusin"); pass(10); out.push(held());
            press("Enter"); out.push([all(".lc-veil").length, held()]);""",
            back=True,
        )

        assert (before, over, after) == (False, True, False)
        assert opener is True, "Enter would grade the card instead of opening it"
        assert opened == [1, True]


class TestANumberKey:
    def test_picks_in_reading(self):
        (seen,) = _run(
            "Main idea",
            "open(); press('2'); out.push([given(), sent.filter(function (s) { return s[0] === 'answer'; })[0][1].option]);",
        )

        assert seen == [1, 1]

    def test_picks_then_orders_in_the_quiz(self):
        (seen,) = _run(
            "Lesson",
            """open(); press("1"); pass(500); press("Enter"); pass(500); type("0.25"); pass(500); press("Enter"); pass(500);
            press("Enter"); pass(500); press("3"); press("1"); out.push([given(), all(".lc-nth"), at()]);""",
        )

        assert seen == [2, ["2", "1"], "page"], "the third line first, then the first"

    def test_nought_is_not_knowing_at_a_pick_and_a_digit_at_a_value(self):
        picked, value, shown = _run(
            "Lesson",
            """open(); press("0"); out.push([given(), document.querySelector(".lc-outcome b").textContent]); pass(500);
            press("Enter"); pass(500); leaveBox(); type("0.25"); out.push([given(), box().value, at()]);
            out.push(all(".lc-unsure kbd").length);""",
        )

        assert picked == [1, "✗ No answer"]
        assert value == [1, "0.25", "box"]
        assert shown == 0, "the key is not printed where it does not work"


class TestAnyOtherKey:
    @pytest.mark.parametrize("card", ["Draft 1", "Ask 1", "Fill in", "Dictation"])
    def test_goes_into_the_box_wherever_the_keyboard_was(self, card):
        (seen,) = _run(
            card,
            "open(); leaveBox(); type('Kerr'); out.push([at(), box().value, given()]);",
        )

        assert seen == ["box", "Kerr", 0]

    def test_r_plays_it_again_while_nothing_is_written(self):
        (seen,) = _run(
            "Fill in",
            """open(); leaveBox(); played = []; press("r"); pass(10); hear(); out.push([at() === "box", clips().length > 0]);""",
        )

        assert seen == [False, True]

    def test_and_is_a_letter_where_there_is_nothing_to_play(self):
        (seen,) = _run(
            "Draft 1",
            "open(); leaveBox(); type('rose'); out.push([at(), box().value]);",
        )

        assert seen == ["box", "rose"]
