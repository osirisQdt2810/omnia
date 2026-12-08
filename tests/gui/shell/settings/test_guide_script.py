"""A feature's guide read inside its pane, in the shipped page script, run in node.

Pressing the pane's Guide asks Python for the guide (``guide``) and draws its tabs in place of
the settings — the first tab on screen, the way back above — and nothing asks for a window. A
link in it asks Python where it goes (``guide-link``) and draws the page it answers in place.
"""

from __future__ import annotations

from omnia.gui.shell.kit.assets import with_i18n
from omnia.gui.shell.settings import document as settings_html

_PAGE = """
const _create = document.createElement;
document.createElement = function (tag) {
  const node = _create(tag);
  node.style.setProperty = function (k, v) { node.style[k] = v; };
  node.style.removeProperty = function (k) { delete node.style[k]; };
  return node;
};
document.createTextNode = function (text) {
  const node = _create("#text");
  node.textContent = text;
  return node;
};
// innerHTML is only ever set to Python's drawn guide here: kept as the text it was given.
// Each anchored heading in it is made a node, as a browser would.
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
Node.prototype.focus = function () { focused = this; document.activeElement = this; };
let focused = null;
let scrolled = null;
Node.prototype.scrollIntoView = function () { scrolled = this; };
Node.prototype.closest = function (selector) {
  for (let node = this; node && node.classList; node = node.parentNode) {
    if (matches(node, selector)) { return node; }
  }
  return null;
};
window.setTimeout = function () {};
document.body.dataset = {};
const side = make(document.body, "aside", {});
const search = make(side, "input", {id: "omnia-search"});
search.value = "";
const navOverview = make(side, "button", {class: "omnia-nav", "data-pane": ""});
const navA = make(side, "button", {class: "omnia-nav", "data-pane": "auto_flip"});
const main = make(document.body, "main", {id: "omnia-main"});
const overview = make(main, "section", {id: "omnia-overview"});
make(overview, "h1", {});
make(overview, "span", {class: "omnia-ov-on"}, "0");
const pane = make(main, "section", {class: "omnia-pane", "data-pane": "auto_flip"});
pane.hidden = true;
const head = make(pane, "header", {class: "omnia-pane-head"});
make(head, "h1", {});
const guideButton = make(head, "button", {class: "omnia-guide", "data-id": "auto_flip", "aria-pressed": "false"});
const body = make(pane, "div", {class: "omnia-pane-body"});
make(body, "div", {class: "omnia-config-fields"});
const results = make(main, "section", {id: "omnia-results"});
results.hidden = true;
make(results, "h1", {id: "omnia-results-title"});
make(results, "div", {id: "omnia-results-list"});
make(results, "p", {id: "omnia-results-empty"});
window.__OMNIA_SEARCH = [];
const GUIDE = {id: "auto_flip", name: "Auto Flip", path: "auto-flip/README.md", title: "Auto Flip",
  fallback: false, tabs: [{title: "What it does", html: "<p>Flips.</p>"},
                          {title: "Where", html: "<p>Here.</p>"}]};
const OTHER = {path: "ai-settings/README.md", title: "AI settings", fallback: true,
  tabs: [{title: "Keys", html: "<p>K.</p>"}]};
// A glossary term, as GuideOps.on_guide_link answers it: on the term's tab, at the term.
const TERM = {path: "glossary/README.md", title: "Terms", fallback: false, initialTab: 1,
  anchor: "measured-grade",
  tabs: [{title: "Anki · Notes and cards", html: '<h3 data-anchor="note-type">Note type</h3>'},
         {title: "Omnia · Grading", html: '<h3 data-anchor="coverage">Coverage</h3>' +
                                          '<h3 data-anchor="measured-grade">Measured grade</h3>'}]};
const replies = {"guide": GUIDE, "guide-link": OTHER};
pycmd = function (msg, cb) {
  const env = JSON.parse(msg.slice("omnia:".length));
  calls.push(env);
  if (cb) { cb(replies[env.op] || {}); }
};
function ops() { return calls.map(function (c) { return c.op; }); }
function view() { return pane.querySelector(".omnia-guide-view"); }
function tabTitles() {
  return Array.prototype.map.call(view().querySelectorAll(".omnia-guide-tab"),
    function (b) { return b.textContent; });
}
function shown() {
  return Array.prototype.map.call(view().querySelectorAll(".omnia-guide-panel"),
    function (p) { return !p.hidden; });
}
"""


def _run(run_in_page, *steps: str) -> list:
    return run_in_page(_PAGE, with_i18n(settings_html.page_script()), *steps)


