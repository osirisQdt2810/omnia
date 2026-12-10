"""Memory Stages' page script, run in node on the shared fake DOM over a real payload.

The page draws the note types, one note type's block (its thresholds and a row per card
template) and the settings every note type shares from what Python sends; it reports what the
learner did, saving its whole edit as it changes, and has the settings window around it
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
    "templates": {
        "Typing": {"answer_field": "Front"},
        "Synonyms": {"unlocks_after": "Typing"},
    },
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
    def sample_notes(_name):
        return [
            {"Front": w, "Back": f"meaning of {w}"}
            for w in ("resilient", "curious", "fragile")
        ]

    @staticmethod
    def swap_choices(_name):
        return {
            "Typing": {"front": {"Back": ["Front", "Example"]}, "back": {}},
            "Synonyms": {"front": {}, "back": {}},
            "Recall": {"front": {}, "back": {"Audio": ["Audio 2"]}},
        }

    @staticmethod
    def check(_name, _setup):
        return [SetupWarning.of("overlay_cloze")]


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
const replies = {note_type: %(vocab)s, checks: [{text: "Checked again.", blocks: true}],
  preview: {asks: true, answer: "resilient", type: null, cue: {panel: "hint", cue: "r _ _ t"},
    choice: {panel: "choice", options: ["reside", "resilient"], correct: 1},
    fronts: [{tab: "type", target: "", filled: true, html: "<html>as written</html>"},
      {tab: "swap:0", target: "Example", filled: true, html: "<html>from Example</html>"}]},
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
function rows() { return qa(".ms-template"); }
function names() { return qa(".ms-template-name").map(function (n) { return n.textContent; }); }
function badges() { return qa(".ms-badge").map(function (n) { return n.textContent; }); }
function selectIn(row, key) {
  return row.querySelectorAll(".ms-row").filter(function (r) {
    return r.children[0].getAttribute("data-href") === "setting:" + key;
  })[0].querySelectorAll("select");
}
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
    def test_the_chosen_note_types_and_the_first_ones_block(
        self, run_in_page, payloads
    ):
        listed, asked, templates, marks = _run(
            run_in_page,
            payloads,
            "out.push(qa('.ntl-item-name').map(function (n) { return n.textContent; }));"
            "out.push(sent.map(function (e) { return [e.op, e.data]; }));"
            "out.push(names()); out.push(badges());",
        )

        assert listed == ["Vocab"]
        # Looking at a note type is not a change: nothing is saved, and no preview is asked
        # for until its button is pressed.
        assert [op for op, _data in asked] == ["note_type"]
        assert templates == ["Typing", "Synonyms", "Recall"]
        assert marks == [
            "● always open",
            "🔒 opens when Typing is secure",
            "● always open",
        ]

    def test_every_threshold_and_global_setting_has_its_row(
        self, run_in_page, payloads
    ):
        (keys,) = _run(
            run_in_page,
            payloads,
            "out.push(qa('.ms-link').map(function (l) {"
            " return l.getAttribute('data-href'); }));",
        )

        for row in payloads["vocab"]["thresholds"] + payloads["page"]["global"]:
            assert f"setting:{row['key']}" in keys

    def test_an_asking_template_shows_its_answer_rows_and_a_self_asking_one_its_audio(
        self, run_in_page, payloads
    ):
        typing, recall = _run(
            run_in_page,
            payloads,
            "function keys(row) { return row.querySelectorAll('.ms-link').map("
            " function (l) { return l.getAttribute('data-href'); }); }"
            "out.push(keys(rows()[0])); out.push(keys(rows()[2]));",
        )

        for swaps in ("front_swaps", "back_audio_swaps", "swap_share"):
            assert f"setting:{swaps}" in typing and f"setting:{swaps}" in recall
        assert "setting:cue_style" in typing and "setting:cue_style" not in recall

    def test_each_threshold_kind_is_one_line(self, run_in_page, payloads):
        lines, unlocking = _run(
            run_in_page,
            payloads,
            "const shared = q('.ms-section').querySelectorAll('.ms-row')"
            ".filter(function (r) { return !r.parentNode.classList.contains('ms-penalties'); });"
            "out.push(shared.map(function (r) {"
            " return r.querySelectorAll('.ms-number').length; }));"
            "out.push(q('.ms-group').querySelectorAll('.ms-link').map(function (l) {"
            " return l.getAttribute('data-href'); }));",
        )

        assert lines == [1, 2]  # Choice; Type with S and R side by side
        assert unlocking == [
            "setting:unlock_stability_days",
            "setting:unlock_retrievability",
            "setting:daily_unlock_cap",
            "setting:hold_below",
            "setting:release_to_front",
        ]

    def test_the_check_line_marks_a_warning_amber(self, run_in_page, payloads):
        (classes,) = _run(
            run_in_page,
            payloads,
            "out.push(qa('li').map(function (li) { return li.className; })"
            ".filter(function (c) { return c.indexOf('ms-') === 0; }));",
        )

        assert classes == ["ms-warn"]


class TestSaving:
    def test_a_pick_is_saved_at_once_with_the_whole_block(self, run_in_page, payloads):
        (data,) = _run(
            run_in_page,
            payloads,
            "const style = selectIn(rows()[0], 'cue_style')[0];"
            "style.value = 'scramble'; fire(style, 'change');"
            "out.push(saves().map(function (e) { return e.data; }));",
        )

        assert len(data) == 1
        edit = data[0]["edit"]
        assert edit["chosen"] == ["Vocab"]
        block = edit["noteTypes"]["Vocab"]
        assert set(block) == {"thresholds", "penalties", "templates"}
        assert block["templates"]["Typing"]["cue_style"] == "scramble"
        assert set(edit["global"]) == {
            "hold_below",
            "release_to_front",
            "choice_spoken_penalty",
        }

    def test_an_opens_after_change_redraws_the_badge_and_asks_for_the_check(
        self, run_in_page, payloads
    ):
        marks, checks = _run(
            run_in_page,
            payloads,
            "const after = selectIn(rows()[2], 'unlocks_after')[0];"
            "after.value = 'Synonyms'; fire(after, 'change'); tick();"
            "out.push(badges()); out.push(last('checks').data.state.templates.Recall);",
        )

        assert marks[2] == "🔒 opens when Synonyms is secure"
        assert checks["unlocks_after"] == "Synonyms"

    def test_choosing_an_answer_field_shows_the_answer_rows(
        self, run_in_page, payloads
    ):
        (keys,) = _run(
            run_in_page,
            payloads,
            "const answer = selectIn(rows()[2], 'answer_field')[0];"
            "answer.value = 'Back'; fire(answer, 'change');"
            "out.push(rows()[2].querySelectorAll('.ms-link').map("
            " function (l) { return l.getAttribute('data-href'); }));",
        )

        assert "setting:cue_style" in keys and "setting:front_swaps" in keys

    def test_the_toast_names_what_was_saved(self, run_in_page, payloads):
        (said,) = _run(
            run_in_page,
            payloads,
            "const style = selectIn(rows()[0], 'cue_style')[0];"
            "style.value = 'scramble'; fire(style, 'change'); out.push(told);",
        )

        assert said == [["saved", "Vocab — saved", ""]]


class TestTheSwapLists:
    def test_a_pair_is_added_picked_and_saved(self, run_in_page, payloads):
        froms, tos, saved = _run(
            run_in_page,
            payloads,
            "const list = rows()[0].querySelectorAll('.ms-pairs')[0];"
            "fire(list.querySelectorAll('.ms-add')[0], 'click');"
            "const pickers = () => list.querySelectorAll('select');"
            "out.push(pickers()[0].children.map(function (o) { return o.value; }));"
            "pickers()[0].value = 'Back'; fire(pickers()[0], 'change');"
            "out.push(pickers()[1].children.map(function (o) { return o.value; }));"
            "pickers()[1].value = 'Example'; fire(pickers()[1], 'change');"
            "out.push(saves().pop().data.edit.noteTypes.Vocab.templates.Typing.front_swaps);",
        )

        assert froms == ["", "Back"]
        # The answer field (Front) is never offered.
        assert tos == ["", "Example"]
        assert saved == [{"from": "Back", "to": "Example"}]

    def test_a_pair_is_removed(self, run_in_page, payloads):
        (saved,) = _run(
            run_in_page,
            payloads,
            "const list = rows()[2].querySelectorAll('.ms-pairs')[1];"
            "fire(list.querySelectorAll('.ms-add')[0], 'click');"
            "fire(list.querySelectorAll('.ms-remove')[0], 'click');"
            "out.push(list.querySelectorAll('.ms-pair').length);",
        )

        assert saved == 0

    def test_a_side_with_nothing_to_offer_cannot_add(self, run_in_page, payloads):
        (disabled,) = _run(
            run_in_page,
            payloads,
            "out.push(rows()[1].querySelectorAll('.ms-add').map(function (b) {"
            " return !!b.disabled; }));",
        )

        assert disabled == [True, True]


class TestTheWindowsUndo:
    def test_it_asks_python_to_draw_it_anew_on_the_note_type_on_screen(
        self, run_in_page, payloads
    ):
        (asked,) = _run(
            run_in_page,
            payloads,
            "window.omniaRestored(); out.push(last('revert').data);",
        )

        assert asked == {"note_type": "Vocab"}


class TestTheExplanations:
    def test_a_note_types_threshold_sends_the_value_its_block_shows(
        self, run_in_page, payloads
    ):
        # The block's numbers are the note type's own: the help's "Now" line must say them.
        (asked,) = _run(
            run_in_page,
            payloads,
            "const box = q('.ms-editor').querySelectorAll('.ms-number')[0];"
            "box.value = '30'; fire(box, 'input');"
            "fire(q('.ms-editor').querySelectorAll('.ms-link')[0], 'click');"
            "out.push(last('help').data);",
        )

        assert asked == {"kind": "setting", "target": "choice_below", "shown": 30}

    def test_a_settings_name_opens_its_page(self, run_in_page, payloads):
        asked, shown, shared = _run(
            run_in_page,
            payloads,
            "fire(q('.ms-global').querySelectorAll('.ms-link')[0], 'click');"
            "out.push(last('help').data); out.push(!q('.ms-help').hidden);"
            "fire(q('.ms-shared-rows').querySelectorAll('.ms-link')[0], 'click');"
            "out.push(last('help').data);",
        )

        assert asked == {
            "kind": "setting",
            "target": "choice_spoken_penalty",
            "shown": 0,
        }
        assert shown is True
        assert shared == {"kind": "setting", "target": "hold_below", "shown": 80}

    def test_the_terms_button_opens_memory_stages_terms_page(
        self, run_in_page, payloads
    ):
        (asked,) = _run(
            run_in_page,
            payloads,
            "fire(button('Terms'), 'click'); out.push(last('guide-link').data);",
        )

        assert asked == {"href": "terms.md"}


class TestTheHeadersNoteTypesButton:
    def test_it_brings_the_note_type_list_into_view_and_focuses_its_search(
        self, run_in_page, payloads
    ):
        (focused,) = _run(
            run_in_page,
            payloads,
            "let seen = null; const input = q('.ms-list-card').querySelector('input');"
            "input.focus = function () { seen = 'search'; };"
            "q('.ms-list-card').scrollIntoView = function () {};"
            "window.omniaOpenNoteTypes(); out.push(seen);",
        )

        assert focused == "search"


# The answer field's line of a template's row: its links, its pickers and its buttons.
_ANSWER_LINE = (
    "function answerLine(row) { return row.querySelectorAll('.ms-row').filter(function (r) {"
    " return r.children[0].getAttribute('data-href') === 'setting:answer_field'; })[0]; }"
    "function describe(row) { const l = answerLine(row); return ["
    " l.querySelectorAll('.ms-link').map(function (a) { return a.getAttribute('data-href'); }),"
    " l.querySelectorAll('select').length,"
    " l.querySelectorAll('button').filter(function (b) { return !b.classList.contains('ms-link'); })"
    "  .map(function (b) { return b.textContent; })]; }"
)


class TestTheAnswerLine:
    def test_answer_field_answer_by_and_preview_share_one_line(
        self, run_in_page, payloads
    ):
        typing, recall = _run(
            run_in_page,
            payloads,
            _ANSWER_LINE
            + "out.push(describe(rows()[0])); out.push(describe(rows()[2]));",
        )

        assert typing == [
            ["setting:answer_field", "setting:answer_mode"],
            2,
            ["Preview"],
        ]
        # No answer field: no Answer by, and nothing to preview.
        assert recall == [["setting:answer_field"], 1, []]


# Preview's button on the first template's row, the view under it, and its tabs' words.
_PREVIEW = (
    "function preview() { return rows()[0].querySelectorAll('.ms-preview-open')[0]; }"
    "function strip() { return rows()[0].querySelectorAll('.ms-preview')[0]; }"
    "function tabs() { return strip().querySelectorAll('.ms-tab'); }"
    "function tabWords() { return tabs().map(function (b) { return b.textContent; }); }"
    "function onTab() { return tabs().filter(function (b) {"
    " return b.classList.contains('on'); })[0].textContent; }"
    "function frame() { return strip().querySelectorAll('iframe')[0]; }"
    "function view() { return strip().querySelectorAll('.ms-preview-view')[0]; }"
)


class TestThePreview:
    def test_it_is_hidden_until_preview_is_pressed(self, run_in_page, payloads):
        before, asked, after, word, selects = _run(
            run_in_page,
            payloads,
            _PREVIEW + "out.push(strip().hidden); out.push(ops().indexOf('preview'));"
            "fire(preview(), 'click');"
            "out.push(strip().hidden);"
            "out.push(strip().querySelectorAll('.ms-preview-word')[0].textContent);"
            "out.push(strip().querySelectorAll('select').length);",
        )

        assert before is True and asked == -1
        assert after is False
        # Named by its answer, never by a note id; no note picker.
        assert word == "resilient" and selects == 0

    def test_each_press_shows_another_sample_note(self, run_in_page, payloads):
        (notes,) = _run(
            run_in_page,
            payloads,
            _PREVIEW + "const draws = [0, 0, 0.99, 0.2]; let at = 0;"
            "Math.random = function () { return draws[at++]; };"
            "const seen = [];"
            "for (let i = 0; i < 4; i++) {"
            " fire(preview(), 'click'); seen.push(last('preview').data.note); }"
            "out.push(seen);",
        )

        # Three sample notes: never the one just shown.
        assert notes == [0, 1, 2, 0]

    def test_it_opens_on_choice_with_one_tab_per_front_pair(
        self, run_in_page, payloads
    ):
        words, on, shown = _run(
            run_in_page,
            payloads,
            _PREVIEW + "fire(preview(), 'click');"
            "out.push(tabWords()); out.push(onTab()); out.push(view().textContent);",
        )

        assert words == ["choice", "cue", "type", "type · asked from Example"]
        assert on == "choice"
        assert shown == "reside   ·   ✓ resilient"

    def test_the_type_tabs_show_the_rendered_front_in_a_frame_where_nothing_runs(
        self, run_in_page, payloads
    ):
        typed, sandbox, swapped, words = _run(
            run_in_page,
            payloads,
            _PREVIEW + "fire(preview(), 'click');"
            "fire(tabs()[2], 'click'); out.push(frame().getAttribute('srcdoc'));"
            "out.push(frame().getAttribute('sandbox'));"
            "fire(tabs()[3], 'click'); out.push(frame().getAttribute('srcdoc'));"
            "out.push(view().textContent);",
        )

        assert typed == "<html>as written</html>"
        assert sandbox == "allow-same-origin"
        assert swapped == "<html>from Example</html>"
        assert "typing box asks" not in words

    def test_no_front_pair_no_swap_tab(self, run_in_page, payloads):
        (words,) = _run(
            run_in_page,
            payloads,
            _PREVIEW + "replies.preview = Object.assign({}, replies.preview,"
            " {fronts: replies.preview.fronts.slice(0, 1)});"
            "fire(preview(), 'click'); out.push(tabWords());",
        )

        assert words == ["choice", "cue", "type"]

    def test_the_chosen_tab_is_kept_across_presses_and_redraws(
        self, run_in_page, payloads
    ):
        again, redrawn = _run(
            run_in_page,
            payloads,
            _ANSWER_LINE
            + _PREVIEW
            + "fire(preview(), 'click'); fire(tabs()[3], 'click');"
            "fire(preview(), 'click'); out.push(onTab());"
            "const field = answerLine(rows()[0]).querySelectorAll('select')[0];"
            "field.value = 'Back'; fire(field, 'change'); out.push(onTab());",
        )

        assert again == "type · asked from Example"
        assert redrawn == "type · asked from Example"


class TestFindingsUnderTheirPair:
    def test_a_pairs_finding_is_under_it_and_the_rest_at_the_top(
        self, run_in_page, payloads
    ):
        under, kind, top = _run(
            run_in_page,
            payloads,
            "const list = rows()[0].querySelectorAll('.ms-pairs')[0];"
            "fire(list.querySelectorAll('.ms-add')[0], 'click');"
            "const pickers = () => list.querySelectorAll('select');"
            "pickers()[0].value = 'Back'; fire(pickers()[0], 'change');"
            "pickers()[1].value = 'Example'; fire(pickers()[1], 'change');"
            "replies.checks = [{text: 'Typing: Example is empty.', blocks: true,"
            " pair: {template: 'Typing', side: 'front_swaps', from: 'Back', to: 'Example'}},"
            " {text: 'A cloze note type.', blocks: false, pair: null}];"
            "tick();"
            "const found = list.querySelectorAll('.ms-pair-checks')[0].querySelectorAll('li');"
            "out.push(found.map(function (li) { return li.textContent; }));"
            "out.push(found.map(function (li) { return li.className; }));"
            "out.push(q('.ms-editor-head').querySelectorAll('li').map("
            " function (li) { return li.textContent; }));",
        )

        assert under == ["Typing: Example is empty."]
        assert kind == ["ms-block"]
        assert top == ["A cloze note type."]
