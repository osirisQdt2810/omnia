"""A category's settings panes, in the shipped page script, run in node on the shared fake DOM.

Grading's settings are tabs of a pane of the settings page (06-sections): each tab's form is
drawn from what Python sends, saved on its own as it changes, refused with its tab put on screen,
and undone. The AI settings are a page drawn in a pane's frame (06-embed): its document is set
once, its messages go on to Python as ``embed``, and what Python pushes runs inside it once it
has loaded. The page's markup is stood in for by the elements the script looks up.
"""

from __future__ import annotations

import json

import pytest

from omnia.gui.shell.kit.assets import with_i18n
from omnia.gui.shell.settings import document as settings_html
from omnia.gui.shell.settings.category_tabs import CategorySettings
from omnia.plugins.grading.settings.display_interval import DisplayIntervalSetting
from omnia.plugins.grading.settings.grading_status import GradingStatusSetting

_IDS = ["display_interval", "grading_status"]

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
const timers = [];
window.setTimeout = function (cb) { timers.push(cb); return timers.length; };
window.clearTimeout = function (id) { if (id) { timers[id - 1] = null; } };
function tick() {
  const due = timers.splice(0, timers.length);
  due.forEach(function (cb) { if (cb) { cb(); } });
}
document.body.dataset = {};
const side = make(document.body, "aside", {});
const search = make(side, "input", {id: "omnia-search"});
search.value = "";
const navOverview = make(side, "button", {class: "omnia-nav", "data-pane": ""});
const gear = make(side, "button",
  {class: "omnia-side-btn omnia-side-settings omnia-settings-link", "data-pane": "settings:Grading"});
const aiGear = make(side, "button",
  {class: "omnia-side-btn omnia-side-settings omnia-settings-link", "data-pane": "settings:AI"});
const main = make(document.body, "main", {id: "omnia-main"});
const overview = make(main, "section", {id: "omnia-overview"});
overview.hidden = false;
make(overview, "h1", {});
make(overview, "span", {class: "omnia-ov-on"}, "0");
const pane = make(main, "section",
  {class: "omnia-pane omnia-settings-pane", "data-pane": "settings:Grading", "data-kind": "sections"});
pane.hidden = true;
make(pane, "h1", {});
const refusal = make(pane, "div", {class: "omnia-callout omnia-pane-refused"});
refusal.hidden = true;
make(refusal, "span", {class: "omnia-callout-text"});
const bar = make(pane, "nav", {class: "omnia-tabs"});
const IDS = %(ids)s;
const tabButtons = IDS.map(function (id, i) {
  return make(bar, "button", {class: "omnia-tab", "data-tab": id, "aria-selected": String(i === 0)});
});
const panels = IDS.map(function (id, i) {
  const panel = make(pane, "section", {class: "omnia-tab-panel", "data-tab": id});
  panel.hidden = i !== 0;
  make(panel, "div", {class: "omnia-config-fields", "data-fields": id});
  return panel;
});
const aiPane = make(main, "section",
  {class: "omnia-pane omnia-settings-pane", "data-pane": "settings:AI", "data-kind": "embedded"});
aiPane.hidden = true;
make(aiPane, "h1", {});
const frame = make(aiPane, "iframe", {class: "omnia-embed-frame", "data-embed": "settings:AI"});
frame.srcdoc = "";
frame.contentWindow = {ran: [], eval: function (js) { this.ran.push(js); }};
const featurePane = make(main, "section",
  {class: "omnia-pane", "data-pane": "cultivation", "data-kind": "embedded"});
featurePane.hidden = true;
make(featurePane, "h1", {});
const featureSwitch = make(featurePane, "input", {role: "switch", "data-id": "cultivation"});
const featureFrame = make(featurePane, "iframe",
  {class: "omnia-embed-frame", "data-embed": "cultivation"});
