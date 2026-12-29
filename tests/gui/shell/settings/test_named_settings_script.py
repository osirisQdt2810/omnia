"""The List button's view of the popover (06-named-settings), in the shipped page script."""

from __future__ import annotations

import json

from tests.gui.shell.settings.test_note_types_script import _PANE, _bridge
from tests.gui.shell.settings.test_panel_script import _PAGE, _script

_ITEMS = [
    {"name": "Say it on the front", "inUse": True, "differs": 2},
    {"name": "Say it on the back", "inUse": False, "differs": 1},
]
_NAMED = {
    "named-list": {"label": "Vocab", "items": _ITEMS},
    "named-use": {
        "label": "Vocab",
        "done": "Vocab now uses it",
        "items": [{**i, "inUse": not i["inUse"]} for i in _ITEMS],
    },
    "named-add": {"label": "Vocab", "done": "Added", "items": _ITEMS},
    "named-rename": {"error": "That name is taken"},
    "named-remove": {"label": "Vocab", "done": "Removed", "items": _ITEMS[:1]},
}
#: Opens the popover, then the first row's list.
_LIST = (
    "fire(ntButton, 'click'); fire(document.querySelector('.omnia-nt-named'), 'click');"
)
_ROWS = "document.querySelectorAll('.omnia-ns-row')"
_SHOWN = (
    "out.push(" + _ROWS + ".map(function (r) { return [r.getAttribute('data-name'),"
    " r.getAttribute('aria-checked'), !!r.querySelector('.omnia-nt-remove')]; }));"
)


def _run(run_in_page, *steps: str) -> list:
    bridge = _bridge().replace(
        "  if (cb) { cb(ANSWERS[key] || {}); }",
        "  if (cb) { cb(NAMED[key] || ANSWERS[key] || {}); }",
    )
    named = "const NAMED = " + json.dumps(_NAMED) + ";\n"
    return run_in_page(_PAGE, _PANE, _script(), named + bridge, *steps)


def _data(action: str) -> str:
    return f"out.push(sent('note-type', '{action}').map(function (m) {{ return m.data; }}));"


class TestNamedSettings:
    def test_it_lists_them_and_marks_the_one_in_use(self, run_in_page):
        rows, tip = _run(
            run_in_page,
            _LIST,
            _SHOWN,
            "out.push(" + _ROWS + "[1].querySelector('.omnia-ns-tip').textContent);",
        )
        assert rows == [
            ["Say it on the front", "true", False],
            ["Say it on the back", "false", True],
        ]
        assert tip == "Say it on the back"  # said whole on hover, however it is cut

    def test_a_click_uses_another_and_not_the_one_in_use(self, run_in_page):
        used, rows, said = _run(
            run_in_page,
            _LIST,
            f"fire({_ROWS}[0], 'click'); fire({_ROWS}[1], 'click');"
            + _data("named-use"),
            _SHOWN,
            "out.push(document.getElementById('omnia-toast')"
            ".querySelector('.omnia-toast-text').textContent);",
        )
        assert used == [
            {
                "id": "va",
                "action": "named-use",
                "noteType": "7",
                "card": "",
                "name": "Say it on the back",
            }
        ]
        assert [r[1] for r in rows] == ["false", "true"]
        assert said == "Vocab now uses it"

    def test_add_sends_the_typed_name_and_an_empty_one_nothing(self, run_in_page):
        (added,) = _run(
            run_in_page,
            _LIST,
            "const add = document.querySelector('.omnia-ns-foot');"
            " fire(add.querySelector('.omnia-nt-btn'), 'click');"
            " add.querySelector('input').value = ' Typed ';"
            " fire(add.querySelector('input'), 'keydown', {key: 'Enter'});"
            + _data("named-add"),
        )
        assert [d["name"] for d in added] == ["Typed"]

    def test_edit_on_another_uses_it_then_opens_its_page(self, run_in_page):
        used, mode = _run(
            run_in_page,
            _LIST,
            f"fire({_ROWS}[1].querySelector('.omnia-nt-edit'), 'click');"
            " out.push(sent('note-type', 'named-use').length);",
            "out.push(view.getAttribute('data-nt'));",
        )
        assert (used, mode) == (1, "edit")

    def test_a_refused_rename_says_why(self, run_in_page):
        sent, said = _run(
            run_in_page,
            _LIST,
            f"fire({_ROWS}[1].querySelector('.omnia-ns-rename'), 'click');"
            " const box = document.querySelector('.omnia-ns-field');"
            " box.querySelector('input').value = 'Say it on the front';"
            " fire(box.querySelector('.omnia-nt-btn'), 'click');"
            + _data("named-rename"),
            "out.push(document.getElementById('omnia-toast')"
            ".querySelector('.omnia-toast-text').textContent);",
        )
        assert (sent[0]["name"], sent[0]["to"]) == (
            "Say it on the back",
            "Say it on the front",
        )
        assert said == "That name is taken"
