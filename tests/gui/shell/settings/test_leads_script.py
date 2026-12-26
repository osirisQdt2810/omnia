"""Rows that show what is set in another place and lead there (04-leads), in the page script."""

from __future__ import annotations

import json

from omnia.gui.samples.library.leads.row import Lead, LeadTarget, LeadValue
from omnia.gui.shell.settings.page.entries import SAMPLE_LOOK
from tests.gui.shell.settings.test_note_types_script import _edit, _run

_TIMED = Lead(
    name="Question shown for",
    line="Then the answer shows by itself.",
    look=SAMPLE_LOOK,
    owner="Auto Flip",
    values=(LeadValue("15 s", "Fill in"), LeadValue("30 s", "Dictation")),
    target=LeadTarget("va", key="delay_question_seconds", note_type="7", card="b"),
)
_OFF = Lead(
    name="Step-through",
    line="Asks a long answer part by part.",
    look=SAMPLE_LOOK,
    on=False,
    target=LeadTarget("samples:features", tab="step_through"),
)


def _entry(*leads: Lead) -> dict:
    """A note type map's row: one note type, its switch, and what it leans on elsewhere."""
    switch = {"key": "enabled", "label": "On", "kind": "bool", "control": "switch"}
    entry = {
        "name": "Listening",
        "stored": True,
        "fields": [{**switch, "value": True}],
        "leads": [lead.payload() for lead in leads],
    }
    return {
        "key": "note_types",
        "label": "Note types",
        "control": "note_type_map",
        "noteTypes": [entry],
        "value": {},
    }


def _drawn(run_in_page, *steps: str, leads=(_TIMED, _OFF)) -> list:
    """The map drawn by the page's own form builder, reached through a pane's payload."""
    payload = {
        "id": "va",
        "name": "Auto Flip",
        "embed": False,
        "fields": [_entry(*leads)],
    }
    return _run(
        run_in_page,
        "fire(back, 'click');",
        f"ANSWERS['open-pane'] = {json.dumps(payload)};",
        "window.omniaSettings.openPane('');"
        "window.omniaSettings.openPane('va');"
        "const foot = view.querySelector('.omnia-map-foot');"
        "const head = foot && foot.querySelector('.omnia-leads-head');",
        *steps,
    )


class TestTheFoldedList:
    def test_the_title_line_is_the_button_and_says_how_much_is_inside(
        self, run_in_page
    ):
        tag, title, expanded, hidden = _drawn(
            run_in_page,
            "out.push(head.tagName, head.textContent, head.getAttribute('aria-expanded'),"
            " foot.querySelector('.omnia-leads').hidden);",
        )

        assert (tag, expanded, hidden) == ("BUTTON", "false", True)
        assert title.replace(" ", "") == "Listening:setinotherfeatures·2"

    def test_a_press_opens_it(self, run_in_page):
        state = _drawn(
            run_in_page,
            "fire(head, 'click');"
            "out.push(head.getAttribute('aria-expanded'),"
            " foot.querySelector('.omnia-leads').hidden);",
        )

        assert state == ["true", False]

    def test_it_goes_while_the_feature_is_off_there_and_comes_back_as_it_was(
        self, run_in_page
    ):
        gone, back = _drawn(
            run_in_page,
            "fire(head, 'click');"
            "const box = view.querySelector('.omnia-map-form').querySelector('input');"
            "const turn = function (on) { box.checked = on; fire(box, 'change'); };"
            "turn(false); out.push(!foot.querySelector('.omnia-leads-fold'));"
            "turn(true);"
            "out.push(foot.querySelector('.omnia-leads-head').getAttribute('aria-expanded'));",
        )

        assert gone is True and back == "true"

    def test_with_nothing_set_elsewhere_there_is_no_list(self, run_in_page):
        (foot,) = _drawn(run_in_page, "out.push(foot === null);", leads=())

        assert foot is True


