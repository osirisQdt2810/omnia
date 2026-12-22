"""The shared note type list (gui/shell/kit/web/note-type-list.js), run in node on the shared fake DOM.

The chosen note types are listed in the collection's order, then the ones it lacks, marked; a
typed name adds one of the others when it names exactly one; ✕ removes one and selects its
neighbour; whoever drew the list is told what is selected and that the list changed. Each row's
buttons are the kit's row buttons (row-action.js): ✕ always, and On/Off and Copy to on a note
type the collection has when the page offers them.
"""

from __future__ import annotations

import json

from omnia.gui.shell.kit.assets import note_type_list, with_i18n

_OPTIONS = {
    "collection": ["Vocab", "Verbs", "Basic", "Basic (and reversed card)"],
    "chosen": ["Gone", "Verbs"],
    "missing": ["Gone"],
    "texts": {
        "title": "Note types",
        "search": "Search…",
        "add": "Add",
        "empty": "None yet.",
        "remove": "Remove",
        "missingSuffix": " — not here",
        "missingTip": "Kept.",
        "hint": "",
    },
}

_PAGE = """
Node.prototype.focus = function () {};
const told = {selected: [], changes: 0};
const options = %s;
options.onSelect = function (name) { told.selected.push(name); };
options.onChange = function () { told.changes += 1; };
"""

_LIST = """
const drawn = noteTypeList(options);
document.body.appendChild(drawn.node);
function names() {
  return drawn.node.querySelectorAll(".ntl-item-name").map(function (n) { return n.textContent; });
}
function type(text) {
  const box = drawn.node.querySelector(".ntl-add-input");
  box.value = text;
  fire(box, "keydown", {key: "Enter"});
}
"""


def _run(run_in_page, *steps: str) -> list:
    return run_in_page(
        _PAGE % json.dumps(_OPTIONS),
        with_i18n(note_type_list()[1]),
        _LIST,
        *steps,
    )


class TestTheList:
    def test_the_collections_order_then_the_lost_ones_marked(self, run_in_page):
        listed, offered, hint = _run(
            run_in_page,
            "out.push(names());"
            "out.push(drawn.node.querySelectorAll('option').map(function (o) { return o.value; }));"
            "out.push(!drawn.node.querySelectorAll('.ntl-hint').pop().hidden);",
        )

        assert listed == ["Verbs", "Gone — not here"]
        assert offered == ["Vocab", "Basic", "Basic (and reversed card)"]
        assert hint is True

    def test_a_name_is_added_when_it_names_exactly_one(self, run_in_page):
        listed, told = _run(
            run_in_page,
            "type('basic'); type('voc');"  # "basic" is exact; "voc" is the one Vocab
            "out.push(names()); out.push(told);",
        )

        assert listed == ["Vocab", "Verbs", "Basic", "Gone — not here"]
        assert told == {"selected": ["Basic", "Vocab"], "changes": 2}

    def test_a_fragment_naming_several_adds_nothing(self, run_in_page):
        (listed,) = _run(run_in_page, "type('ba'); out.push(names());")

        assert listed == ["Verbs", "Gone — not here"]

    def test_removing_the_selected_one_selects_its_neighbour(self, run_in_page):
        listed, told = _run(
            run_in_page,
            "drawn.select('Verbs');"
            "fire(drawn.node.querySelector('.ntl-item-remove'), 'click');"
            "out.push(names()); out.push(told);",
        )

        assert listed == ["Gone — not here"]
        assert told == {"selected": ["Verbs", "Gone"], "changes": 1}


# Each row's icon buttons: class, aria-label, tooltip, aria-pressed.
_ACTS = """
function acts() {
  return drawn.node.querySelectorAll(".ntl-item").map(function (row) {
    return [row.hasAttribute("data-off"), row.querySelectorAll(".omnia-nt-act").map(function (b) {
      return [b.className, b.getAttribute("aria-label"),
              b.querySelector(".omnia-nt-tip").textContent, b.getAttribute("aria-pressed")];
    })];
  });
}
"""

