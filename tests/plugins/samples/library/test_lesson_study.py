"""What is read over a lesson card, and where the keyboard is afterwards, run in node.

The (i) and a figure open over the card (``lesson-study``). Closing them, however it is done, must
let the learner go on typing where they were: the first Space of what they type next would
otherwise reach the page, which used to hand the half-written part in. So must a Space typed after
a press beside the box, on every skill's cards. In Anki the reviewer's own shortcuts take the key
first: those are off while a box holds words (``focus``). Skips without node.
"""

from __future__ import annotations

import pytest

from tests.plugins.samples.library.ielts_page import (
    LESSON_PAGE,
    IeltsSample,
    run_page,
)
from tests.plugins.samples.library.listening_lesson import LESSON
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
function open() { hear(); pass(3000); hear(); pass(500); }
"""
_CARDS = {
    "Draft 1": ("writing", REPORT),
    "Fix 1": ("writing", REPORT),
    "Frame 2": ("writing", ESSAY),
    "Ask 1": ("speaking", TOPIC),
    "Talk 2": ("speaking", THEME),
    "Fill in": ("listening", LESSON),
    "Dictation": ("listening", LESSON),
}
_SAMPLES = {name: IeltsSample(f"ielts-{name}") for name in ("writing", "speaking")}
_SAMPLES["listening"] = IeltsSample("ielts-listening")


def _run(card: str, steps: str) -> list:
    name, note = _CARDS[card]
    side = _SAMPLES[name].side(card, False, note)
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
        [("Draft 1", ".lc-larger"), ("Draft 1", ".lc-info"), ("Ask 1", ".lc-info")],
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
        "card", ["Draft 1", "Frame 2", "Ask 1", "Fill in", "Dictation"]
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

    def test_the_sentence_to_correct_is_words_too(self):
        (seen,) = _run(
            "Fix 1",
            """open(); leaveBox(); pass(500); press(" "); pass(500); press(" ");
            out.push([at(), given(), document.querySelector(".lc-turn .lc-go").textContent]);""",
        )

        assert seen == ["box", 0, "Check"]

    def test_with_nothing_written_it_is_enter_as_before(self):
        held, asked = _run(
            "Ask 1",
            """open(); box().focus(); leaveBox(); out.push(holds()); pass(500); press(" ");
            out.push(given());""",
        )

        assert held is False and asked == 1

    def test_once_handed_in_ankis_keys_are_its_own_again(self):
        (held,) = _run(
            "Draft 1",
            """open(); box().focus(); type("The graph"); leaveBox(); pass(500); click(".lc-turn .lc-go"); out.push(holds());""",
        )

        assert held is False
