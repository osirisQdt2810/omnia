"""A sample's pane, in the shipped page script, run in node on the shared fake DOM (item 11).

Opening it draws what Python sends (06-samples): where the sample stands, its buttons, and each
feature it brings as a form kept saved as it changes, with Undo. A button asks Python to run its
flow and opens nothing itself; Python's word afterwards draws the pane again. The study guide and
a feature's guide are read in place (06-guide).
"""

from __future__ import annotations

import json

from omnia.gui.shell.kit.assets import with_i18n
from omnia.gui.shell.settings import document as settings_html

_SAMPLE = {
    "id": "vocab",
    "title": "Vocab",
    "version": "version 1.0.0",
    "status": {"label": "Not installed", "explanation": "", "tone": "indigo"},
    "actions": [
        {
            "op": "install",
            "label": "Install",
            "tip": "",
            "enabled": True,
            "primary": True,
        },
        {
            "op": "update",
            "label": "Update",
            "tip": "Install the sample first.",
            "enabled": False,
            "primary": False,
        },
    ],
    "features": [
        {
            "id": "thread_view",
            "name": "Conversation View",
            "description": "A conversation, one turn at a time.",
            "guide": True,
            "fields": [
                {
                    "key": "show_later_turns",
                    "label": "Show what comes after",
                    "kind": "bool",
                    "control": "switch",
                    "help": "",
                    "value": False,
                    "section": "What opens",
                }
            ],
        }
    ],
    "featuresNote": "",
}

_INSTALLED = {
    **_SAMPLE,
    "status": {"label": "Installed", "explanation": "", "tone": "green"},
}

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
const navVocab = make(side, "button", {class: "omnia-nav", "data-pane": "sample:vocab"});
const main = make(document.body, "main", {id: "omnia-main"});
const overview = make(main, "section", {id: "omnia-overview"});
make(overview, "h1", {});
make(overview, "span", {class: "omnia-ov-on"}, "0");
const row = make(overview, "div", {class: "omnia-frow omnia-frow-sample", "data-sample": "vocab"});
const dot = make(row, "span", {class: "omnia-tone-dot", "data-hue": "indigo"});
const rowStatus = make(row, "span", {class: "omnia-frow-status-text"}, "Not installed");
const rowNews = make(row, "span", {class: "omnia-frow-line omnia-frow-news"}, "");
rowNews.hidden = true;
const pane = make(main, "section",
  {class: "omnia-pane omnia-settings-pane", "data-pane": "sample:vocab", "data-kind": "sample"});
pane.hidden = true;
const head = make(pane, "header", {class: "omnia-pane-head"});
make(head, "h1", {});
const guideButton = make(head, "button",
  {class: "omnia-guide", "data-id": "sample:vocab", "aria-pressed": "false"});
const refusal = make(pane, "div", {class: "omnia-callout omnia-pane-refused"});
refusal.hidden = true;
make(refusal, "span", {class: "omnia-callout-text"});
const body = make(pane, "div", {class: "omnia-sample", "data-sample": "vocab"});
const results = make(main, "section", {id: "omnia-results"});
results.hidden = true;
make(results, "h1", {id: "omnia-results-title"});
make(results, "div", {id: "omnia-results-list"});
make(results, "p", {id: "omnia-results-empty"});
window.__OMNIA_SEARCH = [];
const GUIDE = {path: "vocab/guide.md", title: "Vocab", fallback: false, name: "Vocab",
  tabs: [{title: "What it's for", html: "<p>x</p>"}]};
const replies = {"open-pane": {sample: %(sample)s}, "undo-sample-feature": {sample: %(installed)s},
  "guide": GUIDE};
