"""Note Maintenance's page script, run in node on the shared fake DOM over a real payload.

The page lists the note types; the selected one's tasks come from Python in run order, each
with its tick; ▲/▼ move the selected task; each option is drawn as the control Python chose, a
field map as rows of two field pickers; Save sends what the learner did.
"""

from __future__ import annotations

import json
import types

import pytest

from omnia.gui.assets import note_type_list, read_asset, with_i18n
from omnia.gui.note_maintenance import page as page_module
from omnia.gui.note_maintenance.form import NoteMaintenanceForm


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
        note_type_list()[1]
        + "\n"
        + read_asset(page_module.__file__, "web", "settings-page.js")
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
