"""A pane's sections, dependent fields, shortcuts and pickers, in the shipped script.

The page script is run whole, as the page builder assembles it, on the shared fake DOM
(``tests/fake_dom.js``): a press on a feature's sidebar item opens Voice Answer's real panel
payload in its pane, and what the pane then draws, greys and saves is read back. A harness that re-implemented the grouping
or the greying would pass while the shipped code was broken.
"""

from __future__ import annotations

import json

import pytest

from omnia.core.plugin import ConfigField
from omnia.gui.assets import (
    feature_models,
    model_source,
    read_assets,
    with_i18n,
    with_sender,
)
from omnia.gui.settings import html as settings_html
from omnia.gui.settings.config_panel import panel_payload
from omnia.gui.settings.controls.collection_choices import CollectionChoices
from omnia.plugins.audio_speed import AudioSpeedPlugin
from omnia.plugins.voice_answer import VoiceAnswerPlugin

#: What the page script needs of the document and the window to load and open a pane, beyond
#: what the fake DOM gives: the skeleton of ``settings.html`` with one feature's pane, its
#: sidebar item, inline style properties, text nodes, ``closest``, ``dataset`` and focus.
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
// Timers run when a test says so (tick), so "half a second after the last change" is a step.
const timers = [];
window.setTimeout = function (cb) { timers.push(cb); return timers.length; };
window.clearTimeout = function (id) { if (id) { timers[id - 1] = null; } };
function tick() {
  const due = timers.splice(0, timers.length);
  due.forEach(function (cb) { if (cb) { cb(); } });
}
// Ctrl+S: save what changed, now.
function saveNow() { fire(document.body, "keydown", {key: "s", ctrlKey: true}); }
function saves() {
  return calls.filter(function (m) { return m.indexOf('"save-config"') >= 0; });
}
document.body.dataset = {};
const main = make(document.body, "main", {id: "omnia-main"});
make(main, "section", {id: "omnia-overview"});
const configure = make(document.body, "button", {class: "omnia-nav", "data-pane": "va"});
const view = make(main, "section", {class: "omnia-pane", "data-pane": "va"});
make(view, "h1", {});
const fields = make(view, "div", {class: "omnia-config-fields", "data-fields": "va"});
const refused = make(view, "div", {class: "omnia-pane-refused"});
make(refused, "span", {class: "omnia-callout-text"});
const results = make(main, "section", {id: "omnia-results"});
make(results, "h1", {id: "omnia-results-title"});
make(results, "div", {id: "omnia-results-list"});
make(results, "p", {id: "omnia-results-empty"});
make(document.body, "input", {id: "omnia-search"});
const vi = make(document.body, "button", {"data-op": "set-language", "data-lang": "vi",
  "aria-pressed": "false"});
