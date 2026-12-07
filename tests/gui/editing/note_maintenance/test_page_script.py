"""Note Maintenance's page script, run in node on the shared fake DOM over a real payload.

The page lists the note types; the selected one's tasks come from Python in run order, each
with its tick; ▲/▼ move the selected task; each option is drawn as the control Python chose, a
field map as rows of two field pickers; Save sends what the learner did.
"""

from __future__ import annotations

import json
import types

import pytest

from omnia.gui.editing.note_maintenance import page as page_module
from omnia.gui.editing.note_maintenance.form import NoteMaintenanceForm
from omnia.gui.shell.kit.assets import (
    info_marker,
    note_type_list,
    read_asset,
    with_i18n,
    with_sender,
)


class _Reader:
    @staticmethod
    def note_types():
        return ["Vocab", "Basic"]

    @staticmethod
    def fields(_name):
        return ["Word", "Synonyms", "IPA"]


@pytest.fixture(scope="module")
def payloads() -> dict:
    stored = {
        "note_types": {
            "Vocab": {
                "enable": True,
                "tasks": {"strip_ipa": {"enable": True, "fields": {"Synonyms": ""}}},
            }
        }
    }
    repo = types.SimpleNamespace(raw_section=lambda _name: stored)
    form = NoteMaintenanceForm(repo, _Reader())
    return {"page": form.payload(), "vocab": form.note_type("Vocab")}


_HARNESS = """
Node.prototype.focus = function () {};
const timers = [];
window.setTimeout = function (cb) { timers.push(cb); return timers.length; };
window.clearTimeout = function () {};
make(document.body, "div", {id: "nm-page"});
window.__NM = %(page)s;
const replies = {note_type: %(vocab)s, save: {saved: true}};
const sent = [];
pycmd = function (msg, cb) {
  const env = JSON.parse(msg.slice("omnia:".length));
  sent.push(env);
  if (cb) { cb(replies[env.op]); }
};
function last(op) { return sent.filter(function (e) { return e.op === op; }).pop(); }
const page = document.getElementById("nm-page");
function q(selector) { return page.querySelector(selector); }
function qa(selector) { return page.querySelectorAll(selector); }
function taskNames() { return qa(".nm-task-name").map(function (n) { return n.textContent; }); }
function button(words) {
  return page.querySelectorAll("button").filter(function (b) { return b.textContent === words; })[0];
}
"""


def _run(run_in_page, payloads: dict, *steps: str) -> list:
    harness = _HARNESS % {
        "page": json.dumps(payloads["page"]),
        "vocab": json.dumps(payloads["vocab"]),
    }
    script = with_i18n(
        with_sender(
            note_type_list()[1]
            + "\n"
            + info_marker()[1]
            + "\n"
            + read_asset(page_module.__file__, "web", "page.js")
        )
    )
    return run_in_page(harness, script, *steps)


class TestWhatItDraws:
    def test_the_first_note_types_tasks_in_run_order(self, run_in_page, payloads):
        asked, names, disabled = _run(
            run_in_page,
            payloads,
            "out.push(sent.map(function (e) { return [e.op, e.data]; }));"
            "out.push(taskNames());"
            "out.push([button('Save').disabled, button('Revert').disabled]);",
        )

        assert asked == [["note_type", {"name": "Vocab"}]]
        assert names == [task["name"] for task in payloads["vocab"]["tasks"]]
        assert disabled == [True, True]

    def test_a_field_map_is_rows_of_two_field_pickers(self, run_in_page, payloads):
        strip = next(
            i
            for i, t in enumerate(payloads["vocab"]["tasks"])
            if t["id"] == "strip_ipa"
        )
        (pairs,) = _run(
            run_in_page,
            payloads,
            f"fire(qa('.nm-task-name')[{strip}], 'click');"
            "out.push(qa('.nm-map-rows')[0].children.map(function (row) {"
            " return [row.children[0].value, row.children[1].value]; }));",
        )

        assert pairs == [["Synonyms", ""]]


