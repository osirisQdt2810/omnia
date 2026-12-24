"""The shipped page script (``gui/samples/sample/ielts/band_estimate/web/band.js``), run in
node over the shared fake page, drawing the views the real ``BlockLabels`` builds.
"""

from __future__ import annotations

import json

import omnia.gui.samples.sample.ielts.band_estimate as page
from omnia.gui.shell.kit.assets import read_asset
from omnia.plugins.samples.sample.ielts.band_estimate.estimating.criteria import (
    CriteriaSet,
)
from omnia.plugins.samples.sample.ielts.band_estimate.estimating.reply import (
    BandEstimate,
    Fault,
)
from omnia.plugins.samples.sample.ielts.band_estimate.reviewer.labels import BlockLabels

_JS = read_asset(page.__file__, "web", "band.js")
#: A page whose Python answers with ``reply``, and the card's own rubric beside the slot.
_PAGE = """
var sent = [], reply = {ok: true}, taps = 0;
pycmd = function (msg, cb) {
  sent.push(JSON.parse(msg.slice("omnia:".length)));
  if (cb) { cb(reply); }
};
function ops() { return sent.map(function (m) { return m.op; }); }
var rubric = make(document.body, "button", {class: "ie-cell"});
rubric.addEventListener("click", function () { taps++; });
var slot = make(document.body, "div", {class: "omnia-slot", "data-omnia": "band_estimate"});
function words(cls) {
  return slot.querySelectorAll("." + cls).map(function (n) { return n.textContent; });
}
function said(on, index) {
  document.dispatchEvent({type: "ielts:answer",
    detail: {on: on, index: index, part: 1, question: "Q" + index + "?"}});
}
"""
_FRONT = 'window.omniaBandEstimate.front({card_id: 7, chip: "Listening"});'
_BACK = "window.omniaBandEstimate.back({card_id: 7});"


def _done() -> dict:
    criteria = CriteriaSet.speaking()
    estimate = BandEstimate(
        {"fc": 6, "lr": 6, "gra": 7},
        {"fc": "Stays on topic.", "lr": "", "gra": "<b>Mostly</b> right."},
        (Fault("people loves", "people love", "agreement"),),
    )
    return BlockLabels(7, spoken=True).done(estimate, criteria)


class TestTheBack:
    def test_it_asks_what_to_show_with_the_written_answer(self, run_in_page):
        (state,) = run_in_page(
            _PAGE,
            'make(document.body, "div", {id: "ie-yours"}, "My essay.");',
            _JS,
            _BACK,
            "out.push(sent);",
        )
        assert state == [
            {
                "plugin": "band_estimate",
                "op": "state",
                "data": {"card_id": 7, "text": "My essay."},
            }
        ]

    def test_the_cards_nothing_written_line_is_no_answer(self, run_in_page):
        (text,) = run_in_page(
            _PAGE,
            'make(document.body, "div", {id: "ie-yours", class: "ie-empty"}, "Nothing");',
            _JS,
            _BACK,
            "out.push(sent[0].data.text);",
        )
        assert text == ""

    def test_the_button_asks_for_the_estimate(self, run_in_page):
        (state,) = run_in_page(
            _PAGE,
            _JS,
            f"reply.view = {json.dumps(BlockLabels(7, False).ready())};",
            _BACK,
            f"reply.view = {json.dumps(BlockLabels(7, False).running())};",
            """
            fire(slot.querySelector(".omnia-band-button"), "click");
            out.push({ops: ops(), message: words("omnia-band-message"),
                      buttons: words("omnia-band-button")});
            """,
        )
        assert state["ops"] == ["state", "estimate"]
        assert state["message"] == ["Estimating…"] and state["buttons"] == []

    def test_the_button_can_be_pressed_again_when_no_view_comes_back(self, run_in_page):
        (disabled,) = run_in_page(
            _PAGE,
            _JS,
            f"reply.view = {json.dumps(BlockLabels(7, False).ready())};",
            _BACK,
            """
            reply = {ok: false};
            var button = slot.querySelector(".omnia-band-button");
            fire(button, "click");
            out.push(button.disabled);
            """,
        )
        assert disabled is False

    def test_an_estimate_is_drawn_as_text_with_what_was_not_judged(self, run_in_page):
        (state,) = run_in_page(
            _PAGE,
            _JS,
            _BACK,
            f"window.omniaBandEstimate.show({json.dumps(_done())});",
            """
            out.push({title: words("omnia-band-title"), bands: words("omnia-band-value"),
                      reasons: words("omnia-band-reason"), faults: words("omnia-band-fault"),
                      bold: slot.querySelectorAll("b").length, taps: taps, ops: ops()});
            """,
        )
        assert state["title"] == ["AI estimate, not an official score"]
        assert state["bands"] == ["6.5", "6", "6", "7", "–"]
        assert "<b>Mostly</b> right." in state["reasons"]
        assert state["bold"] == 5
        assert "people loves" in state["faults"][0]
        # It never rates for the learner, and reports nothing.
        assert state["taps"] == 0 and state["ops"] == ["state"]

    def test_another_cards_view_is_not_drawn(self, run_in_page):
        view = json.dumps({**_done(), "card_id": 8})
        (drawn,) = run_in_page(
            _PAGE,
            _JS,
            _BACK,
            f"window.omniaBandEstimate.show({view}); out.push(slot.children.length);",
        )
        assert drawn == 0

    def test_a_template_without_the_place_gets_nothing(self, run_in_page):
        (sent,) = run_in_page(
            _PAGE,
            "document.body.removeChild(slot);",
            _JS,
            _BACK,
            "out.push(sent.length);",
        )
        assert sent == 0


class TestTheFront:
    def test_an_answer_is_passed_on_with_a_chip_while_it_is_heard(self, run_in_page):
        (state,) = run_in_page(
            _PAGE,
            _JS,
            # Injected again on every show: it must not listen twice.
            _JS,
            _FRONT,
            """
            said(true, 0);
            var during = words("omnia-band-chip");
            said(false, 0);
            out.push({during: during, after: words("omnia-band-chip"), sent: sent});
            """,
        )
        assert state["during"] == ["Listening"] and state["after"] == []
        assert [m["op"] for m in state["sent"]] == ["start", "stop"]
        assert state["sent"][0]["data"] == {
            "card_id": 7,
            "index": 0,
            "part": 1,
            "question": "Q0?",
        }

    def test_no_chip_when_it_is_not_being_heard(self, run_in_page):
        (chips,) = run_in_page(
            _PAGE,
            _JS,
            _FRONT,
            'reply = {ok: false}; said(true, 0); out.push(words("omnia-band-chip"));',
        )
        assert chips == []

    def test_before_a_front_and_on_a_back_nothing_is_sent(self, run_in_page):
        (sent,) = run_in_page(
            _PAGE,
            _JS,
            "said(true, 0);",
            _FRONT,
            _BACK,
            "said(true, 1); out.push(ops());",
        )
        assert sent == ["state"]
