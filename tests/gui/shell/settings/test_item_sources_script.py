"""The fields-whose-items-count control (settings/web/04-item-sources.js), run in node.

The shipped control, with the simple controls it draws its field picker with (03-controls.js)
and the shared rule editor (gui/shell/kit/web/item-rule.js), on the fake DOM: a card per field
that folds to "Back · 2 items", added and removed; the note-type payloads it sends; what it
reads back (unknown keys kept); and, with no scope, the line a scoped-only setting shows.
"""

from __future__ import annotations

import json
import re

from omnia.gui.shell.kit.assets import item_rule, read_asset
from omnia.gui.shell.settings import document as settings_html

_SCOPE = {"id": "voice_answer", "noteType": "1700", "card": "Recall"}

_FIELD = {
    "key": "done_items",
    "label": "Move on with",
    "control": "item_sources",
    "value": [
        {
            "field": "Back",
            "items": {"mode": "regex", "pattern": "[^;]+"},
            "answer_part": {"mode": "auto"},
            "weight": 2,
        },
        {"field": "Gone", "note": "kept"},
    ],
    "options": ["Front", "Back", "Synonyms"],
    "scope": _SCOPE,
    "skeletons": {"items": "class MyItems: pass", "answer_part": "class MyPart: pass"},
    "ruleSources": [
        {
            "items": {"source": "", "missing": False},
            "answer_part": {"source": "", "missing": False},
        },
        {
            "items": {"source": "", "missing": False},
            "answer_part": {"source": "", "missing": False},
        },
    ],
}

_PAGE = """
document.createTextNode = function (text) {
  const node = document.createElement("#text");
  node.textContent = text;
  return node;
};
Node.prototype.focus = function () {};
const timers = [];
window.setTimeout = function (cb) { timers.push(cb); return timers.length; };
window.clearTimeout = function (id) { if (id) { timers[id - 1] = null; } };
function tick() { timers.splice(0, timers.length).forEach(function (cb) { if (cb) { cb(); } }); }
const sent = [];
const toasts = [];
const replies = {
  "item-preview": {sources: [
    {field: "Back", count: 7, items: ["brave", "bold", "daring", "fearless", "plucky", "gutsy", "game"]},
    {field: "Gone", count: 0, items: []}]},
  "item-rule": {ok: true, problems: [], rule: null,
    samples: [{input: "a; b", output: ["a", "b"]}]},
};
let changes = 0;
document.body.addEventListener("change", function () { changes += 1; });
"""

_HELPERS = """
function cards() { return host.querySelectorAll(".omnia-isrc-item"); }
function heads() {
  return cards().map(function (c) { return c.querySelector(".omnia-isrc-toggle").textContent; });
}
function bodyOf(card) { return card.querySelector(".omnia-isrc-body"); }
function open(card) { const b = bodyOf(card); return !!b && !b.hidden; }
function previews() { return sent.filter(function (d) { return d.action === "item-preview"; }); }
"""


def _control_script(field: dict) -> str:
    """The control inside an IIFE of its own, as the settings page holds it."""
    folder = settings_html.__file__
    form = read_asset(folder, "web", "05-form.js")
    scope_note = re.search(r"  function scopeNoteControl\(.*?\n  \}", form, re.S)
    assert scope_note, "scopeNoteControl moved"
    return (
        "(function () {\n"
        "function send(op, data, cb) { data.op = op; sent.push(data);"
        " if (cb) { cb(replies[data.action] || {}); } }\n"
        "function toast(text) { toasts.push(text); }\n"
        + read_asset(folder, "web", "03-controls.js")
        + "\n"
        + scope_note.group(0)
        + "\n"
        + read_asset(folder, "web", "04-item-sources.js")
        + "\n"
        + read_asset(folder, "web", "04-template-marks.js")
        + "\n"
        + read_asset(folder, "web", "04-hide-with.js")
        + "\nwindow.built = itemSourcesControl("
        + json.dumps(field)
        + ");\n})();\n"
        "const host = document.body.appendChild(window.built.node);\n"
    )


def _run(run_in_page, *steps: str, field: dict = _FIELD) -> list:
    import omnia.gui.shell.kit.assets as assets

    return run_in_page(
        read_asset(assets.__file__, "web", "i18n.js"),
        _PAGE,
        item_rule()[1],
        _control_script(field),
        _HELPERS,
        *steps,
    )


