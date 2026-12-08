"""A feature's guide read inside its pane, in the shipped page script, run in node.

Pressing the pane's Guide asks Python for the guide (``guide``) and draws its tabs in place of
the settings — the first tab on screen, the way back above — and nothing asks for a window. A
link in it asks Python where it goes (``guide-link``) and draws the page it answers in place.
"""

from __future__ import annotations

import json

from omnia.core.language import i18n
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

    def test_a_framed_pages_term_opens_the_glossary_over_its_pane_with_the_way_back(
        self, run_in_page
    ):
        asked, titles, on_screen, anchor, back, mode_after = _run(
            run_in_page,
            "replies['guide-link'] = TERM;"
            "fire(navA, 'click'); calls.length = 0;"
            "window.omniaSettings.showGuideLink('auto_flip', 'memory-stages/README.md',"
            " '../glossary/README.md#measured-grade');"
            "out.push(calls); out.push(tabTitles()); out.push(shown());"
            "out.push(scrolled && scrolled.getAttribute('data-anchor'));"
            "out.push(view().querySelector('.omnia-guide-back').textContent);"
            "fire(view().querySelector('.omnia-guide-back'), 'click');"
            "out.push([pane.getAttribute('data-mode'), view()]);",
        )

        # Asked as a guide's own link is, read from the page the link is written for.
        assert asked == [
            {
                "plugin": "settings",
                "op": "guide-link",
                "data": {
                    "path": "memory-stages/README.md",
                    "href": "../glossary/README.md#measured-grade",
                },
            }
        ]
        assert titles == ["Anki · Notes and cards", "Omnia · Grading"]
        assert on_screen == [False, True]
        assert anchor == "measured-grade"
        # The way back puts the framed page back, as it was left.
        assert back == "← Settings"
        assert mode_after == [None, None]

    def test_a_term_link_that_goes_nowhere_draws_nothing(self, run_in_page):
        (shown_view,) = _run(
            run_in_page,
            "replies['guide-link'] = {};"
            "fire(navA, 'click');"
            "window.omniaSettings.showGuideLink('auto_flip', 'memory-stages/README.md',"
            " 'javascript:x');"
            "out.push(view());",
        )

        assert shown_view is None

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


class TestAFramedPanesGuideScrolls:
    """A pane whose settings are a page drawn in a frame (Memory Stages, Note Maintenance,
    Smart Notes, the AI settings) keeps the frame-filling layout only while its settings are
    on screen: page.css keys it off ``body[data-kind="embedded"]`` with `.omnia-main`
    `overflow: hidden`, so the frame can scroll its own document without a second, outer
    scrollbar. Its guide, though, is plain content read in the very same pane (``drawGuide``
    appends ``.omnia-guide-view`` beside the frame, in the outer document) — left under that
    rule, `.omnia-main` cannot scroll it and a long guide is cut off. `data-kind` must be
    cleared while the guide is on screen, and restored once it is put away.
    """

    def test_opening_the_guide_lifts_the_frame_layout_so_the_pane_can_scroll(
        self, run_in_page
    ):
        before, during = _run(
            run_in_page,
            "pane.setAttribute('data-kind', 'embedded');"
            "fire(navA, 'click'); out.push(document.body.dataset.kind);"
            "fire(guideButton, 'click'); out.push(document.body.dataset.kind);",
        )

        assert before == "embedded"
        assert during == ""

    def test_closing_the_guide_puts_the_frame_layout_back(self, run_in_page):
        (after,) = _run(
            run_in_page,
            "pane.setAttribute('data-kind', 'embedded');"
            "fire(navA, 'click'); fire(guideButton, 'click');"
            "fire(view().querySelector('.omnia-guide-back'), 'click');"
            "out.push(document.body.dataset.kind);",
        )

        assert after == "embedded"

    def test_a_plain_panes_guide_clears_it_too_and_closing_puts_it_back(
        self, run_in_page
    ):
        # auto_flip carries no `data-kind` ("feature", `show`'s fallback): page.css keys no
        # rule off it, so clearing it here is harmless — the same one path runs for every pane.
        during, after = _run(
            run_in_page,
            "fire(navA, 'click'); fire(guideButton, 'click');"
            "out.push(document.body.dataset.kind);"
            "fire(view().querySelector('.omnia-guide-back'), 'click');"
            "out.push(document.body.dataset.kind);",
        )

        assert (during, after) == ("", "feature")

    def test_a_search_escaped_away_does_not_bring_the_frame_layout_back(
        self, run_in_page
    ):
        # Searching never closes a guide (`runSearch` only hides the pane); clearing the box
        # puts the pane back through `show`, which must stay guide-aware (`01-page.js`) rather
        # than blindly reading the pane's own `data-kind` — or the guide is clipped again.
        kind, mode = _run(
            run_in_page,
            "pane.setAttribute('data-kind', 'embedded');"
            "fire(navA, 'click'); fire(guideButton, 'click');"
            "search.value = 'x'; fire(search, 'input');"
            "fire(search, 'keydown', {key: 'Escape'});"
            "out.push(document.body.dataset.kind); out.push(pane.getAttribute('data-mode'));",
        )

        assert (kind, mode) == ("", "guide")


