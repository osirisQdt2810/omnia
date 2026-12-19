"""Cultivation's page script (``web/page.js``), run in node on the shared fake DOM.

Its *How it counts* tab draws a control for each setting Python baked in (the start day as a
date box, the suspended cards as a switch), saves each as it changes through the op named as
its key, and puts the stored value back when a save is refused. A card arriving carries the
start day it counted from.
"""

from __future__ import annotations

import json
import types

import pytest

from tests.gui.aqt_stubs import install_gui_stubs

install_gui_stubs()

from omnia.gui.progress.cultivation import page as html_module  # noqa: E402
from omnia.gui.progress.cultivation.page import CultivationPage  # noqa: E402
from omnia.gui.shell.kit.assets import (  # noqa: E402
    info_marker,
    read_asset,
    with_i18n,
    with_sender,
)
from omnia.gui.shell.kit.embedded import FrameHost  # noqa: E402
from omnia.plugins.progress.cultivation import CultivationPlugin  # noqa: E402
from omnia.plugins.progress.cultivation.config import CultivationSettings  # noqa: E402


@pytest.fixture(scope="module")
def settings() -> dict:
    """What the page bakes in, from the real model's fields and words."""
    plugin = types.SimpleNamespace(
        settings=CultivationSettings(start_date="2026-11-01", include_suspended=True),
        config_schema=lambda: CultivationPlugin().config_schema(),
        add_listener=lambda _listener: None,
    )
    host = FrameHost(
        eval_js=lambda _js: None,
        set_html=lambda _html: None,
        parent_widget=lambda: None,
    )
    return CultivationPage(plugin, host).settings_payload()  # type: ignore[arg-type]


_HARNESS = """
Object.defineProperty(Node.prototype, "dataset", {
  get: function () { return this._dataset || (this._dataset = {}); },
});
const timers = [];
globalThis.setTimeout = function (cb) { timers.push(cb); return timers.length; };
globalThis.clearTimeout = function (id) { if (id) { timers[id - 1] = null; } };
function tick() { timers.splice(0, timers.length).forEach(function (cb) { if (cb) { cb(); } }); }
make(document.body, "button", {id: "cv-refresh"});
make(document.body, "div", {id: "cv-anki"});
make(document.body, "section", {id: "cv-setup"});
make(document.body, "div", {id: "cv-toast", class: "cv-toast cv-hidden"});
window.__CV = %(settings)s;
const replies = {
  start_date: {saved: true, value: "2026-10-15"},
  include_suspended: {saved: true, value: false},
};
const sent = [];
pycmd = function (msg, cb) {
  const env = JSON.parse(msg.slice("omnia:".length));
  sent.push(env);
  if (cb) { cb(replies[env.op]); }
};
function settingOps() {
  return sent.filter(function (e) { return e.op !== "refresh"; })
    .map(function (e) { return [e.op, e.data]; });
}
function $(id) { return document.getElementById(id); }
const toastText = function () { return $("cv-toast").textContent; };
"""


def _run(run_in_page, settings: dict, *steps: str) -> list:
    harness = _HARNESS % {"settings": json.dumps(settings)}
    script = with_i18n(
        with_sender(
            info_marker()[1] + "\n" + read_asset(html_module.__file__, "web", "page.js")
        )
    )
    return run_in_page(harness, script, *steps)


class TestTheControls:
    def test_each_setting_has_its_control_with_its_stored_value(
        self, run_in_page, settings
    ):
        day, switch, labels = _run(
            run_in_page,
            settings,
            "const day = $('cv-set-start_date');"
            "out.push([day.type, day.value, day.max]);"
            "const box = $('cv-set-include_suspended');"
            "out.push([box.type, box.checked, box.parentNode.className]);"
            "out.push(document.querySelectorAll('.cv-field-label')"
            ".map(function (l) { return l.textContent; }));",
        )

        assert day == ["date", "2026-11-01", settings["today"]]
        assert switch == ["checkbox", True, "cv-switch"]
        assert labels == [
            "Count words reviewed since",
            "Count suspended and buried cards",
        ]


class TestTheSuspendedCards:
    def test_flipping_the_switch_saves_it(self, run_in_page, settings):
        ops, toast = _run(
            run_in_page,
            settings,
            "const box = $('cv-set-include_suspended'); box.checked = false;"
            "fire(box, 'change'); out.push(settingOps()); out.push(toastText());",
        )

        assert ops == [["include_suspended", {"value": False}]]
        assert toast == "Saved"

    def test_a_refused_save_puts_the_switch_back(self, run_in_page, settings):
        checked, toast = _run(
            run_in_page,
            settings,
            "replies.include_suspended = {error: 'db is locked'};"
            "const box = $('cv-set-include_suspended'); box.checked = false;"
            "fire(box, 'change'); out.push(box.checked); out.push(toastText());",
        )

        assert checked is True and toast == "db is locked"