"""


def _answer(payload: dict) -> str:
    """The bridge: answer ``open-pane`` with ``payload`` (and ``save-config`` with nothing)."""
    return (
        "pycmd = function (msg, cb) { calls.push(msg); if (cb) { cb("
        "msg.indexOf('\"open-pane\"') >= 0 ? " + json.dumps(payload) + " : {}); } };\n"
    )


def _open(payload: dict) -> str:
    """Answer ``open-pane`` with ``payload``, then open it."""
    return _answer(payload) + "fire(configure, 'click');\n"


#: Each row as the test reads it: key, its group's heading (or ""), and whether it is greyed.
_READ = """
function rows() {
  const found = [];
  fields.children.forEach(function (child) {
    const inGroup = child.classList.contains("omnia-section");
    const heading = inGroup ? child.children[0].textContent : "";
    (inGroup ? child.children.slice(1) : [child]).forEach(function (row) {
      const reason = row.querySelector(".omnia-field-reason");
      found.push({
        control: row.getAttribute("data-control"),
        section: heading,
        greyed: row.getAttribute("aria-disabled") === "true",
        reason: reason && !reason.hidden ? reason.textContent : "",
      });
    });
  });
  return found;
}
function switchOf(index) {
  const all = [];
  fields.children.forEach(function (child) {
    (child.classList.contains("omnia-section") ? child.children.slice(1) : [child])
      .forEach(function (row) { all.push(row); });
  });
  return all[index].querySelector("input");
}
"""


@pytest.fixture
def voice_payload() -> dict:
    plugin = VoiceAnswerPlugin()
    return panel_payload(
        plugin_id="va", name="Voice Answer", fields=plugin.config_schema(), values={}
    )


def _script() -> str:
    return with_i18n(
        with_sender(
            model_source()[1]
            + "\n"
            + feature_models()[1]
            + "\n"
            + read_assets(
                settings_html.__file__, "web", names=settings_html._PAGE_JS_PARTS
            )
        )
    )


class TestTheShippedPanel:
    def test_rows_sit_in_their_sections_under_one_heading_each(
        self, run_in_page, voice_payload
    ):
        (drawn,) = run_in_page(
            _PAGE, _script(), _READ, _open(voice_payload), "out.push(rows());"
        )

        assert [row["section"] for row in drawn] == [
            field["section"] for field in voice_payload["fields"]
        ]
        headings = run_in_page(
            _PAGE,
            _script(),
            _open(voice_payload),
            "out.push(fields.querySelectorAll('h3').map(function (h) "
            "{ return h.textContent; }));",
        )[0]
        assert headings == ["Recording", "Note types", "Checking", "Grading"]

    def test_a_field_whose_switch_is_off_is_greyed_with_the_reason(
        self, run_in_page, voice_payload
    ):
        keys = [field["key"] for field in voice_payload["fields"]]
        (drawn,) = run_in_page(
            _PAGE, _script(), _READ, _open(voice_payload), "out.push(rows());"
        )
        greyed = {
            key: row for key, row in zip(keys, drawn, strict=True) if row["greyed"]
        }

        # Manual mode, the meaning check and coverage grading are the defaults; the 🎤 button
        # is on.
        assert set(greyed) == {
            "start_timeout_seconds",
            "end_silence_seconds",
            "max_duration_seconds",
            "sensitivity",
            "semantic_threshold",
            "good_from",
            "hard_from",
        }
        assert greyed["semantic_threshold"]["reason"] == (
            "Turn on “Also check meaning (local model)” to use this."
        )
        assert greyed["sensitivity"]["reason"] == (
            "Choose “Auto (hands-free)” in “Mode” to use this."
        )

    def test_choosing_auto_frees_the_hands_free_settings(
        self, run_in_page, voice_payload
    ):
        keys = [field["key"] for field in voice_payload["fields"]]
        hands_free = (
            "start_timeout_seconds",
            "end_silence_seconds",
            "max_duration_seconds",
            "sensitivity",
        )
        pick = (
            "const cards = fields.querySelectorAll('.omnia-choice');\n"
            "fire(cards[1], 'click'); out.push(rows());\n"
            "fire(cards[0], 'click'); out.push(rows());"
        )

        auto, manual = run_in_page(_PAGE, _script(), _READ, _open(voice_payload), pick)

        assert [auto[keys.index(key)]["greyed"] for key in hands_free] == [False] * 4
        assert [manual[keys.index(key)]["greyed"] for key in hands_free] == [True] * 4

    def test_turning_the_switch_on_frees_the_field(self, run_in_page, voice_payload):
        keys = [field["key"] for field in voice_payload["fields"]]
        flip = (
            f"const box = switchOf({keys.index('semantic_check')});\n"
            "box.checked = true; fire(box, 'change'); out.push(rows());"
        )

        (drawn,) = run_in_page(_PAGE, _script(), _READ, _open(voice_payload), flip)
        row = drawn[keys.index("semantic_threshold")]

        assert (row["greyed"], row["reason"]) == (False, "")

    def test_a_change_elsewhere_saves_a_greyed_field_as_it_was(
        self, run_in_page, voice_payload
    ):
        keys = [field["key"] for field in voice_payload["fields"]]
        (sent,) = run_in_page(
            _PAGE,
            _script(),
            _READ,
            _open(voice_payload),
            f"const box = switchOf({keys.index('submit_after_transcribing')});"
            "box.checked = !box.checked; fire(box, 'change');"
            "saveNow(); out.push(saves()[0]);",
        )
        values = json.loads(sent[len("omnia:") :])["data"]["values"]

        assert values["semantic_threshold"] == 0.6
        assert values["good_from"] == 0.8


#: A page built on a pane, as a language switch or a reopened window builds it, with Anki's
#: bridge as it really arrives: Anki injects ``pycmd`` at DocumentReady and defines it once its
#: QWebChannel connects, so there is none while the page's own script runs.
_BUILT_ON_THE_PANE_BEFORE_THE_BRIDGE = (
    'document.body.setAttribute("data-pane", "va");\npycmd = undefined;\n'
)


class TestAPageBuiltOnAPane:
    def test_its_settings_are_drawn_once_the_bridge_connects(
        self, run_in_page, voice_payload
    ):
        (state,) = run_in_page(
            _PAGE,
            _BUILT_ON_THE_PANE_BEFORE_THE_BRIDGE,
            _script(),
            _READ,
            _answer(voice_payload),
            "tick();",
            "out.push({rows: rows().length, asked: calls.filter(function (m) {"
            " return m.indexOf('\"open-pane\"') >= 0; }).length});",
        )

        assert state == {"rows": len(voice_payload["fields"]), "asked": 1}


@pytest.fixture
def speed_payload() -> dict:
    plugin = AudioSpeedPlugin()
    return panel_payload(
        plugin_id="va",
        name="Audio Speed",
        fields=plugin.config_schema(),
        values={"reset_shortcut": "Ctrl+]"},
        describe_shortcut=lambda value: f"<{value}>",
    )


#: Each shortcut control as the test reads it, by key, and the values a Save would send.
_SHORTCUTS = """
function control(key) {
  return fields.querySelectorAll(".omnia-ctl--shortcut")[KEYS.indexOf(key)];
}
function shown(key) {
  const node = control(key);
  const warn = node.querySelector(".omnia-keys-warn");
  return {
    keys: node.querySelector(".omnia-keys-value").textContent,
    button: node.querySelector(".omnia-keys-record").textContent,
    warning: warn.hidden ? "" : warn.textContent,
    state: node.getAttribute("data-state"),
  };
}
function saved() {
  saveNow();
  return JSON.parse(saves()[saves().length - 1].slice("omnia:".length)).data.values;
}
// A change to another setting, so a save goes out and what it sends can be read.
function touch() {
  const box = fields.querySelectorAll(".omnia-ctl--switch")[0].querySelector("input");
  box.checked = !box.checked;
  fire(box, "change");
}
"""


def _keys(payload: dict) -> str:
    keys = [row["key"] for row in payload["fields"] if row["control"] == "shortcut"]
    return f"const KEYS = {json.dumps(keys)};\n"


class TestTheShortcutControl:
    def test_it_shows_the_keys_as_this_platform_writes_them(
        self, run_in_page, speed_payload
    ):
        (state,) = run_in_page(
            _PAGE,
            _script(),
            _keys(speed_payload),
            _SHORTCUTS,
            _open(speed_payload),
            "out.push(shown('reset_shortcut'));",
        )

        assert state["keys"] == "<Ctrl+]>"
        assert state["button"] == "Change\u2026"

    def test_record_asks_python_for_the_keys_of_that_field(
        self, run_in_page, speed_payload
    ):
        (sent,) = run_in_page(
            _PAGE,
            _script(),
            _keys(speed_payload),
            _SHORTCUTS,
            _open(speed_payload),
            "fire(control('reset_shortcut').querySelector('.omnia-keys-record'), 'click');"
            "out.push(calls[calls.length - 1]);",
        )
        envelope = json.loads(sent[len("omnia:") :])

        assert envelope["op"] == "capture-shortcut"
        assert envelope["data"] == {
            "key": "reset_shortcut",
            "value": "Ctrl+]",
            "label": "Reset shortcut",
        }

    def test_a_change_elsewhere_saves_the_shortcuts_exactly_as_stored(
        self, run_in_page, speed_payload
    ):
        (values,) = run_in_page(
            _PAGE,
            _script(),
            _keys(speed_payload),
            _SHORTCUTS,
            _open(speed_payload),
            "touch(); out.push(saved());",
        )
        stored = {
            row["key"]: row["value"]
            for row in speed_payload["fields"]
            if row["control"] == "shortcut"
        }

        assert {key: values[key] for key in stored} == stored

    def test_a_recorded_shortcut_is_shown_and_saved(self, run_in_page, speed_payload):
        state, values = run_in_page(
            _PAGE,
            _script(),
            _keys(speed_payload),
            _SHORTCUTS,
            _open(speed_payload),
            "window.omniaSettings.setShortcut('reset_shortcut',"
            " {value: 'F9', display: 'F9!', takenBy: []});"
            "out.push(shown('reset_shortcut')); out.push(saved());",
        )

        assert (state["keys"], state["warning"]) == ("F9!", "")
        assert values["reset_shortcut"] == "F9"

    def test_keys_another_field_here_holds_are_named(self, run_in_page, speed_payload):
        (state,) = run_in_page(
            _PAGE,
            _script(),
            _keys(speed_payload),
            _SHORTCUTS,
            _open(speed_payload),
            "window.omniaSettings.setShortcut('reset_shortcut',"
            " {value: ']', display: ']', takenBy: ['Some menu item']});"
            "out.push(shown('reset_shortcut'));",
        )

        assert state["state"] == "taken"
        assert state["warning"] == ("Also used by Some menu item, Speed up shortcut.")

    def test_a_clash_that_is_gone_stops_being_reported(
        self, run_in_page, speed_payload
    ):
        held, freed = run_in_page(
            _PAGE,
            _script(),
            _keys(speed_payload),
            _SHORTCUTS,
            _open(speed_payload),
            "window.omniaSettings.setShortcut('reset_shortcut',"
            " {value: ']', display: ']', takenBy: []});"
            "out.push(shown('speed_up_shortcut').warning);"
            "fire(control('reset_shortcut').querySelector('.omnia-keys-clear'), 'click');"
            "out.push(shown('speed_up_shortcut').warning);",
        )

        assert held == "Also used by Reset shortcut."
        assert freed == ""

    def test_clear_leaves_it_unbound(self, run_in_page, speed_payload):
        state, values = run_in_page(
            _PAGE,
            _script(),
            _keys(speed_payload),
            _SHORTCUTS,
            _open(speed_payload),
            "fire(control('reset_shortcut').querySelector('.omnia-keys-clear'), 'click');"
            "out.push(shown('reset_shortcut')); out.push(saved());",
        )

        assert (state["keys"], state["button"]) == ("Not set", "Record\u2026")
        assert values["reset_shortcut"] == ""


_DECKS = CollectionChoices(decks=("Default", "Languages::French", "Words"))


def _picker_payload(value: str, *, allow_new: bool) -> dict:
    field = ConfigField(
        key="deck", label="Deck", kind="deck", default="", allow_new=allow_new
    )
    return panel_payload(
        plugin_id="va",
        name="Picker",
        fields=[field],
        values={"deck": value},
        choices=_DECKS,
    )


#: The picker as the test reads it, and the value a Save would send.
_PICKER = """
const box = () => fields.querySelector(".omnia-pick-input");
function seen() {
  const root = fields.querySelector(".omnia-pick");
  const note = root.querySelector(".omnia-pick-note");
  return {
    typed: box().value,
    state: root.getAttribute("data-state"),
    note: note.hidden ? "" : note.textContent,
    listed: root.querySelectorAll(".omnia-drop-item").map(function (item) {
      return item.textContent.slice(1);
    }),
  };
}
function saved() {
  saveNow();
  const sent = saves();
  return sent.length ? JSON.parse(sent[sent.length - 1].slice("omnia:".length)).data.values.deck : null;
}
function type(text) { box().value = text; fire(box(), "input"); }
function enter() { fire(box(), "keydown", {key: "Enter"}); }
"""


class TestThePicker:
    def test_focus_lists_every_name_and_typing_narrows_it(self, run_in_page):
        everything, narrowed = run_in_page(
            _PAGE,
            _script(),
            _PICKER,
            _open(_picker_payload("Words", allow_new=False)),
            "fire(box(), 'focus'); out.push(seen().listed);"
            "type('fren'); out.push(seen().listed);",
        )

        assert everything == ["Default", "Languages::French", "Words"]
        assert narrowed == ["Languages::French"]

    def test_picking_a_name_is_what_is_saved(self, run_in_page):
        (value,) = run_in_page(
            _PAGE,
            _script(),
            _PICKER,
            _open(_picker_payload("Words", allow_new=False)),
            "fire(box(), 'focus');"
            "fire(fields.querySelectorAll('.omnia-drop-item')[0], 'click');"
            "out.push(saved());",
        )

        assert value == "Default"

    def test_a_stored_name_the_collection_lacks_is_kept_and_said(self, run_in_page):
        state, value = run_in_page(
            _PAGE,
            _script(),
            _PICKER,
            _open(_picker_payload("Gone", allow_new=False)),
            "out.push(seen()); out.push(saved());",
        )

        assert (state["typed"], state["state"]) == ("Gone", "missing")
        assert state["note"] == "Not in this collection: kept as it is."
        assert value is None  # kept as stored: nothing to save

    def test_a_new_name_is_kept_where_new_ones_are_allowed(self, run_in_page):
        state, value = run_in_page(
            _PAGE,
            _script(),
            _PICKER,
            _open(_picker_payload("Words", allow_new=True)),
            "type('Omnia::Fresh'); enter(); out.push(seen()); out.push(saved());",
        )

        assert state["state"] == "new"
        assert state["note"] == (
            "Not in this collection yet: created the first time it is used."
        )
        assert value == "Omnia::Fresh"

    def test_elsewhere_a_typed_name_that_matches_nothing_is_not_kept(self, run_in_page):
        state, value = run_in_page(
            _PAGE,
            _script(),
            _PICKER,
            _open(_picker_payload("Words", allow_new=False)),
            "type('Nowhere'); enter(); out.push(seen()); out.push(saved());",
        )

        assert (state["typed"], value) == ("Words", None)


def _dropdown_and_picker() -> dict:
    fields = [
        ConfigField(
            key="mode",
            label="Mode",
            kind="choice",
            default="a",
            choices=("a", "b", "c", "d"),
        ),
        ConfigField(key="deck", label="Deck", kind="deck", default="", allow_new=True),
    ]
    return panel_payload(
        plugin_id="va", name="Both", fields=fields, values={}, choices=_DECKS
    )


#: Records which element each focus() lands on, after the panel is open.
_FOCUS = """
let focused = [];
Node.prototype.focus = function () { focused.push(this); };
const dropButton = () => fields.querySelector(".omnia-drop-btn");
const pickerBox = () => fields.querySelector(".omnia-pick-input");
"""


class TestClosingADropdownLeavesTheFocus:
    """Only a close the dropdown caused itself hands the focus back to its button."""

    def test_opening_a_picker_keeps_the_focus_in_its_box(self, run_in_page):
        (stolen,) = run_in_page(
            _PAGE,
            _script(),
            _open(_dropdown_and_picker()),
            _FOCUS,
            "fire(dropButton(), 'click'); focused = [];"
            "fire(pickerBox(), 'focus');"
            "out.push(focused.indexOf(dropButton()) >= 0);",
        )

        assert stolen is False

    def test_a_click_elsewhere_closes_it_without_taking_the_focus(self, run_in_page):
        stolen, still_open = run_in_page(
            _PAGE,
            _script(),
            _open(_dropdown_and_picker()),
            _FOCUS,
            "fire(dropButton(), 'click'); focused = [];"
            "fire(view, 'click');"
            "out.push(focused.indexOf(dropButton()) >= 0);"
            "out.push(!!fields.querySelector('.omnia-drop.omnia-open'));",
        )

        assert (stolen, still_open) == (False, False)

    def test_escape_still_hands_it_back(self, run_in_page):
        (returned,) = run_in_page(
            _PAGE,
            _script(),
            _open(_dropdown_and_picker()),
            _FOCUS,
            "document.body.dataset.view = 'config';"
            "fire(dropButton(), 'click'); focused = [];"
            "fire(document.body, 'keydown', {key: 'Escape'});"
            "out.push(focused.indexOf(dropButton()) >= 0);",
        )

        assert returned is True


@pytest.fixture
def map_payload() -> dict:
    plugin = VoiceAnswerPlugin()
    return panel_payload(
        plugin_id="va",
        name="Voice Answer",
        fields=plugin.config_schema(),
        values={
            "note_types": {
                "Interview": {"answer_fields": "Back, Say"},
                "Gone": {"answer_fields": "Back"},
            }
        },
        choices=CollectionChoices(
            note_types=("Basic", "Cloze", "Interview"),
            fields_by_note_type={
                "Basic": ("Front", "Back"),
                "Cloze": ("Text", "Back Extra"),
                "Interview": ("Prompt", "Back", "Say", "KeyPhrases"),
            },
        ),
    )


#: The map as the test reads it, and what a Save sends for it.
_MAP = """
function map() { return fields.querySelector(".omnia-ctl--note_type_map"); }
function listed() {
  return map().querySelectorAll(".omnia-map-item").map(function (item) {
    return {
      name: item.querySelector(".omnia-map-name").textContent,
      selected: item.getAttribute("aria-selected") === "true",
      state: item.getAttribute("data-state"),
    };
  });
}
function pane() {
  return map().querySelectorAll(".omnia-map-entry").filter(function (p) { return !p.hidden; })[0];
}
function chips() {
  return pane().querySelectorAll(".omnia-chip").map(function (chip) {
    return chip.querySelector(".omnia-chip-label").textContent;
  });
}
function item(name) {
  return map().querySelectorAll(".omnia-map-item").filter(function (i) {
    return i.querySelector(".omnia-map-name").textContent === name;
  })[0];
}
function add(typed) {
  const box = map().querySelector(".omnia-map-add-input");
  box.value = typed;
  fire(box, "input");
  fire(box, "keydown", {key: "Enter"});
}
function saved() {
  saveNow();
  return JSON.parse(saves()[saves().length - 1].slice("omnia:".length)).data.values.note_types;
}
function touch() {
  const box = fields.querySelectorAll(".omnia-ctl--switch")[0].querySelector("input");
  box.checked = !box.checked;
  fire(box, "change");
}
"""


class TestThePerNoteTypeMap:
    def _run(self, run_in_page, payload, check: str):
        return run_in_page(_PAGE, _script(), _MAP, _open(payload), check)[0]

    def test_the_stored_note_types_are_listed_and_the_first_is_open(
        self, run_in_page, map_payload
    ):
        drawn = self._run(run_in_page, map_payload, "out.push(listed());")

        assert drawn == [
            {"name": "Interview", "selected": True, "state": None},
            {"name": "Gone", "selected": False, "state": "missing"},
        ]

    def test_the_open_entry_shows_its_fields_as_chips(self, run_in_page, map_payload):
        assert self._run(run_in_page, map_payload, "out.push(chips());") == [
            "Back",
            "Say",
        ]

    def test_a_save_sends_every_listed_entry_and_nothing_removed(
        self, run_in_page, map_payload
    ):
        sent = self._run(run_in_page, map_payload, "touch(); out.push(saved());")

        assert sent == {
            "entries": {
                "Interview": {
                    "answer_fields": "Back, Say",
                    "key_phrases_field": "KeyPhrases",
                    "language": "",
                    "mode": "",
                },
                "Gone": {
                    "answer_fields": "Back",
                    "key_phrases_field": "KeyPhrases",
                    "language": "",
                    "mode": "",
                },
            },
            "removed": [],
        }

    def test_looking_at_an_entry_saves_nothing(self, run_in_page, map_payload):
        sent = self._run(
            run_in_page,
            map_payload,
            'fire(item("Gone"), "click"); tick(); saveNow(); out.push(saves().length);',
        )

        assert sent == 0

    def test_chips_are_removed_and_added_in_order(self, run_in_page, map_payload):
        edit = """
        fire(pane().querySelectorAll(".omnia-chip")[0], "click");
        const button = pane().querySelector(".omnia-fields-add-btn");
        fire(button, "click");
        const back = pane().querySelectorAll(".omnia-drop-item").filter(function (i) {
          return i.textContent === "Back";
        })[0];
        fire(back, "click");
        out.push(saved().entries.Interview.answer_fields);
        """

        assert self._run(run_in_page, map_payload, edit) == "Say, Back"

    def test_a_note_type_is_added_with_its_own_fields_offered(
        self, run_in_page, map_payload
    ):
        added = """
        add("clo");
        out.push({list: listed(), chips: chips(), sent: saved()});
        """

        drawn = self._run(run_in_page, map_payload, added)

        assert drawn["list"][-1] == {"name": "Cloze", "selected": True, "state": None}
        assert drawn["chips"] == []
        assert drawn["sent"]["entries"]["Cloze"] == {
            "answer_fields": "",
            "key_phrases_field": "",
            "language": "",
            "mode": "",
        }

    def test_a_removed_note_type_is_sent_as_removed(self, run_in_page, map_payload):
        removed = """
        fire(item("Gone"), "click");
        fire(pane().querySelector(".omnia-map-remove"), "click");
        out.push({list: listed(), sent: saved()});
        """

        drawn = self._run(run_in_page, map_payload, removed)

        assert [row["name"] for row in drawn["list"]] == ["Interview"]
        assert drawn["sent"]["removed"] == ["Gone"]
        assert "Gone" not in drawn["sent"]["entries"]

    def test_a_note_type_added_then_removed_is_sent_as_removed(
        self, run_in_page, map_payload
    ):
        # It may have been saved between the two; Python forgets only what is stored.
        removed = """
        add("clo");
        fire(pane().querySelector(".omnia-map-remove"), "click");
        out.push({list: listed(), sent: saved()});
        """

        drawn = self._run(run_in_page, map_payload, removed)

        assert [row["name"] for row in drawn["list"]] == ["Interview", "Gone"]
        assert drawn["sent"]["removed"] == ["Cloze"]
        assert "Cloze" not in drawn["sent"]["entries"]

    def test_a_field_the_note_type_lacks_is_kept_and_marked(
        self, run_in_page, map_payload
    ):
        lost = """
        fire(item("Gone"), "click");
        out.push({
          chip: pane().querySelector(".omnia-chip").getAttribute("data-state"),
          note: pane().querySelector(".omnia-map-entry-note").textContent,
          sent: (touch(), saved()).entries.Gone.answer_fields,
        });
        """

        drawn = self._run(run_in_page, map_payload, lost)

        assert drawn == {
            "chip": "stale",
            "note": "Not in this collection: kept as it is.",
            "sent": "Back",
        }


#: A pane with one switch, and Python's answers as the test sets them.
_APPLY = """
const box = () => fields.querySelector("input");
function flip() { box().checked = !box().checked; fire(box(), "change"); }
function ops() {
  return calls.map(function (m) { return JSON.parse(m.slice("omnia:".length)).op; });
}
function toastText() {
  const node = document.getElementById("omnia-toast");
  return node && !node.hidden ? node.querySelector(".omnia-toast-text").textContent : "";
}
let answers = {};
pycmd = function (msg, cb) {
  calls.push(msg);
  const op = JSON.parse(msg.slice("omnia:".length)).op;
  if (cb) { cb(op in answers ? answers[op] : (op === "open-pane" ? PAYLOAD : {})); }
};
"""


def _one_switch() -> dict:
    fields = [ConfigField("wait", "Wait for the audio", "bool", True)]
    return panel_payload(plugin_id="va", name="Speed", fields=fields, values={})


class TestChangesApplyAsTheyAreMade:
    def _run(self, run_in_page, *steps: str):
        payload = _one_switch()
        return run_in_page(
            _PAGE,
            _script(),
            f"const PAYLOAD = {json.dumps(payload)};",
            _APPLY,
            "fire(configure, 'click');",
            *steps,
        )

    def test_a_change_is_saved_a_moment_later_once(self, run_in_page):
        before, after = self._run(
            run_in_page,
            "flip(); out.push(saves().length); tick(); tick();",
            "out.push(saves().map(function (m) {"
            " return JSON.parse(m.slice(6)).data.values; }));",
        )

        assert before == 0
        assert after == [{"wait": False}]

    def test_a_change_undone_by_hand_before_the_moment_saves_nothing(self, run_in_page):
        (count,) = self._run(
            run_in_page, "flip(); flip(); tick(); out.push(saves().length);"
        )

        assert count == 0

    def test_the_toast_names_the_setting_and_offers_undo(self, run_in_page):
        text, undo = self._run(
            run_in_page,
            "flip(); saveNow(); out.push(toastText());",
            "out.push(!document.getElementById('omnia-toast')"
            ".querySelector('.omnia-toast-undo').hidden);",
        )

        assert (text, undo) == ("Wait for the audio — saved", True)

    def test_undo_asks_python_and_redraws_what_it_sends_back(self, run_in_page):
        ops, checked, said = self._run(
            run_in_page,
            "flip(); saveNow();",
            "answers['undo-config'] = {id: 'va', payload: PAYLOAD};",
            "fire(document.getElementById('omnia-toast').querySelector('.omnia-toast-undo'),"
            " 'click');",
            "out.push(ops()); out.push(box().checked); out.push(toastText());",
        )

        assert ops[-1] == "undo-config"
        assert checked is True  # the stored value, drawn again
        assert said == "Undone"

    def test_ctrl_z_undoes_the_last_save_outside_a_text_box(self, run_in_page):
        (ops,) = self._run(
            run_in_page,
            "flip(); saveNow();",
            "fire(document.body, 'keydown', {key: 'z', ctrlKey: true});"
            "out.push(ops());",
        )

        assert ops[-1] == "undo-config"

    def test_a_refused_change_is_said_and_tried_again_on_the_next(self, run_in_page):
        said, shown, tries = self._run(
            run_in_page,
            "answers['save-config'] = {error: 'Not saved — x.'};",
            "flip(); saveNow();",
            "out.push(refused.querySelector('.omnia-callout-text').textContent);"
            "out.push(!refused.hidden);",
            "flip(); flip(); saveNow(); out.push(saves().length);",
        )

        assert (said, shown) == ("Not saved — x.", True)
        assert tries == 2

    def test_leaving_the_pane_saves_what_was_waiting(self, run_in_page):
        (ops,) = self._run(
            run_in_page,
            "flip(); fire(document.body, 'keydown', {key: 'Escape'}); out.push(ops());",
        )

        assert ops[-2:] == ["save-config", "open-pane"]

    def test_switching_the_language_saves_first(self, run_in_page):
        (ops,) = self._run(run_in_page, "flip(); fire(vi, 'click'); out.push(ops());")

        assert ops[-2:] == ["save-config", "set-language"]


class _Hub:
    """Voice Answer's provider view: this computer runs small.en."""

    def stt(self, *, provider="", model=""):
        return type("_Stt", (), {"model": "small.en"})()