class TestARow:
    def test_the_setting_then_whose_it_is_then_its_values(self, run_in_page):
        name, owner, values, go = _drawn(
            run_in_page,
            "const row = foot.querySelector('.omnia-lead');"
            "out.push(row.querySelector('.omnia-lead-name').textContent,"
            " row.querySelector('.omnia-lead-whose').textContent,"
            " row.querySelectorAll('.omnia-lead-value').map((v) => v.textContent),"
            " row.querySelector('.omnia-lead-go').getAttribute('aria-label'));",
        )

        assert (name, owner) == ("Question shown for", "Auto Flip")
        assert values == ["Fill in15 s", "Dictation30 s"]
        assert go == "Open Question shown for in Auto Flip"

    def test_off_is_a_word_and_nothing_in_a_row_can_be_switched(self, run_in_page):
        said, controls = _drawn(
            run_in_page,
            "const row = foot.querySelectorAll('.omnia-lead')[1];"
            "out.push(row.querySelector('.omnia-lead-now').textContent,"
            " foot.querySelectorAll('input').length + foot.querySelectorAll('select').length);",
        )

        assert said == "– Off" and controls == 0

    def test_open_edits_that_card_and_marks_the_setting(self, run_in_page):
        asked, mode, marked, scrolled = _drawn(
            run_in_page,
            "let to = null;"
            "Node.prototype.scrollIntoView = function (how) { to = how.block; };"
            "fire(foot.querySelector('.omnia-lead-go'), 'click');"
            "const opened = sent('note-type', 'open').map((m) => [m.data.noteType, m.data.card]);"
            "out.push(opened, state().mode,"
            " ntRow('delay_question_seconds').classList.contains('omnia-flash'), to);",
        )

        assert asked == [["7", "b"]] and mode == "edit"
        assert marked is True and scrolled == "center"


class TestTheFace:
    """The drawing at a page's head shows the page's own numbers, as they are changed."""

    _FACE = (
        "const paneHead = make(view, 'header', {class: 'omnia-pane-head'});"
        "const face = make(paneHead, 'div', {class: 'omnia-face'});"
        "const wait = make(face, 'text', {'data-text': 'delay_question_seconds', 'data-unit': ' s'});"
        "const arc = make(face, 'path', {'data-bind':"
        " 'stroke-dasharray:delay_question_seconds/delay_answer_seconds:0:100'});"
        "const share = make(face, 'text', {'data-text': 'nothing_here'}, 'kept');"
        "const shows = () => [wait.textContent, arc.getAttribute('stroke-dasharray')];"
    )

    def _open(self, run_in_page, *steps: str) -> list:
        return _run(
            run_in_page,
            self._FACE,
            "window.omniaSettings.openPane('');window.omniaSettings.openPane('va');",
            *steps,
        )

    def test_it_opens_on_the_values_and_leaves_what_the_page_does_not_have(
        self, run_in_page
    ):
        shown, kept = self._open(run_in_page, "out.push(shows(), share.textContent);")

        assert shown == ["3 s", "50 100"] and kept == "kept"

    def test_a_change_is_drawn_at_once(self, run_in_page):
        (shown,) = self._open(
            run_in_page,
            "const row = view.querySelectorAll('.omnia-config-fields')[0]"
            ".querySelectorAll('.omnia-field').filter((r) =>"
            " r.getAttribute('data-key') === 'delay_question_seconds')[0];"
            "const box = row.querySelector('input'); box.value = '9';"
            "fire(box, 'input'); fire(box, 'change'); out.push(shows());",
        )

        assert shown == ["9 s", "75 100"]

    def test_a_note_types_own_values_are_drawn_while_it_is_open(self, run_in_page):
        opened, left = self._open(
            run_in_page,
            "const own = ANSWERS.open.fields.filter((f) =>"
            " f.key === 'delay_question_seconds')[0]; own.value = 27;",
            _edit(),
            "out.push(shows()); fire(back, 'click'); out.push(shows());",
        )

        assert opened == ["27 s", "90 100"] and left == ["3 s", "50 100"]