featureFrame.srcdoc = "";
featureFrame.contentWindow = {ran: [], eval: function (js) { this.ran.push(js); }};
const navCultivation = make(side, "button", {class: "omnia-nav", "data-pane": "cultivation"});
// A feature whose page saves as it changes (Memory Stages): its callout above its frame, and the
// hooks its page answers the window with.
const stagesPane = make(main, "section",
  {class: "omnia-pane", "data-pane": "word_mastery", "data-kind": "embedded"});
stagesPane.hidden = true;
make(stagesPane, "h1", {});
const stagesCallout = make(stagesPane, "div", {class: "omnia-callout omnia-pane-refused"});
stagesCallout.hidden = true;
make(stagesCallout, "span", {class: "omnia-callout-text"});
const stagesFrame = make(stagesPane, "iframe",
  {class: "omnia-embed-frame", "data-embed": "word_mastery"});
stagesFrame.srcdoc = "";
const stagesPage = {flushed: 0, restored: 0, eval: function () {},
  omniaFlush: function (then) { this.flushed += 1; then(); },
  omniaRestored: function () { this.restored += 1; }};
stagesFrame.contentWindow = stagesPage;
const navStages = make(side, "button", {class: "omnia-nav", "data-pane": "word_mastery"});
function openStages() {
  replies["open-pane"]["word_mastery"] = {embed: "<p>stages</p>"};
  fire(navStages, "click"); fire(stagesFrame, "load");
}
function theToast() { return document.getElementById("omnia-toast"); }
const results = make(main, "section", {id: "omnia-results"});
results.hidden = true;
make(results, "h1", {id: "omnia-results-title"});
make(results, "div", {id: "omnia-results-list"});
make(results, "p", {id: "omnia-results-empty"});
window.__OMNIA_SEARCH = [];
const TABS = %(tabs)s;
// What Python answers, by op; `open-pane` by the pane it is asked for.
const replies = {"open-pane": {"settings:Grading": {tabs: TABS}, "settings:AI": {embed: "<p>AI</p>"}},
  "toggle": {active: true, status: "active", pageFollows: true}};
