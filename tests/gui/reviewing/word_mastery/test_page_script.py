"""Memory Stages' page script, run in node on the shared fake DOM over a real payload.

The page draws the note types, one note type's editor and the thresholds from what Python
sends; it reports what the learner did (roles, clicked overlay switches, formats, pickers,
thresholds), saving its whole edit as it changes, and has the settings window around it
(``window.omniaHost``, stood in for here) say how each save went.
"""

from __future__ import annotations

import json
import types

import pytest

from omnia.gui.reviewing.word_mastery import page as page_module
from omnia.gui.reviewing.word_mastery.form import MemoryStagesForm
from omnia.gui.shell.kit.assets import (
    auto_save,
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
const replies = {note_type: %(vocab)s, checks: ["Checked again."],
  save: {saved: true, warning: ""}, help: {html: "<h2>Help</h2>"}};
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
function ops() { return sent.map(function (e) { return e.op; }); }
function last(op) { return sent.filter(function (e) { return e.op === op; }).pop(); }
function saves() { return sent.filter(function (e) { return e.op === "save"; }); }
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
            + auto_save()
            + "\n"
            + read_asset(page_module.__file__, "web", "page.js")
        )
    )
    return run_in_page(harness, script, *steps)


class TestWhatItDraws:
    def test_the_chosen_note_types_and_the_first_ones_editor(
        self, run_in_page, payloads
    ):
        names, asked, roles = _run(
            run_in_page,
            payloads,
            "out.push(qa('.ntl-item-name').map(function (n) { return n.textContent; }));"
            "out.push(sent.map(function (e) { return [e.op, e.data]; }));"
            "out.push(roleSelects().map(function (s) { return s.value; }));",
        )

        assert names == ["Vocab"]
        # Looking at a note type is not a change: nothing is saved.
        assert asked == [["note_type", {"name": "Vocab"}]]
        assert roles == ["truth", "relation", "unused"]

    def test_there_is_no_save_bar(self, run_in_page, payloads):
        save, revert, bar, status = _run(
            run_in_page,
            payloads,
            "out.push(!!button('Save')); out.push(!!button('Revert'));"
            "out.push(!!q('.ms-bar')); out.push(q('.ms-status').hidden);",
        )

        assert (save, revert, bar, status) == (False, False, False, True)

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

    def test_a_change_asks_for_the_check_again(self, run_in_page, payloads):
        state, checks = _run(
            run_in_page,
            payloads,
            "const role = roleSelects()[2]; role.value = 'core'; fire(role, 'change'); tick();"
            "out.push(last('checks').data.state.roles);"
            "out.push(qa('.ms-checks')[0].children.map(function (li) { return li.textContent; }));",
        )

        assert state == {"Typing": "truth", "Synonyms": "relation", "Recall": "core"}
        assert checks == ["Checked again."]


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

    def test_a_removed_note_type_leaves_the_list_and_is_saved_at_once(
        self, run_in_page, payloads
    ):
        names, edit, said = _run(
            run_in_page,
            payloads,
            "fire(q('.ntl-item-remove'), 'click');"
            "out.push(qa('.ntl-item-name').length);"
            "out.push(last('save').data.edit.chosen); out.push(told.pop());",
        )

        assert names == 0 and edit == []
        assert said == ["saved", "Vocab — saved", ""]