@pytest.fixture
def old_voice_payload() -> dict:
    """Voice Answer's panel over a section from before the two-source control."""
    plugin = VoiceAnswerPlugin()
    values = plugin.form_values({"recheck_model": ""}, _Hub())
    return panel_payload(
        plugin_id="va",
        name="Voice Answer",
        fields=plugin.config_schema(),
        values=values,
    )


#: The re-check row's two-source control: what each of its selects shows.
_RECHECK = """
function recheck() {
  return fields.querySelectorAll(".omnia-field").filter(function (row) {
    return row.getAttribute("data-key") === "recheck_model";
  })[0];
}
function recheckShown() {
  return recheck().querySelectorAll("select").map(function (sel) {
    return sel.children.filter(function (o) { return o.selected; })
      .map(function (o) { return o.textContent; })[0];
  });
}
"""


class TestTheReCheckModel:
    def test_an_old_next_size_up_is_shown_as_the_builtin_model_it_means(
        self, run_in_page, old_voice_payload
    ):
        (shown,) = run_in_page(
            _PAGE,
            _script(),
            _READ,
            _RECHECK,
            _open(old_voice_payload),
            "out.push({shown: recheckShown(),"
            " options: recheck().querySelectorAll('option').map(function (o) {"
            "   return o.textContent; })});",
        )

        assert shown["shown"] == [
            "Builtin (on this computer)",
            "builtin::faster_whisper",
            "medium.en · CPU",
        ]
        assert "The next size up" not in shown["options"]

    def test_a_remote_endpoint_is_saved_as_its_provider_and_model(
        self, run_in_page, old_voice_payload
    ):
        (sent,) = run_in_page(
            _PAGE,
            _script(),
            _READ,
            _RECHECK,
            _open(old_voice_payload),
            "const source = recheck().querySelectorAll('select')[0];"
            "source.value = 'remote'; fire(source, 'change');"
            # A cloud engine's models are listed: whisper-1 is picked, not typed.
            "const model = recheck().querySelectorAll('select')[2];"
            "model.value = 'whisper-1'; fire(model, 'change');"
            "saveNow(); out.push(saves()[0]);",
        )
        values = json.loads(sent[len("omnia:") :])["data"]["values"]

        assert (values["recheck_provider"], values["recheck_model"]) == (
            "openai",
            "whisper-1",
        )

    def test_looking_at_the_panel_saves_nothing(self, run_in_page, old_voice_payload):
        # The translated choice is written only with a change the learner makes.
        (count,) = run_in_page(
            _PAGE,
            _script(),
            _READ,
            _RECHECK,
            _open(old_voice_payload),
            "saveNow(); tick(); out.push(saves().length);",
        )

        assert count == 0

    def test_a_change_elsewhere_writes_the_explicit_choice(
        self, run_in_page, old_voice_payload
    ):
        keys = [field["key"] for field in old_voice_payload["fields"]]
        (sent,) = run_in_page(
            _PAGE,
            _script(),
            _READ,
            _open(old_voice_payload),
            f"const box = switchOf({keys.index('submit_after_transcribing')});"
            "box.checked = !box.checked; fire(box, 'change');"
            "saveNow(); out.push(saves()[0]);",
        )
        values = json.loads(sent[len("omnia:") :])["data"]["values"]

        assert (values["recheck_provider"], values["recheck_model"]) == (
            "faster_whisper",
            "medium.en",
        )


