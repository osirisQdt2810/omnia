"""The shared guide-tabs renderer, run in node: tabs, the initial one, arrows, links."""

from __future__ import annotations

from omnia.gui.shell.guides.tabs import GuideTabs

_DOM = """
const _create = document.createElement;
document.createElement = function (tag) { return _create(tag); };
Object.defineProperty(Node.prototype, "innerHTML", {
  set: function (v) { this.children = []; this._text = String(v); },
  get: function () { return this._text; },
});
Node.prototype.focus = function () { document.activeElement = this; };
Node.prototype.closest = function (selector) {
  for (let node = this; node && node.classList; node = node.parentNode) {
    if (matches(node, selector)) { return node; }
  }
  return null;
};
const box = make(document.body, "div", {id: "box"});
const PAYLOAD = {tabs: [{title: "What it does", html: "<p>A</p>"},
                        {title: "Watch out", html: "<p>B</p>"},
                        {title: "Settings", html: "<p>C</p>"}]};
function shown() {
  return box.querySelectorAll(".omnia-guide-panel").map(function (p) { return !p.hidden; });
}
"""


def _run(run_in_page, *steps: str) -> list:
    return run_in_page(_DOM, GuideTabs.script(), *steps)


class TestDraw:
    def test_one_tab_per_section_the_first_on_screen(self, run_in_page):
        titles, on_screen = _run(
            run_in_page,
            "OmniaGuideTabs.draw(box, PAYLOAD, {stem: 's'});"
            "out.push(box.querySelectorAll('.omnia-guide-tab').map(function (b) "
            "{ return b.textContent; })); out.push(shown());",
        )

        assert titles == ["What it does", "Watch out", "Settings"]
        assert on_screen == [True, False, False]

    def test_the_initial_tab_is_the_cited_section(self, run_in_page):
        (on_screen,) = _run(
            run_in_page,
            "OmniaGuideTabs.draw(box, PAYLOAD, {initialTab: 1}); out.push(shown());",
        )

        assert on_screen == [False, True, False]

    def test_an_initial_tab_out_of_range_opens_the_first(self, run_in_page):
        (on_screen,) = _run(
            run_in_page,
            "OmniaGuideTabs.draw(box, PAYLOAD, {initialTab: 9}); out.push(shown());",
        )

        assert on_screen == [True, False, False]

    def test_the_arrows_move_between_tabs(self, run_in_page):
        on_screen, picked = _run(
            run_in_page,
            "const picks = [];"
            "const drawn = OmniaGuideTabs.draw(box, PAYLOAD, {onPick: function (i) "
            "{ picks.push(i); }});"
            "fire(drawn.buttons[0], 'keydown', {key: 'ArrowLeft'});"
            "out.push(shown()); out.push(picks);",
        )

        assert on_screen == [False, False, True]
        assert picked == [0, 2]

    def test_a_link_goes_to_on_link_when_given(self, run_in_page):
        (hrefs,) = _run(
            run_in_page,
            "const hrefs = [];"
            "const drawn = OmniaGuideTabs.draw(box, PAYLOAD, {onLink: function (h) "
            "{ hrefs.push(h); }});"
            "const link = make(drawn.panels[0], 'a', {class: 'omnia-guide-link', "
            "'data-href': '../sync/README.md'}, 'Sync');"
            "fire(link, 'click'); out.push(hrefs);",
        )

        assert hrefs == ["../sync/README.md"]