class TestSaving:
    """Each change is saved as it is made, the page's whole edit at a time."""

    def test_a_pick_is_saved_at_once_with_the_whole_setup(self, run_in_page, payloads):
        (data,) = _run(
            run_in_page,
            payloads,
            "const role = roleSelects()[2]; role.value = 'core'; fire(role, 'change');"
            "out.push(saves().map(function (e) { return e.data; }));",
        )

        first = payloads["page"]["sections"][0]["rows"][0]
        assert len(data) == 1
        edit = data[0]["edit"]
        assert edit["chosen"] == ["Vocab"]
        assert edit["thresholds"][first["key"]] == first["value"]
        assert edit["noteTypes"]["Vocab"]["roles"]["Recall"] == "core"
        # The rest of the note type's setup goes with it: its overlay, its formats.
        assert set(edit["noteTypes"]["Vocab"]) == {
            "roles",
            "overlayTemplates",
            "clicked",
            "formats",
            "overlay",
        }

    def test_the_toast_names_what_was_saved_with_no_warning(
        self, run_in_page, payloads
    ):
        (said,) = _run(
            run_in_page,
            payloads,
            "const role = roleSelects()[2]; role.value = 'core'; fire(role, 'change');"
            "out.push(told);",
        )

        assert said == [["saved", "Vocab — saved", ""]]

    def test_a_number_is_saved_once_the_typing_pauses(self, run_in_page, payloads):
        first = payloads["page"]["sections"][0]["rows"][0]
        typing, after = _run(
            run_in_page,
            payloads,
            "const number = q('.ms-number');"
            "number.value = '3'; fire(number, 'input');"
            "number.value = '30'; fire(number, 'input');"
            "out.push(saves().length); tick();"
            "out.push(saves().map(function (e) { return e.data.edit.thresholds; }));",
        )

        assert typing == 0
        assert len(after) == 1 and after[0][first["key"]] == 30

    def test_leaving_a_number_saves_it_at_once(self, run_in_page, payloads):
        (count,) = _run(
            run_in_page,
            payloads,
            "const number = q('.ms-number'); number.value = '30'; fire(number, 'input');"
            "fire(number, 'blur'); out.push(saves().length);",
        )

        assert count == 1

    def test_a_threshold_changed_back_sends_nothing(self, run_in_page, payloads):
        first = payloads["page"]["sections"][0]["rows"][0]
        (count,) = _run(
            run_in_page,
            payloads,
            "const number = q('.ms-number'); number.value = '30'; fire(number, 'input');"
            f"number.value = '{first['value']}'; fire(number, 'input'); tick();"
            "out.push(saves().length);",
        )

        assert count == 0

    def test_an_emptied_threshold_keeps_its_value_and_shows_it_again(
        self, run_in_page, payloads
    ):
        first = payloads["page"]["sections"][0]["rows"][0]
        shown, nothing, sent = _run(
            run_in_page,
            payloads,
            "const number = q('.ms-number'); number.value = ''; fire(number, 'input');"
            "fire(number, 'blur'); out.push(number.value); out.push(saves().length);"
            "number.value = '30'; fire(number, 'input'); number.value = '';"
            "fire(number, 'input'); tick();"
            "out.push(last('save').data.edit.thresholds);",
        )

        # Left empty, the box says the value it still holds, and nothing is there to save.
        assert float(shown) == first["value"] and nothing == 0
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

    def test_a_setup_that_cannot_work_is_refused_and_goes_again_with_the_next_change(
        self, run_in_page, payloads
    ):
        refused, again, roles = _run(
            run_in_page,
            payloads,
            "replies.save = {error: 'Not saved — Vocab: no main card type.'};"
            "const role = roleSelects()[0]; role.value = 'unused'; fire(role, 'change');"
            "out.push(told.slice());"
            "replies.save = {saved: true, warning: ''};"
            "const box = q('.ms-number'); box.value = '30'; fire(box, 'input'); tick();"
            "out.push(told.slice(1));"
            "out.push(last('save').data.edit.noteTypes.Vocab.roles.Typing);",
        )

        # Not kept: the window's callout says why, and the change stays on screen …
        assert refused == [["refused", "Not saved — Vocab: no main card type."]]
        # … and goes again, with the next change, as one edit.
        assert again == [["saved", "Saved", ""]]
        assert roles == "unused"

    def test_a_setup_changed_back_after_a_refusal_clears_the_callout(
        self, run_in_page, payloads
    ):
        (said,) = _run(
            run_in_page,
            payloads,
            "replies.save = {error: 'Not saved — no main card type.'};"
            "const role = roleSelects()[0]; role.value = 'unused'; fire(role, 'change');"
            "role.value = 'truth'; fire(role, 'change'); out.push(told);",
        )

        # Taken back, the refused change is over: nothing is sent, and the callout goes.
        assert said == [["refused", "Not saved — no main card type."], ["refused", ""]]

    def test_a_saved_setup_changed_back_is_saved_again(self, run_in_page, payloads):
        (roles,) = _run(
            run_in_page,
            payloads,
            "const role = roleSelects()[2]; role.value = 'core'; fire(role, 'change');"
            "role.value = 'unused'; fire(role, 'change');"
            "out.push(saves().map(function (e) {"
            " return e.data.edit.noteTypes.Vocab.roles.Recall; }));",
        )

        # Back as it opened, it is no longer as stored: it must say so.
        assert roles == ["core", "unused"]

    def test_a_setup_that_only_looks_wrong_is_saved_and_the_warning_said(
        self, run_in_page, payloads
    ):
        (said,) = _run(
            run_in_page,
            payloads,
            "replies.save = {saved: true, warning: 'Saved, but it looks wrong — Vocab: x'};"
            "const role = roleSelects()[2]; role.value = 'core'; fire(role, 'change');"
            "out.push(told);",
        )

        assert said == [
            ["saved", "Vocab — saved", "Saved, but it looks wrong — Vocab: x"]
        ]

    def test_in_a_window_of_its_own_it_says_how_a_save_went_itself(
        self, run_in_page, payloads
    ):
        saved, refused = _run(
            run_in_page,
            payloads,
            "delete window.omniaHost;"
            "const role = roleSelects()[2]; role.value = 'core'; fire(role, 'change');"
            "out.push([q('.ms-status').hidden, q('.ms-status').textContent]);"
            "replies.save = {error: 'Not saved — x.'};"
            "role.value = 'truth'; fire(role, 'change');"
            "out.push([q('.ms-status').hidden, q('.ms-status').textContent]);",
        )

        assert saved == [False, "Vocab — saved"]
        assert refused == [False, "Not saved — x."]

    def test_it_never_holds_the_settings_window(self, run_in_page, payloads):
        # The guard that kept a pane with a Save bar from being left (06-embed) asks this.
        before, waiting, after = _run(
            run_in_page,
            payloads,
            "const holds = function () {"
            " return typeof window.omniaUnsaved === 'function' && window.omniaUnsaved(); };"
            "out.push(holds());"
            "const box = q('.ms-number'); box.value = '30'; fire(box, 'input');"
            "out.push(holds()); tick(); out.push(holds());",
        )

        assert (before, waiting, after) == (False, False, False)

    def test_the_window_has_what_still_waits_saved_first(self, run_in_page, payloads):
        # Before it closes or switches the language (06-embed's flushFrames).
        before, sent, then = _run(
            run_in_page,
            payloads,
            "const box = q('.ms-number'); box.value = '30'; fire(box, 'input');"
            "out.push(saves().length); let ran = false;"
            "window.omniaFlush(function () { ran = true; });"
            "out.push(saves().length); out.push(ran);",
        )

        assert (before, sent, then) == (0, 1, True)

    def test_ctrl_s_saves_what_still_waits(self, run_in_page, payloads):
        (count,) = _run(
            run_in_page,
            payloads,
            "const box = q('.ms-number'); box.value = '30'; fire(box, 'input');"
            "fire(document.body, 'keydown', {key: 's', ctrlKey: true});"
            "out.push(saves().length);",
        )

        assert count == 1


