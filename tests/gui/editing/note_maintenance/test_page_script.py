"""Note Maintenance's page script, run in node on the shared fake DOM over a real payload.

The page lists the note types; the selected one's tasks come from Python in run order, each
with its tick; ▲/▼ move the selected task; each option is drawn as the control Python chose, a
field map as rows of two field pickers. It saves what the learner did as it changes, and has the
settings window around it (``window.omniaHost``, stood in for here) say how each save went.
"""

from __future__ import annotations

import json
import types

import pytest

from omnia.gui.editing.note_maintenance import page as page_module
from omnia.gui.editing.note_maintenance.form import NoteMaintenanceForm
from omnia.gui.shell.kit.assets import (
    auto_save,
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
window.clearTimeout = function (id) { if (id) { timers[id - 1] = null; } };
function runTimers() { timers.splice(0, timers.length).forEach(function (cb) { if (cb) { cb(); } }); }
make(document.body, "div", {id: "nm-page"});
window.__NM = %(page)s;
const replies = {note_type: %(vocab)s, save: {saved: true}};
// The settings window around the page (the frame's bridge gives it): what it was told.
const told = [];
window.omniaHost = {
  saved: function (summary, note) { told.push(["saved", summary, note]); },
  refused: function (reason) { told.push(["refused", reason]); },
};
const sent = [];
pycmd = function (msg, cb) {
  const env = JSON.parse(msg.slice("omnia:".length));
  sent.push(env);
  if (cb) { cb(replies[env.op]); }
};
function last(op) { return sent.filter(function (e) { return e.op === op; }).pop(); }
function saves() { return sent.filter(function (e) { return e.op === "save"; }); }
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
            + auto_save()
            + "\n"
            + read_asset(page_module.__file__, "web", "page.js")
        )
    )
    return run_in_page(harness, script, *steps)


