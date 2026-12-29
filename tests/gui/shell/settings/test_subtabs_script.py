"""A view's sub-tabs (TODO 82, 83), in the shipped page script: Voice Answer's "On the answer"
split into "Your answer", "Both rounds", "Round 1", "Round 2", "Sounds" and "Advanced".

The page script is run whole on the shared fake DOM, with the panel harness of
``test_panel_script``: Voice Answer's real panel payload is opened in its pane, and what the
tabs show, dim, grey, remember and save is read back from what was drawn.
"""

from __future__ import annotations

import json

import pytest

from omnia.gui.shell.kit.assets import read_asset
from omnia.gui.shell.settings import document as settings_html
from omnia.gui.shell.settings.form import panel_payload
from omnia.plugins.reviewing.voice_answer import VoiceAnswerPlugin
from tests.gui.shell.settings.test_note_types_script import (
    _PANE,
    _bridge,
    _edit,
    _note_type_payload,
    _view,
)
from tests.gui.shell.settings.test_panel_script import _PAGE, _READ, _open, _script


@pytest.fixture
def voice_payload() -> dict:
    return panel_payload(
        plugin_id="va",
        name="Voice Answer",
        fields=VoiceAnswerPlugin().config_schema(),
        values={},
    )


#: Reading and driving the tabs as a learner sees them.
_TABS = """
function strip() { return fields.querySelector('.omnia-subtabs'); }
function sides() {
  return fields.querySelector('.omnia-field-views').querySelectorAll('.omnia-seg-btn');
}
function subtab(index) { return strip().querySelectorAll('.omnia-seg-btn')[index]; }
function tabsSeen() {
  return {hidden: strip().hidden === true,
    tabs: strip().querySelectorAll('.omnia-seg-btn').map(function (b) {
      return [b.textContent, b.getAttribute('aria-pressed'), b.hasAttribute('data-dimmed')];
    })};
}
function rowOfKey(key) {
  return fields.querySelectorAll('.omnia-field').filter(function (row) {
    return row.getAttribute('data-key') === key;
  })[0];
}
function seen(key) {
  const row = rowOfKey(key);
  const reason = row.querySelector('.omnia-field-reason');
  return {tabOff: row.hasAttribute('data-subtab-off'), viewOff: row.hasAttribute('data-view-off'),
    hidden: row.hidden === true, across: row.hasAttribute('data-across-off'),
    depth: Number(row.getAttribute('data-depth') || 0),
    reason: reason && !reason.hidden ? reason.textContent : ''};
}
function flip(key, on) {
  const box = rowOfKey(key).querySelector('.omnia-switch').querySelector('input');
  box.checked = on;
  fire(box, 'change');
}
"""

#: A viewer's own storage.
_STORAGE = """
const stored = {};
window.localStorage = {
  getItem: function (k) { return k in stored ? stored[k] : null; },
  setItem: function (k, v) { stored[k] = String(v); },
};
"""

_YOUR_ANSWER = ("say_verdict", "move_on_when_right", "say_again_when_wrong")
_BOTH_ROUNDS = ("done_mode", "done_aloud", "done_aloud_result")
_MOVE_ON = ("done_enabled", "done_answer_by", "done_items", "done_tries")
_ROUND_2 = ("done2_enabled", "done2_answer_by", "done2_items", "done2_tries")
_SOUNDS = ("done_aloud_make_sounds",)
_ADVANCED = ("retry_told_by", "speak_at_once")


def _seen_all(keys: tuple[str, ...]) -> str:
    return "out.push({" + ",".join(f"{key}: seen('{key}')" for key in keys) + "});"


def _run(run_in_page, payload: dict, *steps: str) -> list:
    return run_in_page(_PAGE, _script(), _READ, _open(payload), _TABS, *steps)


