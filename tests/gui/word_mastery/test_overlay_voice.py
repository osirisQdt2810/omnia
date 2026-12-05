"""The answer panel answered aloud: a spoken pick or word reaches the panel it was said to."""

from __future__ import annotations

import json

from omnia.plugins.reviewing.word_mastery.integration.answer_overlay import (
    OVERLAY_LIB_JS,
)

#: What the panel needs beyond the fake DOM: focus, and timers a test runs by hand.
_PAGE = """
Node.prototype.focus = function () {};
var timers = [];
setTimeout = function (cb) { timers.push(cb); return timers.length; };
function say(detail) { fire(document.body, "omnia-voice", {detail: detail}); }
function scores() {
  return calls.filter(function (m) { return m.indexOf(":score:") >= 0; });
}
"""

_CHOICE = {
    "panel": "choice",
    "kind": "choice",
    "card_id": 7,
    "flip_ms": 1000,
    "fill_type_box": False,
    "labels": {"right": "Right", "wrong": "Wrong"},
    "options": ["give in", "give up", "give out"],
    "correct": 1,
    "answer": "give up",
    "stack": False,
}
_TYPE = {
    "panel": "type",
    "kind": "produce",
    "card_id": 7,
    "flip_ms": 1000,
    "fill_type_box": False,
    "labels": {"placeholder": "", "check": "Check", "right": "Right", "wrong": "Wrong"},
}


def _render(payload: dict) -> str:
    return f"window.omniaOverlay.render({json.dumps(payload)});"


_OPTIONS = """
out.push(document.querySelectorAll(".omw-ov__option").map(function (b) {
  return b.className;
}));
out.push(scores());
"""


class TestAChoiceSaidAloud:
    def test_the_option_named_is_picked_and_scored(self, run_in_page):
        classes, sent = run_in_page(
            _PAGE,
            OVERLAY_LIB_JS,
            _render(_CHOICE),
            'say({card_id: 7, understood: true, dont_know: false, index: 0, text: "one"});',
            _OPTIONS,
        )

        assert classes == [
            "omw-ov__option omw-ov__option--wrong",
            "omw-ov__option omw-ov__option--right",
            "omw-ov__option",
        ]
        assert [m.split(":")[3:5] for m in sent] == [["0", "1"]]

    def test_i_dont_know_is_scored_wrong_without_a_pick(self, run_in_page):
        classes, sent = run_in_page(
            _PAGE,
            OVERLAY_LIB_JS,
            _render(_CHOICE),
            'say({card_id: 7, understood: true, dont_know: true, index: null, text: ""});',
            _OPTIONS,
        )

        assert "omw-ov__option--wrong" not in " ".join(classes)
        assert [m.split(":")[3:5] for m in sent] == [["0", "1"]]

    def test_an_answer_without_an_index_is_a_miss_not_a_stuck_card(self, run_in_page):
        classes, sent = run_in_page(
            _PAGE,
            OVERLAY_LIB_JS,
            _render(_CHOICE),
            "say({card_id: 7, understood: true, dont_know: false, index: null});",
            _OPTIONS,
        )

        assert "omw-ov__option--wrong" not in " ".join(classes)
        assert [m.split(":")[3:5] for m in sent] == [["0", "1"]]

    def test_an_answer_for_another_card_or_not_understood_is_ignored(self, run_in_page):
        _classes, sent = run_in_page(
            _PAGE,
            OVERLAY_LIB_JS,
            _render(_CHOICE),
            'say({card_id: 6, understood: true, index: 1, text: "two"});',
            'say({card_id: 7, understood: false, index: null, text: "banana"});',
            _OPTIONS,
        )

        assert sent == []

    def test_a_removed_panel_hears_nothing(self, run_in_page):
        (sent,) = run_in_page(
            _PAGE,
            OVERLAY_LIB_JS,
            _render(_CHOICE),
            "window.omniaOverlay.remove();",
            'say({card_id: 7, understood: true, index: 1, text: "two"});',
            "out.push(scores());",
        )

        assert sent == []


class TestAWordSaidIntoTheBox:
    def test_it_is_checked_as_if_typed(self, run_in_page):
        (checks,) = run_in_page(
            _PAGE,
            OVERLAY_LIB_JS,
            _render(_TYPE),
            'say({card_id: 7, understood: true, dont_know: false, text: "give up"});',
            "out.push(calls.filter(function (m) { return m.indexOf('\"check\"') >= 0; }));",
        )

        (message,) = checks
        data = json.loads(message[len("omnia:") :])["data"]
        assert (data["typed"], data["card_id"]) == ("give up", 7)

    def test_nothing_said_is_an_empty_check(self, run_in_page):
        (checks,) = run_in_page(
            _PAGE,
            OVERLAY_LIB_JS,
            _render(_TYPE),
            'say({card_id: 7, understood: true, dont_know: true, text: ""});',
            "out.push(calls.filter(function (m) { return m.indexOf('\"check\"') >= 0; }));",
        )

        assert json.loads(checks[0][len("omnia:") :])["data"]["typed"] == ""
