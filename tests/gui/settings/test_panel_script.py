"""The config panel's sections, dependent fields and shortcuts, run in the shipped page script.

The page script is run whole, as the page builder assembles it, on the shared fake DOM
(``tests/fake_dom.js``): a Configure press opens Voice Answer's real panel payload, and what
the panel then draws, greys and saves is read back. A harness that re-implemented the grouping
or the greying would pass while the shipped code was broken.
"""

from __future__ import annotations

import json

import pytest

from omnia.gui.assets import read_assets, with_i18n
from omnia.gui.settings import html as settings_html
from omnia.gui.settings.config_panel import panel_payload
from omnia.plugins.audio_speed import AudioSpeedPlugin
from omnia.plugins.voice_answer import VoiceAnswerPlugin

#: What the page script needs of the document and the window to load and open a panel, beyond
#: what the fake DOM gives: the panel's skeleton from ``settings.html``, a Configure button,
#: inline style properties, text nodes, ``dataset``, focus and scrolling.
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
window.scrollTo = function () {};
document.body.dataset = {};
make(document.body, "div", {id: "omnia-landing"});
const configure = make(document.body, "button", {class: "omnia-configure", "data-id": "va"});
const view = make(document.body, "section", {id: "omnia-config"});
make(view, "button", {class: "omnia-config-back"});
make(view, "h2", {id: "omnia-config-name"});
const fields = make(view, "div", {id: "omnia-config-fields"});
make(view, "div", {id: "omnia-config-note"});
make(view, "button", {class: "omnia-config-cancel"});
const save = make(view, "button", {class: "omnia-config-save"});
"""


def _open(payload: dict) -> str:
    """Answer ``configure`` with ``payload`` (and ``save-config`` with nothing), then press."""
    return (
        "pycmd = function (msg, cb) { calls.push(msg); if (cb) { cb("
        "msg.indexOf('\"configure\"') >= 0 ? "
        + json.dumps(payload)
        + " : {}); } };\nfire(configure, 'click');\n"
    )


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
        read_assets(settings_html.__file__, "web", names=settings_html._PAGE_JS_PARTS)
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
        assert headings == ["Recording", "Model answer", "Checking", "Grading"]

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

        # Meaning check and coverage grading are off by default; the 🎤 button is on.
        assert set(greyed) == {"semantic_threshold", "good_from", "hard_from"}
        assert greyed["semantic_threshold"]["reason"] == (
            "Turn on “Also check meaning (local model)” to use this."
        )

    def test_turning_the_switch_on_frees_the_field(self, run_in_page, voice_payload):
        keys = [field["key"] for field in voice_payload["fields"]]
        flip = (
            f"const box = switchOf({keys.index('semantic_check')});\n"
            "box.checked = true; fire(box, 'change'); out.push(rows());"
        )

        (drawn,) = run_in_page(_PAGE, _script(), _READ, _open(voice_payload), flip)
        row = drawn[keys.index("semantic_threshold")]

        assert (row["greyed"], row["reason"]) == (False, "")

    def test_a_greyed_field_is_still_saved_as_it_was(self, run_in_page, voice_payload):
        (sent,) = run_in_page(
            _PAGE,
            _script(),
            _open(voice_payload),
            "fire(save, 'click'); out.push(calls[calls.length - 1]);",
        )
        values = json.loads(sent[len("omnia:") :])["data"]["values"]

        assert values["semantic_threshold"] == 0.6
        assert values["good_from"] == 0.8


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
  fire(save, "click");
  return JSON.parse(calls[calls.length - 1].slice("omnia:".length)).data.values;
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

    def test_untouched_shortcuts_are_saved_exactly_as_stored(
        self, run_in_page, speed_payload
    ):
        (values,) = run_in_page(
            _PAGE,
            _script(),
            _keys(speed_payload),
            _SHORTCUTS,
            _open(speed_payload),
            "out.push(saved());",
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