class TestTheTabs:
    def test_drawn_under_the_view_switch_shown_only_on_the_answer(
        self, run_in_page, voice_payload
    ):
        question, answer = _run(
            run_in_page,
            voice_payload,
            "out.push(tabsSeen());",
            "fire(sides()[1], 'click'); out.push(tabsSeen());",
        )

        assert question["hidden"] is True
        assert answer["hidden"] is False
        # Opens on the first; the four whose switch is off (by default) are dimmed.
        assert answer["tabs"] == [
            ["Your answer", "true", False],
            ["Both rounds", "false", True],
            ["Round 1", "false", True],
            ["Round 2", "false", True],
            ["Sounds", "false", True],
            ["Advanced", "false", False],
        ]

    def test_it_sits_right_under_the_mode_row(self, run_in_page, voice_payload):
        (after,) = _run(
            run_in_page,
            voice_payload,
            "const mode = rowOfKey('mode');"
            "const around = mode.parentNode.children;"
            "out.push(around[around.indexOf(mode) + 1].className);",
        )

        assert after == "omnia-subtabs"

    def test_each_row_is_on_its_tab_and_switching_shows_one_tab_at_a_time(
        self, run_in_page, voice_payload
    ):
        keys = _YOUR_ANSWER + _BOTH_ROUNDS + _MOVE_ON + _ROUND_2 + _SOUNDS + _ADVANCED
        first, both, second, third, fourth, fifth = _run(
            run_in_page,
            voice_payload,
            "flip('done_enabled', true);"
            "fire(sides()[1], 'click');" + _seen_all(keys),
            "fire(subtab(1), 'click');" + _seen_all(keys),
            "fire(subtab(2), 'click');" + _seen_all(keys),
            "fire(subtab(3), 'click');" + _seen_all(keys),
            "fire(subtab(4), 'click');" + _seen_all(keys),
            "fire(subtab(5), 'click');" + _seen_all(keys),
        )

        def shown(drawn: dict) -> set[str]:
            return {key for key, row in drawn.items() if not row["tabOff"]}

        assert shown(first) == set(_YOUR_ANSWER)
        assert shown(both) == set(_BOTH_ROUNDS)
        assert shown(second) == set(_MOVE_ON)
        assert shown(third) == set(_ROUND_2)
        assert shown(fourth) == set(_SOUNDS)
        assert shown(fifth) == set(_ADVANCED)

    def test_switching_tabs_saves_nothing(self, run_in_page, voice_payload):
        (count,) = _run(
            run_in_page,
            voice_payload,
            "fire(sides()[1], 'click'); fire(subtab(4), 'click');"
            "tick(); tick(); saveNow(); out.push(saves().length);",
        )

        assert count == 0

    def test_a_tab_is_dimmed_while_its_switch_and_the_ones_above_it_are_off(
        self, run_in_page, voice_payload
    ):
        dimmed = "out.push(tabsSeen().tabs.map(function (tab) { return tab[2]; }));"
        off, moving, aloud, off_again = _run(
            run_in_page,
            voice_payload,
            "fire(sides()[1], 'click');" + dimmed,
            "flip('done_enabled', true);" + dimmed,
            "flip('done_aloud', true);" + dimmed,
            # Speak aloud is still on, but under a switch that is off: Sounds dims again.
            "flip('done_enabled', false);" + dimmed,
        )

        assert off == [False, True, True, True, True, False]
        assert moving == [False, False, False, True, True, False]
        assert aloud == [False, False, False, True, False, False]
        assert off_again == [False, True, True, True, True, False]

    def test_the_question_view_is_unaffected(self, run_in_page, voice_payload):
        keys = ("listen_after_seconds", "end_silence_seconds", "question_overlap")
        (drawn,) = _run(
            run_in_page,
            voice_payload,
            "fire(sides()[1], 'click'); fire(subtab(4), 'click');"
            "fire(sides()[0], 'click');" + _seen_all(keys),
        )

        assert {key: row["tabOff"] or row["viewOff"] for key, row in drawn.items()} == {
            key: False for key in keys
        }


class TestRemembered:
    def test_the_tab_picked_is_remembered_in_this_viewer(
        self, run_in_page, voice_payload
    ):
        (kept,) = run_in_page(
            _PAGE,
            _STORAGE,
            _script(),
            _READ,
            _open(voice_payload),
            _TABS,
            "fire(sides()[1], 'click'); fire(subtab(4), 'click');"
            "out.push(stored['omnia.settings.subtab']);",
        )

        assert json.loads(kept) == {"mode=answer": "sounds"}

    def test_a_form_opens_on_the_tab_remembered(self, run_in_page, voice_payload):
        (tabs,) = run_in_page(
            _PAGE,
            _STORAGE,
            "stored['omnia.settings.subtab'] = JSON.stringify({'mode=answer': 'both_rounds'});",
            _script(),
            _READ,
            _open(voice_payload),
            _TABS,
            "fire(sides()[1], 'click'); out.push(tabsSeen().tabs.map(function (t) {"
            " return t[1]; }));",
        )

        assert tabs == ["false", "true", *["false"] * 4]

    @pytest.mark.parametrize(
        "storage",
        [
            "window.localStorage = undefined;",
            "const stored = {};"
            "window.localStorage = {getItem: function () { return 'not json'; },"
            " setItem: function () { throw new Error('full'); }};",
            "const stored = {};"
            "window.localStorage = {getItem: function () {"
            " return JSON.stringify({'mode=answer': 'gone'}); },"
            " setItem: function () {}};",
        ],
    )
    def test_without_storage_or_a_tab_it_knows_it_opens_on_the_first_and_still_switches(
        self, run_in_page, voice_payload, storage
    ):
        opened, switched = run_in_page(
            _PAGE,
            storage,
            _script(),
            _READ,
            _open(voice_payload),
            _TABS,
            "fire(sides()[1], 'click'); out.push(tabsSeen().tabs.map(function (t) {"
            " return t[1]; }));",
            "fire(subtab(1), 'click'); out.push(tabsSeen().tabs.map(function (t) {"
            " return t[1]; }));",
        )

        assert opened == ["true", *["false"] * 5]
        assert switched == ["false", "true", *["false"] * 4]


