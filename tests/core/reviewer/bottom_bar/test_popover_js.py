"""The bar's popovers in the CARD webview (``bottom_bar/web/popover.js``), run in node.

The page holds a plugin's panel the way Grading Status draws it: its own element, marked
``data-omnia-panel``, hidden by ``POPOVER_CSS`` until the popover opens it.
"""

from __future__ import annotations

from omnia.core.reviewer.bottom_bar import POPOVER_CSS
from omnia.core.reviewer.bottom_bar.popover import Popover

_CARD = """
window.innerWidth = 1000;
var qa = make(document.body, "div", {id: "qa"}, "The card");
var panel = make(document.body, "div", {id: "omnia-grading-status", "data-omnia-panel": "grading_status"});
panel._width = 290;
var inside = make(panel, "div", {class: "omnia-gs__title"}, "This card will be graded");
function tipNode() { return document.getElementById("omnia-bar-tip"); }
function snap(label) {
  var tip = tipNode();
  out.push({
    label: label,
    open: panel.hasAttribute("data-omnia-open"),
    left: panel.style.left || null,
    tip: tip ? {text: tip.textContent, shown: tip.style.display === "block", left: tip.style.left} : null,
    listeners: docListeners.length,
    lib: !!window.omniaBarPopover,
    tipStyle: !!document.getElementById("omnia-bar-tip-style"),
  });
}
"""
_PANEL = "grading_status"


def _snap(label: str) -> str:
    return f'snap("{label}");'


class TestThePanel:
    def test_hovering_opens_it_above_the_button_and_leaving_closes_it(
        self, run_in_page
    ):
        peeked, left = run_in_page(
            _CARD,
            Popover.peek_js(_PANEL, 0.084),
            _snap("peeked"),
            Popover.unpeek_js(_PANEL),
            _snap("left"),
        )
        assert (peeked["open"], peeked["left"]) == (True, "84px")
        assert left["open"] is False

    def test_a_zoomed_card_webview_still_places_it_above_the_button(self, run_in_page):
        # View → Zoom In zooms the card webview only: 1000 px of window are 800 CSS px there.
        (state,) = run_in_page(
            _CARD, "window.innerWidth = 800;", Popover.peek_js(_PANEL, 0.1), _snap("x")
        )
        assert (
            state["left"] == "80px"
        )  # 10% of the way across, as the button is in the bar

    def test_it_never_runs_past_either_edge(self, run_in_page):
        right, left = run_in_page(
            _CARD,
            Popover.peek_js(_PANEL, 0.9),
            _snap("right"),
            Popover.close_js(),
            Popover.peek_js(_PANEL, 0.002),
            _snap("left"),
        )
        assert right["left"] == f"{1000 - 290 - 8}px"
        assert left["left"] == "8px"

    def test_a_click_keeps_it_open_until_a_second_click(self, run_in_page):
        pinned, kept, unpinned = run_in_page(
            _CARD,
            Popover.peek_js(_PANEL, 0.084),
            Popover.pin_js(_PANEL, 0.084),
            _snap("pinned"),
            Popover.unpeek_js(_PANEL),
            _snap("pointer left"),
            Popover.pin_js(_PANEL, 0.084),
            _snap("clicked again"),
        )
        assert (pinned["open"], kept["open"], unpinned["open"]) == (True, True, False)

    def test_esc_and_a_click_outside_close_it_and_a_click_inside_does_not(
        self, run_in_page
    ):
        esc, inside, outside = run_in_page(
            _CARD,
            Popover.pin_js(_PANEL, 0.084),
            'fire(document.body, "keydown", {key: "Escape"});',
            _snap("esc"),
            Popover.pin_js(_PANEL, 0.084),
            "fire(inside, 'click');",
            _snap("inside"),
            "fire(qa, 'click');",
            _snap("outside"),
        )
        assert [esc["open"], inside["open"], outside["open"]] == [False, True, False]

    def test_a_pin_outlives_no_panel_taken_off_the_page(self, run_in_page):
        # Card A pins the panel; card B has nothing to say, so the plugin removes its element
        # before the next card's close; card C draws it again: one click opens it.
        after_close, without_close = run_in_page(
            _CARD,
            Popover.pin_js(_PANEL, 0.084),
            "panel.parentNode.removeChild(panel);",
            Popover.close_js(),
            "document.body.appendChild(panel);",
            Popover.pin_js(_PANEL, 0.084),
            _snap("after the next card's close"),
            "panel.parentNode.removeChild(panel); panel.removeAttribute('data-omnia-open');",
            "document.body.appendChild(panel);",
            Popover.pin_js(_PANEL, 0.084),
            _snap("redrawn without a close in between"),
        )
        assert after_close["open"] is True
        assert without_close["open"] is True

    def test_a_panel_that_is_not_on_the_page_is_not_kept(self, run_in_page):
        (state,) = run_in_page(
            _CARD,
            Popover.pin_js("voice_answer", 0.084),
            Popover.pin_js(_PANEL, 0.084),
            _snap("x"),
        )
        assert state["open"] is True  # the missing panel left nothing pinned behind


class TestTheTip:
    def test_a_tip_is_shown_above_the_bar_as_text_and_hidden_again(self, run_in_page):
        shown, hidden = run_in_page(
            _CARD,
            Popover.tip_js("Answer by voice <Ctrl+Shift+R>", 0.084),
            _snap("shown"),
            Popover.untip_js(),
            _snap("hidden"),
        )
        assert shown["tip"]["text"] == "Answer by voice <Ctrl+Shift+R>"
        assert (shown["tip"]["shown"], shown["tip"]["left"]) == (True, "84px")
        assert hidden["tip"]["shown"] is False

    def test_opening_a_panel_hides_the_tip(self, run_in_page):
        (state,) = run_in_page(
            _CARD,
            Popover.tip_js("x", 0.001),
            Popover.peek_js(_PANEL, 0.084),
            _snap("x"),
        )
        assert state["tip"]["shown"] is False


class TestClosingEverything:
    def test_close_shuts_the_panels_and_the_tip(self, run_in_page):
        (state,) = run_in_page(
            _CARD,
            Popover.pin_js(_PANEL, 0.084),
            Popover.tip_js("x", 0.001),
            Popover.close_js(),
            _snap("closed"),
        )
        assert (state["open"], state["tip"]["shown"]) == (False, False)

    def test_remove_leaves_no_listener_tip_or_library(self, run_in_page):
        (state,) = run_in_page(
            _CARD,
            Popover.pin_js(_PANEL, 0.084),
            Popover.tip_js("x", 0.001),
            Popover.remove_js(),
            _snap("removed"),
        )
        assert state == {
            "label": "removed",
            "open": False,
            "left": "84px",
            "tip": None,
            "listeners": 0,
            "lib": False,
            "tipStyle": False,
        }

    def test_closing_on_a_page_that_never_had_a_popover_does_nothing(self, run_in_page):
        (state,) = run_in_page(
            _CARD,
            Popover.close_js(),
            Popover.unpeek_js(_PANEL),
            Popover.untip_js(),
            Popover.remove_js(),
            _snap("x"),
        )
        assert (state["lib"], state["open"]) == (False, False)


class TestPopoverCss:
    def test_a_panel_is_hidden_until_opened_and_pinned_above_the_bar(self):
        assert (
            "[data-omnia-panel]:not([data-omnia-open]) { display: none !important; }"
            in POPOVER_CSS
        )
        assert "bottom: 8px !important;" in POPOVER_CSS
        assert "top: auto !important;" in POPOVER_CSS
