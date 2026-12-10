"""The answer panel's script: a choice fills the hidden typing box; a cue has the box inside it.

Nothing is graded here: a pick is sent to Python (never from Anki's previewer), and the cue's
inline input passes every keystroke on to the card's real box, which Anki compares.
"""

from __future__ import annotations

import json

from omnia.plugins.reviewing.word_mastery.overlay.answer import OVERLAY_LIB_JS

_PAGE = """
var focused = null;
Node.prototype.focus = function () { focused = this; };
// What a real input does with a dispatched event: its listeners run.
Node.prototype.dispatchEvent = function (ev) { fire(this, ev.type); return true; };
var timers = [];
setTimeout = function (cb) { timers.push(cb); return timers.length; };
make(document.body, "input", {id: "typeans"});
function picks() {
  return calls.filter(function (m) { return m.indexOf(":pick:") >= 0; });
}
"""

_CHOICE = {
    "panel": "choice",
    "kind": "choice",
    "card_id": 7,
    "flip_ms": 1000,
    "hide_type_box": True,
    "labels": {"right": "Right", "wrong": "Wrong"},
    "options": ["give in", "give up", "give out", "give away"],
    "correct": 1,
    "answer": "give up",
    "stack": False,
}


def _render(payload: dict) -> str:
    return f"window.omniaOverlay.render({json.dumps(payload)});"


_CLICK = """
var options = document.querySelectorAll(".omw-ov__option");
fire(options[%d], "click");
"""


class TestAChoice:
    def test_the_box_is_hidden_while_the_options_show(self, run_in_page):
        hidden, cleared = run_in_page(
            _PAGE,
            OVERLAY_LIB_JS,
            _render(_CHOICE),
            "out.push(document.body.classList.contains('omw-hide-typeans'));",
            "window.omniaOverlay.clear();",
            "out.push(document.body.classList.contains('omw-hide-typeans'));",
        )

        assert (hidden, cleared) == (True, False)

    def test_a_click_is_sent_as_a_pick_and_typed_into_the_box(self, run_in_page):
        sent, typed = run_in_page(
            _PAGE,
            OVERLAY_LIB_JS,
            _render(_CHOICE),
            _CLICK % 0,
            "out.push(picks()); out.push(document.getElementById('typeans').value);",
        )

        # The time from the panel drawn to the click rides along (ADR-094).
        [message] = sent
        prefix, _, elapsed = message.rpartition(":")
        assert prefix == "omnia:word_mastery:pick:0:7" and int(elapsed) >= 0
        assert typed == "give in"

    def test_a_card_without_a_box_is_left_alone(self, run_in_page):
        hidden, typed = run_in_page(
            _PAGE,
            OVERLAY_LIB_JS,
            _render({**_CHOICE, "hide_type_box": False}),
            _CLICK % 1,
            "out.push(document.body.classList.contains('omw-hide-typeans'));",
            "out.push(document.getElementById('typeans').value || '');",
        )

        assert (hidden, typed) == (False, "")


_CUE = {
    "panel": "hint",
    "kind": "cue",
    "card_id": 7,
    "flip_ms": 1000,
    "hide_type_box": False,
    "labels": {"hint": "Hint", "show_answer": "Show answer", "type_here": "Type"},
    "cue": "r _ _ _ _ _ _ _ t",
}

_INLINE = """
function inline() { return document.querySelector(".omw-ov__type"); }
function real() { return document.getElementById("typeans"); }
function hidden() { return document.body.classList.contains("omw-hide-typeans"); }
"""


