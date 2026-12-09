"""A feature's settings for one note type (06-note-types), in the shipped page script.

The page script is run whole on the shared fake DOM (``tests/fake_dom.js``), with the panel
harness of ``test_panel_script``: Auto Flip's pane opens with its real form, its Note types button
opens the popover, and the note type's form is Python's own payload (:class:`NoteTypePanel`).
"""

from __future__ import annotations

import json

from omnia.core.components.config.schema import schema_from_model
from omnia.gui.shell.settings.form import panel_payload
from omnia.gui.shell.settings.note_types import NoteTypePanel
from omnia.plugins.reviewing.auto_flip import AutoFlipPlugin
from omnia.plugins.reviewing.auto_flip.config import AutoFlipSettings
from tests.gui.shell.settings.test_panel_script import _PAGE, _script

#: Auto Flip's pane as the page draws it, with the Note types button and note-type mode's
#: hidden banner and form (``Panes._note_types_button``, ``Panes._note_type_html``).
_PANE = """
const ntButton = make(view, "button", {class: "omnia-nt-button", "data-id": "va",
  "data-own": "false", "aria-expanded": "false"});
const badge = make(ntButton, "span", {class: "omnia-nt-badge"});
const banner = make(view, "div", {class: "omnia-nt-banner", "data-nt-banner": "va"});
banner.hidden = true;
make(banner, "span", {class: "omnia-nt-editing"});
const save = make(banner, "button", {class: "omnia-nt-save"});
const discard = make(banner, "button", {class: "omnia-nt-discard"});
const back = make(banner, "button", {class: "omnia-nt-back"});
const ntFields = make(view, "div", {class: "omnia-config-fields omnia-nt-fields",
  "data-nt-fields": "va"});
ntFields.hidden = true;
function sent(op, action) {
  return calls.map(function (m) { return JSON.parse(m.slice(6)); }).filter(function (m) {
    return m.op === op && (!action || m.data.action === action);
  });
}
function state() {
  return {
    mode: view.getAttribute("data-nt"),
    banner: banner.hidden,
    fields: ntFields.hidden,
    editing: banner.querySelector(".omnia-nt-editing").textContent,
    save: save.disabled,
    marked: ntFields.querySelectorAll(".omnia-field").filter(function (row) {
      return row.hasAttribute("data-overridden");
    }).map(function (row) { return row.getAttribute("data-key"); }),
  };
}
function pickSemiAuto() {
  fire(ntFields.querySelectorAll(".omnia-choice")[1], "click");
}
"""

_LISTING = {
    "rows": [
        {"id": "7", "name": "Vocab", "missing": False, "differs": 1},
        {"id": "99", "name": "Gone", "missing": True, "differs": 2},
    ],
    "addable": [{"id": "42", "name": "Basic"}],
    "count": 2,
}


def _note_type_payload(override: dict) -> dict:
    fields = NoteTypePanel.overridable(schema_from_model(AutoFlipSettings))
    return NoteTypePanel(fields, {}, override).payload(
        plugin_id="va",
        name="Auto Flip",
        note_type={"id": "7", "name": "Vocab"},
        stored=bool(override),
    )


def _bridge() -> str:
    """Answer each op the way Python does; ``open-pane`` with Auto Flip's real form."""
    pane = panel_payload(
        plugin_id="va",
        name="Auto Flip",
        fields=AutoFlipPlugin().config_schema(),
        values={},
    )
    answers = {
        "open-pane": pane,
        "list": _LISTING,
        "open": _note_type_payload({}),
        "save": {"count": 2, "stored": True, "saved": "Vocab"},
    }
    return (
        "const ANSWERS = " + json.dumps(answers) + ";\n"
        "pycmd = function (msg, cb) {\n"
        "  calls.push(msg);\n"
        "  const m = JSON.parse(msg.slice(6));\n"
        "  const key = m.op === 'note-type' ? m.data.action : m.op;\n"
        "  if (cb) { cb(ANSWERS[key] || {}); }\n"
        "};\n"
        "fire(configure, 'click');\n"
    )


def _run(run_in_page, *steps: str) -> list:
    return run_in_page(_PAGE, _PANE, _script(), _bridge(), *steps)


def _edit() -> str:
    """Open the popover, then Edit the first row (Vocab)."""
    return (
        "fire(ntButton, 'click');\n"
        "fire(document.querySelector('.omnia-nt-edit'), 'click');\n"
    )