class TestRowsInATab:
    def test_a_switchs_children_hide_and_indent_inside_a_tab(
        self, run_in_page, voice_payload
    ):
        keys = ("done_enabled", "done_items", "done_answer_by", "done_typed_reviews")
        off, on = _run(
            run_in_page,
            voice_payload,
            "fire(sides()[1], 'click'); fire(subtab(2), 'click');" + _seen_all(keys),
            "flip('done_enabled', true);" + _seen_all(keys),
        )

        assert [off[key]["hidden"] for key in keys] == [False, True, True, True]
        assert [on[key]["hidden"] for key in keys] == [False, False, False, True]
        assert on["done_enabled"]["depth"] == 1
        assert on["done_items"]["depth"] == 2
        assert on["done_typed_reviews"]["depth"] == on["done_answer_by"]["depth"] + 1

    def test_one_line_stands_for_the_shared_rows_while_round_one_is_off(
        self, run_in_page, voice_payload
    ):
        steps = (
            "const line = fields.querySelector('.omnia-subtab-off');"
            "out.push({line: line.hidden ? '' : line.textContent,"
            " mode: seen('done_mode').tabOff, tab: tabsSeen().tabs[1][1]});"
        )
        off, on, elsewhere = _run(
            run_in_page,
            voice_payload,
            "fire(sides()[1], 'click'); fire(subtab(1), 'click'); (function () {"
            + steps
            + "})();",
            "flip('done_enabled', true); (function () {" + steps + "})();",
            "flip('done_enabled', false); fire(subtab(2), 'click'); (function () {"
            + steps
            + "})();",
        )

        assert off["mode"] is True and off["line"] == (
            "Nothing here yet: turn on “Round 1: say a word to move on” in Round 1 first."
        )
        assert (on["mode"], on["line"]) == (False, "")
        assert elsewhere["line"] == ""

    def test_a_row_whose_switch_is_on_another_tab_is_greyed_naming_the_first_to_turn_on(
        self, run_in_page, voice_payload
    ):
        steps = "out.push(seen('done_aloud_make_sounds'));"
        everything_off, moving, aloud, result = _run(
            run_in_page,
            voice_payload,
            "fire(sides()[1], 'click'); fire(subtab(4), 'click');" + steps,
            "flip('done_enabled', true);" + steps,
            "flip('done_aloud', true);" + steps,
            "flip('done_aloud_result', true);" + steps,
        )

        # Never hidden, on its own tab under the view switch (one level), greyed with why.
        assert everything_off["hidden"] is False and everything_off["tabOff"] is False
        assert everything_off["depth"] == 1
        assert everything_off["across"] is True
        assert everything_off["reason"] == (
            "Turn on “Round 1: say a word to move on” in Round 1 to use this"
        )
        assert moving["reason"] == (
            "Turn on “Speak aloud with the items” in Both rounds to use this"
        )
        assert aloud["reason"] == (
            "Turn on “Say the result and the item” in Both rounds to use this"
        )
        assert (result["across"], result["reason"]) == (False, "")

    def test_a_greyed_row_is_still_saved_as_it_is(self, run_in_page, voice_payload):
        (sent,) = _run(
            run_in_page,
            voice_payload,
            "fire(sides()[1], 'click'); fire(subtab(4), 'click');"
            "flip('done_aloud_make_sounds', true); tick(); tick(); saveNow();"
            "out.push(JSON.parse(saves().slice(-1)[0].slice(6)).data.values);",
        )

        assert sent["done_aloud_make_sounds"] is True

    def test_the_page_greys_it_and_sets_another_tabs_rows_aside(self):
        sheet = read_asset(settings_html.__file__, "web", "page.css")

        assert ".omnia-field[data-subtab-off] { display: none; }" in sheet
        assert ".omnia-subtabs[hidden] { display: none; }" in sheet
        assert ".omnia-subtabs .omnia-seg-btn[data-dimmed] { opacity: .5; }" in sheet
        assert ".omnia-field[data-across-off] .omnia-field-label," in sheet