pycmd = function (msg, cb) {
  const env = JSON.parse(msg.slice("omnia:".length));
  calls.push(env);
  if (cb) { cb(replies[env.op] || {}); }
};
function ops() { return calls.map(function (c) { return c.op; }); }
function buttons() { return body.querySelectorAll(".omnia-sample-actions")[0].children; }
function saveNow() { fire(document.body, "keydown", {key: "s", ctrlKey: true}); }
"""


def _run(run_in_page, *steps: str, sample: dict = _SAMPLE) -> list:
    page = _PAGE % {
        "sample": json.dumps(sample),
        "installed": json.dumps(_INSTALLED),
    }
    return run_in_page(page, with_i18n(settings_html.page_script()), *steps)


def _shipped(tmp_path) -> dict:
    """What Python sends for the shipped Movie Listening sample, its note type here."""
    from omnia.core.language.guides import GuideCatalog
    from omnia.gui.samples.library.leads import CardFronts
    from omnia.gui.samples.library.pane import SamplePanes
    from omnia.gui.shell.settings.form.choices.collection import CollectionChoices
    from omnia.plugins.samples.library.catalog import SampleCatalog
    from tests.conftest import REPO_ROOT
    from tests.plugins.samples.library.library_fakes import FakeRepo

    class _Reader:
        note_types = staticmethod(lambda: ["Movie Listening", "Basic"])
        same_name = staticmethod(lambda _sample, _names: None)
        names_of = staticmethod(lambda _name: None)
        fronts = staticmethod(lambda _name: CardFronts())

    catalog = SampleCatalog(REPO_ROOT / "docs" / "samples")
    panes = SamplePanes(
        FakeRepo(
            {
                "sample_library": {
                    "installed": {
                        "movie-listening": {
                            "version": "1.0.0",
                            "note_type": "Movie Listening",
                            "tools": {},
                        }
                    }
                }
            }
        ),
        GuideCatalog(REPO_ROOT / "docs" / "guidance"),
        catalog=catalog,
        tools_dir=tmp_path,
        reader=_Reader(),
    )
    choices = CollectionChoices(
        note_types=("Basic", "Movie Listening"),
        fields_by_note_type={
            "Movie Listening": ("Scene", "Lines"),
            "Basic": ("Front", "Back"),
        },
    )
    return {
        **panes.payload(catalog.get("movie-listening"), choices=choices),
        "id": "vocab",
    }


def _outdated(tmp_path) -> dict:
    """What Python sends for the shipped Learning Quiz installed at 1.1.0, its note type here."""
    from omnia.core.language.guides import GuideCatalog
    from omnia.gui.samples.library.leads import CardFronts
    from omnia.gui.samples.library.pane import SamplePanes
    from omnia.plugins.samples.library.catalog import SampleCatalog
    from tests.conftest import REPO_ROOT
    from tests.plugins.samples.library.library_fakes import FakeRepo

    catalog = SampleCatalog(REPO_ROOT / "docs" / "samples")
    sample = catalog.get("learning-quiz")
    name = sample.note_type.name

    class _Reader:
        note_types = staticmethod(lambda: [name])
        same_name = staticmethod(lambda _sample, _names: None)
        names_of = staticmethod(lambda _name: None)
        fronts = staticmethod(lambda _name: CardFronts())

    record = {sample.id: {"version": "1.1.0", "note_type": name, "tools": {}}}
    panes = SamplePanes(
        FakeRepo({"sample_library": {"installed": record}}),
        GuideCatalog(REPO_ROOT / "docs" / "guidance"),
        catalog=catalog,
        tools_dir=tmp_path,
        reader=_Reader(),
    )
    return {**panes.payload(sample), "id": "vocab"}


class TestOpeningASample:
    def test_its_state_buttons_and_features_are_drawn(self, run_in_page):
        badge, version, labels, disabled, features = _run(
            run_in_page,
            "fire(navVocab, 'click');"
            "out.push(body.querySelector('.omnia-sample-badge').textContent);"
            "out.push(body.querySelector('.omnia-sample-version').textContent);"
            "out.push(Array.prototype.map.call(buttons(), (b) => b.textContent));"
            "out.push(Array.prototype.map.call(buttons(), (b) => !!b.disabled));"
            "out.push(Array.prototype.map.call("
            " body.querySelectorAll('.omnia-sample-feature-name'), (n) => n.textContent));",
        )

        assert (badge, version) == ("Not installed", "version 1.0.0")
        assert labels == ["Install", "Update"] and disabled == [False, True]
        assert features == ["Conversation View"]

    def test_a_button_asks_python_to_run_it_and_draws_nothing_itself(self, run_in_page):
        (sent,) = _run(
            run_in_page,
            "fire(navVocab, 'click'); calls.length = 0;"
            "fire(buttons()[0], 'click'); out.push(calls);",
        )

        assert sent == [
            {
                "plugin": "settings",
                "op": "sample-action",
                "data": {"id": "vocab", "op": "install"},
            }
        ]

    def test_a_disabled_buttons_tip_is_said_under_the_row(self, run_in_page):
        (tip,) = _run(
            run_in_page,
            "fire(navVocab, 'click'); fire(buttons()[1], 'focus');"
            "out.push(body.querySelector('.omnia-sample-tip').textContent);",
        )

        assert tip == "Install the sample first."


_BUNDLE = {
    **_SAMPLE,
    "members": [
        {
            "id": "learning-quiz",
            "pane": "sample:learning-quiz",
            "title": "Learning Quiz",
            "noteType": "Learning Quiz",
            "role": "Learning",
            "roleHelp": "Lessons that teach a topic. For example, quiz cards.",
            "version": "1.0.0",
            "status": "Installed",
            "tone": "green",
        }
    ],
}


class TestABundlesPane:
    def test_where_it_stands_is_drawn_above_the_page_its_feature_draws(
        self, run_in_page
    ):
        in_top, in_body = _run(
            run_in_page,
            "const top = make(pane, 'div', {class: 'omnia-sample-top'});"
            "fire(navVocab, 'click');"
            "out.push(!!top.querySelector('.omnia-sample-badge'),"
            " !!body.querySelector('.omnia-sample-badge'));",
        )

        assert (in_top, in_body) == (True, False)

    def test_a_member_is_its_role_its_info_marker_and_its_note_type(self, run_in_page):
        role, marker, name, heading = _run(
            run_in_page,
            "fire(navVocab, 'click');"
            "const mrow = body.querySelector('.omnia-sample-member');"
            "out.push(mrow.querySelector('.omnia-sample-member-role').textContent,"
            " !!mrow.querySelector('.omnia-im-btn'),"
            " mrow.querySelector('.omnia-sample-member-name').textContent,"
            " body.querySelectorAll('.omnia-sample-members-title').length);",
            sample=_BUNDLE,
        )

        assert role.startswith("Learning") and role.endswith(":")
        assert marker is True
        assert name == "Learning Quiz"
        assert heading == 0

    def test_its_note_type_is_the_way_to_the_members_pane(self, run_in_page):
        (target,) = _run(
            run_in_page,
            "fire(navVocab, 'click');"
            "out.push(body.querySelector('.omnia-sample-member-name')"
            ".getAttribute('data-pane'));",
            sample=_BUNDLE,
        )

        assert target == "sample:learning-quiz"


class TestWhatAnUpdateBrings:
    def test_the_pane_says_what_is_new_and_what_is_kept(self, run_in_page, tmp_path):
        sample = _outdated(tmp_path)

        title, versions, bullets, keep, badge = _run(
            run_in_page,
            "fire(navVocab, 'click');"
            "const news = body.querySelector('.omnia-sample-news');"
            "out.push(news.querySelector('.omnia-sample-news-title').textContent);"
            "out.push(news.querySelectorAll('.omnia-sample-news-version')"
            " .map((n) => n.textContent));"
            "out.push(news.querySelectorAll('li').map((n) => n.textContent));"
            "out.push(news.querySelectorAll('.omnia-sample-news-keep')"
            " .map((n) => n.textContent));"
            "out.push(body.querySelector('.omnia-sample-badge').textContent);",
            sample=sample,
        )

        notes = sample["whatsNew"]
        assert badge == "Update available" and title == "What's new" and versions
        assert versions == [e["version"] for e in notes["entries"]]
        assert bullets == [n for e in notes["entries"] for n in e["notes"]]
        assert keep == notes["reassure"] and "Undo in Anki's Edit menu" in keep[0]

    def test_its_row_shows_the_newest_change(self, run_in_page, tmp_path):
        sample = _outdated(tmp_path)

        text, tip, hidden = _run(
            run_in_page,
            "window.omniaSettings.showSample(replies['open-pane'].sample);"
            "out.push(rowNews.textContent); out.push(rowNews.getAttribute('title'));"
            "out.push(!!rowNews.hidden);",
            sample=sample,
        )

        assert (text, tip, hidden) == (sample["news"], sample["news"], False)
        assert text.startswith("New in ")

    def test_once_up_to_date_neither_is_shown(self, run_in_page, tmp_path):
        blocks, hidden = _run(
            run_in_page,
            "window.omniaSettings.showSample(replies['open-pane'].sample);"
            "fire(navVocab, 'click');"
            "window.omniaSettings.showSample(replies['undo-sample-feature'].sample);"
            "out.push(body.querySelectorAll('.omnia-sample-news').length);"
            "out.push(!!rowNews.hidden);",
            sample=_outdated(tmp_path),
        )

        assert (blocks, hidden) == (0, True)


class TestItsFeatures:
    def test_the_shipped_samples_features_are_about_its_note_type_alone(
        self, run_in_page, tmp_path
    ):
        (drawn,) = _run(
            run_in_page,
            "fire(navVocab, 'click');"
            "out.push(['.omnia-map', '.omnia-map-form', '.omnia-map-name', '.omnia-map-add',"
            " '.omnia-map-remove'].map((s) => body.querySelectorAll(s).length));",
            sample=_shipped(tmp_path),
        )

        # The form of each feature of its own (Add a Film, Scene Player, Shadowing) draws the
        # sample's own entry, with no list of note types, nothing to add and nothing to remove;
        # Idea by Idea, drawn elsewhere, has no form.
        assert drawn == [3, 3, 0, 0, 0]

    def test_a_feature_it_uses_is_a_row_that_opens_its_place(
        self, run_in_page, tmp_path
    ):
        text, forms, named, sent, chosen = _run(
            run_in_page,
            "fire(navVocab, 'click');"
            "const away = body.querySelector('.omnia-leads');"
            "out.push(away.textContent, away.querySelectorAll('.omnia-config-fields').length);"
            "const go = away.querySelectorAll('.omnia-lead-go')[3];"
            "out.push(go.getAttribute('aria-label'));"
            "const target = make(main, 'section', {class: 'omnia-pane',"
            " 'data-pane': 'samples:features'}); target.hidden = true; make(target, 'h1', {});"
            "const chosen = [];"
            "['thread_view', 'lesson_walk'].forEach((id) => {"
            " const panel = make(target, 'section', {class: 'omnia-tab-panel', 'data-tab': id});"
            " ['IELTS Reading', 'Movie Listening'].forEach((name) => make(panel, 'button',"
            " {class: 'omnia-map-item', 'data-name': name})"
            ".click = () => chosen.push([id, name])); });"
            "fire(go, 'click');"
            "out.push([calls[calls.length - 1].data, target.hidden,"
            " target.children.slice(1).map((p) => p.hidden)], chosen);",
            sample=_shipped(tmp_path),
        )

        assert "Idea by Idea" in text and "Asks, times and grades" in text
        assert forms == 0
        assert named == "Open Idea by Idea"
        # Its tab is put on screen there.
        assert sent == [{"id": "samples:features"}, False, [True, False]]
        # And the note type whose page it was, not the first of the list.
        assert chosen == [["lesson_walk", "Movie Listening"]]

    def test_what_it_sets_up_is_folded_and_stays_as_it_was_left(
        self, run_in_page, tmp_path
    ):
        closed, opened, again = _run(
            run_in_page,
            "const see = function () {"
            " const fold = body.querySelector('.omnia-leads-fold');"
            " const head = fold.querySelector('.omnia-leads-head');"
            " return [head.tagName, head.getAttribute('aria-expanded'),"
            "  fold.querySelector('.omnia-leads').hidden]; };"
            "fire(navVocab, 'click'); out.push(see());"
            "fire(body.querySelector('.omnia-leads-head'), 'click'); out.push(see());"
            "window.omniaSettings.showSample('vocab', window.__SAMPLE); out.push(see());",
            sample=_shipped(tmp_path),
        )

        assert closed == ["BUTTON", "false", True]
        assert opened == again == ["BUTTON", "true", False]

    def test_a_search_hit_on_its_own_feature_points_at_its_form(self, run_in_page):
        ((flashed, scrolled),) = _run(
            run_in_page,
            "let to = null;"
            "Node.prototype.scrollIntoView = function (how) { to = how.block; };"
            "window.__OMNIA_SEARCH.push({label: 'Conversation View', where: 'Vocab',"
            " pane: 'sample:vocab', key: '', tab: 'thread_view'});"
            "search.value = 'conversation'; fire(search, 'input');"
            "fire(results.querySelector('#omnia-results-list').children[0], 'click');"
            "out.push([body.querySelector('.omnia-sample-feature').classList"
            ".contains('omnia-flash'), to]);",
        )

        assert (flashed, scrolled) == (True, "start")

    def test_several_note_types_are_a_list_with_nothing_to_add_or_remove(
        self, run_in_page
    ):
        switch = _SAMPLE["features"][0]["fields"][0]
        rows = [
            {"name": name, "stored": True, "inCollection": True, "fields": [switch]}
            for name in ("Writing", "Speaking")
        ]
        field = {
            "key": "note_types",
            "label": "Note types it works on",
            "control": "note_type_map",
            "help": "",
            "section": "Note types",
            "fixed": True,
            "noteTypes": rows,
        }
        feature = {**_SAMPLE["features"][0], "fields": [field]}
        names, counts, after = _run(
            run_in_page,
            "fire(navVocab, 'click');"
            "const items = body.querySelectorAll('.omnia-map-item');"
            "out.push(items.map((i) => i.querySelector('.omnia-map-name').textContent));"
            "out.push(['.omnia-map-add', '.omnia-map-remove', '.omnia-map-entry-name']"
            ".map((s) => body.querySelectorAll(s).length));"
            "fire(items[0], 'keydown', {key: 'Delete'});"
            "out.push(body.querySelectorAll('.omnia-map-item').length);",
            sample={**_SAMPLE, "features": [feature]},
        )

        assert names == ["Writing", "Speaking"]
        assert counts == [0, 0, 2]
        assert after == 2

    def test_a_change_is_saved_with_its_feature(self, run_in_page):
        (saved,) = _run(
            run_in_page,
            "fire(navVocab, 'click');"
            "const box = body.querySelector('[data-fields=\"thread_view\"]')"
            ".querySelector('input');"
            "box.checked = true; fire(box, 'change'); saveNow();"
            "out.push(calls.filter((c) => c.op === 'save-sample-feature'));",
        )

        assert saved == [
            {
                "plugin": "settings",
                "op": "save-sample-feature",
                "data": {
                    "feature": "thread_view",
                    "values": {"show_later_turns": True},
                },
            }
        ]

    def test_undo_draws_the_pane_python_answers(self, run_in_page):
        sent, badge, row_status, tone = _run(
            run_in_page,
            "fire(navVocab, 'click');"
            "const box = body.querySelector('[data-fields=\"thread_view\"]')"
            ".querySelector('input');"
            "box.checked = true; fire(box, 'change'); saveNow();"
            "fire(document.querySelector('.omnia-toast-undo'), 'click');"
            "out.push(ops().indexOf('undo-sample-feature') >= 0);"
            "out.push(body.querySelector('.omnia-sample-badge').textContent);"
            "out.push(rowStatus.textContent); out.push(dot.getAttribute('data-hue'));",
        )

        assert sent is True
        assert (badge, row_status, tone) == ("Installed", "Installed", "green")

    def test_details_reads_the_features_guide_in_the_pane(self, run_in_page):
        sent, mode = _run(
            run_in_page,
            "fire(navVocab, 'click'); calls.length = 0;"
            "fire(body.querySelector('.omnia-sample-details'), 'click');"
            "out.push(calls); out.push(pane.getAttribute('data-mode'));",
        )

        assert sent == [
            {"plugin": "settings", "op": "guide", "data": {"id": "thread_view"}}
        ]
        assert mode == "guide"

    def test_after_details_the_header_guide_opens_the_study_guide(self, run_in_page):
        pressed, sent, now_pressed = _run(
            run_in_page,
            "fire(navVocab, 'click');"
            "fire(body.querySelector('.omnia-sample-details'), 'click');"
            "out.push(guideButton.getAttribute('aria-pressed')); calls.length = 0;"
            "fire(guideButton, 'click'); out.push(calls);"
            "out.push(guideButton.getAttribute('aria-pressed'));",
        )

        # Not pressed while a feature's guide is read: its press opens the pane's own guide.
        assert pressed == "false"
        assert sent == [
            {"plugin": "settings", "op": "guide", "data": {"id": "sample:vocab"}}
        ]
        assert now_pressed == "true"


#: A pane with two features: Conversation View's switch, and one Wordweb by voice may refuse.
_TWO = {
    **_SAMPLE,
    "features": [
        *_SAMPLE["features"],
        {
            "id": "wordweb_voice",
            "name": "Wordweb by voice",
            "description": "",
            "guide": False,
            "fields": [
                {
                    "key": "grade_card",
                    "label": "Grade the card",
                    "kind": "bool",
                    "control": "switch",
                    "help": "",
                    "value": False,
                    "section": "What opens",
                }
            ],
        },
    ],
}


class TestARefusedSwitch:
    """A switch the feature refuses is drawn again as stored, alone: the other forms keep what
    they still wait to save, and the focus goes back to the switch."""

    def test_only_its_form_is_drawn_again(self, run_in_page):
        (seen,) = _run(
            run_in_page,
            "Node.prototype.focus = function () { document.activeElement = this; };"
            "let held = null;"
            "const shipped = pycmd;"
            "pycmd = function (msg, cb) {"
            "  const env = JSON.parse(msg.slice('omnia:'.length));"
            "  if (env.op === 'save-sample-feature' && env.data.feature === 'wordweb_voice') {"
            "    calls.push(env); held = cb; return;"
            "  }"
            "  shipped(msg, cb);"
            "};"
            "fire(navVocab, 'click');"
            "const boxOf = (id) => body.querySelectorAll('.omnia-config-fields')"
            ".filter((n) => n.getAttribute('data-fields') === id)[0]"
            ".querySelector('input');"
            "const voice = boxOf('wordweb_voice');"
            "voice.checked = true; fire(voice, 'change'); voice.focus(); saveNow();"
            "const turns = boxOf('thread_view');"
            "turns.checked = true; fire(turns, 'change');"
            "held({error: 'Not now.', sample: " + json.dumps(_TWO) + "});"
            "const redrawn = boxOf('wordweb_voice');"
            "const reason = refusal.querySelector('.omnia-callout-text').textContent;"
            "calls.length = 0; saveNow();"
            "out.push({"
            " reason: reason,"
            " voice: [redrawn !== voice, redrawn.checked, document.activeElement === redrawn],"
            " turns: [boxOf('thread_view') === turns, turns.checked],"
            " saved: calls.filter((c) => c.op === 'save-sample-feature')"
            "   .map((c) => c.data)});",
            sample=_TWO,
        )

        assert seen == {
            "reason": "Not now.",
            "voice": [True, False, True],
            "turns": [True, True],
            "saved": [{"feature": "thread_view", "values": {"show_later_turns": True}}],
        }

    def test_its_former_form_hears_no_recorded_shortcut(self, run_in_page):
        feature = {
            **_SAMPLE["features"][0],
            "fields": [
                *_SAMPLE["features"][0]["fields"],
                {
                    "key": "open_key",
                    "label": "Open it",
                    "kind": "shortcut",
                    "control": "shortcut",
                    "help": "",
                    "value": "",
                    "display": "",
                    "section": "",
                },
            ],
        }
        two = {**_SAMPLE, "features": [feature]}
        (keys,) = _run(
            run_in_page,
            "replies['save-sample-feature'] = {error: 'Not now.', sample: "
            + json.dumps(two)
            + "};"
            "fire(navVocab, 'click');"
            "const keyOf = () => body.querySelector('.omnia-keys-value');"
            "const former = keyOf(); const box = body.querySelector('input');"
            "box.checked = true; fire(box, 'change'); saveNow();"
            "const now = keyOf();"
            "window.omniaSettings.setShortcut('open_key',"
            " {value: 'Ctrl+K', display: 'Ctrl+K', takenBy: []});"
            "out.push([former !== now, former.textContent, now.textContent]);",
            sample=two,
        )

        assert keys == [True, "Not set", "Ctrl+K"]


class TestPythonsWord:
    def test_after_a_button_ran_the_open_pane_is_drawn_again(self, run_in_page):
        badge, row_status = _run(
            run_in_page,
            "fire(navVocab, 'click');"
            "window.omniaSettings.showSample(replies['undo-sample-feature'].sample);"
            "out.push(body.querySelector('.omnia-sample-badge').textContent);"
            "out.push(rowStatus.textContent);",
        )

        assert (badge, row_status) == ("Installed", "Installed")

    def test_on_the_overview_only_its_row_is_restated(self, run_in_page):
        drawn, row_status = _run(
            run_in_page,
            "window.omniaSettings.showSample(replies['undo-sample-feature'].sample);"
            "out.push(body.children.length); out.push(rowStatus.textContent);",
        )

        assert (drawn, row_status) == (0, "Installed")

    def test_its_guide_button_asks_for_the_study_guide(self, run_in_page):
        (sent,) = _run(
            run_in_page,
            "fire(navVocab, 'click'); calls.length = 0; fire(guideButton, 'click');"
            "out.push(calls);",
        )

        assert sent == [
            {"plugin": "settings", "op": "guide", "data": {"id": "sample:vocab"}}
        ]

    def test_leaving_saves_what_waits_and_empties_the_pane(self, run_in_page):
        saved, empty = _run(
            run_in_page,
            "fire(navVocab, 'click');"
            "const box = body.querySelector('[data-fields=\"thread_view\"]')"
            ".querySelector('input');"
            "box.checked = true; fire(box, 'change');"
            "fire(navOverview, 'click');"
            "out.push(ops().indexOf('save-sample-feature') >= 0);"
            "out.push(body.children.length === 0);",
        )

        assert saved is True and empty is True