class TestTheList:
    def test_each_field_is_a_folded_card_counted_from_the_preview(self, run_in_page):
        asked, drawn, folded = _run(
            run_in_page,
            "out.push(previews()); out.push(heads());" "out.push(cards().map(open));",
        )

        assert asked == [
            {
                "id": "voice_answer",
                "action": "item-preview",
                "noteType": "1700",
                "card": "Recall",
                "key": "done_items",
                "sources": _FIELD["value"],
                "op": "note-type",
            }
        ]
        assert drawn == ["Back · 7 items›", "Gone · 0 items›"]
        assert folded == [False, False]

    def test_a_card_opens_on_its_field_rules_and_example(self, run_in_page):
        (shown,) = _run(
            run_in_page,
            "const card = cards()[0];"
            "fire(card.querySelector('.omnia-isrc-toggle'), 'click');"
            "const body = bodyOf(card);"
            "out.push({open: open(card),"
            " field: body.querySelector('.omnia-drop-value').textContent,"
            " rules: body.querySelectorAll('.omnia-ir').length,"
            " labels: body.querySelectorAll('.omnia-isrc-label').map(function (l) {"
            "  return l.textContent; }),"
            " example: body.querySelector('.omnia-isrc-example').textContent,"
            " expanded: card.querySelector('.omnia-isrc-toggle')"
            ".getAttribute('aria-expanded')});",
        )

        assert shown == {
            "open": True,
            "field": "Back",
            "rules": 2,
            # The last one is hidden until "Hide" is ticked (test_hide_with_script).
            "labels": ["Field", "Items", "Answer part", "Hide with it"],
            "example": "e.g. brave · bold · daring · fearless · plucky · …",
            "expanded": "true",
        }

    def test_a_field_the_note_type_lacks_is_kept_and_marked(self, run_in_page):
        (labels,) = _run(
            run_in_page,
            "const card = cards()[1];"
            "fire(card.querySelector('.omnia-isrc-toggle'), 'click');"
            "out.push(bodyOf(card).querySelector('.omnia-drop-value').textContent);",
        )

        assert labels == "Gone (not in this note type)"

    def test_add_appends_an_open_auto_field_and_tells_the_form(self, run_in_page):
        added, read, told = _run(
            run_in_page,
            "fire(host.querySelector('.omnia-isrc-add'), 'click');"
            "out.push([heads().length, open(cards()[2]), heads()[2]]);"
            "out.push(window.built.read()[2]); out.push(changes);",
        )

        assert added == [3, True, "(not set)›"]
        assert read == {
            "field": "",
            "items": {"mode": "auto"},
            "answer_part": {"mode": "auto"},
        }
        assert told == 1

    def test_remove_drops_a_card_and_asks_the_preview_again(self, run_in_page):
        read, asked = _run(
            run_in_page,
            "fire(cards()[0].querySelector('.omnia-isrc-remove'), 'click');"
            "tick(); out.push(window.built.read());"
            "out.push(previews().map(function (d) { return d.sources.length; }));",
        )

        assert read == [{"field": "Gone", "note": "kept"}]
        assert asked == [2, 1]

    def test_with_none_it_says_so(self, run_in_page):
        (said,) = _run(
            run_in_page,
            "out.push([host.querySelector('.omnia-isrc-empty').textContent,"
            " previews().length]);",
            field={**_FIELD, "value": [], "ruleSources": []},
        )

        assert said == ["No field added yet.", 0]


