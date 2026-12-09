"""The settings window's shell, in the shipped script: switches, rows, the sidebar and search.

The page script is run whole, as the page builder assembles it, on the shared fake DOM
(``tests/fake_dom.js``) holding a small copy of the page's markup: two features, a window, the
overview and both panes. What a press, a toggle or a search does to it is read back.
"""

from __future__ import annotations

import json

from omnia.gui.shell.kit.assets import info_marker, read_assets, with_i18n, with_sender
from omnia.gui.shell.settings import document as settings_html

#: Two features (a: off, b: on) in the sidebar, the overview and their panes; Sync; search.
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
Node.prototype.focus = function () {};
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
make(side, "button", {class: "omnia-nav", "data-pane": ""});
const features = make(side, "div", {class: "omnia-nav-group"});
const navA = make(features, "button", {class: "omnia-nav", "data-pane": "a"});
const dotA = make(navA, "span", {class: "omnia-nav-state", "data-id": "a", "data-state": "off"});
const navB = make(features, "button", {class: "omnia-nav", "data-pane": "b"});
const samples = make(side, "div", {class: "omnia-nav-group"});
const navVocab = make(samples, "button", {class: "omnia-nav", "data-pane": "sample:vocab"});
const syncButton = make(side, "button",
  {class: "omnia-side-btn omnia-brand-action", "data-pane": "omnia:sync", "data-job": "sync"});
const main = make(document.body, "main", {id: "omnia-main"});
const overview = make(main, "section", {id: "omnia-overview"});
overview.hidden = false;
make(overview, "h1", {});
const count = make(overview, "span", {class: "omnia-ov-on"}, "1");
function row(id, on) {
  const node = make(overview, "div", {class: on ? "omnia-frow" : "omnia-frow omnia-off", "data-id": id});
  const open = make(node, "button", {class: "omnia-frow-open", "data-pane": id});
  make(open, "span", {class: "omnia-frow-status"}, "Desc");
  make(open, "span", {class: "omnia-frow-fail-text"});
  const label = make(node, "label", {class: "omnia-switch"});
  const input = make(label, "input", {role: "switch", "data-id": id});
  input.checked = on;
  return {node: node, open: open, input: input};
}
const rowA = row("a", false);
const rowB = row("b", true);
function pane(id) {
  const node = make(main, "section", {class: "omnia-pane", "data-pane": id});
  node.hidden = true;
  make(node, "h1", {});
  make(node, "span", {class: "omnia-master-state"}, "Off");
  make(node, "input", {role: "switch", "data-id": id});
  make(node, "div", {class: "omnia-config-fields"});
  return node;
}
const paneA = pane("a");
const turnOnA = make(paneA, "button", {class: "omnia-turn-on", "data-id": "a"});
const paneB = pane("b");
const paneSync = make(main, "section", {class: "omnia-pane", "data-pane": "omnia:sync",
  "data-kind": "embedded"});
paneSync.hidden = true;
make(paneSync, "h1", {});
const paneVocab = make(main, "section", {class: "omnia-pane", "data-pane": "sample:vocab",
  "data-kind": "sample"});
