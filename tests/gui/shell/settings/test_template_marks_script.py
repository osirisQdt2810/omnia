"""The lines about fields no card template marks (settings/web/04-template-marks.js), in node:
shown while the list's "Hide" is ticked, the button that marks one after a confirm, and what a
finished write says. Drawn by the shipped list of fields, on the fake DOM."""

from __future__ import annotations

import re

from omnia.gui.shell.kit.assets import read_asset
from omnia.gui.shell.settings import document as settings_html
from tests.gui.shell.settings.test_item_sources_script import _SCOPE, _run

_STEPS = """
const field = "Back";
function lines() { return host.querySelectorAll(".omnia-marks-line"); }
function words() {
  return lines().map(function (l) { return l.querySelector(".omnia-marks-words").textContent; });
}
function btns() {
  return host.querySelectorAll(".omnia-marks-btn").map(function (b) { return b.textContent; });
}
function press(n) { fire(host.querySelectorAll(".omnia-marks-btn")[n], "click"); }
function asks() { return sent.filter(function (d) { return d.action === "item-marks"; }); }
function missing(cards, markable, byHand) {
  replies["item-marks"] = {cards: cards,
    fields: [{field: "Back", markable: markable, byHand: byHand}]};
}
missing(1, ["Recall"], []);
"""

_WARNING = "Back is not marked in the card template, so it stays shown."


class TestTheWarning:
    def test_only_while_hide_is_ticked(self, run_in_page):
        off, on, again = _run(
            run_in_page,
            _STEPS,
            "window.built.companion(false); out.push([words(), asks().length]);"
            "window.built.companion(true); out.push([words(), btns(), asks()]);"
            "window.built.companion(false); out.push(words());",
        )

        assert off == [[], 0] and again == []
        assert on[:2] == [[_WARNING], ["Mark it in the template"]]
        assert on[2] == [
            {
                **_SCOPE,
                "action": "item-marks",
                "key": "done_items",
                "fields": ["Back", "Gone"],
                "op": "note-type",
            }
        ]

    def test_none_when_every_field_is_marked(self, run_in_page):
        (out,) = _run(
            run_in_page,
            _STEPS,
            "replies['item-marks'] = {cards: 1, fields: []};"
            "window.built.companion(true);"
            "out.push([words(), host.querySelector('.omnia-marks').hidden]);",
        )

        assert out == [[], True]

    def test_by_hand_has_no_button(self, run_in_page):
        (out,) = _run(
            run_in_page,
            _STEPS,
            "missing(1, [], ['Recall']); window.built.companion(true);"
            "out.push([words(), btns()]);",
        )

        assert out == [
            [
                f"{_WARNING} The template shows it through its front side or a script, "
                "so it can only be marked by hand."
            ],
            [],
        ]

    def test_a_note_types_cards_are_named(self, run_in_page):
        (out,) = _run(
            run_in_page,
            _STEPS,
            "missing(3, ['A', 'B'], []); window.built.companion(true);"
            "out.push(words());",
        )

        assert out == [
            "Back is not marked in the card template of A, B, so it stays shown there."
        ]

    def test_removing_a_field_asks_again(self, run_in_page):
        (out,) = _run(
            run_in_page,
            _STEPS,
            "window.built.companion(true);"
            "fire(cards()[0].querySelector('.omnia-isrc-remove'), 'click');"
            "out.push(asks().map(function (d) { return d.fields; }));",
        )

        assert out == [["Back", "Gone"], ["Gone"]]


class TestTheButton:
    def test_it_says_what_changes_and_marks_only_on_yes(self, run_in_page):
        asked, cancelled, posted = _run(
            run_in_page,
            _STEPS,
            "function marks() { return sent.filter(function (d) {"
            " return d.action === 'item-mark'; }); }"
            "window.built.companion(true); press(0);"
            "out.push([words(), btns(), marks().length]);"
            "press(1); out.push([words(), btns(), marks().length]);"
            "press(0); press(0); out.push(marks());",
        )

        assert asked == [
            ["This changes the back template of Recall: it only adds the mark."],
            ["Mark it", "Cancel"],
            0,
        ]
        assert cancelled == [[_WARNING], ["Mark it in the template"], 0]
        assert posted == [
            {
                **_SCOPE,
                "action": "item-mark",
                "key": "done_items",
                "field": "Back",
                "cards": ["Recall"],
                "op": "note-type",
            }
        ]

    def test_once_written_the_line_goes_and_a_toast_says_so(self, run_in_page):
        other, done, toasts = _run(
            run_in_page,
            _STEPS,
            "window.built.companion(true); replies['item-marks'] = {cards: 1, fields: []};"
            "const at = {id: 'voice_answer', noteType: '1700', card: 'Recall',"
            " key: 'done_items', field: 'Back', cards: ['Recall']};"
            "templateMarked(Object.assign({}, at, {card: 'Other'})); out.push(words().length);"
            "templateMarked(at); out.push(words().length); out.push(toasts);",
        )

        assert [other, done] == [1, 0]
        assert toasts == ["Back is marked in Recall. Anki's Edit → Undo takes it back."]

    def test_a_failed_write_says_why_and_the_button_is_back(self, run_in_page):
        (out,) = _run(
            run_in_page,
            _STEPS,
            "window.built.companion(true); press(0); press(0);"
            "templateMarked({id: 'voice_answer', noteType: '1700', card: 'Recall',"
            " key: 'done_items', field: 'Back', error: 'No.'});"
            "out.push([toasts, words(), btns()]);",
        )

        assert out == [["No."], [_WARNING], ["Mark it in the template"]]


class TestTheFormTellsTheList:
    def test_the_rows_tick_reaches_a_control_that_listens(self):
        """The form hands the tick's state to the control as drawn and on each change."""
        form = read_asset(settings_html.__file__, "web", "05-form.js")

        assert re.search(
            r"if \(control\.companion\) \{\s+control\.companion\(tick\.read\(\)\);\s+"
            r'tick\.node\.addEventListener\("change"',
            form,
        )