class TestACue:
    def test_the_box_sits_on_the_hint_line_and_the_real_one_is_hidden(
        self, run_in_page
    ):
        line, hidden, cleared = run_in_page(
            _PAGE,
            OVERLAY_LIB_JS,
            _INLINE,
            _render(_CUE),
            "timers.forEach(function (cb) { cb(); });",
            "var cue = document.querySelector('.omw-ov__cue');",
            "out.push([cue.children.map(function (c) { return c.tagName; }),"
            " focused === inline()]);",
            "out.push(hidden());",
            "window.omniaOverlay.clear(); out.push(hidden());",
        )

        assert line == [["#TEXT", "INPUT"], True]  # the hint, then the box; focused
        assert (hidden, cleared) == (True, False)

    def test_the_real_box_stays_hidden_when_the_body_classes_are_reset(
        self, run_in_page
    ):
        # Anki's previewer sets the body's classes after the card's scripts run.
        shown, back = run_in_page(
            _PAGE,
            OVERLAY_LIB_JS,
            _INLINE,
            _render(_CUE),
            "document.body.className = 'card card2';",
            "out.push(real().style.display);",
            "window.omniaOverlay.clear(); out.push(real().style.display);",
        )

        assert shown == "none" and back != "none"

    def test_a_blank_in_the_hint_becomes_the_box(self, run_in_page):
        (parts,) = run_in_page(
            _PAGE,
            OVERLAY_LIB_JS,
            _render({**_CUE, "cue": "The ______ is in the street."}),
            "out.push(document.querySelector('.omw-ov__cue').children.map("
            " function (c) { return c.tagName === 'INPUT' ? '[box]' : c.textContent; }));",
        )

        assert parts == ["The ", "[box]", " is in the street."]

    def test_every_keystroke_goes_on_to_the_real_box(self, run_in_page):
        typed, events, back = run_in_page(
            _PAGE,
            OVERLAY_LIB_JS,
            _INLINE,
            "var seen = 0;",
            _render(_CUE),
            "real().addEventListener('input', function () { seen += 1; });",
            "inline().value = 'resil'; fire(inline(), 'input');",
            "out.push(real().value); out.push(seen);",
            # What fills the real box (Voice Answer) shows in the inline one.
            "real().value = 'resilient'; fire(real(), 'input'); out.push(inline().value);",
        )

        assert (typed, events, back) == ("resil", 1, "resilient")

    def test_enter_turns_the_card_over_as_the_real_box_does(self, run_in_page):
        (sent,) = run_in_page(
            _PAGE,
            OVERLAY_LIB_JS,
            _INLINE,
            _render(_CUE),
            "fire(inline(), 'keydown', {key: 'a'});",
            "fire(inline(), 'keydown', {key: 'Enter'}); out.push(calls);",
        )

        assert sent == ["ans"]

    def test_a_card_without_a_box_gets_the_hint_alone(self, run_in_page):
        hidden, boxes = run_in_page(
            "Node.prototype.focus = function () {};",
            OVERLAY_LIB_JS,
            _INLINE,
            _render(_CUE),
            "out.push(hidden()); out.push(document.querySelectorAll('input').length);",
        )

        assert (hidden, boxes) == (False, 0)


class TestTheTypeForm:
    def test_nothing_is_drawn_and_the_real_box_stays_visible(self, run_in_page):
        hidden, panels = run_in_page(
            _PAGE,
            OVERLAY_LIB_JS,
            "window.omniaOverlay.clear();",
            "out.push(document.body.classList.contains('omw-hide-typeans'));",
            "out.push(document.querySelectorAll('#omnia-mastery-overlay').length);",
        )

        assert (hidden, panels) == (False, 0)


class TestInAnkisPreviewer:
    def test_a_pick_shows_right_or_wrong_and_is_never_sent(self, run_in_page):
        sent, marked = run_in_page(
            _PAGE,
            OVERLAY_LIB_JS,
            _render({**_CHOICE, "preview": True}),
            _CLICK % 1,
            "timers.forEach(function (cb) { cb(); });",
            "out.push(calls);",
            "out.push(document.querySelectorAll('.omw-ov__option--right').length);",
        )

        # The flip after the pick is asked of the previewer, never the reviewer's op.
        assert sent == ["omnia_preview:flip"]
        assert marked == 1

    def test_enter_in_a_cue_turns_the_previewer_over(self, run_in_page):
        (sent,) = run_in_page(
            _PAGE,
            OVERLAY_LIB_JS,
            _INLINE,
            _render({**_CUE, "preview": True}),
            "fire(inline(), 'keydown', {key: 'Enter'}); out.push(calls);",
        )

        assert sent == ["omnia_preview:flip"]