class TestTheEdits:
    def test_picking_a_field_keeps_unknown_keys_and_previews_again(self, run_in_page):
        read, head, told, asked = _run(
            run_in_page,
            "const card = cards()[0];"
            "fire(card.querySelector('.omnia-isrc-toggle'), 'click');"
            "fire(bodyOf(card).querySelector('.omnia-drop-btn'), 'click');"
            "const pick = document.body.querySelectorAll('.omnia-drop-item').filter("
            " function (i) { return i.textContent.indexOf('Synonyms') >= 0; })[0];"
            "fire(pick, 'click');"
            "out.push(window.built.read()[0]); out.push(heads()[0].split(' ')[0]);"
            "out.push(changes > 0); tick(); out.push(previews().length);",
        )

        assert read == {
            "field": "Synonyms",
            "items": {"mode": "regex", "pattern": "[^;]+"},
            "answer_part": {"mode": "auto"},
            "weight": 2,
        }
        assert head == "Synonyms"
        assert told is True
        assert asked == 2

    def test_a_rule_check_is_sent_on_the_scope_with_the_sources_items_rule(
        self, run_in_page
    ):
        posted, read = _run(
            run_in_page,
            "const card = cards()[0];"
            "fire(card.querySelector('.omnia-isrc-toggle'), 'click');"
            "const box = bodyOf(card).querySelector('.omnia-ir-pattern');"
            "box.value = '[^,]+'; fire(box, 'input'); tick();"
            "out.push(sent.filter(function (d) { return d.action === 'item-rule'; }));"
            "out.push(window.built.read()[0].items);",
        )

        assert posted == [
            {
                "id": "voice_answer",
                "action": "item-rule",
                "noteType": "1700",
                "card": "Recall",
                "key": "done_items",
                "field": "Back",
                "kind": "items",
                "rule": {"mode": "regex", "pattern": "[^,]+"},
                "items": {"mode": "regex", "pattern": "[^,]+"},
                "op": "note-type",
            }
        ]
        assert read == {"mode": "regex", "pattern": "[^,]+"}

    def test_a_check_shows_its_sample_in_the_settings_words(self, run_in_page):
        (shown,) = _run(
            run_in_page,
            "const card = cards()[0];"
            "fire(card.querySelector('.omnia-isrc-toggle'), 'click');"
            "const box = bodyOf(card).querySelector('.omnia-ir-pattern');"
            "box.value = 'x'; fire(box, 'input'); tick();"
            "const sample = bodyOf(card).querySelector('.omnia-ir-sample');"
            "out.push([sample.hidden, sample.querySelectorAll('.omnia-ir-sample-label')"
            ".map(function (l) { return l.textContent; }),"
            " sample.querySelector('.omnia-ir-input').textContent,"
            " sample.querySelectorAll('li').map(function (l) { return l.textContent; })]);",
        )

        assert shown == [False, ["Input:", "Output:"], "a; b", ["a", "b"]]

    def test_a_refused_check_shows_its_error(self, run_in_page):
        (problems,) = _run(
            run_in_page,
            "replies['item-rule'] = {error: 'That setting is no longer available.'};"
            "const card = cards()[0];"
            "fire(card.querySelector('.omnia-isrc-toggle'), 'click');"
            "const box = bodyOf(card).querySelector('.omnia-ir-pattern');"
            "box.value = 'x'; fire(box, 'input'); tick();"
            "out.push(bodyOf(card).querySelectorAll('.omnia-ir-problem').map(function (p) {"
            " return p.textContent; }));",
        )

        assert problems == ["That setting is no longer available."]

    def test_a_python_rule_typed_survives_a_fold(self, run_in_page):
        (code,) = _run(
            run_in_page,
            "const card = cards()[0];"
            "const toggle = card.querySelector('.omnia-isrc-toggle');"
            "fire(toggle, 'click');"
            "function seg(words) { return bodyOf(card).querySelectorAll('.omnia-ir-seg-btn')"
            " .filter(function (b) { return b.textContent === words; })[0]; }"
            "fire(seg('Python'), 'click');"
            "const editor = bodyOf(card).querySelector('.omnia-ir-code');"
            "editor.value = 'class Mine: pass'; fire(editor, 'input');"
            "fire(toggle, 'click'); fire(toggle, 'click');"
            "out.push(bodyOf(card).querySelector('.omnia-ir-code').value);",
        )

        assert code == "class Mine: pass"


class TestWithoutAScope:
    def test_the_features_own_page_shows_where_to_set_it(self, run_in_page):
        (drawn,) = _run(
            run_in_page,
            "out.push([host.className, host.textContent, window.built.read, sent.length]);",
            field={
                "key": "done_items",
                "control": "item_sources",
                "value": [{"field": "Back"}],
                "note": "Set per note type.",
            },
        )

        assert drawn == ["omnia-scope-note", "Set per note type.", None, 0]