class TestWhatItDraws:
    def test_the_first_note_types_tasks_in_run_order(self, run_in_page, payloads):
        asked, names = _run(
            run_in_page,
            payloads,
            "out.push(sent.map(function (e) { return [e.op, e.data]; }));"
            "out.push(taskNames());",
        )

        # Looking at a note type is not a change: nothing is saved.
        assert asked == [["note_type", {"name": "Vocab"}]]
        assert names == [task["name"] for task in payloads["vocab"]["tasks"]]

    def test_there_is_no_save_bar(self, run_in_page, payloads):
        save, revert, bar, status = _run(
            run_in_page,
            payloads,
            "out.push(!!button('Save')); out.push(!!button('Revert'));"
            "out.push(!!q('.nm-bar')); out.push(q('.nm-status').hidden);",
        )

        assert (save, revert, bar, status) == (False, False, False, True)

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
    def test_moving_a_task_and_ticking_one_are_each_saved_at_once(
        self, run_in_page, payloads
    ):
        count, edit, said = _run(
            run_in_page,
            payloads,
            "fire(qa('.nm-task-name')[1], 'click');"
            "fire(button('▲'), 'click');"
            "const tick = qa('.nm-task')[1].children[0]; tick.checked = !tick.checked;"
            "fire(tick, 'change');"
            "out.push(saves().length); out.push(last('save').data.edit); out.push(told);",
        )

        tasks = payloads["vocab"]["tasks"]
        order = [t["id"] for t in edit["noteTypes"]["Vocab"]["tasks"]]
        assert count == 2
        assert order == [tasks[1]["id"], tasks[0]["id"], *[t["id"] for t in tasks[2:]]]
        assert (
            edit["noteTypes"]["Vocab"]["tasks"][1]["enabled"] is not tasks[0]["enabled"]
        )
        assert edit["chosen"] == ["Vocab"]
        assert said == [["saved", "Vocab — saved", ""], ["saved", "Vocab — saved", ""]]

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
            f"out.push(last('save').data.edit.noteTypes.Vocab.tasks[{strip}].options.fields);"
            "fire(rows.children[0].children[2], 'click');"
            f"out.push(last('save').data.edit.noteTypes.Vocab.tasks[{strip}].options.fields);",
        )

        assert added == {"Synonyms": "", "IPA": ""}
        assert removed == {"IPA": ""}

    def test_a_number_is_saved_once_the_typing_pauses(self, run_in_page, payloads):
        task, option = next(
            (i, o)
            for i, t in enumerate(payloads["vocab"]["tasks"])
            for o in t["options"]
            if o["control"] in ("number", "slider") and o.get("max") is not None
        )
        typing, sent = _run(
            run_in_page,
            payloads,
            f"fire(qa('.nm-task-name')[{task}], 'click');"
            "const number = q('.nm-number'); number.value = '0.5'; fire(number, 'input');"
            "out.push(saves().length); runTimers();"
            f"out.push(saves().map(function (e) {{"
            f" return e.data.edit.noteTypes.Vocab.tasks[{task}].options; }}));",
        )

        assert typing == 0
        assert len(sent) == 1 and sent[0][option["key"]] == 0.5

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
            "fire(tick, 'change');"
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
            f"out.push(last('save').data.edit.noteTypes.Vocab.tasks[{task}].options);",
        )

        assert (option["min"], option["max"]) == (0.0, 1.0)
        assert float(shown) == kept and sent[option["key"]] == kept

    def test_a_save_python_could_not_write_is_said_and_goes_again(
        self, run_in_page, payloads
    ):
        refused, again = _run(
            run_in_page,
            payloads,
            "replies.save = {error: 'db is locked'};"
            "const tick = qa('.nm-task')[0].children[0]; tick.checked = !tick.checked;"
            "fire(tick, 'change'); out.push(told.slice());"
            "replies.save = {saved: true};"
            "const other = qa('.nm-task')[1].children[0]; other.checked = !other.checked;"
            "fire(other, 'change'); out.push(told.slice(1));",
        )

        assert refused == [["refused", "db is locked"]]
        assert again == [["saved", "Vocab — saved", ""]]

    def test_an_added_note_type_is_saved_in_a_moment_with_its_tasks(
        self, run_in_page, payloads
    ):
        at_once, later = _run(
            run_in_page,
            payloads,
            "const box = q('.ntl-add-input'); box.value = 'basic';"
            "fire(box, 'keydown', {key: 'Enter'}); out.push(saves().length); runTimers();"
            "out.push(last('save').data.edit);",
        )

        assert at_once == 0
        assert later["chosen"] == ["Vocab", "Basic"] and "Basic" in later["noteTypes"]

    def test_it_never_holds_the_settings_window(self, run_in_page, payloads):
        # The guard that kept a pane with a Save bar from being left (06-embed) asks this.
        (holds,) = _run(
            run_in_page,
            payloads,
            "const tick = qa('.nm-task')[0].children[0]; tick.checked = !tick.checked;"
            "fire(tick, 'change');"
            "out.push(typeof window.omniaUnsaved === 'function' && window.omniaUnsaved());",
        )

        assert holds is False

    def test_the_window_has_what_still_waits_saved_first(self, run_in_page, payloads):
        # Before it closes or switches the language (06-embed's flushFrames).
        before, sent, then = _run(
            run_in_page,
            payloads,
            "const box = q('.ntl-add-input'); box.value = 'basic';"
            "fire(box, 'keydown', {key: 'Enter'});"
            "out.push(saves().length); let ran = false;"
            "window.omniaFlush(function () { ran = true; });"
            "out.push(saves().length); out.push(ran);",
        )

        assert (before, sent, then) == (0, 1, True)


class TestTheWindowsUndo:
    """The settings window's Undo put back what a save replaced: drawn anew, on screen."""

    @staticmethod
    def _two(payloads: dict, shown: str) -> dict:
        page = payloads["page"]
        note_types = {**page["noteTypes"], "chosen": ["Vocab", "Basic"]}
        return {**payloads, "page": {**page, "noteTypes": note_types, "shown": shown}}

    def test_it_asks_python_to_draw_it_anew_on_the_note_type_on_screen(
        self, run_in_page, payloads
    ):
        (asked,) = _run(
            run_in_page,
            self._two(payloads, "Basic"),
            "window.omniaRestored(); out.push(last('revert').data);",
        )

        assert asked == {"note_type": "Basic"}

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
