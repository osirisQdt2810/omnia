"""What hides with a field, in its own card (settings/web/04-hide-with.js), run in node inside the
shipped list of fields: shown while "Hide" is ticked, a chip per chosen part of the card, a menu
of the others, kept in the field's table."""

from __future__ import annotations

import copy

from tests.gui.shell.settings.test_item_sources_script import _FIELD, _SCOPE, _run

_STEPS = """
replies["item-blocks"] = {fields: [{field: "Back", blocks: [
  {key: "b.hint", label: "≈ close"}, {key: "#note", label: "Note"}]}]};
function line(n) { return bodyOf(cards()[n]).querySelector(".omnia-blocks"); }
function chips(n) {
  return line(n).querySelectorAll(".omnia-chip").map(function (c) {
    return [c.querySelector(".omnia-chip-label").textContent, c.getAttribute("data-state")]; });
}
function menu(n) { return line(n).querySelectorAll(".omnia-drop-item"); }
function asks() { return sent.filter(function (d) { return d.action === "item-blocks"; }); }
function unfold(n) { fire(cards()[n].querySelector(".omnia-isrc-toggle"), "click"); }
unfold(0);
"""


def _field(*hide_with: str) -> dict:
    field = copy.deepcopy(_FIELD)
    if hide_with:
        field["value"][0]["hide_with"] = list(hide_with)
    return field


def test_it_is_the_last_line_of_the_fields_card_under_the_answer_part(run_in_page):
    (labels,) = _run(
        run_in_page,
        _STEPS,
        "window.built.companion(true);"
        "out.push(bodyOf(cards()[0]).querySelectorAll('.omnia-isrc-label').map("
        "function (l) { return l.textContent; }));",
    )

    assert labels == ["Field", "Items", "Answer part", "Hide with it"]


def test_it_shows_only_while_hide_is_ticked(run_in_page):
    (seen,) = _run(
        run_in_page,
        _STEPS,
        "const a = line(0).hidden, none = asks().length; window.built.companion(true);"
        "const b = line(0).hidden; window.built.companion(false);"
        "out.push([a, none, b, line(0).hidden]);",
    )

    assert seen == [True, 0, False, True]


def test_the_parts_are_asked_for_that_field_once(run_in_page):
    (asked,) = _run(
        run_in_page,
        _STEPS,
        "window.built.companion(true); window.built.companion(true); out.push(asks());",
    )

    assert asked == [
        {
            **_SCOPE,
            "action": "item-blocks",
            "key": "done_items",
            "fields": ["Back"],
            "op": "note-type",
        }
    ]


def test_the_chosen_ones_are_chips_and_one_gone_from_the_card_says_so(run_in_page):
    drawn, offered = _run(
        run_in_page,
        _STEPS,
        "window.built.companion(true); out.push(chips(0));"
        "out.push(menu(0).map(function (m) { return m.textContent; }));",
        field=_field("b.hint", "b.gone"),
    )

    assert drawn == [["≈ close", ""], ["b.gone", "stale"]]
    assert offered == ["Note"]


def test_a_pick_and_a_removal_are_kept_in_the_fields_table(run_in_page):
    picked, removed, told = _run(
        run_in_page,
        _STEPS,
        "window.built.companion(true); fire(menu(0)[0], 'click');"
        "out.push(window.built.read()[0].hide_with);"
        "fire(line(0).querySelector('.omnia-chip'), 'click');"
        "out.push('hide_with' in window.built.read()[0]); out.push(changes);",
    )

    assert (picked, removed, told) == (["b.hint"], False, 2)


def test_another_field_starts_with_nothing(run_in_page):
    (table,) = _run(
        run_in_page,
        _STEPS,
        "window.built.companion(true);"
        "const items = bodyOf(cards()[0]).querySelector('.omnia-drop')"
        ".querySelectorAll('.omnia-drop-item');"
        "fire(items[0], 'click'); out.push(window.built.read()[0]);",
        field=_field("b.hint"),
    )

    assert table["field"] == "Front" and "hide_with" not in table