class TestThePopover:
    def test_the_button_lists_the_rows(self, run_in_page):
        (rows,) = _run(
            run_in_page,
            "fire(ntButton, 'click');",
            "out.push(document.querySelectorAll('.omnia-nt-row').map(function (r) {"
            " return [r.getAttribute('data-name'), r.hasAttribute('data-missing'),"
            " !!r.querySelector('.omnia-nt-edit')]; }));",
        )

        assert rows == [["Vocab", False, True], ["Gone", True, False]]

    def test_a_second_press_closes_it(self, run_in_page):
        open_, closed = _run(
            run_in_page,
            "fire(ntButton, 'click'); out.push(ntButton.getAttribute('aria-expanded'));",
            "fire(ntButton, 'click');"
            " out.push(document.querySelectorAll('.omnia-nt-pop').length);",
        )

        assert (open_, closed) == ("true", 0)


class TestNoteTypeMode:
    def test_edit_enters_the_mode_with_the_banner(self, run_in_page):
        (shown,) = _run(run_in_page, _edit(), "out.push(state());")

        assert shown["mode"] == "edit"
        assert shown["banner"] is False and shown["fields"] is False
        assert shown["editing"] == "Editing for Vocab"
        assert shown["save"] is True  # nothing changed yet

    def test_a_changed_control_is_marked_and_save_is_offered(self, run_in_page):
        (shown,) = _run(run_in_page, _edit(), "pickSemiAuto(); out.push(state());")

        assert shown["marked"] == ["mode"]
        assert shown["save"] is False

    def test_save_sends_the_values(self, run_in_page):
        (saves,) = _run(
            run_in_page,
            _edit(),
            "pickSemiAuto(); fire(save, 'click');"
            " out.push(sent('note-type', 'save').map(function (m) { return m.data; }));",
        )

        assert len(saves) == 1
        assert saves[0]["noteType"] == "7"
        assert saves[0]["values"]["mode"] == "semi_auto"

    def test_discard_opens_the_stored_values_again(self, run_in_page):
        opened, shown = _run(
            run_in_page,
            _edit(),
            "pickSemiAuto(); fire(discard, 'click');"
            " out.push(sent('note-type', 'open').length); out.push(state());",
        )

        assert opened == 2
        assert shown["marked"] == [] and shown["save"] is True

    def test_back_to_default_restores_the_features_form(self, run_in_page):
        (shown,) = _run(run_in_page, _edit(), "fire(back, 'click'); out.push(state());")

        assert shown["mode"] is None
        assert shown["banner"] is True and shown["fields"] is True

    def test_unsaved_changes_hold_back_and_the_pane(self, run_in_page):
        held, toast = _run(
            run_in_page,
            _edit(),
            "pickSemiAuto(); fire(back, 'click');"
            " fire(document.body, 'keydown', {key: 'Escape'});"
            " out.push([state().mode, view.hidden]);"
            " out.push(document.getElementById('omnia-toast')"
            ".querySelector('.omnia-toast-text').textContent);",
        )

        assert held == ["edit", False]
        assert toast == "Save or discard your changes for Vocab first."

    def test_nothing_is_saved_as_it_changes(self, run_in_page):
        (count,) = _run(
            run_in_page,
            _edit(),
            "pickSemiAuto(); tick(); tick(); out.push(saves().length);",
        )

        assert count == 0

    def test_unsaved_changes_hold_a_language_switch(self, run_in_page):
        lang = (
            'const toVi = make(document.body, "button",'
            ' {"data-op": "set-language", "data-lang": "vi", "aria-pressed": "false"});\n'
        )
        held, toast = run_in_page(
            _PAGE,
            _PANE + lang,
            _script(),
            _bridge(),
            _edit(),
            "pickSemiAuto(); fire(toVi, 'click');"
            " out.push([state().mode, sent('set-language').length]);"
            " out.push(document.getElementById('omnia-toast')"
            ".querySelector('.omnia-toast-text').textContent);",
        )

        assert held == ["edit", 0]
        assert toast == "Save or discard your changes for Vocab first."

    def test_a_clean_note_type_form_lets_the_language_switch(self, run_in_page):
        lang = (
            'const toVi = make(document.body, "button",'
            ' {"data-op": "set-language", "data-lang": "vi", "aria-pressed": "false"});\n'
        )
        (switched,) = run_in_page(
            _PAGE,
            _PANE + lang,
            _script(),
            _bridge(),
            _edit(),
            "fire(toVi, 'click'); out.push(sent('set-language').length);",
        )

        assert switched == 1