class TestTheWayBackFromALinkedPage:
    """A link leads to a page titled as itself; the way back returns exactly where it was."""

    _STEPS = (
        "function guideTitle() { return view().querySelector('.omnia-guide-title').textContent; }"
        "function backLabel() { return view().querySelector('.omnia-guide-back').textContent; }"
        "function follow(tab) { const link = make("
        "view().querySelectorAll('.omnia-guide-panel')[tab], 'a',"
        " {class: 'omnia-guide-link', 'data-href': '../glossary/README.md#measured-grade'});"
        " fire(link, 'click'); }"
        "function back() { fire(view().querySelector('.omnia-guide-back'), 'click'); }"
        "replies['guide-link'] = TERM;"
        "fire(navA, 'click'); fire(guideButton, 'click');"
    )

    def test_the_linked_page_is_titled_as_itself(self, run_in_page):
        before, after, label = _run(
            run_in_page,
            self._STEPS,
            "out.push(guideTitle()); follow(0); out.push(guideTitle()); out.push(backLabel());",
        )

        assert before == "Auto Flip guide"
        assert after == "Terms"
        assert label == "← Auto Flip guide"

    def test_back_restores_the_guide_its_tab_and_its_scroll(self, run_in_page):
        title, path, on_screen, scroll, label, mode = _run(
            run_in_page,
            self._STEPS,
            "fire(view().querySelectorAll('.omnia-guide-tab')[1], 'click');"
            "main.scrollTop = 320; follow(1); main.scrollTop = 5; back();"
            "out.push(guideTitle()); out.push(view().getAttribute('data-path'));"
            "out.push(shown()); out.push(main.scrollTop); out.push(backLabel());"
            "out.push(pane.getAttribute('data-mode'));",
        )

        assert (title, path) == ("Auto Flip guide", "auto-flip/README.md")
        assert on_screen == [False, True] and scroll == 320
        assert label == "← Settings"
        assert mode == "guide"

    def test_two_links_go_back_one_page_at_a_time(self, run_in_page):
        labels, titles, places = _run(
            run_in_page,
            self._STEPS,
            "main.scrollTop = 70; follow(0);"
            "replies['guide-link'] = OTHER;"
            "fire(view().querySelectorAll('.omnia-guide-tab')[0], 'click');"
            "main.scrollTop = 45; follow(0);"
            "const labels = [backLabel()]; const titles = [guideTitle()]; const places = [];"
            "back(); labels.push(backLabel()); titles.push(guideTitle());"
            "places.push([shown(), main.scrollTop]);"
            "back(); labels.push(backLabel()); titles.push(guideTitle());"
            "places.push([shown(), main.scrollTop]);"
            "out.push(labels); out.push(titles); out.push(places);",
        )

        assert labels == ["← Terms", "← Auto Flip guide", "← Settings"]
        assert titles == ["AI settings", "Terms", "Auto Flip guide"]
        assert places == [[[True, False], 45], [[True, False], 70]]

    def test_with_nothing_to_go_back_to_it_returns_to_the_settings(self, run_in_page):
        label, gone, mode = _run(
            run_in_page,
            self._STEPS,
            "follow(0); back(); out.push(backLabel()); back();"
            "out.push(view() === null); out.push(pane.getAttribute('data-mode'));",
        )

        assert label == "← Settings"
        assert (gone, mode) == (True, None)

    def test_the_way_back_reads_vietnamese_in_vietnamese(self, run_in_page):
        (label,) = _run(
            run_in_page,
            "window.__OMNIA_LANG = 'vi';" + self._STEPS,
            "follow(0); out.push(backLabel());",
        )

        assert label == "← Hướng dẫn Auto Flip"

    def test_opening_the_guide_again_starts_without_a_way_back(self, run_in_page):
        (label,) = _run(
            run_in_page,
            self._STEPS,
            "follow(0); fire(guideButton, 'click'); fire(guideButton, 'click');"
            "out.push(backLabel());",
        )

        assert label == "← Settings"


