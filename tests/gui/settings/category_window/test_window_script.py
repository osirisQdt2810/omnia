"""The window's shipped script, run in node on the shared fake DOM.

The script is taken from the built page, so what runs is what ships: the window's own pieces
around the settings page's form. The page's markup is stood in for by the elements the script
looks up (tabs, panels, Close); what is checked is what the tabs and the forms do, and how a
change is saved as it is made.
"""

from __future__ import annotations

import json
import re

import pytest

from omnia.gui.settings.category_window.html import build_category_settings_html
from omnia.gui.settings.category_window.sections import CategorySettings
from omnia.plugins.display_interval import DisplayIntervalPlugin
from omnia.plugins.grading_status import GradingStatusPlugin

_IDS = ["display_interval", "grading_status"]

#: The elements the script reads, as ``window.html`` and ``html.py`` lay them out.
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
const IDS = %(ids)s;
const tabButtons = IDS.map(function (id, i) {
  return make(document.body, "button", {class: "omnia-tab", "data-tab": id,
    "aria-selected": String(i === 0)});
});
const panels = IDS.map(function (id, i) {
  const panel = make(document.body, "section", {class: "omnia-tab-panel", "data-tab": id});
  panel.hidden = i !== 0;
  make(panel, "div", {class: "omnia-config-fields", "data-fields": id});
  return panel;
});
make(document.body, "div", {id: "omnia-window-note"});
const close = make(document.body, "button", {class: "omnia-window-close"});
const timers = [];
window.setTimeout = function (cb) { timers.push(cb); return timers.length; };
window.clearTimeout = function (id) { if (id) { timers[id - 1] = null; } };
function tick() {
  const due = timers.splice(0, timers.length);
  due.forEach(function (cb) { if (cb) { cb(); } });
}
function saveNow() { fire(document.body, "keydown", {key: "s", ctrlKey: true}); }
let reply = {};
// What the tabs' previews ask (`preview`) is kept apart: what is checked here is what is SAVED.
const asked = [];
pycmd = function (msg, cb) {
  (msg.indexOf('"op":"preview"') >= 0 ? asked : calls).push(msg);
  if (cb) { cb(reply); }
};
const note = () => document.getElementById("omnia-window-note").textContent;
const sent = () => calls.map(function (m) { return JSON.parse(m.slice("omnia:".length)); });
const switchIn = (id) => document.querySelector('[data-fields="' + id + '"]').querySelector("input");
"""


@pytest.fixture(scope="module")
def script() -> str:
    tabs = [
        CategorySettings.tab_payload(DisplayIntervalPlugin(), {}),
        CategorySettings.tab_payload(GradingStatusPlugin(), {"show_label": True}),
    ]
    page = build_category_settings_html(category="Grading", tabs=tabs, dark=False)
    return re.findall(r"<script>(.*?)</script>", page, re.S)[-1]


def _run(run_in_page, script: str, *checks: str) -> list:
    return run_in_page(_PAGE % {"ids": json.dumps(_IDS)}, script, *checks)


class TestTheWindow:
    def test_each_tab_gets_its_form(self, run_in_page, script):
        (counts,) = _run(
            run_in_page,
            script,
            "out.push(IDS.map(function (id) { return document.querySelector("
            "'[data-fields=\"' + id + '\"]').querySelectorAll('.omnia-field').length; }));",
        )

        assert counts == [3, 3]

    def test_a_tab_shows_its_panel_and_hides_the_others(self, run_in_page, script):
        (state,) = _run(
            run_in_page,
            script,
            "fire(tabButtons[1], 'click');"
            "out.push({hidden: panels.map(function (p) { return p.hidden; }),"
            " selected: tabButtons.map(function (b) { return b.getAttribute('aria-selected'); })});",
        )

        assert state == {"hidden": [True, False], "selected": ["false", "true"]}

    def test_nothing_changed_sends_nothing(self, run_in_page, script):
        (count,) = _run(
            run_in_page, script, "tick(); saveNow(); out.push(calls.length);"
        )

        assert count == 0

    def test_a_change_sends_only_its_tab_a_moment_later(self, run_in_page, script):
        before, envelope = _run(
            run_in_page,
            script,
            "const box = switchIn('display_interval'); box.checked = true;"
            "fire(box, 'change'); out.push(calls.length); tick(); out.push(sent()[0]);",
        )

        assert before == 0

        assert envelope["op"] == "save-sections"
        assert list(envelope["data"]["sections"]) == ["display_interval"]
        assert envelope["data"]["sections"]["display_interval"]["show_interval"] is True

    def test_a_refused_tab_is_named_and_put_on_screen(self, run_in_page, script):
        said, hidden = _run(
            run_in_page,
            script,
            "reply = {errors: {grading_status: 'Grading Status: not saved — x.'}};"
            "const box = switchIn('grading_status'); box.checked = false;"
            "fire(box, 'change'); saveNow();"
            "out.push(note()); out.push(panels.map(function (p) { return p.hidden; }));",
        )

        assert said == "Grading Status: not saved — x."
        assert hidden == [True, False]

    def test_a_saved_tab_is_not_sent_again(self, run_in_page, script):
        (count,) = _run(
            run_in_page,
            script,
            "const box = switchIn('display_interval'); box.checked = true;"
            "fire(box, 'change'); saveNow(); saveNow(); tick(); out.push(calls.length);",
        )

        assert count == 1

    def test_undo_asks_python_and_redraws_the_tabs_it_sends_back(
        self, run_in_page, script
    ):
        ops, checked = _run(
            run_in_page,
            script,
            "const box = switchIn('display_interval'); box.checked = true;"
            "fire(box, 'change'); saveNow();"
            "reply = {tabs: [window.__OMNIA_TABS[0]]};"
            "fire(document.getElementById('omnia-toast').querySelector('.omnia-toast-undo'),"
            " 'click');"
            "out.push(sent().map(function (e) { return e.op; }));"
            "out.push(switchIn('display_interval').checked);",
        )

        assert ops == ["save-sections", "undo-sections"]
        assert checked is False  # drawn again as stored

    def test_close_saves_what_was_waiting_first(self, run_in_page, script):
        (ops,) = _run(
            run_in_page,
            script,
            "const box = switchIn('display_interval'); box.checked = true;"
            "fire(box, 'change'); fire(close, 'click');"
            "out.push(sent().map(function (e) { return e.op; }));",
        )

        assert ops == ["save-sections", "close"]

    def test_close_asks_python_to_close(self, run_in_page, script):
        (op,) = _run(
            run_in_page, script, "fire(close, 'click'); out.push(sent()[0].op);"
        )

        assert op == "close"

    def test_a_dependent_field_is_greyed_until_its_switch_is_on(
        self, run_in_page, script
    ):
        greyed, freed = _run(
            run_in_page,
            script,
            "const rows = document.querySelector('[data-fields=\"display_interval\"]')"
            ".querySelectorAll('.omnia-field');"
            "out.push(rows[1].getAttribute('aria-disabled'));"
            "const box = switchIn('display_interval'); box.checked = true;"
            "fire(box, 'change'); out.push(rows[1].getAttribute('aria-disabled'));",
        )

        assert (greyed, freed) == ("true", "false")


class TestEachTabsPreview:
    def test_each_tab_opens_with_its_sections_preview(self, run_in_page, script):
        (shown,) = _run(
            run_in_page,
            script,
            "out.push(panels.map(function (p) {"
            " const hero = p.querySelector('.omnia-hero');"
            " return hero && hero.getAttribute('data-preview'); }));",
        )

        assert shown == _IDS

    def test_a_change_redraws_the_preview_from_the_values_on_screen(
        self, run_in_page, script
    ):
        before, after = _run(
            run_in_page,
            script,
            "const hero = panels[0].querySelector('.omnia-hero');"
            "out.push(hero.querySelectorAll('.omnia-di-ratio').length);"
            "const box = switchIn('display_interval'); box.checked = true;"
            "fire(box, 'change');"
            "out.push(hero.querySelectorAll('.omnia-di-ratio').length);",
        )

        # Off: no label, so nothing to measure; on: its contrast in both of Anki's themes.
        assert (before, after) == (0, 2)

    def test_it_asks_python_with_the_unsaved_values(self, run_in_page, script):
        (last,) = _run(
            run_in_page,
            script,
            "const box = switchIn('display_interval'); box.checked = true;"
            "fire(box, 'change');"
            "out.push(JSON.parse(asked[asked.length - 1].slice('omnia:'.length)).data);",
        )

        assert last["id"] == "display_interval"
        assert last["values"]["show_interval"] is True


#: The tabs, their previews, and what the previews asked Python, as the window reads them.
_DRAWN = (
    "out.push({forms: IDS.map(function (id) { return document.querySelector("
    "'[data-fields=\"' + id + '\"]').querySelectorAll('.omnia-field').length; }),"
    " previews: panels.map(function (p) { return !!p.querySelector('.omnia-hero'); }),"
    " asked: asked.length});"
)


class TestBeforeTheBridgeConnects:
    def test_every_tab_is_drawn_and_its_preview_asks_once_it_connects(
        self, run_in_page, script
    ):
        # Anki injects ``pycmd`` at DocumentReady and defines it once its QWebChannel connects:
        # the tabs are drawn, and their previews ask Python, before there is one.
        (bridged,) = _run(run_in_page, script, _DRAWN)
        early, late = run_in_page(
            _PAGE % {"ids": json.dumps(_IDS)},
            "const bridge = pycmd; pycmd = undefined;",
            script,
            "out.push(asked.length); pycmd = bridge; tick();",
            _DRAWN,
        )

        assert early == 0
        assert late == bridged
        assert bridged["forms"] == [3, 3]
        assert bridged["asked"] > 0