class TestEditing:
    def test_moving_a_task_and_ticking_one_is_what_save_sends(
        self, run_in_page, payloads
    ):
        (edit,) = _run(
            run_in_page,
            payloads,
            "fire(qa('.nm-task-name')[1], 'click');"
            "fire(button('▲'), 'click');"
            "const tick = qa('.nm-task')[1].children[0]; tick.checked = !tick.checked;"
            "fire(tick, 'change');"
            "fire(button('Save'), 'click'); out.push(last('save').data.edit);",
        )

        tasks = payloads["vocab"]["tasks"]
        order = [t["id"] for t in edit["noteTypes"]["Vocab"]["tasks"]]
        assert order == [tasks[1]["id"], tasks[0]["id"], *[t["id"] for t in tasks[2:]]]
        assert (
            edit["noteTypes"]["Vocab"]["tasks"][1]["enabled"] is not tasks[0]["enabled"]
        )
        assert edit["chosen"] == ["Vocab"]

    def test_a_field_map_row_is_added_and_removed(self, run_in_page, payloads):
        strip = next(
            i
            for i, t in enumerate(payloads["vocab"]["tasks"])
            if t["id"] == "strip_ipa"
        )
        added, removed = _run(
            run_in_page,
            payloads,
            f"fire(qa('.nm-task-name')[{strip}], 'click');"
            "fire(button('Add field'), 'click');"
            "const rows = qa('.nm-map-rows')[0];"
            "const fresh = rows.children[1]; fresh.children[0].value = 'IPA';"
            "fire(fresh.children[0], 'change');"
            "fire(button('Save'), 'click');"
            f"out.push(last('save').data.edit.noteTypes.Vocab.tasks[{strip}].options.fields);"
            "fire(rows.children[0].children[2], 'click');"
            "fire(button('Save'), 'click');"
            f"out.push(last('save').data.edit.noteTypes.Vocab.tasks[{strip}].options.fields);",
        )

        assert added == {"Synonyms": "", "IPA": ""}
        assert removed == {"IPA": ""}

    def test_an_emptied_number_keeps_its_value_and_shows_it_again(
        self, run_in_page, payloads
    ):
        task, option = next(
            (i, o)
            for i, t in enumerate(payloads["vocab"]["tasks"])
            for o in t["options"]
            if o["control"] in ("number", "slider")
        )
        shown, sent = _run(
            run_in_page,
            payloads,
            f"fire(qa('.nm-task-name')[{task}], 'click');"
            "const number = q('.nm-number'); number.value = ''; fire(number, 'input');"
            "fire(number, 'blur'); out.push(number.value);"
            "const tick = qa('.nm-task')[0].children[0]; tick.checked = !tick.checked;"
            "fire(tick, 'change'); fire(button('Save'), 'click');"
            f"out.push(last('save').data.edit.noteTypes.Vocab.tasks[{task}].options);",
        )

        assert shown == str(option["value"])
        assert sent[option["key"]] == option["value"]

    @pytest.mark.parametrize(("typed", "kept"), [("5", 1.0), ("-2", 0.0)])
    def test_a_number_out_of_range_shows_the_end_it_was_kept_to(
        self, run_in_page, payloads, typed, kept
    ):
        task, option = next(
            (i, o)
            for i, t in enumerate(payloads["vocab"]["tasks"])
            for o in t["options"]
            if o["control"] in ("number", "slider") and o.get("max") is not None
        )
        shown, sent = _run(
            run_in_page,
            payloads,
            f"fire(qa('.nm-task-name')[{task}], 'click');"
            f"const number = q('.nm-number'); number.value = '{typed}';"
            "fire(number, 'input'); fire(number, 'blur'); out.push(number.value);"
            "fire(button('Save'), 'click');"
            f"out.push(last('save').data.edit.noteTypes.Vocab.tasks[{task}].options);",
        )

        assert (option["min"], option["max"]) == (0.0, 1.0)
        assert float(shown) == kept and sent[option["key"]] == kept

    def test_the_page_a_save_drew_says_it_was_saved(self, run_in_page, payloads):
        saved = {**payloads, "page": {**payloads["page"], "saved": True}}

        (drawn,) = _run(run_in_page, saved, "out.push(q('.nm-status').textContent);")
        (fresh,) = _run(run_in_page, payloads, "out.push(q('.nm-status').textContent);")

        assert (drawn, fresh) == ("Saved", "")

    def test_revert_asks_python_to_draw_it_anew(self, run_in_page, payloads):
        (op,) = _run(
            run_in_page,
            payloads,
            "const tick = qa('.nm-task')[0].children[0]; tick.checked = !tick.checked;"
            "fire(tick, 'change');"
            "fire(button('Revert'), 'click'); out.push(sent.pop().op);",
        )

        assert op == "revert"

    def test_opened_again_after_a_save_it_no_longer_says_saved(
        self, run_in_page, payloads
    ):
        saved = {**payloads, "page": {**payloads["page"], "saved": True}}

        (status,) = _run(
            run_in_page,
            saved,
            "window.__nmShownAgain(); out.push(q('.nm-status').textContent);",
        )

        assert status == ""

    def test_opened_again_with_unsaved_changes_it_still_says_so(
        self, run_in_page, payloads
    ):
        (status,) = _run(
            run_in_page,
            payloads,
            "const tick = qa('.nm-task')[0].children[0]; tick.checked = !tick.checked;"
            "fire(tick, 'change');"
            "window.__nmShownAgain(); out.push(q('.nm-status').textContent);",
        )

        assert status == "Unsaved changes"

    def test_it_tells_the_settings_window_whether_anything_waits_to_be_saved(
        self, run_in_page, payloads
    ):
        # Asked before a language switch, which would draw the page anew over the edit.
        clean, edited = _run(
            run_in_page,
            payloads,
            "out.push(window.omniaUnsaved());"
            "const tick = qa('.nm-task')[0].children[0]; tick.checked = !tick.checked;"
            "fire(tick, 'change'); out.push(window.omniaUnsaved());",
        )

        assert (clean, edited) == (False, True)