class TestTheStartDay:
    def test_a_day_picked_is_saved_once_it_rests(self, run_in_page, settings):
        before, after, toast = _run(
            run_in_page,
            settings,
            "const day = $('cv-set-start_date');"
            "day.value = '0002-10-15'; fire(day, 'change');"
            "day.value = '2026-10-15'; fire(day, 'change');"
            "out.push(settingOps()); tick(); out.push(settingOps()); out.push(toastText());",
        )

        assert before == []
        assert after == [["start_date", {"value": "2026-10-15"}]]
        assert toast == "Saved"

    def test_leaving_the_box_saves_it_at_once(self, run_in_page, settings):
        (ops,) = _run(
            run_in_page,
            settings,
            "const day = $('cv-set-start_date');"
            "day.value = '2026-10-15'; fire(day, 'change'); fire(day, 'blur');"
            "out.push(settingOps());",
        )

        assert ops == [["start_date", {"value": "2026-10-15"}]]

    def test_a_refused_day_puts_the_stored_one_back(self, run_in_page, settings):
        value, toast = _run(
            run_in_page,
            settings,
            "replies.start_date = {error: 'The start day cannot be after today.'};"
            "const day = $('cv-set-start_date');"
            "day.value = '2999-01-01'; fire(day, 'change'); tick();"
            "out.push(day.value); out.push(toastText());",
        )

        assert value == "2026-11-01"
        assert toast == "The start day cannot be after today."

    def test_an_emptied_box_shows_the_stored_day_and_saves_nothing(
        self, run_in_page, settings
    ):
        value, ops = _run(
            run_in_page,
            settings,
            "const day = $('cv-set-start_date');"
            "day.value = ''; fire(day, 'change'); tick();"
            "out.push(day.value); out.push(settingOps());",
        )

        assert (value, ops) == ("2026-11-01", [])

    def test_a_card_after_start_over_shows_its_start_day_and_readies_the_button(
        self, run_in_page, settings
    ):
        armed, value, ready = _run(
            run_in_page,
            settings,
            "const again = $('cv-start-over');"
            "fire(again, 'click'); fire(again, 'click'); out.push(again.disabled);"
            "window.cultivation.update('anki', {missing: true, error: 'x',"
            " start: '2026-12-05'});"
            "out.push($('cv-set-start_date').value); out.push(again.disabled);",
        )

        assert armed is True and value == "2026-12-05" and ready is False


class TestSwitchedOff:
    """Off, the pane still draws the page: its settings, and a card saying when the level comes."""

    @pytest.fixture
    def off(self, settings) -> dict:
        return {**settings, "running": False}

    def test_the_card_says_the_level_comes_once_it_is_on(self, run_in_page, off):
        (card,) = _run(
            run_in_page,
            off,
            "window.cultivation.update('anki', {domain: 'anki', off: true});"
            "out.push($('cv-anki').innerHTML);",
        )

        assert "Your level shows here once Cultivation is on." in card

    def test_there_is_no_history_to_start_over_and_nothing_to_refresh(
        self, run_in_page, off
    ):
        (state,) = _run(
            run_in_page,
            off,
            "out.push({again: !!$('cv-start-over'), refresh: $('cv-refresh').hidden,"
            " day: !!$('cv-set-start_date')});",
        )

        assert state == {"again": False, "refresh": True, "day": True}

    def test_running_it_keeps_both(self, run_in_page, settings):
        (state,) = _run(
            run_in_page,
            settings,
            "out.push({again: !!$('cv-start-over'), refresh: !!$('cv-refresh').hidden});",
        )

        assert state == {"again": True, "refresh": False}


#: The page's two tabs and their panels, as ``web/page.html`` lays them out.
_TABS = """
["overview", "setup"].forEach(function (name, index) {
  const tab = make(document.body, "button", {class: index ? "cv-tab" : "cv-tab cv-tab-on"});
  tab.dataset.tab = name;
  const panel = make(document.body, "section", {class: index ? "cv-panel cv-hidden" : "cv-panel"});
  panel.dataset.panel = name;
});
function onScreen() {
  return document.querySelectorAll(".cv-tab").filter(function (t) {
    return t.classList.contains("cv-tab-on"); }).map(function (t) { return t.dataset.tab; })
    .concat(document.querySelectorAll(".cv-panel").filter(function (p) {
      return !p.classList.contains("cv-hidden"); }).map(function (p) { return p.dataset.panel; }));
}
"""


def _run_with_tabs(run_in_page, settings: dict, *steps: str) -> list:
    harness = _HARNESS % {"settings": json.dumps(settings)} + _TABS
    script = with_i18n(
        with_sender(
            info_marker()[1] + "\n" + read_asset(html_module.__file__, "web", "page.js")
        )
    )
    return run_in_page(harness, script, *steps)


class TestTheTabSurvivesALanguageSwitch:
    """The settings window hands the page drawn anew the tab it was on (gui/shell/settings)."""

    def test_how_it_counts_is_said_and_put_back(self, run_in_page, settings):
        (place,) = _run_with_tabs(
            run_in_page,
            settings,
            "fire(document.querySelectorAll('.cv-tab')[1], 'click');"
            "out.push(window.omniaPlace());",
        )
        (shown,) = _run_with_tabs(
            run_in_page,
            settings,
            f"window.omniaRestorePlace({json.dumps(place)}); out.push(onScreen());",
        )

        assert place == {"tab": "setup"}
        assert shown == ["setup", "setup"]

    def test_a_tab_it_does_not_have_leaves_the_overview(self, run_in_page, settings):
        (shown,) = _run_with_tabs(
            run_in_page,
            settings,
            "window.omniaRestorePlace({tab: 'gone'}); out.push(onScreen());",
        )

        assert shown == ["overview", "overview"]