paneVocab.hidden = true;
make(paneVocab, "h1", {});
make(paneVocab, "div", {class: "omnia-sample", "data-sample": "vocab"});
const results = make(main, "section", {id: "omnia-results"});
results.hidden = true;
make(results, "h1", {id: "omnia-results-title"});
const list = make(results, "div", {id: "omnia-results-list"});
make(results, "p", {id: "omnia-results-empty"});
window.__OMNIA_SEARCH = [
  {label: "Speed", where: "Reviewing", pane: "a", key: ""},
  {label: "Record shortcut", where: "B › Recording", pane: "b", key: "shortcut"},
  {label: "AnkiVocabulary", where: "Samples & study", pane: "sample:vocab", key: ""},
  {label: "Sync", where: "Omnia", pane: "omnia:sync", key: ""},
];
pycmd = function (msg, cb) {
  calls.push(JSON.parse(msg.slice("omnia:".length)));
  if (cb) { cb(msg.indexOf('"toggle"') >= 0 ? {active: !FAIL, status: FAIL ? "failed" : "active"} : {}); }
};
let FAIL = false;
function ops() { return calls.map(function (c) { return c.op; }); }
"""


def _script() -> str:
    return with_i18n(
        with_sender(
            info_marker()[1]
            + "\n"
            + read_assets(
                settings_html.__file__, "web", names=settings_html._PAGE_JS_PARTS
            )
        )
    )


def _run(run_in_page, *steps: str) -> dict:
    (result,) = run_in_page(_PAGE, _script(), *steps)
    return result


class TestAFeaturesSwitch:
    def test_turning_it_on_restates_it_everywhere_it_is_drawn(self, run_in_page):
        out = _run(
            run_in_page,
            "rowA.input.checked = true; fire(rowA.input, 'change');",
            "out.push({ops: ops(), dot: dotA.getAttribute('data-state'),"
            " row: rowA.node.className, pane: paneA.className,"
            " word: paneA.querySelector('.omnia-master-state').textContent,"
            " master: paneA.querySelector('input').checked, count: count.textContent});",
        )

        assert out["ops"] == ["toggle"]
        assert out["dot"] == "on"
        assert out["row"] == "omnia-frow"
        assert out["pane"] == "omnia-pane"
        assert (out["word"], out["master"], out["count"]) == ("On", True, "2")

    def test_an_enable_that_could_not_start_stays_on_and_says_so(self, run_in_page):
        out = _run(
            run_in_page,
            "FAIL = true; rowA.input.checked = true; fire(rowA.input, 'change');",
            "out.push({dot: dotA.getAttribute('data-state'), row: rowA.node.className,"
            " fail: rowA.node.querySelector('.omnia-frow-fail-text').textContent,"
            " on: rowA.input.checked});",
        )

        assert out == {
            "dot": "failed",
            "row": "omnia-frow omnia-failed",
            "fail": "failed",
            "on": True,
        }

    def test_turn_on_in_a_pane_is_its_master_switch(self, run_in_page):
        out = _run(run_in_page, "fire(turnOnA, 'click'); out.push({calls: calls});")

        assert out["calls"] == [
            {"plugin": "settings", "op": "toggle", "data": {"id": "a", "enabled": True}}
        ]


class TestTheRows:
    def test_a_row_opens_its_pane_once(self, run_in_page):
        out = _run(
            run_in_page,
            "fire(rowA.open, 'click');",
            "out.push({ops: ops(), pane: paneA.hidden, overview: overview.hidden,"
            " view: document.body.dataset.view});",
        )

        assert out == {
            "ops": ["open-pane"],
            "pane": False,
            "overview": True,
            "view": "pane",
        }

    def test_its_switch_does_not_open_it(self, run_in_page):
        out = _run(
            run_in_page,
            "fire(rowA.input, 'click'); out.push({ops: ops(), pane: paneA.hidden});",
        )

        assert out == {"ops": [], "pane": True}

    def test_the_sidebar_marks_the_open_pane(self, run_in_page):
        out = _run(
            run_in_page,
            "fire(navB, 'click');",
            "out.push({b: navB.getAttribute('aria-current'),"
            " a: navA.getAttribute('aria-current'), sent: calls[0].data});",
        )

        assert out == {"b": "page", "a": None, "sent": {"id": "b"}}

    def test_a_sample_item_opens_its_pane_and_is_marked(self, run_in_page):
        out = _run(
            run_in_page,
            "fire(navVocab, 'click');"
            "out.push({calls: calls, pane: !paneVocab.hidden,"
            " marked: navVocab.getAttribute('aria-current')});",
        )

        assert out["calls"] == [
            {"plugin": "settings", "op": "open-pane", "data": {"id": "sample:vocab"}}
        ]
        assert out["pane"] is True and out["marked"] == "page"

    def test_the_sync_button_opens_its_pane_and_is_marked(self, run_in_page):
        out = _run(
            run_in_page,
            "fire(syncButton, 'click');"
            "out.push({calls: calls, pane: !paneSync.hidden,"
            " marked: syncButton.getAttribute('aria-current')});",
        )

        assert out["calls"] == [
            {"plugin": "settings", "op": "open-pane", "data": {"id": "omnia:sync"}}
        ]
        assert out["pane"] is True and out["marked"] == "page"

    def test_a_pull_draws_its_progress_on_the_sync_button(self, run_in_page):
        out = _run(
            run_in_page,
            "window.omniaSettings.setActionProgress('sync', 30, 'Copying… · 30%');",
            "out.push({state: syncButton.getAttribute('data-progress'),"
            " width: syncButton.style['--progress']});",
        )

        assert out == {"state": "known", "width": "30%"}

    def test_a_job_draws_its_count_in_the_row(self, run_in_page):
        out = _run(
            run_in_page,
            "window.omniaSettings.setCardProgress('b', 40, '12 of 30', true);",
            "out.push({state: rowB.node.getAttribute('data-progress'),"
            " width: rowB.node.style['--progress']});",
        )

        assert out == {"state": "known", "width": "40%"}


#: The AI heading: a Features button whose pane holds Clippers, found by search.
_PAGE_HEADING = """
const clippers = make(side, "div", {class: "omnia-nav-group"});
make(make(clippers, "div", {class: "omnia-side-head"}), "button",
  {class: "omnia-side-features", "data-pane": "ai:features"});
