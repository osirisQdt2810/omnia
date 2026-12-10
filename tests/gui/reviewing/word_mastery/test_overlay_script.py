"""The answer panel's script: a choice is graded in Python and fills the hidden typing box."""

from __future__ import annotations

import json

from omnia.plugins.reviewing.word_mastery.overlay.answer import OVERLAY_LIB_JS

_PAGE = """
Node.prototype.focus = function () {};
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
