"""The Samples category, in the shipped page script, run in node on the shared fake DOM.

One Samples item with the sample open nested under it (shown, marked, kept while another pane is
open, sent along with a language switch), the Samples pane's rows and their buttons, and the
Features pane: a tab per sample feature whose form is the one Python builds, kept saved with
``save-sample-feature``, offering only the installed samples' note types to add.
"""

from __future__ import annotations

import json

import pytest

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
Object.defineProperty(Node.prototype, "innerHTML", {
  set: function (v) { this.children = []; this._text = String(v); },
  get: function () { return this._text; },
});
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
document.body.dataset = {};
const side = make(document.body, "aside", {});
const search = make(side, "input", {id: "omnia-search"});
search.value = "";
const navOverview = make(side, "button", {class: "omnia-nav", "data-pane": ""});
const langVi = make(side, "button",
  {"data-op": "set-language", "data-lang": "vi", "aria-pressed": "false"});
const others = make(side, "div", {class: "omnia-nav-group"});
const navA = make(others, "button", {class: "omnia-nav", "data-pane": "a"});
const group = make(side, "div", {class: "omnia-nav-group"});
const head = make(group, "div", {class: "omnia-side-head"});
make(head, "div", {class: "omnia-side-label"}, "Samples & study");
const featuresButton = make(head, "button",
  {class: "omnia-side-features", "data-pane": "samples:features"});
const navSamples = make(group, "button",
  {class: "omnia-nav", "data-pane": "samples:library", "data-family": "sample:"});
const kids = make(group, "div", {class: "omnia-nav-children"});
function child(id) {
  const node = make(kids, "button", {class: "omnia-nav omnia-nav-child", "data-pane": "sample:" + id});
  node.hidden = START_CHILD !== "sample:" + id;
  return node;
}
const childVocab = child("vocab");
const childQuiz = child("quiz");
const main = make(document.body, "main", {id: "omnia-main"});
const overview = make(main, "section", {id: "omnia-overview"});
make(overview, "h1", {});
const paneA = make(main, "section", {class: "omnia-pane", "data-pane": "a"});
paneA.hidden = true;
make(paneA, "h1", {});
const paneSamples = make(main, "section",
  {class: "omnia-pane omnia-settings-pane", "data-pane": "samples:library", "data-kind": "samples"});
paneSamples.hidden = true;
make(paneSamples, "h1", {});
const rowVocab = make(paneSamples, "div", {class: "omnia-frow omnia-frow-sample", "data-sample": "vocab"});
const rowOpen = make(rowVocab, "button", {class: "omnia-frow-open", "data-pane": "sample:vocab"});
const rowDot = make(rowOpen, "span", {class: "omnia-tone-dot", "data-hue": "indigo"});
const rowStatus = make(rowOpen, "span", {class: "omnia-frow-status-text"}, "Not installed");
const rowAction = make(rowVocab, "button",
  {class: "omnia-btn omnia-frow-action", "data-sample-id": "vocab", "data-op": "install"}, "Install");
function samplePane(id) {
  const node = make(main, "section",
    {class: "omnia-pane omnia-settings-pane", "data-pane": "sample:" + id, "data-kind": "sample"});
  node.hidden = true;
  make(node, "h1", {});
  make(node, "div", {class: "omnia-sample", "data-sample": id});
  return node;
}
const paneVocab = samplePane("vocab");
const paneQuiz = samplePane("quiz");
const paneFeatures = make(main, "section",
  {class: "omnia-pane omnia-settings-pane", "data-pane": "samples:features",
   "data-kind": "sample-features"});
paneFeatures.hidden = true;
make(paneFeatures, "h1", {});
const refusal = make(paneFeatures, "div", {class: "omnia-callout omnia-pane-refused"});
refusal.hidden = true;
make(refusal, "span", {class: "omnia-callout-text"});
const tabs = make(paneFeatures, "nav", {class: "omnia-tabs", role: "tablist"});
const tabThread = make(tabs, "button",
  {class: "omnia-tab", role: "tab", "data-tab": "thread_view", "aria-selected": "true"});