make(clippers, "button", {class: "omnia-nav", "data-pane": "phrase_check"});
window.__OMNIA_SEARCH.push(
  {label: "Word Lookup", where: "Clippers", pane: "ai:features", key: "", tab: "clippers"});
"""


class TestSearch:
    def test_the_ai_features_heading_follows_search_and_comes_back(self, run_in_page):
        (out,) = run_in_page(
            _PAGE + _PAGE_HEADING,
            _script(),
            "search.value = 'shortcut'; fire(search, 'input');"
            "const missed = !!clippers.hidden;"
            "search.value = 'word look'; fire(search, 'input');"
            "const found = !clippers.hidden;"
            "search.value = ''; fire(search, 'input');",
            "out.push({missed: missed, found: found, back: !clippers.hidden});",
        )

        assert out == {"missed": True, "found": True, "back": True}

    def test_typing_lists_what_matches_and_narrows_the_sidebar(self, run_in_page):
        out = _run(
            run_in_page,
            "search.value = 'shortcut'; fire(search, 'input');",
            "out.push({shown: !results.hidden, hits: list.children.length,"
            " label: list.children[0].children[0].textContent,"
            " a: !!navA.hidden, b: !!navB.hidden, samples: !!samples.hidden,"
            " overview: overview.hidden});",
        )

        assert out == {
            "shown": True,
            "hits": 1,
            "label": "Record shortcut",
            "a": True,
            "b": False,
            "samples": True,
            "overview": True,
        }

    def test_enter_opens_the_first_match_and_points_at_its_row(self, run_in_page):
        out = _run(
            run_in_page,
            "search.value = 'record'; fire(search, 'input');",
            "fire(search, 'keydown', {key: 'Enter'});",
            "out.push({calls: calls, pane: paneB.hidden, results: results.hidden,"
            " box: search.value, a: !!navA.hidden});",
        )

        assert out["calls"] == [
            {"plugin": "settings", "op": "open-pane", "data": {"id": "b"}}
        ]
        assert (out["pane"], out["results"], out["box"], out["a"]) == (
            False,
            True,
            "",
            False,
        )

    def test_a_sample_is_found_and_opens_its_pane(self, run_in_page):
        out = _run(
            run_in_page,
            "search.value = 'ankivoc'; fire(search, 'input');",
            "fire(list.children[0], 'click'); out.push({calls: calls});",
        )

        assert out["calls"] == [
            {"plugin": "settings", "op": "open-pane", "data": {"id": "sample:vocab"}}
        ]

    def test_sync_is_found_and_opens_its_pane(self, run_in_page):
        out = _run(
            run_in_page,
            "search.value = 'sync'; fire(search, 'input');",
            "fire(list.children[0], 'click'); out.push({calls: calls});",
        )

        assert out["calls"] == [
            {"plugin": "settings", "op": "open-pane", "data": {"id": "omnia:sync"}}
        ]

    def test_escape_puts_back_the_view_it_covered(self, run_in_page):
        out = _run(
            run_in_page,
            "fire(navA, 'click');",
            "search.value = 'zzz'; fire(search, 'input');",
            "const empty = !document.getElementById('omnia-results-empty').hidden;",
            "fire(search, 'keydown', {key: 'Escape'});",
            "out.push({empty: empty, pane: paneA.hidden, results: results.hidden,"
            " box: search.value});",
        )

        assert out == {"empty": True, "pane": False, "results": True, "box": ""}

    def test_what_the_index_holds_is_matched_in_lower_case(self, run_in_page):
        out = _run(
            run_in_page,
            "search.value = 'SPEED'; fire(search, 'input');"
            " out.push({hits: list.children.length});",
        )

        assert out == {"hits": 1}


class TestTheHarness:
    def test_it_reads_the_shipped_script(self):
        """The checks above read the shipped pieces; this keeps them from reading none."""
        assert "function goTo(" in _script()
        assert json.dumps("open-pane") in _script()
