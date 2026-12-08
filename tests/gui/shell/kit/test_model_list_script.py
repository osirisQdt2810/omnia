"""The model list (gui/shell/kit/web/model-list.js), run in node on the fake DOM.

An endpoint card's model row: one button saying the choice, a grid of the endpoint's models in a
layer on ``<body>``; each row its model and what it is, an installed one with a 🗑 of its own;
the 🗑 never picks the row; an icon, ONE space, then the word; the keys of a WAI-ARIA grid.
"""

from __future__ import annotations

import json

from omnia.gui.shell.kit.assets import model_list, model_source

_ROWS = [
    {
        "value": "qwen3-4b",
        "name": "Qwen3 4B",
        "mark": {"text": "Installed · 2.5 GB"},
        "note": "Loaded now",
        "action": {"icon": "🗑", "word": "Remove", "title": "Remove · 2.5 GB"},
    },
    {
        "value": "qwen3-1.7b",
        "name": "Qwen3 1.7B",
        "mark": {"icon": "⬇", "text": "Download · 1.1 GB"},
    },
    {
        "value": "gemma",
        "name": "Gemma",
        "mark": {"text": "Installed · 9.0 GB"},
        "group": "Gemma",
        "action": {"icon": "🗑", "word": "Remove", "title": "Remove · 9.0 GB"},
    },
]

_PAGE = """
Node.prototype.focus = function () { document.activeElement = this; };
document.activeElement = null;
const picked = [];
const acted = [];
const opened = [];
function list(value) {
  const rows = ROWS.map(function (row) {
    const copy = Object.assign({}, row);
    if (row.action) {
      copy.action = Object.assign({}, row.action, {run: function (r) { acted.push(r.value); }});
    }
    return copy;
  });
  const l = new OmniaModelList({label: 'Text model', empty: '(not set)',
    onSelect: function (row) { picked.push(row.value); },
    onOpen: function () { opened.push(true); }});
  l.setRows(rows, value);
  make(document.body, 'div', {}).appendChild(l.element);
  return l;
}
function layer() {
  return document.body.children.filter(function (n) {
    return n.classList.contains('omnia-ml-layer');
  })[0] || null;
}
function grid() { const l = layer(); return l ? l.querySelector('.omnia-ml-grid') : null; }
function rowOf(name) {
  return grid().querySelectorAll('.omnia-ml-row').filter(function (r) {
    return r.querySelector('.omnia-ml-name').textContent === name;
  })[0];
}
function key(name) { fire(document.activeElement, 'keydown', {key: name}); }
function focused() {
  const cell = document.activeElement;
  if (!cell || !cell._row) { return null; }
  return (cell.classList.contains('omnia-ml-action') ? 'trash:' : '') + cell._row.value;
}
"""
_PAGE += f"const ROWS = {json.dumps(_ROWS)};\n"


def _run(run_in_page, *steps: str) -> list:
    return run_in_page(_PAGE, model_source()[1], model_list()[1], *steps)


class TestTheButton:
    def test_it_says_the_choice_and_what_it_is(self, run_in_page):
        (said,) = _run(
            run_in_page,
            "out.push([list('qwen3-4b').button.textContent, list('').button.textContent,"
            " list('qwen3-4b').button.getAttribute('aria-haspopup')]);",
        )
        assert said == ["Qwen3 4B · Installed · 2.5 GB▾", "(not set)▾", "grid"]


class TestTheList:
    def test_it_opens_on_body_as_a_grid_of_rows_with_their_marks(self, run_in_page):
        (state,) = _run(
            run_in_page,
            "const l = list('qwen3-4b'); fire(l.button, 'click');"
            "out.push({onBody: layer().parentNode === document.body,"
            " role: grid().getAttribute('role'), expanded: l.button.getAttribute('aria-expanded'),"
            " rows: grid().querySelectorAll('.omnia-ml-row').map(function (r) {"
            "   return r.textContent; }),"
            " groups: grid().querySelectorAll('.omnia-ml-group').map(function (g) {"
            "   return g.textContent; }),"
            " focused: focused(), opened: opened.length});",
        )
        assert state == {
            "onBody": True,
            "role": "grid",
            "expanded": "true",
            "rows": [
                "Qwen3 4BInstalled · 2.5 GBLoaded now🗑 Remove",
                "Qwen3 1.7B⬇ Download · 1.1 GB",
                "GemmaInstalled · 9.0 GB🗑 Remove",
            ],
            "groups": ["Gemma"],
            "focused": "qwen3-4b",
            "opened": 1,
        }

    def test_an_icon_is_its_own_element_then_one_space_then_the_word(self, run_in_page):
        (parts,) = _run(
            run_in_page,
            "const l = list(''); fire(l.button, 'click');"
            "const trash = rowOf('Qwen3 4B').querySelector('.omnia-ml-action');"
            "const mark = rowOf('Qwen3 1.7B').querySelector('.omnia-ml-mark');"
            "out.push({trash: trash.children.map(function (c) { return c.textContent; }),"
            " mark: mark.children.map(function (c) { return c.textContent; }),"
            " title: trash.title, aria: trash.getAttribute('aria-label')});",
        )
        assert parts == {
            "trash": ["🗑", " ", "Remove"],
            "mark": ["⬇", " ", "Download · 1.1 GB"],
            "title": "Remove · 2.5 GB",
            "aria": "Remove · 2.5 GB",
        }

    def test_only_an_installed_row_has_a_trash(self, run_in_page):
        (counts,) = _run(
            run_in_page,
            "const l = list(''); fire(l.button, 'click');"
            "out.push(['Qwen3 4B', 'Qwen3 1.7B', 'Gemma'].map(function (n) {"
            "  return rowOf(n).querySelectorAll('.omnia-ml-action').length; }));",
        )
        assert counts == [1, 0, 1]