const panel = make(paneFeatures, "section", {class: "omnia-tab-panel", "data-tab": "thread_view"});
make(panel, "div", {class: "omnia-tab-intro"});
const fields = make(panel, "div", {class: "omnia-config-fields", "data-fields": "thread_view"});
const results = make(main, "section", {id: "omnia-results"});
results.hidden = true;
make(results, "h1", {id: "omnia-results-title"});
const list = make(results, "div", {id: "omnia-results-list"});
make(results, "p", {id: "omnia-results-empty"});
window.__OMNIA_SEARCH = [
  {label: "Speed", where: "Reviewing", pane: "a", key: "", tab: ""},
  {label: "AnkiVocabulary", where: "Samples & study", pane: "sample:vocab", key: "", tab: ""},
  {label: "Note type features", where: "Samples & study", pane: "samples:features",
   key: "", tab: ""},
];
const SAMPLE = {id: "vocab", title: "Vocab", version: "version 1", actions: [],
  status: {label: "Not installed", explanation: "", tone: "indigo"}, features: [],
  featuresNote: ""};
const replies = {
  "open-pane": function (data) {
    if (data.id === "samples:features") { return {sampleFeatures: FEATURES}; }
    if (data.id.indexOf("sample:") === 0) { return {sample: SAMPLE}; }
    return {};
  },
  "undo-sample-feature": function () { return {sampleFeatures: FEATURES}; },
};
pycmd = function (msg, cb) {
  const env = JSON.parse(msg.slice("omnia:".length));
  calls.push(env);
  const reply = replies[env.op];
  if (cb) { cb(reply ? reply(env.data) : {}); }
};
function ops() { return calls.map(function (c) { return c.op; }); }
function saveNow() { fire(document.body, "keydown", {key: "s", ctrlKey: true}); }
function shown() {
  return kids.children.filter(function (n) { return !n.hidden; })
    .map(function (n) { return n.getAttribute("data-pane"); });
}
function map() { return fields.querySelector(".omnia-ctl--note_type_map"); }
function listed() {
  return map().querySelectorAll(".omnia-map-item").map(function (item) {
    return item.querySelector(".omnia-map-name").textContent;
  });
}
function offered() {
  const box = map().querySelector(".omnia-map-add-input");
  box.value = "";
  fire(box, "focus");
  return document.querySelector(".omnia-drop-floating").querySelectorAll(".omnia-drop-item")
    .map(function (item) { return item.textContent; });
}
function add(typed) {
  const box = map().querySelector(".omnia-map-add-input");
  box.value = typed;
  fire(box, "input");
  fire(box, "keydown", {key: "Enter"});
}
function entry(name) {
  return map().querySelectorAll(".omnia-map-item").filter(function (i) {
    return i.querySelector(".omnia-map-name").textContent === name;
  })[0];
}
function saved() {
  return calls.filter(function (c) { return c.op === "save-sample-feature"; });
}
"""


def _features(tmp_path, installed: tuple[str, ...] = ("ankivocabulary",)) -> dict:
    """What Python sends for the Features pane: the shipped feature, real forms."""
    from omnia.core.language.guides import GuideCatalog
    from omnia.gui.samples.library.leads import CardFronts
    from omnia.gui.samples.library.pane import SamplePanes
    from omnia.gui.shell.settings.form.choices.collection import CollectionChoices
    from omnia.plugins.samples.library.catalog import SampleCatalog
    from tests.conftest import REPO_ROOT
    from tests.plugins.samples.library.library_fakes import FakeRepo

    names = ("AnkiVocabulary", "Basic", "Interview Speaking")

    class _Reader:
        note_types = staticmethod(lambda: list(names))
        same_name = staticmethod(lambda _sample, _names: None)
        names_of = staticmethod(lambda _name: None)
        fronts = staticmethod(lambda _name: CardFronts())

    catalog = SampleCatalog(REPO_ROOT / "docs" / "samples")
    record = {
        sample_id: {
            "version": catalog.get(sample_id).manifest.version,
            "note_type": catalog.get(sample_id).note_type.name,
            "tools": {},
        }
        for sample_id in installed
    }
    panes = SamplePanes(
        FakeRepo({"sample_library": {"installed": record}}),
        GuideCatalog(REPO_ROOT / "docs" / "guidance"),
        catalog=catalog,
        tools_dir=tmp_path,
        reader=_Reader(),
    )
    return panes.features_pane.payload(
        choices=CollectionChoices(
            note_types=names,
            fields_by_note_type={
                "AnkiVocabulary": ("Word", "Meaning"),
                "Basic": ("Front", "Back"),
                "Interview Speaking": ("Prompt", "Answer", "Back"),
            },
        )
    )


@pytest.fixture
def run(run_in_page, tmp_path):
    def go(*steps: str, start_child: str = "", installed=("ankivocabulary",)) -> list:
        page = (
            f"const START_CHILD = {json.dumps(start_child)};\n"
            f"const FEATURES = {json.dumps(_features(tmp_path, installed))};\n" + _PAGE
        )
        return run_in_page(page, with_i18n(settings_html.page_script()), *steps)

    return go


class TestTheNestedSample:
    def test_none_is_shown_until_a_sample_is_opened(self, run):
        assert run("out.push(shown());") == [[]]

    def test_opening_a_sample_shows_it_nested_and_marked(self, run):
        nested, marked, samples = run(
            "fire(rowOpen, 'click');"
            "out.push(shown()); out.push(childVocab.getAttribute('aria-current'));"
            "out.push(navSamples.getAttribute('aria-current'));"
        )

        assert nested == ["sample:vocab"]
        assert (marked, samples) == ("page", None)

    def test_a_bundles_member_is_shown_under_its_bundle(self, run):
        nested, marked, bundle = run(
            "childQuiz.setAttribute('data-inside', 'sample:vocab');"
            "window.omniaSettings.openPane('sample:quiz');"
            "out.push(shown(), childVocab.getAttribute('aria-current'));"
            "window.omniaSettings.openPane('sample:vocab'); out.push(shown());"
        )

        assert nested == ["sample:vocab", "sample:quiz"] and marked is None
        assert bundle == ["sample:vocab"]

    def test_it_stays_nested_while_another_pane_is_open(self, run):
        nested, marked, ops = run(
            "fire(rowOpen, 'click'); fire(navA, 'click');"
            "out.push(shown()); out.push(childVocab.getAttribute('aria-current'));"
            "fire(childVocab, 'click'); out.push(ops());"
        )

        assert nested == ["sample:vocab"] and marked is None
        assert ops == ["open-pane", "open-pane", "open-pane"]

    def test_opening_another_sample_takes_its_place(self, run):
        (nested,) = run(
            "fire(rowOpen, 'click');"
            "window.omniaSettings.openPane('sample:quiz'); out.push(shown());"
        )

        assert nested == ["sample:quiz"]

    def test_a_search_hit_on_a_sample_shows_it_nested(self, run):
        nested, sent = run(
            "search.value = 'ankivoc'; fire(search, 'input');"
            "fire(list.children[0], 'click'); out.push(shown());"
            "out.push(calls[calls.length - 1]);"
        )

        assert nested == ["sample:vocab"]
        assert sent["data"] == {"id": "sample:vocab"}

    def test_the_page_drawn_with_one_nested_keeps_it(self, run):
        (nested,) = run(
            "fire(navA, 'click'); out.push(shown());", start_child="sample:quiz"
        )

        assert nested == ["sample:quiz"]

    def test_the_language_switch_sends_it_along(self, run):
        (sent,) = run(
            "fire(rowOpen, 'click'); fire(navA, 'click'); fire(langVi, 'click');"
            "out.push(calls[calls.length - 1]);"
        )

        assert sent["op"] == "set-language"
        assert sent["data"] == {
            "language": "vi",
            "view": "a",
            "sample": "sample:vocab",
            "place": {"tab": "", "scroll": 0, "guide": None, "frame": None},
        }

    def test_samples_stays_in_a_narrowed_sidebar_for_a_sample(self, run):
        samples_hidden, child_hidden, other_hidden = run(
            "search.value = 'ankivoc'; fire(search, 'input');"
            "out.push(!!navSamples.hidden); out.push(!!childVocab.hidden);"
            "out.push(!!navA.hidden);"
        )

        assert (samples_hidden, child_hidden, other_hidden) == (False, True, True)

    def test_a_search_that_finds_no_sample_hides_the_one_nested(self, run):
        child_hidden, group_hidden, samples_hidden = run(
            "fire(navA, 'click'); search.value = 'speed'; fire(search, 'input');"
            "out.push(!!childVocab.hidden); out.push(!!group.hidden);"
            "out.push(!!navSamples.hidden);",
            start_child="sample:vocab",
        )

        assert (child_hidden, group_hidden, samples_hidden) == (True, True, True)

    def test_a_search_that_finds_nothing_leaves_no_orphan(self, run):
        child_hidden, group_hidden = run(
            "search.value = 'zzzz'; fire(search, 'input');"
            "out.push(!!childVocab.hidden); out.push(!!group.hidden);",
            start_child="sample:vocab",
        )

        assert (child_hidden, group_hidden) == (True, True)

    def test_the_nested_sample_comes_back_when_the_search_is_cleared(self, run):
        (nested,) = run(
            "fire(navA, 'click'); search.value = 'speed'; fire(search, 'input');"
            "fire(search, 'keydown', {key: 'Escape'}); out.push(shown());",
            start_child="sample:vocab",
        )

        assert nested == ["sample:vocab"]

    def test_clearing_the_search_never_shows_every_sample(self, run):
        (nested,) = run(
            "search.value = 'ankivoc'; fire(search, 'input');"
            "fire(search, 'keydown', {key: 'Escape'}); out.push(shown());"
        )

        assert nested == []

    def test_a_hit_on_the_features_pane_keeps_its_group(self, run):
        (group_hidden,) = run(
            "search.value = 'note type feat'; fire(search, 'input');"
            "out.push(!!group.hidden);"
        )

        assert group_hidden is False


class TestTheSamplesPane:
    def test_samples_opens_its_list_and_is_marked(self, run):
        shown_, marked, sent = run(
            "fire(navSamples, 'click'); out.push(!paneSamples.hidden);"
            "out.push(navSamples.getAttribute('aria-current')); out.push(calls[0]);"
        )

        assert shown_ is True and marked == "page"
        assert sent == {
            "plugin": "settings",
            "op": "open-pane",
            "data": {"id": "samples:library"},
        }

    def test_a_rows_button_runs_its_action_without_opening_the_sample(self, run):
        sent, opened = run(
            "fire(navSamples, 'click'); calls.length = 0; fire(rowAction, 'click');"
            "out.push(calls); out.push(!paneVocab.hidden);"
        )

        assert sent == [
            {
                "plugin": "settings",
                "op": "sample-action",
                "data": {"id": "vocab", "op": "install"},
            }
        ]
        assert opened is False

    def test_a_hidden_button_is_shown_when_a_status_calls_for_one(self, run):
        hidden, label, op = run(
            "rowAction.hidden = true; rowAction.textContent = '';"
            "rowAction.setAttribute('data-op', '');"
            "window.omniaSettings.showSample({id: 'vocab', actions: ["
            " {op: 'tools', label: 'Install tools', primary: true, enabled: true}],"
            " status: {label: 'Tools missing', tone: 'rose', explanation: ''}});"
            "out.push(!!rowAction.hidden); out.push(rowAction.textContent);"
            "out.push(rowAction.getAttribute('data-op'));"
        )

        assert (hidden, label, op) == (False, "Install tools", "tools")

    def test_pythons_word_restates_the_row_and_its_button(self, run):
        status, tone, hidden = run(
            "window.omniaSettings.showSample({id: 'vocab', actions: ["
            " {op: 'update', label: 'Update', primary: false, enabled: true}],"
            " status: {label: 'Installed', tone: 'green', explanation: ''}});"
            "out.push(rowStatus.textContent); out.push(rowDot.getAttribute('data-hue'));"
            "out.push(!!rowAction.hidden);"
        )

        assert (status, tone, hidden) == ("Installed", "green", True)

    def test_a_new_button_takes_the_rows_place(self, run):
        label, op = run(
            "window.omniaSettings.showSample({id: 'vocab', actions: ["
            " {op: 'update', label: 'Update', primary: true, enabled: true}],"
            " status: {label: 'Update available', tone: 'amber', explanation: ''}});"
            "out.push(rowAction.textContent); out.push(rowAction.getAttribute('data-op'));"
        )

        assert (label, op) == ("Update", "update")


class TestTheFeaturesPane:
    def test_features_opens_its_pane_and_is_marked(self, run):
        shown_, marked, listed = run(
            "fire(featuresButton, 'click'); out.push(!paneFeatures.hidden);"
            "out.push(featuresButton.getAttribute('aria-current')); out.push(listed());"
        )

        assert shown_ is True and marked == "page"
        assert listed == ["Interview Speaking"]

    def test_the_shared_settings_come_before_the_note_types(self, run):
        (heads,) = run(
            "fire(featuresButton, 'click');"
            "out.push(fields.querySelectorAll('.omnia-section-head')"
            ".map(function (h) { return h.textContent; }));"
        )

        assert heads == ["Note types"]

    def test_only_an_installed_samples_note_type_is_offered(self, run):
        (names,) = run("fire(featuresButton, 'click'); out.push(offered());")

        assert names == ["AnkiVocabulary"]

    def test_nothing_installed_offers_nothing_and_says_why(self, run):
        listed, note = run(
            "fire(featuresButton, 'click'); out.push(listed());"
            "out.push(panel.querySelector('.omnia-sample-note').textContent);",
            installed=(),
        )

        assert listed == ["Interview Speaking"]
        assert note.startswith("Only the note types of installed samples")

    def test_adding_a_note_type_saves_its_entry(self, run):
        listed, sent = run(
            "fire(featuresButton, 'click'); add('anki'); saveNow();"
            "out.push(listed()); out.push(saved());"
        )

        assert listed == ["Interview Speaking", "AnkiVocabulary"]
        (call,) = sent
        values = call["data"]["values"]
        assert call["data"]["feature"] == "thread_view"
        assert values["note_types"]["entries"]["AnkiVocabulary"]["enabled"] is True
        assert values["note_types"]["removed"] == []
        assert values["position"] == "card_slot"

    def test_the_drawing_at_the_head_follows_the_note_type_on_screen(self, run):
        on, off = run(
            "const face = make(panel.querySelector('.omnia-tab-intro'), 'div', {class: 'omnia-face'});"
            "const yes = make(face, 'g', {'data-when': 'enabled=true'});"
            "const no = make(face, 'g', {'data-when': 'enabled=false'});"
            "const parts = () => [yes, no].map((p) => p.getAttribute('display'));"
            "fire(featuresButton, 'click'); out.push(parts());"
            "const box = map().querySelector('.omnia-map-form').querySelector('input');"
            "box.checked = !box.checked; fire(box, 'change'); out.push(parts());"
        )

        assert sorted(on) == ["inline", "none"] and off == on[::-1]

    def test_removing_a_note_type_is_sent_as_removed(self, run):
        (sent,) = run(
            "fire(featuresButton, 'click'); add('anki'); saveNow();"
            "fire(entry('AnkiVocabulary'), 'click');"
            "const pane = map().querySelectorAll('.omnia-map-entry')"
            ".filter(function (p) { return !p.hidden; })[0];"
            "fire(pane.querySelector('.omnia-map-remove'), 'click'); saveNow();"
            "out.push(saved()[saved().length - 1].data.values.note_types);"
        )

        assert sent["removed"] == ["AnkiVocabulary"]
        assert "AnkiVocabulary" not in sent["entries"]

    def test_undo_draws_the_tabs_python_answers(self, run):
        undone, listed = run(
            "fire(featuresButton, 'click'); add('anki'); saveNow();"
            "fire(document.querySelector('.omnia-toast-undo'), 'click');"
            "out.push(ops().indexOf('undo-sample-feature') >= 0); out.push(listed());"
        )

        assert undone is True and listed == ["Interview Speaking"]

    def test_leaving_saves_what_waits_and_empties_the_forms(self, run):
        saved_, empty = run(
            "fire(featuresButton, 'click'); add('anki'); fire(navA, 'click');"
            "out.push(saved().length); out.push(fields.children.length === 0);"
        )

        assert saved_ == 1 and empty is True

    def test_a_refused_save_is_said_and_its_tab_shown(self, run):
        reason, hidden = run(
            "replies['save-sample-feature'] = function () { return {error: 'Not saved — x.'}; };"
            "fire(featuresButton, 'click'); add('anki'); saveNow();"
            "out.push(refusal.querySelector('.omnia-callout-text').textContent);"
            "out.push(!!panel.hidden);"
        )

        assert reason == "Not saved — x." and hidden is False

    def test_a_refused_tab_alone_is_drawn_again_the_focus_kept(self, run):
        (seen,) = run(
            "Node.prototype.focus = function () { document.activeElement = this; };"
            "make(tabs, 'button',"
            " {class: 'omnia-tab', role: 'tab', 'data-tab': 'other', 'aria-selected': 'false'});"
            "const panel2 = make(paneFeatures, 'section',"
            " {class: 'omnia-tab-panel', 'data-tab': 'other', hidden: ''});"
            "const fields2 = make(panel2, 'div',"
            " {class: 'omnia-config-fields', 'data-fields': 'other'});"
            "const sw = (key) => [{key: key, label: key, kind: 'bool', control: 'switch',"
            " help: '', value: false, section: 'What opens'}];"
            "FEATURES.features = [{id: 'thread_view', name: 'A', fields: sw('a')},"
            " {id: 'other', name: 'B', fields: sw('b')}];"
            "let held = null;"
            "const shipped = pycmd;"
            "pycmd = function (msg, cb) {"
            "  const env = JSON.parse(msg.slice('omnia:'.length));"
            "  if (env.op === 'save-sample-feature' && env.data.feature === 'thread_view') {"
            "    calls.push(env); held = cb; return;"
            "  }"
            "  shipped(msg, cb);"
            "};"
            "fire(featuresButton, 'click');"
            "const mine = fields.querySelector('input');"
            "mine.checked = true; fire(mine, 'change'); mine.focus(); saveNow();"
            "const theirs = fields2.querySelector('input');"
            "theirs.checked = true; fire(theirs, 'change');"
            "held({error: 'Not now.', sampleFeatures: {features: FEATURES.features}});"
            "const redrawn = fields.querySelector('input');"
            "const reason = refusal.querySelector('.omnia-callout-text').textContent;"
            "calls.length = 0; saveNow();"
            "out.push({reason: reason,"
            " mine: [redrawn !== mine, redrawn.checked, document.activeElement === redrawn],"
            " theirs: [fields2.querySelector('input') === theirs, theirs.checked],"
            " saved: saved().map((c) => c.data)});"
        )

        assert seen == {
            "reason": "Not now.",
            "mine": [True, False, True],
            "theirs": [True, True],
            "saved": [{"feature": "other", "values": {"b": True}}],
        }

    def test_a_search_hit_opens_the_features_pane(self, run):
        (sent,) = run(
            "search.value = 'note type feat'; fire(search, 'input');"
            "fire(list.children[0], 'click'); out.push(calls[calls.length - 1].data);"
        )

        assert sent == {"id": "samples:features"}