pycmd = function (msg, cb) {
  const env = JSON.parse(msg.slice("omnia:".length));
  if (env.op !== "preview") { calls.push(env); }
  if (!cb) { return; }
  const reply = replies[env.op];
  cb(env.op === "open-pane" ? (reply[env.data.id] || {}) : (reply === undefined ? {} : reply));
};
function ops() { return calls.map(function (c) { return c.op; }); }
const switchIn = (id) => document.querySelector('[data-fields="' + id + '"]').querySelector("input");
function change(id, on) { const box = switchIn(id); box.checked = on; fire(box, "change"); }
function saveNow() { fire(document.body, "keydown", {key: "s", ctrlKey: true}); }
"""


@pytest.fixture(scope="module")
def page() -> str:
    tabs = [
        CategorySettings.tab_payload(DisplayIntervalSetting(), {}),
        CategorySettings.tab_payload(GradingStatusSetting(), {"show_label": True}),
    ]
    return _PAGE % {"ids": json.dumps(_IDS), "tabs": json.dumps(tabs)}


def _run(run_in_page, page: str, *steps: str) -> list:
    script = with_i18n(settings_html.page_script())
    return run_in_page(page, script, *steps)


class TestGradingsSettingsPane:
    def test_its_gear_opens_it_and_each_tab_gets_its_form(self, run_in_page, page):
        sent, shown, current, rows = _run(
            run_in_page,
            page,
            "fire(gear, 'click');"
            "out.push(calls[0]); out.push(!pane.hidden);"
            "out.push(gear.getAttribute('aria-current'));"
            "out.push(IDS.map(function (id) { return document.querySelector("
            "'[data-fields=\"' + id + '\"]').querySelectorAll('.omnia-field').length; }));",
        )

        assert sent == {
            "plugin": "settings",
            "op": "open-pane",
            "data": {"id": "settings:Grading"},
        }
        assert shown is True and current == "page"
        assert rows == [3, 3]

    def test_a_tab_shows_its_panel_and_hides_the_others(self, run_in_page, page):
        (state,) = _run(
            run_in_page,
            page,
            "fire(gear, 'click'); fire(tabButtons[1], 'click');"
            "out.push({hidden: panels.map(function (p) { return p.hidden; }),"
            " selected: tabButtons.map(function (b) { return b.getAttribute('aria-selected'); })});",
        )

        assert state == {"hidden": [True, False], "selected": ["false", "true"]}

    def test_a_change_sends_only_its_tab_a_moment_later(self, run_in_page, page):
        before, envelope = _run(
            run_in_page,
            page,
            "fire(gear, 'click'); calls.length = 0;"
            "change('display_interval', true); out.push(calls.length);"
            "tick(); out.push(calls[0]);",
        )

        assert before == 0
        assert envelope["op"] == "save-sections"
        assert list(envelope["data"]["sections"]) == ["display_interval"]
        assert envelope["data"]["sections"]["display_interval"]["show_interval"] is True

    def test_a_refused_tab_is_named_and_put_on_screen(self, run_in_page, page):
        said, hidden = _run(
            run_in_page,
            page,
            "fire(gear, 'click');"
            "replies['save-sections'] = {errors: {grading_status: 'Grading Status: no.'}};"
            "change('grading_status', false); saveNow();"
            "out.push(refusal.hidden ? '' : refusal.textContent);"
            "out.push(panels.map(function (p) { return p.hidden; }));",
        )

        assert said == "Grading Status: no."
        assert hidden == [True, False]

    def test_undo_asks_python_and_redraws_the_tabs_it_sends_back(
        self, run_in_page, page
    ):
        sent, checked = _run(
            run_in_page,
            page,
            "fire(gear, 'click'); change('display_interval', true); saveNow();"
            "replies['undo-sections'] = {tabs: [TABS[0]]};"
            "fire(document.getElementById('omnia-toast').querySelector('.omnia-toast-undo'),"
            " 'click');"
            "out.push(ops()); out.push(switchIn('display_interval').checked);",
        )

        assert sent == ["open-pane", "save-sections", "undo-sections"]
        assert checked is False  # drawn again as stored

    def test_leaving_it_saves_what_was_waiting_first(self, run_in_page, page):
        (sent,) = _run(
            run_in_page,
            page,
            "fire(gear, 'click'); change('display_interval', true);"
            "fire(navOverview, 'click'); out.push(ops());",
        )

        assert sent == ["open-pane", "save-sections", "open-pane"]

    def test_a_dependent_field_is_greyed_until_its_switch_is_on(
        self, run_in_page, page
    ):
        greyed, freed = _run(
            run_in_page,
            page,
            "fire(gear, 'click');"
            "const rows = document.querySelector('[data-fields=\"display_interval\"]')"
            ".querySelectorAll('.omnia-field');"
            "out.push(rows[1].getAttribute('aria-disabled'));"
            "change('display_interval', true); out.push(rows[1].getAttribute('aria-disabled'));",
        )

        assert (greyed, freed) == ("true", "false")

    def test_each_tab_opens_with_its_sections_preview(self, run_in_page, page):
        (shown,) = _run(
            run_in_page,
            page,
            "fire(gear, 'click');"
            "out.push(panels.map(function (p) {"
            " const hero = p.querySelector('.omnia-hero');"
            " return hero && hero.getAttribute('data-preview'); }));",
        )

        assert shown == _IDS


class TestTheAiSettingsInAFrame:
    def test_its_page_is_drawn_in_the_frame_and_the_frame_fills_the_window(
        self, run_in_page, page
    ):
        doc, loaded, kind = _run(
            run_in_page,
            page,
            "fire(aiGear, 'click');"
            "out.push(frame.srcdoc); out.push(frame.getAttribute('data-loaded'));"
            "out.push(document.body.dataset.kind);",
        )

        assert doc == "<p>AI</p>"
        assert loaded == "false"
        assert kind == "embedded"

    def test_opening_it_again_keeps_the_page_as_it_was(self, run_in_page, page):
        (doc,) = _run(
            run_in_page,
            page,
            "fire(aiGear, 'click'); frame.srcdoc = 'as left';"
            "replies['open-pane']['settings:AI'] = {};"
            "fire(navOverview, 'click'); fire(aiGear, 'click'); out.push(frame.srcdoc);",
        )

        assert doc == "as left"

    def test_a_push_waits_for_the_page_to_load_then_runs_inside_it(
        self, run_in_page, page
    ):
        before, after = _run(
            run_in_page,
            page,
            "fire(aiGear, 'click');"
            "window.omniaEmbed.run('settings:AI', 'a();');"
            "out.push(frame.contentWindow.ran.slice());"
            "fire(frame, 'load'); window.omniaEmbed.run('settings:AI', 'b();');"
            "out.push(frame.contentWindow.ran.slice());",
        )

        assert before == []
        assert after == ["a();", "b();"]

    def test_a_framed_message_goes_to_python_as_embed_with_its_pane(
        self, run_in_page, page
    ):
        envelope, answer = _run(
            run_in_page,
            page,
            "replies['embed'] = {ok: 1};"
            "let got = null;"
            "window.omniaEmbed.send('settings:AI', 'omnia:{\"op\":\"x\"}',"
            " function (res) { got = res; });"
            "out.push(calls[calls.length - 1]); out.push(got);",
        )

        assert envelope == {
            "plugin": "settings",
            "op": "embed",
            "data": {"id": "settings:AI", "message": 'omnia:{"op":"x"}'},
        }
        assert answer == {"ok": 1}

    def test_a_page_redrawn_whole_waits_for_its_new_document(self, run_in_page, page):
        doc, loaded, queued, ran = _run(
            run_in_page,
            page,
            "fire(aiGear, 'click'); fire(frame, 'load');"
            "window.omniaEmbed.mount('settings:AI', '<p>again</p>');"
            "window.omniaEmbed.run('settings:AI', 'later();');"
            "out.push(frame.srcdoc); out.push(frame.getAttribute('data-loaded'));"
            "out.push(frame.contentWindow.ran.slice());"
            "fire(frame, 'load'); out.push(frame.contentWindow.ran.slice());",
        )

        assert doc == "<p>again</p>" and loaded == "false"
        assert queued == [] and ran == ["later();"]


class TestAFeaturesOwnPage:
    """Cultivation draws its own page in its pane, drawn anew when it is switched."""

    def test_switching_it_on_on_its_pane_asks_for_its_page(self, run_in_page, page):
        sent, doc = _run(
            run_in_page,
            page,
            "fire(navCultivation, 'click'); calls.length = 0;"
            "replies['open-pane']['cultivation'] = {embed: '<p>cards</p>'};"
            "featureSwitch.checked = true; fire(featureSwitch, 'change');"
            "out.push(ops()); out.push(featureFrame.srcdoc);",
        )

        assert sent == ["toggle", "open-pane"]
        assert doc == "<p>cards</p>"

    def test_switching_it_off_draws_its_page_anew_for_setting_it_up(
        self, run_in_page, page
    ):
        """Off, the pane said "You can still set it up" over an empty frame."""
        sent, doc, loaded = _run(
            run_in_page,
            page,
            "replies['open-pane']['cultivation'] = {embed: '<p>cards</p>'};"
            "fire(navCultivation, 'click'); calls.length = 0;"
            "replies['toggle'] = {active: false, status: 'off', pageFollows: true};"
            "replies['open-pane']['cultivation'] = {embed: '<p>set it up</p>'};"
            "featureSwitch.checked = false; fire(featureSwitch, 'change');"
            "out.push(ops()); out.push(featureFrame.srcdoc);"
            "out.push(featureFrame.getAttribute('data-loaded'));",
        )

        assert sent == ["toggle", "open-pane"]
        assert doc == "<p>set it up</p>" and loaded == "false"

    def test_a_page_that_sets_its_feature_up_stays_when_it_is_switched_off(
        self, run_in_page, page
    ):
        (doc,) = _run(
            run_in_page,
            page,
            "replies['open-pane']['cultivation'] = {embed: '<p>setup</p>'};"
            "fire(navCultivation, 'click');"
            "replies['toggle'] = {active: false, status: 'off', pageFollows: false};"
            "featureSwitch.checked = false; fire(featureSwitch, 'change');"
            "out.push(featureFrame.srcdoc);",
        )

        assert doc == "<p>setup</p>"


class TestAFramedPageThatSavesAsItChanges:
    """Memory Stages and Note Maintenance save in their frame; the window says how it went."""

    def test_a_save_is_said_in_the_toast_with_undo(self, run_in_page, page):
        shown, words, undo, callout = _run(
            run_in_page,
            page,
            "openStages();"
            "window.omniaEmbed.saved('word_mastery', 'Vocab — saved', '');"
            "out.push(!theToast().hidden);"
            "out.push(theToast().querySelector('.omnia-toast-text').textContent);"
            "out.push(!theToast().querySelector('.omnia-toast-undo').hidden);"
            "out.push(stagesCallout.hidden);",
        )

        assert (shown, words, undo, callout) == (True, "Vocab — saved", True, True)

    def test_undo_asks_python_and_has_the_page_drawn_anew(self, run_in_page, page):
        sent, restored, said = _run(
            run_in_page,
            page,
            "openStages();"
            "window.omniaEmbed.saved('word_mastery', 'Vocab — saved', 'looks wrong');"
            "replies['undo-config'] = {id: 'word_mastery'};"
            "fire(theToast().querySelector('.omnia-toast-undo'), 'click');"
            "out.push(ops().slice(-1)); out.push(stagesPage.restored);"
            "out.push([theToast().querySelector('.omnia-toast-text').textContent,"
            " stagesCallout.hidden]);",
        )

        assert sent == ["undo-config"] and restored == 1
        assert said == ["Undone", True]  # the callout of the save taken back goes

    def test_a_change_it_could_not_keep_is_said_in_the_callout(self, run_in_page, page):
        shown, words, cleared = _run(
            run_in_page,
            page,
            "openStages();"
            "window.omniaEmbed.refused('word_mastery', 'Not saved — no main card type.');"
            "out.push(!stagesCallout.hidden); out.push(stagesCallout.textContent);"
            "window.omniaEmbed.refused('word_mastery', ''); out.push(stagesCallout.hidden);",
        )

        assert shown is True and words == "Not saved — no main card type."
        assert cleared is True

    def test_a_setup_that_only_looks_wrong_is_saved_and_said_in_the_callout(
        self, run_in_page, page
    ):
        toast, callout = _run(
            run_in_page,
            page,
            "openStages();"
            "window.omniaEmbed.saved('word_mastery', 'Saved', 'Saved, but it looks wrong — x');"
            "out.push(!theToast().hidden);"
            "out.push([stagesCallout.hidden, stagesCallout.textContent]);",
        )

        assert toast is True
        assert callout == [False, "Saved, but it looks wrong — x"]

    def test_saving_everything_saves_what_it_still_waits_to_save(
        self, run_in_page, page
    ):
        (flushed,) = _run(
            run_in_page,
            page,
            "openStages(); saveNow(); out.push(stagesPage.flushed);",
        )

        assert flushed == 1

    def test_it_never_holds_the_pane_nor_the_language(self, run_in_page, page):
        sent, flushed = _run(
            run_in_page,
            page,
            "openStages(); calls.length = 0;"
            "fire(navOverview, 'click'); out.push(ops()); out.push(stagesPage.flushed);",
        )

        assert sent == ["open-pane"] and flushed == 0
