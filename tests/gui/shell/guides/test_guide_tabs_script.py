"""The shared guide-tabs renderer, run in node: tabs, the initial one, arrows, links."""

from __future__ import annotations

from omnia.gui.shell.guides.tabs import GuideTabs

_DOM = """
const _create = document.createElement;
document.createElement = function (tag) { return _create(tag); };
// Kept as the text it was given; each anchored heading in it is made a node, as a browser would.
Object.defineProperty(Node.prototype, "innerHTML", {
  set: function (v) {
    this.children = [];
    this._text = String(v);
    const found = /<h3 data-anchor="([^"]*)">/g;
    let match;
    while ((match = found.exec(this._text))) { make(this, "h3", {"data-anchor": match[1]}); }
  },
  get: function () { return this._text; },
});
let scrolled = null;
Node.prototype.scrollIntoView = function () { scrolled = this; };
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
const TERMS = {anchor: "measured-grade",
               tabs: [{title: "Anki · Notes and cards", html: '<h3 data-anchor="note-type">N</h3>'},
                      {title: "Omnia · Grading", html: '<h3 data-anchor="coverage">C</h3>' +
                                                       '<h3 data-anchor="measured-grade">M</h3>'}]};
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


class TestReveal:
    """A link to a glossary term: its tab on screen, the term scrolled into view."""

    def test_the_anchored_heading_is_put_on_screen(self, run_in_page):
        found, on_screen, anchor = _run(
            run_in_page,
            "const drawn = OmniaGuideTabs.draw(box, TERMS, {initialTab: 1});"
            "out.push(drawn.reveal()); out.push(shown());"
            "out.push(scrolled && scrolled.getAttribute('data-anchor'));",
        )

        assert found is True
        assert on_screen == [False, True]
        assert anchor == "measured-grade"

    def test_its_tab_is_picked_even_when_another_was_opened(self, run_in_page):
        on_screen, picked = _run(
            run_in_page,
            "const picks = [];"
            "const drawn = OmniaGuideTabs.draw(box, TERMS, {onPick: function (i) "
            "{ picks.push(i); }});"
            "drawn.reveal(); out.push(shown()); out.push(picks);",
        )

        assert on_screen == [False, True]
        assert picked == [0, 1]

    def test_nothing_to_reveal_without_an_anchor(self, run_in_page):
        found, nothing = _run(
            run_in_page,
            "const drawn = OmniaGuideTabs.draw(box, PAYLOAD, {});"
            "out.push(drawn.reveal()); out.push(scrolled === null);",
        )

        assert (found, nothing) == (False, True)


class TestOneListenerPerContainer:
    def test_a_container_drawn_again_follows_a_link_once_for_its_last_page(
        self, run_in_page
    ):
        (hrefs,) = _run(
            run_in_page,
            "const hrefs = [];"
            "OmniaGuideTabs.draw(box, PAYLOAD, {onLink: function (h) { hrefs.push('old'); }});"
            "box.textContent = '';"
            "const drawn = OmniaGuideTabs.draw(box, PAYLOAD, {onLink: function (h) "
            "{ hrefs.push(h); }});"
            "const link = make(drawn.panels[0], 'a', {class: 'omnia-guide-link', "
            "'data-href': '../glossary/README.md'}, 'Term');"
            "fire(link, 'click'); out.push(hrefs);",
        )

        assert hrefs == ["../glossary/README.md"]


class TestTheTrail:
    """The way back: the places links left, the last on top, each labelled with its title."""

    def test_back_returns_the_last_place_left_with_its_tab_and_scroll(
        self, run_in_page
    ):
        empty, first, second, after, last, none = _run(
            run_in_page,
            "const trail = OmniaGuideTabs.trail(); const scroller = {scrollTop: 0};"
            "out.push(trail.label('← Settings'));"
            "const drawn = OmniaGuideTabs.draw(box, PAYLOAD, {initialTab: 2});"
            "scroller.scrollTop = 310; trail.leave({path: 'a'}, 'Auto Flip guide', drawn,"
            " scroller);"
            "out.push(trail.label('← Settings'));"
            "drawn.pick(1); scroller.scrollTop = 20;"
            "trail.leave({path: 'g'}, 'Terms', drawn, scroller);"
            "out.push(trail.label('← Settings'));"
            "const back = trail.back();"
            "out.push([back.page.path, back.tab, back.scroll, trail.label('← Settings')]);"
            "out.push(trail.back());"
            "out.push(trail.back());",
        )

        assert empty == "← Settings"
        assert first == "← Auto Flip guide"
        assert second == "← Terms"
        assert after == ["g", 1, 20, "← Auto Flip guide"]
        assert last == {
            "page": {"path": "a"},
            "title": "Auto Flip guide",
            "tab": 2,
            "scroll": 310,
        }
        assert none is None

    def test_its_places_can_be_handed_out_and_put_back(self, run_in_page):
        handed, size, label = _run(
            run_in_page,
            "const trail = OmniaGuideTabs.trail();"
            "const drawn = OmniaGuideTabs.draw(box, PAYLOAD, {});"
            "trail.leave({path: 'a'}, 'A', drawn, {scrollTop: 5});"
            "const places = trail.places(); places.push('not kept');"
            "out.push(trail.places());"
            "trail.reset(); out.push(trail.size());"
            "trail.reset([{page: {}, title: 'Thuật ngữ', tab: 0, scroll: 0}]);"
            "out.push(trail.label(''));",
        )

        assert handed == [{"page": {"path": "a"}, "title": "A", "tab": 0, "scroll": 5}]
        assert size == 0
        assert label == "← Thuật ngữ"
