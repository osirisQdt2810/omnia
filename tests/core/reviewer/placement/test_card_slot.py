"""``core/reviewer/placement/card_slot``: a place a card template keeps for a widget, else a corner.

The script (``web/card_slot.js``) runs in node over ``tests/fake_dom.js``. Anki replaces ``#qa``
for every card and side; the test does the same and tells the observer, as the browser would.
"""

from __future__ import annotations

from omnia.core.reviewer.placement.card_slot import (
    CARD_SLOT,
    FALLBACK_CORNER,
    SLOT_JS,
    SLOT_PLACEMENTS,
    CardSlot,
)
from omnia.core.reviewer.placement.corner import CORNERS


class TestCardSlot:
    def test_the_markup_a_template_keeps_the_place_with(self):
        assert CardSlot("thread_view").html == (
            '<span class="omnia-slot" data-omnia="thread_view"></span>'
        )

    def test_the_slot_is_the_default_and_falls_back_to_the_top_left(self):
        # Clear of Grading Status' label, which a stored top_right corner keeps there.
        assert SLOT_PLACEMENTS.values == (CARD_SLOT, *CORNERS)
        assert FALLBACK_CORNER == "top_left"
        assert CardSlot.placement(CARD_SLOT) == {"slot": True, "corner": "top_left"}

    def test_a_chosen_corner_is_kept_whatever_the_template_holds(self):
        assert CardSlot.placement("bottom_left") == {
            "slot": False,
            "corner": "bottom_left",
        }

    def test_an_unknown_value_reads_as_the_slot(self):
        # ADR-024: a synced value this build does not know is translated, never refused.
        assert CardSlot.placement("middle") == {"slot": True, "corner": "top_left"}
        assert CardSlot.placement(None)["slot"] is True


#: A card webview: Anki's #qa holding a card with a slot in its top row, and a widget built by
#: its own script on <body>.
_PAGE = """
var qa = make(document.body, "div", {id: "qa"});
function card(withSlot) {
  qa.children.slice().forEach(function (c) { qa.removeChild(c); });
  var top = make(qa, "div", {class: "iv-top"});
  make(top, "span", {class: "chip"}, "Section");
  if (withSlot) { make(top, "span", {class: "omnia-slot", "data-omnia": "thread_view"}); }
  make(top, "span", {class: "omnia-slot", "data-omnia": "other"});
  mutated(qa);
  return top;
}
var widget = make(document.body, "div", {id: "w"});
var told = [];
function where() {
  var p = widget.parentNode;
  return !documentElement.contains(widget) ? "nowhere" : p === document.body ? "body"
    : p.getAttribute("data-omnia") === "thread_view" ? "slot" : "elsewhere";
}
function snap(label) {
  out.push({label: label, where: where(), told: told.slice(), lib: !!window.omniaSlot,
    watching: observers.length});
}
function place() { window.omniaSlot.place("thread_view", widget, function (s) { told.push(s); }); }
"""


class TestTheScript:
    def test_a_widget_goes_into_its_slot_and_not_another_plugins(self, run_in_page):
        (state,) = run_in_page(_PAGE, SLOT_JS, "card(true);", "place();", 'snap("x");')
        assert (state["where"], state["told"]) == ("slot", [True])

    def test_without_a_slot_it_stays_on_body_for_the_corner(self, run_in_page):
        (state,) = run_in_page(_PAGE, SLOT_JS, "card(false);", "place();", 'snap("x");')
        assert (state["where"], state["told"]) == ("body", [False])

    def test_it_follows_every_redraw_of_the_card(self, run_in_page):
        # Placed on the old card, then Anki draws the next one (the order of a slow redraw).
        next_card, no_slot, slot_again = run_in_page(
            _PAGE,
            SLOT_JS,
            "card(true);",
            "place();",
            "card(true);",
            'snap("next card");',
            "card(false);",
            'snap("a card without a slot");',
            "card(true);",
            'snap("a slot again");',
        )
        assert next_card["where"] == "slot"
        assert no_slot["where"] == "body"
        assert slot_again["where"] == "slot"
        assert slot_again["told"] == [True, True, False, True]

    def test_a_template_that_rebuilds_its_row_gets_the_widget_back(self, run_in_page):
        # The card's own script replaces the row the slot is in; #qa's children stay.
        state = run_in_page(
            _PAGE,
            SLOT_JS,
            "card(true);",
            "place();",
            "var top = qa.children[0];",
            "top.parentNode.removeChild(top);",
            "make(make(qa, 'div', {class: 'iv-top'}), 'span',"
            " {class: 'omnia-slot', 'data-omnia': 'thread_view'});",
            "mutated(qa);",
            'snap("rebuilt");',
            "out.push({subtree: observers[0].options.subtree === true});",
        )
        assert (state[0]["where"], state[1]) == ("slot", {"subtree": True})

    def test_the_library_is_defined_once(self, run_in_page):
        (state,) = run_in_page(
            _PAGE,
            SLOT_JS,
            "var first = window.omniaSlot;",
            SLOT_JS,
            "out.push({same: window.omniaSlot === first});",
        )
        assert state == {"same": True}

    def test_release_stops_watching_and_takes_the_library_away(self, run_in_page):
        released, redrawn = run_in_page(
            _PAGE,
            SLOT_JS,
            "card(true);",
            "place();",
            'window.omniaSlot.release("thread_view");',
            'snap("released");',
            "card(true);",
            'snap("redrawn");',
        )
        assert (released["lib"], released["watching"]) == (False, 0)
        # Nothing puts the widget back once released: its own script removes it.
        assert redrawn["where"] == "nowhere"
        assert redrawn["told"] == [True]
