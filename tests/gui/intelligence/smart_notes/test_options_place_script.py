"""Smart Notes' Options keep their tab across a language switch (``window.omniaPlace``).

The settings window draws the page anew in the other language and hands it back what it said
before (gui/shell/settings 06-embed). The Options wiring is cut out of the shipped script
(``web/05-handlers.js``) and run on the shared fake DOM, with the modal and its tabs laid out
as ``web/page.html`` has them. Its tabs are one form: switching them keeps every edit, so the
unsaved-changes guard has nothing to hold there.
"""

from __future__ import annotations

import json

import omnia.gui.intelligence.smart_notes.document as html_module
from omnia.gui.shell.kit.assets import read_asset

_START = "  function closeOptions() {"
_END = "  // --- AI settings"

_DOM = """
const optionsBtn = make(document.body, "button", {id: "sn-options"});
const optionsModal = make(document.body, "div", {id: "sn-options-modal"});
optionsModal.hidden = true;
const optionsClose = make(optionsModal, "button", {});
const optionsDone = make(optionsModal, "button", {});
const link = make(optionsModal, "button", {class: "sn-tab sn-tab-link"});
link.dataset = {};
["general", "tools", "integrations", "advanced"].forEach(function (name) {
  const tab = make(optionsModal, "button", {class: "sn-tab", "data-tab": name});
  tab.dataset = {tab: name};
  const pane = make(optionsModal, "div", {class: "sn-tabpane"});
  pane.dataset = {pane: name};
});
const field = make(optionsModal, "input", {});
field.value = "";
function refreshInstallStatus() { calls.push("install-status"); }
function loadUserTools() { calls.push("user-tools"); }
function tabEl(name) {
  return document.querySelectorAll(".sn-tab").filter(function (t) { return t.dataset.tab === name; })[0];
}
function onScreen() {
  return {
    open: !optionsModal.hidden,
    tabs: document.querySelectorAll(".sn-tab").filter(function (t) {
      return t.classList.contains("sn-tab-active"); }).map(function (t) { return t.dataset.tab; }),
    panes: document.querySelectorAll(".sn-tabpane").filter(function (p) { return !p.hidden; })
      .map(function (p) { return p.dataset.pane; }),
  };
}
"""


def _options_wiring() -> str:
    script = read_asset(html_module.__file__, "web", "05-handlers.js")
    start = script.index(_START)
    return script[start : script.index(_END, start)]


def _run(run_in_page, *steps: str) -> list:
    return run_in_page(_DOM, _options_wiring(), *steps)


class TestTheOptionsTabSurvivesALanguageSwitch:
    def test_options_open_on_integrations_are_said_and_put_back(self, run_in_page):
        (place,) = _run(
            run_in_page,
            "fire(optionsBtn, 'click'); fire(tabEl('integrations'), 'click');"
            "out.push(window.omniaPlace());",
        )
        (shown,) = _run(
            run_in_page,
            f"window.omniaRestorePlace({json.dumps(place)}); out.push(onScreen());",
        )

        assert place == {"options": True, "tab": "integrations"}
        assert shown == {
            "open": True,
            "tabs": ["integrations"],
            "panes": ["integrations"],
        }

    def test_options_left_closed_stay_closed(self, run_in_page):
        (place,) = _run(
            run_in_page,
            "fire(optionsBtn, 'click'); fire(tabEl('tools'), 'click');"
            "fire(optionsDone, 'click'); out.push(window.omniaPlace());",
        )
        (state,) = _run(
            run_in_page,
            f"window.omniaRestorePlace({json.dumps(place)});"
            "out.push({open: !optionsModal.hidden, asked: calls});",
        )

        assert place == {"options": False, "tab": "tools"}
        assert state == {"open": False, "asked": []}

    def test_a_tab_it_does_not_have_opens_options_on_general(self, run_in_page):
        (shown,) = _run(
            run_in_page,
            "window.omniaRestorePlace({options: true, tab: 'gone'}); out.push(onScreen());",
        )

        assert shown == {"open": True, "tabs": ["general"], "panes": ["general"]}


class TestSwitchingAnOptionsTabKeepsEdits:
    def test_an_edit_on_general_is_still_there_after_advanced(self, run_in_page):
        (value,) = _run(
            run_in_page,
            "fire(optionsBtn, 'click'); field.value = '12';"
            "fire(tabEl('advanced'), 'click'); fire(tabEl('general'), 'click');"
            "out.push(field.value);",
        )

        assert value == "12"