class TestALanguageSwitchKeepsTheGuide:
    """A switch hands the guide, its tab, its scroll and its way back to the page drawn anew."""

    def test_the_switch_hands_over_the_guide_and_its_way_back(self, run_in_page):
        (sent,) = run_in_page(
            _PAGE,
            "const vi = make(document.body, 'button', {'data-op': 'set-language',"
            " 'data-lang': 'vi', 'aria-pressed': 'false'});",
            with_i18n(settings_html.page_script()),
            TestTheWayBackFromALinkedPage._STEPS,
            "fire(view().querySelectorAll('.omnia-guide-tab')[1], 'click');"
            "main.scrollTop = 320; follow(0); main.scrollTop = 15; fire(vi, 'click');"
            "out.push(calls.filter(function (c) { return c.op === 'set-language'; })[0]);",
        )

        assert sent["data"] == {
            "language": "vi",
            "view": "auto_flip",
            "sample": "",
            "place": {
                "tab": "",
                "scroll": 15,
                "guide": {
                    "id": "auto_flip",
                    "pages": [
                        {"path": "", "tab": 1, "scroll": 320},
                        {"path": "glossary/README.md", "tab": 1, "scroll": 15},
                    ],
                },
                "frame": None,
            },
        }

    def test_the_new_page_opens_on_the_guide_with_its_way_back_in_its_language(
        self, run_in_page
    ):
        saved = {
            "tab": "",
            "scroll": 15,
            "guide": {
                "id": "auto_flip",
                "pages": [
                    {"path": "", "tab": 1, "scroll": 320},
                    {"path": "glossary/README.md", "tab": 1, "scroll": 15},
                ],
            },
        }
        i18n.set_language("vi")
        title, label, on_screen, scroll, back_title, back_tab, back_scroll, asked = (
            run_in_page(
                _PAGE,
                f"window.__OMNIA_PLACE = {json.dumps(saved)};"
                "document.body.setAttribute('data-pane', 'auto_flip');"
                "replies['guide-page'] = Object.assign({}, TERM, {title: 'Thuật ngữ'});",
                with_i18n(settings_html.page_script()),
                "out.push(view().querySelector('.omnia-guide-title').textContent);"
                "out.push(view().querySelector('.omnia-guide-back').textContent);"
                "out.push(shown()); out.push(main.scrollTop);"
                "fire(view().querySelector('.omnia-guide-back'), 'click');"
                "out.push(view().querySelector('.omnia-guide-title').textContent);"
                "out.push(shown()); out.push(main.scrollTop);"
                "out.push(calls.filter(function (c) { return c.op.indexOf('guide') === 0; }));",
            )
        )

        assert (title, label) == ("Thuật ngữ", "← Hướng dẫn Auto Flip")
        assert (on_screen, scroll) == ([False, True], 15)
        assert (back_title, back_tab, back_scroll) == (
            "Hướng dẫn Auto Flip",
            [False, True],
            320,
        )
        assert asked == [
            {"plugin": "settings", "op": "guide", "data": {"id": "auto_flip"}},
            {
                "plugin": "settings",
                "op": "guide-page",
                "data": {"path": "glossary/README.md"},
            },
        ]