class TestTheWindowsUndo:
    """The settings window's Undo put back what a save replaced: drawn anew, on screen."""

    @staticmethod
    def _two(payloads: dict, shown: str) -> dict:
        page = payloads["page"]
        note_types = {**page["noteTypes"], "chosen": ["Vocab", "Verbs"]}
        return {**payloads, "page": {**page, "noteTypes": note_types, "shown": shown}}

    def test_it_asks_python_to_draw_it_anew_on_the_note_type_on_screen(
        self, run_in_page, payloads
    ):
        (asked,) = _run(
            run_in_page,
            self._two(payloads, "Verbs"),
            "window.omniaRestored(); out.push(last('revert').data);",
        )

        assert asked == {"note_type": "Verbs"}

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

    def test_a_term_in_a_text_opens_the_shared_glossary(self, run_in_page, payloads):
        asked, helped = _run(
            run_in_page,
            payloads,
            "const link = make(q('.ms-roles-aside'), 'a',"
            " {class: 'omnia-guide-link', 'data-href': '../glossary/README.md#core-card'});"
            "fire(link, 'click'); out.push(last('guide-link').data); out.push(!!last('help'));",
        )

        assert asked == {"href": "../glossary/README.md#core-card"}
        # No term page of its own: the panel is not asked for one.
        assert helped is False

    def test_the_terms_button_opens_memory_stages_tab_of_the_glossary(
        self, run_in_page, payloads
    ):
        (asked,) = _run(
            run_in_page,
            payloads,
            "fire(button('Terms'), 'click'); out.push(last('guide-link').data);",
        )

        assert asked == {"href": "../glossary/README.md#omnia--memory-stages"}

    def test_the_formats_row_opens_its_glossary_entry(self, run_in_page, payloads):
        (asked,) = _run(
            run_in_page,
            payloads,
            "fire(qa('.ms-link').filter(function (link) {"
            " return link.textContent.indexOf('Formats') === 0; })[0], 'click');"
            "out.push(last('guide-link').data);",
        )

        assert asked == {"href": "../glossary/README.md#formats-these-cards-can-show"}

    def test_its_explanation_panel_has_no_glossary_of_its_own(
        self, run_in_page, payloads
    ):
        (words,) = _run(
            run_in_page,
            payloads,
            "out.push(qa('.ms-help-bar button').map(function (b) { return b.textContent; }));",
        )

        assert "Terms" not in words and "Glossary" not in words