class TestSearch:
    def test_a_hit_on_another_tab_puts_its_view_and_tab_on_screen(
        self, run_in_page, voice_payload
    ):
        index = [
            {
                "label": "Make missing sounds with TTS",
                "where": "Voice Answer › Listening",
                "pane": "va",
                "key": "done_aloud_make_sounds",
            }
        ]
        (found,) = run_in_page(
            _PAGE,
            "window.__OMNIA_SEARCH = " + json.dumps(index) + ";",
            _script(),
            _READ,
            _open(voice_payload),
            _TABS,
            "const box = document.getElementById('omnia-search');"
            "box.value = 'missing sounds'; fire(box, 'input');"
            "fire(box, 'keydown', {key: 'Enter'});"
            "out.push([sides()[1].getAttribute('aria-pressed'), tabsSeen(),"
            " seen('done_aloud_make_sounds'),"
            " rowOfKey('done_aloud_make_sounds').classList.contains('omnia-flash')]);",
        )

        side, tabs, row, flashed = found
        assert side == "true"
        assert [tab[1] for tab in tabs["tabs"]] == [*["false"] * 4, "true", "false"]
        assert not row["tabOff"] and not row["viewOff"]
        assert flashed is True


#: The note type's form, its tabs and rows read and driven as on the feature's own page; Reset
#: answered with the form drawn again.
_NT_TABS = """
ANSWERS.render = ANSWERS.open;
function strip() { return ntFields.querySelector('.omnia-subtabs'); }
function sides() {
  return ntFields.querySelector('.omnia-field-views').querySelectorAll('.omnia-seg-btn');
}
function subtab(index) { return strip().querySelectorAll('.omnia-seg-btn')[index]; }
function pressed() {
  return [sides()[1].getAttribute('aria-pressed')].concat(
    strip().querySelectorAll('.omnia-seg-btn').map(function (b) {
      return b.getAttribute('aria-pressed'); }));
}
function ntSeen(key) {
  const row = ntRow(key);
  return {tabOff: row.hasAttribute('data-subtab-off'), hidden: row.hidden === true,
    inert: !!row.querySelector('.omnia-ctl').inert,
    checked: row.querySelector('.omnia-switch').querySelector('input').checked};
}
function ntFlip(key, on) {
  const box = ntRow(key).querySelector('.omnia-switch').querySelector('input');
  box.checked = on;
  fire(box, 'change');
}
"""


class TestInANoteTypesForm:
    """The same tabs on a note type's or card's form: open to click while viewing (the rows
    stay read-only), and while editing the changed mark, Save and Reset work on any tab.
    """

    def _run(self, run_in_page, opening: str, *steps: str) -> list:
        opened = _note_type_payload(
            {"done_enabled": True, "done_aloud": True}, "voice_answer"
        )
        return run_in_page(
            _PAGE,
            _STORAGE,
            _PANE,
            _script(),
            _bridge(opened),
            opening,
            _NT_TABS,
            *steps,
        )

    def test_viewing_switches_tabs_and_takes_no_input(self, run_in_page):
        before, after = self._run(
            run_in_page,
            _view(),
            "fire(sides()[1], 'click'); fire(subtab(2), 'click');"
            "out.push([pressed(), ntSeen('done_word_too')]);",
            "actOnEveryControl(); out.push([pressed(), ntSeen('done_word_too')]);",
        )

        tabs, row = before
        assert tabs == ["true", "false", "false", "true", *["false"] * 3]
        assert row == {"tabOff": False, "hidden": False, "inert": True, "checked": True}
        assert after == before

    def test_editing_marks_a_row_on_a_tab_and_saves_it(self, run_in_page):
        marked, saves = self._run(
            run_in_page,
            _edit(),
            "fire(sides()[1], 'click'); fire(subtab(2), 'click');"
            "ntFlip('done_word_too', false); out.push(state().marked);",
            "tick();"
            " out.push(sent('note-type', 'save').map(function (m) { return m.data; }));",
        )

        assert "done_word_too" in marked
        assert saves[0]["values"]["done_word_too"] is False
        assert saves[0]["values"]["done_enabled"] is True

    def test_reset_draws_the_form_again_on_the_same_view_and_tab(self, run_in_page):
        (after,) = self._run(
            run_in_page,
            _edit(),
            "fire(sides()[1], 'click'); fire(subtab(2), 'click');"
            "ntFlip('done_word_too', false);"
            "fire(ntRow('done_word_too').querySelector('.omnia-nt-reset'), 'click');"
            "out.push([pressed(), ntSeen('done_word_too'),"
            " sent('note-type', 'render').length]);",
        )

        tabs, row, renders = after
        assert renders == 1
        assert tabs == ["true", "false", "false", "true", *["false"] * 3]
        # Drawn again from Python's payload: the note type's value, on screen.
        assert row["tabOff"] is False and row["checked"] is True
