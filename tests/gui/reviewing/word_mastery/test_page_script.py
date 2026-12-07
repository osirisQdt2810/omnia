"""Memory Stages' page script, run in node on the shared fake DOM over a real payload.

The page draws the note types, one note type's editor, the thresholds and the Save bar from
what Python sends; it reports what the learner did (roles, clicked overlay switches, formats,
pickers, thresholds) and asks before saving when Python says a setup looks wrong.
"""

from __future__ import annotations

import json
import types

import pytest

from omnia.gui.reviewing.word_mastery import page as page_module
from omnia.gui.reviewing.word_mastery.form import MemoryStagesForm
from omnia.gui.shell.kit.assets import (
    note_type_list,
    read_asset,
    with_i18n,
    with_sender,
)
from omnia.plugins.reviewing.word_mastery.stages.setup_checks import SetupWarning

_ENTRY = {
    "enabled": True,
    "core_templates": ["Typing"],
    "relation_templates": ["Synonyms"],
    "truth_templates": ["Typing"],
    "overlay_templates": {"Synonyms": False},
}


class _Inspector:
    @staticmethod
    def note_types():
        return ["Vocab", "Verbs", "Basic"]

    @staticmethod
    def templates(_name):
        return ["Typing", "Synonyms", "Recall"]

    @staticmethod
    def typed_templates(_name):
        return ["Typing"]

    @staticmethod
    def fields(_name):
        return ["Front", "Back"]

    @staticmethod
    def check(_name, _roles, _spec):
        return [SetupWarning.of("no_main")]


@pytest.fixture(scope="module")
def payloads() -> dict:
    repo = types.SimpleNamespace(
        raw_section=lambda _name: {"note_types": {"Vocab": dict(_ENTRY)}}
    )
    form = MemoryStagesForm(repo, _Inspector())
    return {"page": form.payload("en"), "vocab": form.note_type("Vocab", "en")}


