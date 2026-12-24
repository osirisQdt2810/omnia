"""The "Hide with them" control (settings/web/04-template-blocks.js), run in node: a group per
field of the list it follows, a chip per chosen block, a menu of the others, what it reads back.
"""

from __future__ import annotations

import json
import re

from omnia.gui.shell.kit.assets import read_asset
from omnia.gui.shell.settings import document as settings_html

_SCOPE = {"id": "voice_answer", "noteType": "7", "card": "Recall"}
_FIELD = {
    "key": "done_hide_with",
    "label": "Hide with them",
    "control": "template_blocks",
    "blocksOf": "done_items",
    "value": {"Syn": ["b.hint", "b.gone"]},
    "scope": _SCOPE,
}
_PAGE = """
document.createTextNode = function (text) {
  const node = document.createElement("#text");
  node.textContent = text;
  return node;
};
const sent = [];
let changes = 0;
document.body.addEventListener("change", function () { changes += 1; });
let listed = [{field: "Syn"}, {field: "Ant"}, {field: ""}];
const blocks = [{key: "b.hint", label: "≈ close"}, {key: "#note", label: "Note"}];
"""
_HELPERS = """
function groups() { return host.querySelectorAll(".omnia-blocks-field"); }
function names() { return groups().map(function (g) { return g.getAttribute("data-field"); }); }
function chips(n) {
  return groups()[n].querySelectorAll(".omnia-chip-label").map(function (c) {
    return c.textContent; });
}
function menu(n) { return groups()[n].querySelectorAll(".omnia-drop-item"); }
"""


def _run(run_in_page, *steps: str, field: dict = _FIELD) -> list:
    import omnia.gui.shell.kit.assets as assets

    folder = settings_html.__file__
    form = read_asset(folder, "web", "05-form.js")
    scope_note = re.search(r"  function scopeNoteControl\(.*?\n  \}", form, re.S)
    assert scope_note, "scopeNoteControl moved"
    script = (
        "(function () {\n"
        "function send(op, data, cb) { sent.push(data); cb({fields: data.fields.map("
        "function (name) { return {field: name, blocks: blocks}; })}); }\n"
        + read_asset(folder, "web", "03-controls.js")
        + scope_note.group(0)
        + read_asset(folder, "web", "04-template-blocks.js")
        + "\nwindow.built = templateBlocksControl("
        + json.dumps(field)
        + ", {readers: {done_items: function () { return listed; }}});\n})();\n"
        "const host = document.body.appendChild(window.built.node);\n"
    )
    return run_in_page(
        read_asset(assets.__file__, "web", "i18n.js"), _PAGE, script, _HELPERS, *steps
    )


def test_each_listed_field_with_its_chosen_blocks_and_the_others(run_in_page):
    asked, drawn = _run(
        run_in_page,
        "window.built.follow(); out.push(sent);"
        "out.push([names(), chips(0), chips(1),"
        " menu(0).map(function (m) { return m.textContent; }), menu(1).length]);",
    )

    assert asked == [
        {
            **_SCOPE,
            "action": "item-blocks",
            "key": "done_items",
            "fields": ["Syn", "Ant"],
        }
    ]
    assert drawn == [["Syn", "Ant"], ["≈ close", "b.gone"], [], ["Note"], 2]


def test_a_block_no_longer_on_the_card_is_kept_and_says_so(run_in_page):
    (states,) = _run(
        run_in_page,
        "window.built.follow(); out.push(host.querySelectorAll('.omnia-chip').map("
        "function (c) { return [c.getAttribute('data-state'), c.title]; }));",
    )

    assert states == [["", "≈ close"], ["stale", "b.gone (no longer on the card)"]]


def test_a_pick_and_a_removal_are_read_back(run_in_page):
    picked, removed, told = _run(
        run_in_page,
        "window.built.follow(); fire(menu(1)[1], 'click'); out.push(window.built.read());"
        "groups()[0].querySelectorAll('.omnia-chip').forEach(function () {"
        " fire(groups()[0].querySelector('.omnia-chip'), 'click'); });"
        "out.push(window.built.read()); out.push(changes);",
    )

    assert picked == {"Syn": ["b.hint", "b.gone"], "Ant": ["#note"]}
    assert removed == {"Ant": ["#note"]}
    assert told == 3


def test_it_follows_the_list_and_asks_only_when_it_changed(run_in_page):
    (out,) = _run(
        run_in_page,
        "window.built.follow(); window.built.follow();"
        "listed = [{field: 'Ant'}]; window.built.follow();"
        "out.push([sent.length, names(), window.built.read()]);",
    )

    # What was chosen for a field taken off the list comes back with it.
    assert out == [2, ["Ant"], _FIELD["value"]]


def test_with_no_scope_it_is_the_line_of_a_scoped_setting(run_in_page):
    (blocks,) = _run(
        run_in_page,
        "out.push(host.querySelectorAll('.omnia-blocks').length);",
        field={**_FIELD, "scope": None, "note": "Per note type."},
    )

    assert blocks == 0