_OFFERED = """
const off = {Verbs: true};
const asked = [];
options.texts.on = "On here";
options.texts.turnOff = "On: turn off";
options.texts.turnOn = "Off: turn on";
options.texts.copy = "Copy to…";
options.actions = {
  isOn: function (name) { return !off[name]; },
  onSwitch: function (name) { asked.push(["switch", name]); off[name] = !off[name]; },
  onCopy: function (name, button) { asked.push(["copy", name, button.className]); },
};
"""


class TestTheRowButtons:
    def test_without_actions_a_row_has_its_remove_only(self, run_in_page):
        (rows,) = _run(run_in_page, _ACTS + "out.push(acts());")

        assert rows == [
            [
                False,
                [
                    [
                        "omnia-nt-act omnia-nt-remove ntl-item-remove",
                        "Remove",
                        "Remove",
                        None,
                    ]
                ],
            ],
            [
                False,
                [
                    [
                        "omnia-nt-act omnia-nt-remove ntl-item-remove",
                        "Remove",
                        "Remove",
                        None,
                    ]
                ],
            ],
        ]

    def test_with_actions_on_off_and_copy_come_before_remove(self, run_in_page):
        (rows,) = _run_offered(run_in_page, _ACTS + "out.push(acts());")

        verbs, gone = rows
        assert verbs == [
            True,
            [
                ["omnia-nt-act omnia-nt-switch", "On here", "Off: turn on", "false"],
                ["omnia-nt-act omnia-nt-copy", "Copy to…", "Copy to…", None],
                [
                    "omnia-nt-act omnia-nt-remove ntl-item-remove",
                    "Remove",
                    "Remove",
                    None,
                ],
            ],
        ]
        # Not in the collection: it can only be removed.
        assert gone == [
            False,
            [
                [
                    "omnia-nt-act omnia-nt-remove ntl-item-remove",
                    "Remove",
                    "Remove",
                    None,
                ]
            ],
        ]

    def test_on_off_tells_the_page_and_draws_the_row_again(self, run_in_page):
        before, after, told = _run_offered(
            run_in_page,
            _ACTS + "out.push(acts()[0]);"
            "fire(drawn.node.querySelector('.omnia-nt-switch'), 'click');"
            "out.push(acts()[0]); out.push([asked, told]);",
        )

        assert before[0] is True
        assert after[0] is False
        assert after[1][0] == [
            "omnia-nt-act omnia-nt-switch",
            "On here",
            "On: turn off",
            "true",
        ]
        # A button's press is its own: the row is not selected by it.
        assert told == [[["switch", "Verbs"]], {"selected": [], "changes": 0}]

    def test_copy_hands_the_page_the_note_type_and_its_button(self, run_in_page):
        (asked,) = _run_offered(
            run_in_page,
            "fire(drawn.node.querySelector('.omnia-nt-copy'), 'click'); out.push(asked);",
        )

        assert asked == [["copy", "Verbs", "omnia-nt-act omnia-nt-copy"]]


def _run_offered(run_in_page, *steps: str) -> list:
    return run_in_page(
        _PAGE % json.dumps(_OPTIONS),
        _OFFERED,
        with_i18n(note_type_list()[1]),
        _LIST,
        *steps,
    )


class TestTwoLists:
    def test_each_list_offers_its_own_suggestions(self, run_in_page):
        ids, lists = _run(
            run_in_page,
            "const other = noteTypeList(options);"
            "const boxes = [drawn.node, other.node].map(function (n) {"
            " return n.querySelector('.ntl-add-input'); });"
            "const datalists = [drawn.node, other.node].map(function (n) {"
            " return n.querySelector('datalist').id; });"
            "out.push(datalists);"
            "out.push(boxes.map(function (b) { return b.getAttribute('list'); }));",
        )

        assert len(set(ids)) == 2
        assert lists == ids