@pytest.fixture
def modelled_payload(config_dir, voice_payload) -> dict:
    """Voice Answer's panel as the dialog sends it: its form, and its Model section."""
    import omnia.plugins  # noqa: F401  (registration side effect)
    from omnia.core.config.repository import ConfigRepository
    from omnia.core.config.storage.loader import ConfigLoader
    from omnia.gui.settings.controls.feature_models import FeatureModels

    repo = ConfigRepository(ConfigLoader(config_dir))
    section = FeatureModels.of("voice_answer")
    assert section is not None
    return {**voice_payload, "aiModels": section.payload(repo)}


#: The Model section's rows, and a way to pick in one of its controls.
_MODELS = """
function modelSection() { return fields.querySelector(".omnia-fm"); }
function needRow(kind) {
  return modelSection().querySelector('.omnia-fm-need[data-kind="' + kind + '"]');
}
function pick(kind, index, value) {
  const sel = needRow(kind).querySelectorAll("select")[index];
  sel.value = value;
  fire(sel, "change");
}
function aiSaves() {
  return calls.filter(function (m) { return m.indexOf('"save-ai-choice"') >= 0; })
    .map(function (m) { return JSON.parse(m.slice("omnia:".length)).data; });
}
"""


class TestTheModelSection:
    """A feature that does AI work draws its Model section under its form (ADR-034)."""

    def test_it_is_drawn_after_the_form_with_one_row_per_need(
        self, run_in_page, modelled_payload
    ):
        (drawn,) = run_in_page(
            _PAGE,
            _script(),
            _MODELS,
            _open(modelled_payload),
            "const section = modelSection();"
            "out.push({last: fields.children[fields.children.length - 1] === section,"
            " heading: section.querySelector('h3').textContent,"
            " kinds: section.querySelectorAll('.omnia-fm-kind')"
            ".map(function (k) { return k.textContent; }),"
            " source: needRow('stt').querySelector('select').children"
            ".filter(function (o) { return o.selected; })[0].textContent});",
        )

        assert drawn == {
            "last": True,
            "heading": "Model",
            "kinds": ["Speech recognition", "Text"],
            "source": "Omnia’s default",
        }

    def test_a_choice_is_saved_apart_from_the_form(self, run_in_page, modelled_payload):
        (sent,) = run_in_page(
            _PAGE,
            _script(),
            _MODELS,
            _open(modelled_payload),
            "pick('stt', 0, 'builtin'); pick('stt', 2, 'medium.en');"
            "saveNow(); tick();"
            "out.push({ai: aiSaves(), form: saves().length,"
            " status: modelSection().querySelector('.omnia-fm-status').textContent});",
        )

        assert sent["ai"][-1] == {
            "id": "va",
            "kind": "stt",
            "provider": "faster_whisper",
            "model": "medium.en",
        }
        assert sent["form"] == 0
        assert sent["status"] == "Saved"

    def test_omnias_default_is_sent_as_the_blank_pair(
        self, run_in_page, modelled_payload
    ):
        text = next(
            need
            for need in modelled_payload["aiModels"]["needs"]
            if need["kind"] == "text"
        )
        text["value"] = {"provider": "openrouter", "model": "gpt-x"}

        (sent,) = run_in_page(
            _PAGE,
            _script(),
            _MODELS,
            _open(modelled_payload),
            "pick('text', 0, 'inherit'); out.push(aiSaves());",
        )

        assert sent == [{"id": "va", "kind": "text", "provider": "", "model": ""}]

    def test_a_feature_without_ai_work_draws_none(self, run_in_page, voice_payload):
        (found,) = run_in_page(
            _PAGE,
            _script(),
            _open(voice_payload),
            "out.push(!!fields.querySelector('.omnia-fm'));",
        )

        assert found is False
