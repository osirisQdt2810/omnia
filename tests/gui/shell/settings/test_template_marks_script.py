"""The lines about fields "Hide" cannot hide (settings/web/04-template-marks.js), in node: shown
while the list's "Hide" is ticked, one line each, with nothing to press. Drawn by the shipped
list of fields, on the fake DOM."""

from __future__ import annotations

import re

from omnia.gui.shell.kit.assets import read_asset
from omnia.gui.shell.settings import document as settings_html
from tests.gui.shell.settings.test_item_sources_script import _SCOPE, _run

_STEPS = """
function lines() { return host.querySelectorAll(".omnia-marks-line"); }
function words() { return lines().map(function (l) { return l.textContent; }); }
function asks() { return sent.filter(function (d) { return d.action === "item-marks"; }); }
function missing(covered, cards) {
  replies["item-marks"] = {cards: covered, fields: [{field: "Back", cards: cards}]};
}
missing(1, ["Recall"]);
"""

_WARNING = "Back cannot be hidden: a script or the front side of the card shows it."


class TestTheWarning:
    def test_only_while_hide_is_ticked(self, run_in_page):
        off, on, again = _run(
            run_in_page,
            _STEPS,
            "window.built.companion(false); out.push([words(), asks().length]);"
            "window.built.companion(true); out.push([words(), asks()]);"
            "window.built.companion(false); out.push(words());",
        )

        assert off == [[], 0] and again == []
        assert on == [
            [_WARNING],
            [
                {
                    **_SCOPE,
                    "action": "item-marks",
                    "key": "done_items",
                    "fields": ["Back", "Gone"],
                    "op": "note-type",
                }
            ],
        ]

    def test_none_when_every_field_can_be_hidden(self, run_in_page):
        (out,) = _run(
            run_in_page,
            _STEPS,
            "replies['item-marks'] = {cards: 1, fields: []};"
            "window.built.companion(true);"
            "out.push([words(), host.querySelector('.omnia-marks').hidden]);",
        )

        assert out == [[], True]

    def test_a_note_types_cards_are_named(self, run_in_page):
        (out,) = _run(
            run_in_page,
            _STEPS,
            "missing(3, ['A', 'B']); window.built.companion(true); out.push(words());",
        )

        assert out == [
            "Back cannot be hidden on A, B: a script or the front side shows it there."
        ]

    def test_there_is_nothing_to_press(self, run_in_page):
        (out,) = _run(
            run_in_page,
            _STEPS,
            "window.built.companion(true);"
            "out.push(host.querySelector('.omnia-marks').querySelectorAll('button')"
            ".length);",
        )

        assert out == 0

    def test_removing_a_field_asks_again(self, run_in_page):
        (out,) = _run(
            run_in_page,
            _STEPS,
            "window.built.companion(true);"
            "fire(cards()[0].querySelector('.omnia-isrc-remove'), 'click');"
            "out.push(asks().map(function (d) { return d.fields; }));",
        )

        assert out == [["Back", "Gone"], ["Gone"]]


class TestTheFormTellsTheList:
    def test_the_rows_tick_reaches_a_control_that_listens(self):
        """The form hands the tick's state to the control as drawn and on each change."""
        form = read_asset(settings_html.__file__, "web", "05-form.js")

        assert re.search(
            r"if \(control\.companion\) \{\s+control\.companion\(tick\.read\(\)\);\s+"
            r'tick\.node\.addEventListener\("change"',
            form,
        )