class TestTheNoteTypeOnScreen:
    """Save and Revert draw the page anew: on the note type that was on screen."""

    @staticmethod
    def _two(payloads: dict, shown: str) -> dict:
        page = payloads["page"]
        note_types = {**page["noteTypes"], "chosen": ["Vocab", "Basic"]}
        return {**payloads, "page": {**page, "noteTypes": note_types, "shown": shown}}

    def test_save_and_revert_name_it(self, run_in_page, payloads):
        saved, reverted = _run(
            run_in_page,
            self._two(payloads, "Basic"),
            "const tick = qa('.nm-task')[0].children[0]; tick.checked = !tick.checked;"
            "fire(tick, 'change');"
            "fire(button('Save'), 'click'); out.push(last('save').data.note_type);"
            "fire(button('Revert'), 'click'); out.push(last('revert').data.note_type);",
        )

        assert (saved, reverted) == ("Basic", "Basic")

    def test_the_page_drawn_anew_opens_on_it(self, run_in_page, payloads):
        (asked,) = _run(
            run_in_page,
            self._two(payloads, "Basic"),
            "out.push(last('note_type').data.name);",
        )

        assert asked == "Basic"

    @pytest.mark.parametrize("shown", ["", "Removed meanwhile"])
    def test_on_the_first_when_it_is_not_in_the_list(
        self, run_in_page, payloads, shown
    ):
        (asked,) = _run(
            run_in_page,
            self._two(payloads, shown),
            "out.push(last('note_type').data.name);",
        )

        assert asked == "Vocab"