class TestTheGuideInItsPane:
    def test_guide_draws_the_tabs_in_place_of_the_settings_and_opens_no_window(
        self, run_in_page
    ):
        sent, titles, on_screen, mode, pressed = _run(
            run_in_page,
            "fire(navA, 'click'); calls.length = 0; fire(guideButton, 'click');"
            "out.push(calls); out.push(tabTitles()); out.push(shown());"
            "out.push(pane.getAttribute('data-mode'));"
            "out.push(guideButton.getAttribute('aria-pressed'));",
        )

        # One op, answered to the page: nothing asks for a window.
        assert sent == [
            {"plugin": "settings", "op": "guide", "data": {"id": "auto_flip"}}
        ]
        assert titles == ["What it does", "Where"]
        assert on_screen == [True, False]
        assert (mode, pressed) == ("guide", "true")

    def test_a_tab_puts_its_section_on_screen(self, run_in_page):
        (on_screen,) = _run(
            run_in_page,
            "fire(navA, 'click'); fire(guideButton, 'click');"
            "fire(view().querySelectorAll('.omnia-guide-tab')[1], 'click');"
            "out.push(shown());",
        )

        assert on_screen == [False, True]

    def test_the_way_back_puts_the_settings_back(self, run_in_page):
        gone, mode, pressed = _run(
            run_in_page,
            "fire(navA, 'click'); fire(guideButton, 'click');"
            "fire(view().querySelector('.omnia-guide-back'), 'click');"
            "out.push(view() === null); out.push(pane.getAttribute('data-mode'));"
            "out.push(guideButton.getAttribute('aria-pressed'));",
        )

        assert gone is True and mode is None and pressed == "false"

    def test_pressing_guide_again_goes_back_too(self, run_in_page):
        (gone,) = _run(
            run_in_page,
            "fire(navA, 'click'); fire(guideButton, 'click'); fire(guideButton, 'click');"
            "out.push(view() === null);",
        )

        assert gone is True

    def test_escape_leaves_the_guide_before_it_leaves_the_pane(self, run_in_page):
        gone, still_on_pane = _run(
            run_in_page,
            "fire(navA, 'click'); fire(guideButton, 'click');"
            "fire(document.body, 'keydown', {key: 'Escape'});"
            "out.push(view() === null); out.push(!pane.hidden);",
        )

        assert gone is True and still_on_pane is True

    def test_a_link_asks_python_and_draws_the_page_it_answers_in_place(
        self, run_in_page
    ):
        envelope, titles, note = _run(
            run_in_page,
            "fire(navA, 'click'); fire(guideButton, 'click');"
            "const link = make(view().querySelectorAll('.omnia-guide-panel')[0], 'a',"
            " {class: 'omnia-guide-link', 'data-href': '../ai-settings/README.md'});"
            "fire(link, 'click');"
            "out.push(calls[calls.length - 1]); out.push(tabTitles());"
            "out.push(!!view().querySelector('.omnia-guide-note'));",
        )

        assert envelope == {
            "plugin": "settings",
            "op": "guide-link",
            "data": {"path": "auto-flip/README.md", "href": "../ai-settings/README.md"},
        }
        assert titles == ["Keys"]
        assert note is True  # shown in English for want of a translation, and said

    def test_a_page_a_link_led_to_is_still_read_under_its_guide(self, run_in_page):
        pressed, gone = _run(
            run_in_page,
            "fire(navA, 'click'); fire(guideButton, 'click');"
            "const link = make(view().querySelectorAll('.omnia-guide-panel')[0], 'a',"
            " {class: 'omnia-guide-link', 'data-href': '../ai-settings/README.md'});"
            "fire(link, 'click');"
            "out.push(guideButton.getAttribute('aria-pressed'));"
            "fire(guideButton, 'click'); out.push(view() === null);",
        )

        # Still pressed: pressing it goes back to the settings, as it would from the guide.
        assert (pressed, gone) == ("true", True)

    def test_a_framed_pages_guide_link_opens_the_feature_and_its_guide(
        self, run_in_page
    ):
        shown_pane, sent = _run(
            run_in_page,
            "window.omniaSettings.showGuide('auto_flip');"
            "out.push(!pane.hidden); out.push(ops());",
        )

        assert shown_pane is True
        assert sent == ["open-pane", "guide"]

    def test_its_own_sidebar_item_puts_its_settings_back(self, run_in_page):
        # The pane's form is open, so going to it again takes goTo's early return.
        mode, shown = _run(
            run_in_page,
            "replies['open-pane'] = {id: 'auto_flip', name: 'Auto Flip', fields: []};"
            "fire(navA, 'click'); fire(guideButton, 'click'); fire(navA, 'click');"
            "out.push(pane.getAttribute('data-mode')); out.push(!!view());",
        )

        assert (mode, shown) == (None, False)

    def test_going_back_gives_the_focus_to_the_guide_button(self, run_in_page):
        (focus,) = _run(
            run_in_page,
            "fire(navA, 'click'); fire(guideButton, 'click');"
            "fire(view().querySelector('.omnia-guide-back'), 'click');"
            "out.push(focused === guideButton);",
        )

        assert focus is True

    def test_each_tab_names_its_panel_and_each_panel_its_tab(self, run_in_page):
        (pairs,) = _run(
            run_in_page,
            "fire(navA, 'click'); fire(guideButton, 'click');"
            "out.push(Array.prototype.map.call(view().querySelectorAll('.omnia-guide-tab'),"
            " function (b) { const p = document.getElementById(b.getAttribute('aria-controls'));"
            " return !!p && p.getAttribute('aria-labelledby') === b.id; }));",
        )

        assert pairs == [True, True]

    def test_leaving_the_pane_closes_its_guide(self, run_in_page):
        (gone,) = _run(
            run_in_page,
            "fire(navA, 'click'); fire(guideButton, 'click');"
            "fire(navOverview, 'click'); out.push(view() === null);",
        )

        assert gone is True

    def test_a_link_to_a_term_opens_the_glossary_on_its_tab_at_the_term(
        self, run_in_page
    ):
        titles, on_screen, anchor = _run(
            run_in_page,
            "replies['guide-link'] = TERM;"
            "fire(navA, 'click'); fire(guideButton, 'click');"
            "const link = make(view().querySelectorAll('.omnia-guide-panel')[0], 'a',"
            " {class: 'omnia-guide-link',"
            " 'data-href': '../glossary/README.md#measured-grade'});"
            "fire(link, 'click');"
            "out.push(tabTitles()); out.push(shown());"
            "out.push(scrolled && scrolled.getAttribute('data-anchor'));",
        )

        assert titles == ["Anki · Notes and cards", "Omnia · Grading"]
        assert on_screen == [False, True]
        assert anchor == "measured-grade"
