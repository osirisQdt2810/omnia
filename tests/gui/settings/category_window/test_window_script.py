"""The window's shipped script, run in node on the shared fake DOM.

The script is taken from the built page, so what runs is what ships: the window's own pieces
around the settings page's form. The page's markup is stood in for by the elements the script
looks up (tabs, panels, Save, Close); what is checked is what the tabs, the forms and Save do.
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
const save = make(document.body, "button", {class: "omnia-window-save"});
const close = make(document.body, "button", {class: "omnia-window-close"});
let reply = {};
pycmd = function (msg, cb) { calls.push(msg); if (cb) { cb(reply); } };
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

    def test_save_with_nothing_changed_sends_nothing(self, run_in_page, script):
        said, count = _run(
            run_in_page,
            script,
            "fire(save, 'click'); out.push(note()); out.push(calls.length);",
        )

        assert (said, count) == ("Nothing has changed.", 0)

    def test_save_sends_only_the_tab_that_changed(self, run_in_page, script):
        (envelope,) = _run(
            run_in_page,
            script,
            "const box = switchIn('display_interval'); box.checked = true;"
            "fire(box, 'change'); fire(save, 'click'); out.push(sent()[0]);",
        )

        assert envelope["op"] == "save-sections"
        assert list(envelope["data"]["sections"]) == ["display_interval"]
        assert envelope["data"]["sections"]["display_interval"]["show_interval"] is True

    def test_a_refused_tab_is_named_and_put_on_screen(self, run_in_page, script):
        said, hidden = _run(
            run_in_page,
            script,
            "reply = {errors: {grading_status: 'Grading Status: not saved — x.'}};"
            "const box = switchIn('grading_status'); box.checked = false;"
            "fire(box, 'change'); fire(save, 'click');"
            "out.push(note()); out.push(panels.map(function (p) { return p.hidden; }));",
        )

        assert said == "Grading Status: not saved — x."
        assert hidden == [True, False]

    def test_a_saved_tab_is_not_sent_again(self, run_in_page, script):
        (second,) = _run(
            run_in_page,
            script,
            "const box = switchIn('display_interval'); box.checked = true;"
            "fire(box, 'change'); fire(save, 'click'); fire(save, 'click');"
            "out.push(note());",
        )

        assert second == "Nothing has changed."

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