_HARNESS = """
const _create = document.createElement;
document.createElement = function (tag) {
  const node = _create(tag);
  node.style.setProperty = function (k, v) { node.style[k] = v; };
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
function tick() { timers.splice(0, timers.length).forEach(function (cb) { if (cb) { cb(); } }); }
make(document.body, "div", {id: "ms-page"});
window.__MS = %(page)s;
const replies = {note_type: %(vocab)s, checks: ["Checked again."], save: {saved: true},
  help: {html: "<h2>Help</h2>"}};
const sent = [];
pycmd = function (msg, cb) {
  const env = JSON.parse(msg.slice("omnia:".length));
  sent.push(env);
  if (cb) { cb(replies[env.op]); }
};
function ops() { return sent.map(function (e) { return e.op; }); }
function last(op) { return sent.filter(function (e) { return e.op === op; }).pop(); }
const page = document.getElementById("ms-page");
function q(selector) { return page.querySelector(selector); }
function qa(selector) { return page.querySelectorAll(selector); }
function roleSelects() { return qa(".ms-roles-row").slice(1).map(function (r) { return r.children[1]; }); }
function overlayBoxes() { return qa(".ms-roles-row").slice(1).map(function (r) { return r.children[2]; }); }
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
            + read_asset(page_module.__file__, "web", "page.js")
        )
    )
    return run_in_page(harness, script, *steps)


class TestWhatItDraws:
    def test_the_chosen_note_types_and_the_first_ones_editor(
        self, run_in_page, payloads
    ):
        names, asked, roles, disabled = _run(
            run_in_page,
            payloads,
            "out.push(qa('.ntl-item-name').map(function (n) { return n.textContent; }));"
            "out.push(sent.map(function (e) { return [e.op, e.data]; }));"
            "out.push(roleSelects().map(function (s) { return s.value; }));"
            "out.push([button('Save').disabled, button('Revert').disabled]);",
        )

        assert names == ["Vocab"]
        assert asked == [["note_type", {"name": "Vocab"}]]
        assert roles == ["truth", "relation", "unused"]
        assert disabled == [True, True]

    def test_every_threshold_has_its_row(self, run_in_page, payloads):
        (keys,) = _run(
            run_in_page,
            payloads,
            "out.push(qa('.ms-row').map(function (r) { return r.getAttribute('data-key'); }));",
        )

        expected = [
            row["key"]
            for column in payloads["page"]["columns"]
            for section_id in column
            for section in payloads["page"]["sections"]
            if section["id"] == section_id
            for row in section["rows"]
        ]
        assert keys == expected


class TestTheRoles:
    def test_a_card_type_follows_its_role_until_its_switch_is_clicked(
        self, run_in_page, payloads
    ):
        before, after, kept = _run(
            run_in_page,
            payloads,
            "out.push(overlayBoxes().map(function (b) { return b.checked; }));"
            # Recall (not used: no overlay) becomes Core: its switch follows (on).
            "const recall = roleSelects()[2]; recall.value = 'core'; fire(recall, 'change');"
            "out.push(overlayBoxes()[2].checked);"
            # Clicked, it is its own: a role change no longer moves it.
            "const box = overlayBoxes()[2]; box.checked = false; fire(box, 'change');"
            "recall.value = 'truth'; fire(recall, 'change');"
            "out.push(overlayBoxes()[2].checked);",
        )

        assert before == [True, False, False]
        assert after is True and kept is False

    def test_a_stored_switch_keeps_its_value_when_the_role_changes(
        self, run_in_page, payloads
    ):
        (synonyms,) = _run(
            run_in_page,
            payloads,
            "const role = roleSelects()[1]; role.value = 'core'; fire(role, 'change');"
            "out.push(overlayBoxes()[1].checked);",
        )

        assert synonyms is False

    def test_a_change_asks_for_the_check_again_and_offers_save(
        self, run_in_page, payloads
    ):
        state, checks, enabled = _run(
            run_in_page,
            payloads,
            "const role = roleSelects()[2]; role.value = 'core'; fire(role, 'change'); tick();"
            "out.push(last('checks').data.state.roles);"
            "out.push(qa('.ms-checks')[0].children.map(function (li) { return li.textContent; }));"
            "out.push(!button('Save').disabled);",
        )

        assert state == {"Typing": "truth", "Synonyms": "relation", "Recall": "core"}
        assert checks == ["Checked again."]
        assert enabled is True


class TestTheList:
    def test_a_note_type_is_added_by_its_name(self, run_in_page, payloads):
        names, asked = _run(
            run_in_page,
            payloads,
            "const box = q('.ntl-add-input'); box.value = 'verb';"
            "fire(box, 'keydown', {key: 'Enter'});"
            "out.push(qa('.ntl-item-name').map(function (n) { return n.textContent; }));"
            "out.push(last('note_type').data);",
        )

        assert names == ["Vocab", "Verbs"]
        assert asked == {"name": "Verbs"}

    def test_a_removed_note_type_leaves_the_list_and_save_says_so(
        self, run_in_page, payloads
    ):
        names, edit = _run(
            run_in_page,
            payloads,
            "fire(q('.ntl-item-remove'), 'click');"
            "out.push(qa('.ntl-item-name').length);"
            "fire(button('Save'), 'click'); out.push(last('save').data.edit.chosen);",
        )

        assert names == 0 and edit == []


class TestSaving:
    def test_save_sends_what_the_learner_did(self, run_in_page, payloads):
        (edit,) = _run(
            run_in_page,
            payloads,
            "const number = q('.ms-number'); number.value = '30'; fire(number, 'input');"
            "fire(button('Save'), 'click'); out.push(last('save').data);",
        )

        first = payloads["page"]["sections"][0]["rows"][0]["key"]
        assert edit["force"] is False
        assert edit["edit"]["chosen"] == ["Vocab"]
        assert edit["edit"]["thresholds"][first] == 30
        assert set(edit["edit"]["noteTypes"]) == {"Vocab"}

    def test_an_emptied_threshold_keeps_its_value_and_shows_it_again(
        self, run_in_page, payloads
    ):
        first = payloads["page"]["sections"][0]["rows"][0]
        shown, dirty, sent = _run(
            run_in_page,
            payloads,
            "const number = q('.ms-number'); number.value = ''; fire(number, 'input');"
            "fire(number, 'blur'); out.push(number.value);"
            "out.push(button('Save').disabled === false);"
            "number.value = '30'; fire(number, 'input'); number.value = '';"
            "fire(number, 'input'); fire(button('Save'), 'click');"
            "out.push(last('save').data.edit.thresholds);",
        )

        # Left empty, the box says the value it still holds, and nothing is there to save.
        assert float(shown) == first["value"] and dirty is False
        # Emptied after a number was typed, it holds that number.
        assert sent[first["key"]] == 30

    def test_a_threshold_out_of_range_shows_the_end_it_was_kept_to(
        self, run_in_page, payloads
    ):
        first = payloads["page"]["sections"][0]["rows"][0]
        (shown,) = _run(
            run_in_page,
            payloads,
            f"const number = q('.ms-number'); number.value = '{first['max'] + 1000}';"
            "fire(number, 'input'); fire(number, 'blur'); out.push(number.value);",
        )

        assert float(shown) == first["max"]

    def test_a_setup_that_looks_wrong_is_asked_about_before_it_is_saved(
        self, run_in_page, payloads
    ):
        shown, lines, forced = _run(
            run_in_page,
            payloads,
            "replies.save = {confirm: {title: 'Check', intro: 'Some look wrong:',"
            " lines: ['Vocab: x'], othersTitle: '', others: [], saveAnyway: 'Save anyway',"
            " goBack: 'Go back'}};"
            "const role = roleSelects()[0]; role.value = 'core'; fire(role, 'change');"
            "fire(button('Save'), 'click');"
            "out.push(!q('.ms-confirm').hidden);"
            "out.push(q('.ms-confirm').querySelectorAll('li').map(function (li) {"
            " return li.textContent; }));"
            "replies.save = {saved: true}; fire(button('Save anyway'), 'click');"
            "out.push(last('save').data.force);",
        )

        assert shown is True and lines == ["Vocab: x"] and forced is True

    def test_the_page_a_save_drew_says_it_was_saved(self, run_in_page, payloads):
        saved = {**payloads, "page": {**payloads["page"], "saved": True}}

        drawn, fresh = _run(
            run_in_page,
            saved,
            "out.push(q('.ms-status').textContent);",
        ) + _run(run_in_page, payloads, "out.push(q('.ms-status').textContent);")

        assert (drawn, fresh) == ("Saved", "")

    def test_revert_asks_python_to_draw_it_anew(self, run_in_page, payloads):
        (asked,) = _run(
            run_in_page,
            payloads,
            "const role = roleSelects()[0]; role.value = 'core'; fire(role, 'change');"
            "fire(button('Revert'), 'click'); out.push(ops().pop());",
        )

        assert asked == "revert"

    def test_opened_again_after_a_save_it_no_longer_says_saved(
        self, run_in_page, payloads
    ):
        saved = {**payloads, "page": {**payloads["page"], "saved": True}}

        (status,) = _run(
            run_in_page,
            saved,
            "window.__msShownAgain(); out.push(q('.ms-status').textContent);",
        )

        assert status == ""

    def test_opened_again_with_unsaved_changes_it_still_says_so(
        self, run_in_page, payloads
    ):
        (status,) = _run(
            run_in_page,
            payloads,
            "const role = roleSelects()[0]; role.value = 'core'; fire(role, 'change');"
            "window.__msShownAgain(); out.push(q('.ms-status').textContent);",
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
            "const role = roleSelects()[0]; role.value = 'core'; fire(role, 'change');"
            "out.push(window.omniaUnsaved());",
        )

        assert (clean, edited) == (False, True)


class TestTheNoteTypeOnScreen:
    """Save and Revert draw the page anew: on the note type that was on screen."""

    @staticmethod
    def _two(payloads: dict, shown: str) -> dict:
        page = payloads["page"]
        note_types = {**page["noteTypes"], "chosen": ["Vocab", "Verbs"]}
        return {**payloads, "page": {**page, "noteTypes": note_types, "shown": shown}}

    def test_save_and_revert_name_it(self, run_in_page, payloads):
        saved, reverted = _run(
            run_in_page,
            self._two(payloads, "Verbs"),
            "const role = roleSelects()[0]; role.value = 'core'; fire(role, 'change');"
            "fire(button('Save'), 'click'); out.push(last('save').data.note_type);"
            "fire(button('Revert'), 'click'); out.push(last('revert').data.note_type);",
        )

        assert (saved, reverted) == ("Verbs", "Verbs")

    def test_the_page_drawn_anew_opens_on_it(self, run_in_page, payloads):
        (asked,) = _run(
            run_in_page,
            self._two(payloads, "Verbs"),
            "out.push(last('note_type').data.name);",
        )

        assert asked == "Verbs"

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


class TestTheExplanations:
    def test_a_settings_name_opens_its_page_with_its_value_now(
        self, run_in_page, payloads
    ):
        asked, shown = _run(
            run_in_page,
            payloads,
            "const number = q('.ms-number'); number.value = '25'; fire(number, 'input');"
            "fire(number.parentNode.parentNode.children[0], 'click');"
            "out.push(last('help').data); out.push(!q('.ms-help').hidden);",
        )

        first = payloads["page"]["sections"][0]["rows"][0]["key"]
        assert asked == {"kind": "setting", "target": first, "shown": 25}
        assert shown is True

    def test_a_term_in_a_text_opens_its_glossary_entry(self, run_in_page, payloads):
        (asked,) = _run(
            run_in_page,
            payloads,
            "const link = make(q('.ms-roles-aside'), 'a',"
            " {class: 'omnia-guide-link', 'data-href': 'term:core_card'});"
            "fire(link, 'click'); out.push(last('help').data);",
        )

        assert asked == {"kind": "term", "target": "core_card", "shown": None}