class TestPickingAndRemoving:
    def test_a_rows_label_picks_it_and_closes(self, run_in_page):
        (state,) = _run(
            run_in_page,
            "const l = list('qwen3-4b'); fire(l.button, 'click');"
            "fire(rowOf('Qwen3 1.7B').querySelector('.omnia-ml-label'), 'click');"
            "out.push({picked: picked, value: l.value(), open: !!layer(),"
            " shown: l.shown.textContent});",
        )
        assert state == {
            "picked": ["qwen3-1.7b"],
            "value": "qwen3-1.7b",
            "open": False,
            "shown": "Qwen3 1.7B · Download · 1.1 GB",
        }

    def test_the_trash_never_picks_the_row_it_closes_then_acts(self, run_in_page):
        (state,) = _run(
            run_in_page,
            "const l = list('qwen3-4b'); fire(l.button, 'click');"
            "fire(rowOf('Gemma').querySelector('.omnia-ml-action'), 'click');"
            "out.push({picked: picked, acted: acted, value: l.value(), open: !!layer()});",
        )
        assert state == {
            "picked": [],
            "acted": ["gemma"],
            "value": "qwen3-4b",
            "open": False,
        }

    def test_a_click_outside_closes_it(self, run_in_page):
        (open_,) = _run(
            run_in_page,
            "const l = list(''); fire(l.button, 'click');"
            "fire(document.body, 'mousedown'); out.push(!!layer());",
        )
        assert open_ is False


class TestKeys:
    def test_rows_and_the_trash_are_walked_with_the_arrows(self, run_in_page):
        (seen,) = _run(
            run_in_page,
            "const l = list('qwen3-4b'); fire(l.button, 'click');"
            "const seen = [focused()];"
            "key('ArrowRight'); seen.push(focused());"
            "key('ArrowDown'); seen.push(focused());"  # 1.7B has no trash: its label
            "key('ArrowDown'); seen.push(focused());"
            "key('ArrowRight'); seen.push(focused());"
            "key('ArrowLeft'); seen.push(focused());"
            "key('Home'); seen.push(focused());"
            "key('End'); seen.push(focused());"
            "out.push(seen);",
        )
        assert seen == [
            "qwen3-4b",
            "trash:qwen3-4b",
            "qwen3-1.7b",
            "gemma",
            "trash:gemma",
            "gemma",
            "qwen3-4b",
            "gemma",
        ]

    def test_enter_picks_a_label_and_acts_on_a_trash(self, run_in_page):
        (state,) = _run(
            run_in_page,
            "const l = list(''); fire(l.button, 'click');"
            "key('ArrowRight'); key('Enter');"
            "const afterTrash = {acted: acted.slice(), picked: picked.slice()};"
            "fire(l.button, 'click'); key('ArrowDown'); key(' ');"
            "out.push({afterTrash: afterTrash, picked: picked});",
        )
        assert state == {
            "afterTrash": {"acted": ["qwen3-4b"], "picked": []},
            "picked": ["qwen3-1.7b"],
        }

    def test_esc_closes_and_gives_the_focus_back(self, run_in_page):
        (state,) = _run(
            run_in_page,
            "const l = list(''); fire(l.button, 'click'); key('Escape');"
            "out.push({open: !!layer(), back: document.activeElement === l.button});",
        )
        assert state == {"open": False, "back": True}

    def test_a_typed_letter_jumps_to_a_row_by_name(self, run_in_page):
        (where,) = _run(
            run_in_page,
            "const l = list('qwen3-4b'); fire(l.button, 'click'); key('g');"
            "out.push(focused());",
        )
        assert where == "gemma"
