"""A feature's settings for one note type (06-note-types), in the shipped page script.

The page script is run whole on the shared fake DOM (``tests/fake_dom.js``), with the panel
harness of ``test_panel_script``: Auto Flip's pane opens with its real form, its Note types button
opens the popover, and the note type's page is Python's own payload (:class:`NoteTypePanel`):
the whole form, read-only in view mode, and in edit mode with only the rows a note type may
have its own of taking input. The fake DOM lands no event inside an ``inert`` node, as a
browser does, so "read-only" is checked by acting on the controls.
"""

from __future__ import annotations

import json
from typing import Optional

import pytest

import omnia.plugins  # noqa: F401 — registers the plugins
from omnia.core.components.config.repository import ConfigRepository
from omnia.core.components.config.schema import schema_from_model
from omnia.core.components.config.storage import ConfigLoader
from omnia.core.registry import get_registered
from omnia.gui.shell.settings.form import panel_payload
from omnia.gui.shell.settings.form.choices.model import ModelChoices
from omnia.gui.shell.settings.note_types import NoteTypePanel
from omnia.plugins.reviewing.auto_flip import AutoFlipPlugin
from omnia.plugins.reviewing.auto_flip.config import AutoFlipSettings
from tests.gui.model_menu_page import MENU_STEPS
from tests.gui.shell.settings.test_panel_script import _PAGE, _script

#: Auto Flip's pane as the page draws it, with the Note types button and note-type mode's
#: hidden banner and form (``Panes._note_types_button``, ``Panes._note_type_html``).
_PANE = """
const ntButton = make(view, "button", {class: "omnia-nt-button", "data-id": "va",
  "aria-expanded": "false"});
const badge = make(ntButton, "span", {class: "omnia-nt-badge"});
const banner = make(view, "div", {class: "omnia-nt-banner", "data-nt-banner": "va"});
banner.hidden = true;
make(banner, "span", {class: "omnia-nt-editing"});
const offNote = make(banner, "span", {class: "omnia-nt-off"});
offNote.hidden = true;
const startEdit = make(banner, "button", {class: "omnia-nt-start-edit"});
const back = make(banner, "button", {class: "omnia-nt-back"});
const ntFields = make(view, "div", {class: "omnia-config-fields omnia-nt-fields",
  "data-nt-fields": "va"});
ntFields.hidden = true;
// The page of the feature's own under its form (06-embed), as Auto Flip's decks page sits.
const pageFrame = make(view, "iframe", {class: "omnia-embed-frame omnia-embed-fit",
  "data-embed": "va"});
function sent(op, action) {
  return calls.map(function (m) { return JSON.parse(m.slice(6)); }).filter(function (m) {
    return m.op === op && (!action || m.data.action === action);
  });
}
function state() {
  return {
    mode: view.getAttribute("data-nt"),
    banner: banner.hidden,
    fields: ntFields.hidden,
    editing: banner.querySelector(".omnia-nt-editing").textContent,
    saved: sent("note-type", "save").length,
    edit: startEdit.hidden,
    marked: ntFields.querySelectorAll(".omnia-field").filter(function (row) {
      return row.hasAttribute("data-overridden");
    }).map(function (row) { return row.getAttribute("data-key"); }),
  };
}
function pickSemiAuto() {
  fire(ntFields.querySelectorAll(".omnia-choice")[1], "click");
}
function ntRow(key) {
  return ntFields.querySelectorAll(".omnia-field").filter(function (row) {
    return row.getAttribute("data-key") === key;
  })[0];
}
function readOnly(key) {
  const row = ntRow(key);
  const note = row.querySelector(".omnia-nt-same");
  return [!!row.querySelector(".omnia-ctl").inert, note ? note.textContent : null,
          !!row.querySelector(".omnia-nt-reset")];
}
// Everything the note type's form shows, from its DOM (the form itself is the page's own):
// each node's classes, attributes, value, check, style and text.
// Everything drawn in the note type's form but this computer's rows (`perMachine`), which take
// input in either mode (TestThisComputersRows).
function ntValues() {
  return JSON.stringify(ntFields.all().filter(function (n) {
    const row = n.closest(".omnia-field");
    return !row || !row.querySelector(".omnia-nt-machine");
  }).map(function (n) {
    return [n.className, n.attrs, n.value, n.checked, n.style, n._text, n.hidden];
  }));
}
// Act on every part of every control of the note type's form as a user would: press, drag,
// click, type a key. Nothing is typed into a box: a script can write an inert box, a user not.
function actOnEveryControl() {
  ntFields.querySelectorAll(".omnia-ctl").forEach(function (ctl) {
    [ctl].concat(ctl.all()).forEach(function (part) {
      ["pointerdown", "mousedown", "pointermove", "pointerup", "click", "input", "change"]
        .forEach(function (type) { fire(part, type, {clientX: 400, pointerId: 1, button: 0}); });
      ["ArrowRight", "ArrowUp", " ", "Enter", "End"].forEach(function (key) {
        fire(part, "keydown", {key: key});
      });
    });
  });
}
"""

_LISTING = {
    "rows": [
        {
            "id": "7",
            "card": "",
            "name": "Vocab",
            "label": "Vocab",
            "missing": False,
            "differs": 1,
            "stored": True,
        },
        {
            "id": "7",
            "card": "word2mean",
            "name": "Vocab",
            "label": "Vocab › word2mean",
            "missing": False,
            "differs": 0,
            "stored": True,
            "enabled": False,
        },
        {
            "id": "99",
            "card": "",
            "name": "Gone",
            "label": "Gone",
            "missing": True,
            "differs": 2,
            "stored": True,
        },
        {
            "id": "8",
            "card": "",
            "name": "Pairs",
            "label": "Pairs",
            "missing": False,
            "differs": 0,
            "stored": False,
        },
        {
            "id": "8",
            "card": "b",
            "name": "Pairs",
            "label": "Pairs › b",
            "missing": True,
            "differs": 0,
            "stored": True,
        },
    ],
    "addable": [
        {"id": "42", "card": "", "label": "Basic"},
        {"id": "7", "card": "mean2word", "label": "Vocab › mean2word"},
    ],
    "count": 4,
}


def _note_type_payload(
    override: dict,
    plugin_id: Optional[str] = None,
    card: str = "",
    models: Optional[ModelChoices] = None,
) -> dict:
    fields = (
        get_registered()[plugin_id]().config_schema()
        if plugin_id
        else schema_from_model(AutoFlipSettings)
    )
    return NoteTypePanel(fields, {}, override).payload(
        plugin_id="va",
        name="Auto Flip",
        note_type={
            "id": "7",
            "card": card,
            "name": "Vocab",
            "label": "Vocab › " + card if card else "Vocab",  # i18n: keep
            "parent": False,
        },
        stored=bool(override),
        models=models,
    )


#: The features with settings a note type may have its own of (``per_note_type``).
_PER_NOTE_TYPE = (
    "auto_flip",
    "audio_speed",
    "answer_grading",
    "overdue_guard",
    "voice_answer",
)


def _bridge(opened: Optional[dict] = None) -> str:
    """Answer each op the way Python does; ``open-pane`` with Auto Flip's real form."""
    pane = panel_payload(
        plugin_id="va",
        name="Auto Flip",
        fields=AutoFlipPlugin().config_schema(),
        values={},
    )
    answers = {
        "open-pane": pane,
        "list": _LISTING,
        "open": opened if opened is not None else _note_type_payload({}),
        "save": {"count": 2, "stored": True, "saved": "Vocab"},
    }
    return (
        "const ANSWERS = " + json.dumps(answers) + ";\n"
        "pycmd = function (msg, cb) {\n"
        "  calls.push(msg);\n"
        "  const m = JSON.parse(msg.slice(6));\n"
        "  const key = m.op === 'note-type' ? m.data.action : m.op;\n"
        "  if (cb) { cb(ANSWERS[key] || {}); }\n"
        "};\n"
        "fire(configure, 'click');\n"
    )


def _run(run_in_page, *steps: str) -> list:
    return run_in_page(_PAGE, _PANE, _script(), _bridge(), *steps)


def _edit() -> str:
    """Open the popover, then Edit the first row (Vocab)."""
    return (
        "fire(ntButton, 'click');\n"
        "fire(document.querySelector('.omnia-nt-edit'), 'click');\n"
    )


def _view() -> str:
    """Open the popover, then click the first row's name (Vocab)."""
    return (
        "fire(ntButton, 'click');\n"
        "fire(document.querySelector('.omnia-nt-row-name'), 'click');\n"
    )


class TestThePopover:
    def test_the_button_lists_the_rows(self, run_in_page):
        (rows,) = _run(
            run_in_page,
            "fire(ntButton, 'click');",
            "out.push(document.querySelector('.omnia-nt-list').children.map(function (r) {"
            " return [r.className, r.getAttribute('data-name'),"
            " r.hasAttribute('data-missing'), !!r.querySelector('.omnia-nt-edit'),"
            " r.querySelector('.omnia-nt-row-note')"
            " ? r.querySelector('.omnia-nt-row-note').textContent : null]; }));",
        )

        assert rows == [
            ["omnia-nt-row", "Vocab", False, True, "1 value differs from the default"],
            [
                "omnia-nt-row omnia-nt-row--card",
                "Vocab › word2mean",
                False,
                True,
                "Same as the default",
            ],
            ["omnia-nt-row", "Gone", True, False, "Not in this collection"],
            ["omnia-nt-group", "Pairs", False, False, None],
            [
                "omnia-nt-row omnia-nt-row--card",
                "Pairs › b",
                True,
                False,
                "Not in this note type",
            ],
        ]

    def test_a_second_press_closes_it(self, run_in_page):
        open_, closed = _run(
            run_in_page,
            "fire(ntButton, 'click'); out.push(ntButton.getAttribute('aria-expanded'));",
            "fire(ntButton, 'click');"
            " out.push(document.querySelectorAll('.omnia-nt-pop').length);",
        )

        assert (open_, closed) == ("true", 0)


def _opened() -> str:
    """Push which note types were opened, the pane's mode and whether the popover is open."""
    return (
        "out.push([sent('note-type', 'open').map(function (m) { return m.data.noteType; }),"
        " state().mode, document.querySelectorAll('.omnia-nt-pop').length]);"
    )


class TestOpening:
    def test_a_click_on_the_rows_name_views_it(self, run_in_page):
        (opened,) = _run(run_in_page, _view(), _opened())

        assert opened == [["7"], "view", 0]

    def test_a_click_on_the_row_views_it(self, run_in_page):
        (opened,) = _run(
            run_in_page,
            "fire(ntButton, 'click');"
            " fire(document.querySelector('.omnia-nt-row'), 'click');",
            _opened(),
        )

        assert opened == [["7"], "view", 0]

    def test_the_rows_edit_edits_it_opened_once(self, run_in_page):
        (opened,) = _run(run_in_page, _edit(), _opened())

        assert opened == [["7"], "edit", 0]

    def test_a_missing_note_type_opens_nothing_and_remove_only_removes(
        self, run_in_page
    ):
        (sent_,) = _run(
            run_in_page,
            "fire(ntButton, 'click');"
            " fire(document.querySelectorAll('.omnia-nt-row')[2], 'click');"
            " fire(document.querySelectorAll('.omnia-nt-remove')[3], 'click');"
            " out.push([sent('note-type', 'open').length,"
            " sent('note-type', 'remove').map(function (m) {"
            " return [m.data.noteType, m.data.card]; })]);",
        )

        assert sent_ == [0, [["8", "b"]]]

    def test_a_card_row_opens_its_card(self, run_in_page):
        (opened,) = _run(
            run_in_page,
            "fire(ntButton, 'click');"
            " fire(document.querySelectorAll('.omnia-nt-edit')[1], 'click');"
            " out.push(sent('note-type', 'open').map(function (m) {"
            " return [m.data.noteType, m.data.card]; }));",
        )

        assert opened == [["7", "word2mean"]]

    def test_the_group_heading_opens_nothing(self, run_in_page):
        (count,) = _run(
            run_in_page,
            "fire(ntButton, 'click');"
            " fire(document.querySelector('.omnia-nt-group'), 'click');"
            " out.push(sent('note-type', 'open').length);",
        )

        assert count == 0

    def test_add_a_note_type_edits_the_one_picked(self, run_in_page):
        (opened,) = _run(
            run_in_page,
            "fire(ntButton, 'click');"
            " const adder = document.querySelector('.omnia-map-add-input');"
            " adder.value = ''; fire(adder, 'click');"
            " fire(document.querySelector('.omnia-drop-item'), 'click');",
            _opened(),
        )

        assert opened == [["42"], "edit", 0]


class TestViewMode:
    def test_the_banner_says_viewing_with_edit_and_back(self, run_in_page):
        stored = _note_type_payload({"mode": "auto"})
        (shown,) = run_in_page(
            _PAGE,
            _PANE,
            _script(),
            _bridge(stored),
            _view(),
            "out.push(Object.assign(state(), {edit: startEdit.textContent,"
            " editHidden: startEdit.hidden}));",
        )

        assert shown["editHidden"] is False

        assert (shown["editing"], shown["edit"]) == ("Viewing Vocab", "Edit")
        assert shown["banner"] is False and shown["fields"] is False

    def test_a_scope_with_nothing_of_its_own_uses_the_default_and_is_customised(
        self, run_in_page
    ):
        (shown,) = _run(
            run_in_page,
            _view(),
            "out.push(Object.assign(state(), {edit: startEdit.textContent}));",
        )

        assert shown["editing"] == "Vocab uses the default settings"
        assert shown["edit"] == "Customise"

    def test_a_card_under_a_customised_note_type_uses_its_settings(self, run_in_page):
        card = _note_type_payload({}, card="word2mean")
        card["noteType"]["parent"] = True
        (shown,) = run_in_page(
            _PAGE, _PANE, _script(), _bridge(card), _view(), "out.push(state());"
        )

        assert shown["editing"] == "Vocab › word2mean uses Vocab's settings"

    def test_every_row_of_the_default_form_is_drawn_in_order(self, run_in_page):
        default, mode = _run(
            run_in_page,
            "out.push(fields.querySelectorAll('.omnia-field').map(function (r) {"
            " return r.getAttribute('data-key'); }));",
            _view() + "out.push(ntFields.querySelectorAll('.omnia-field').map("
            "function (r) { return r.getAttribute('data-key'); }));",
        )

        assert mode == default
        assert "wait_for_audio" in mode and "show_timer" in mode

    def test_every_row_is_read_only_with_no_note_and_no_reset(self, run_in_page):
        shared, own = _run(
            run_in_page,
            _view(),
            "out.push(readOnly('wait_for_audio'));",
            "out.push(readOnly('mode'));",
        )

        assert shared == [True, None, False]
        assert own == [True, None, False]

    def test_a_value_of_its_own_is_still_marked(self, run_in_page):
        stored = json.dumps(_note_type_payload({"mode": "semi_auto"}))
        (shown,) = run_in_page(
            _PAGE,
            _PANE,
            _script(),
            _bridge(json.loads(stored)),
            _view(),
            "out.push(state().marked);",
        )

        assert shown == ["mode"]

    def test_the_banners_edit_makes_the_own_rows_editable(self, run_in_page):
        (shown,) = _run(
            run_in_page,
            _view(),
            "fire(startEdit, 'click');"
            " out.push([state().mode, state().editing, readOnly('mode'),"
            " readOnly('wait_for_audio'), state().edit]);",
        )

        assert shown == [
            "edit",
            "Editing for Vocab",
            [False, None, True],
            [True, "Same for every note type", False],
            True,
        ]

    def test_the_page_under_the_form_is_read_only_until_back(self, run_in_page):
        viewing, editing, outside = _run(
            run_in_page,
            _view(),
            "out.push([!!pageFrame.inert,"
            " document.querySelectorAll('.omnia-nt-page-note').length]);",
            "fire(startEdit, 'click'); out.push([!!pageFrame.inert,"
            " document.querySelector('.omnia-nt-page-note').textContent]);",
            "fire(back, 'click'); out.push([!!pageFrame.inert,"
            " document.querySelectorAll('.omnia-nt-page-note').length]);",
        )

        assert viewing == [True, 0]
        assert editing == [True, "Same for every note type"]
        assert outside == [False, 0]


def _saved_outside(field: dict) -> list[str]:
    """The keys a shared row that takes input on a note type's page saves (`savedOutside`)."""
    if field.get("perMachine"):
        return [field["key"]]
    if field["control"] != "model_source" or field["overridable"]:
        return []
    return [k for k in (field["key"], field["providerKey"], field.get("modeKey")) if k]


class TestReadOnlyControls:
    """Every control kind of the four features' forms takes no input where it is read-only."""

    @pytest.mark.parametrize("plugin_id", _PER_NOTE_TYPE)
    def test_view_mode_takes_no_input_on_any_control(self, run_in_page, plugin_id):
        opened = _note_type_payload({}, plugin_id)
        machine = {key for f in opened["fields"] for key in _saved_outside(f)}
        kinds, inert, before, after, written = run_in_page(
            _PAGE,
            _PANE,
            _script(),
            _bridge(opened),
            _view(),
            "out.push(ntFields.querySelectorAll('.omnia-field').map(function (r) {"
            " return r.getAttribute('data-control'); }));",
            "out.push(ntFields.querySelectorAll('.omnia-field').filter(function (r) {"
            " return !r.parentNode.closest('.omnia-ctl')"
            " && !r.querySelector('.omnia-nt-machine');"
            " }).every(function (r) { return !!r.querySelector('.omnia-ctl').inert; }));",
            "out.push(ntValues()); actOnEveryControl(); tick(); tick();",
            "out.push(ntValues());",
            # A save of this computer's rows only ever carries their keys.
            "out.push([sent('save-config').filter(function (m) {"
            " return Object.keys(m.data.values).some(function (k) {"
            f" return {json.dumps(sorted(machine))}.indexOf(k) < 0; }}); }}).length,"
            " sent('save-ai-choice').length,"
            " sent('note-type', 'save').length]);",
        )

        assert kinds  # the whole form is drawn
        assert inert is True
        assert after == before
        assert written == [0, 0, 0]

    @pytest.mark.parametrize("plugin_id", _PER_NOTE_TYPE)
    def test_edit_mode_frees_only_the_own_rows(self, run_in_page, plugin_id):
        opened = _note_type_payload({}, plugin_id)
        # A note type's own rows take input, and so do this computer's (TestThisComputersRows).
        own = {
            f["key"]: f["overridable"] or bool(_saved_outside(f))
            for f in opened["fields"]
        }
        (rows,) = run_in_page(
            _PAGE,
            _PANE,
            _script(),
            _bridge(opened),
            _edit(),
            "out.push(ntFields.querySelectorAll('.omnia-field').filter(function (r) {"
            " return !r.parentNode.closest('.omnia-ctl');"
            " }).map(function (r) { return [r.getAttribute('data-key'),"
            " !!r.querySelector('.omnia-ctl').inert]; }));",
        )

        assert rows and {key: not inert for key, inert in rows} == own

    def test_shared_rows_take_no_input_in_edit_mode(self, run_in_page):
        (unchanged,) = _run(
            run_in_page,
            _edit(),
            "const shared = ntRow('wait_for_audio').querySelector('.omnia-ctl');"
            " const was = ntValues();"
            " [shared].concat(shared.all()).forEach(function (n) {"
            " fire(n, 'click'); fire(n, 'change'); });"
            " out.push([ntValues() === was, state().marked]);",
        )

        assert unchanged == [True, []]

    def test_no_global_save_is_ever_sent(self, run_in_page):
        (count,) = _run(
            run_in_page,
            _view(),
            "actOnEveryControl(); tick(); fire(startEdit, 'click');"
            " pickSemiAuto(); actOnEveryControl(); tick(); tick();"
            " saveNow(); tick();"
            " fire(back, 'click'); tick();"
            " out.push(saves().length);",
        )

        assert count == 0


#: Voice Answer's note-type form switched to "On the answer", and what its Say a word to move on
#: rows show: each one's key, whether it is hidden, how deep it sits, and the Mode's tabs.
_SAY_A_WORD = """
fire(ntFields.querySelector('.omnia-field-views').querySelectorAll('.omnia-seg-btn')[1],
  'click');
function tab(n) { return ntRow('done_mode').querySelectorAll('.omnia-seg-btn')[n]; }
function sayAWord() {
  return ntFields.querySelectorAll('.omnia-field').filter(function (r) {
    return (r.getAttribute('data-key') || '').indexOf('done_') === 0;
  }).map(function (r) {
    return [r.getAttribute('data-key'), r.hidden === true,
      Number(r.getAttribute('data-depth') || 0)];
  });
}
function tabs() {
  const mode = ntRow('done_mode');
  return [mode.getAttribute('data-control'), !!mode.querySelector('.omnia-ctl').inert,
    mode.querySelectorAll('.omnia-seg-btn').map(function (b) {
      return b.getAttribute('aria-pressed'); })];
}
"""


class TestTheModeOnTheAnswer:
    """A note type's Say a word to move on: drawn as the feature's own page draws it, its Mode's
    tabs read-only while viewing and freeing Start listening after under Auto while editing.
    """

    def _run(self, run_in_page, opening: str, *steps: str) -> list:
        opened = _note_type_payload({"done_enabled": True}, "voice_answer")
        for row in opened["fields"]:
            if row["key"] == "done_items":
                # As the note-type op draws it (``ItemSources.decorate``).
                row["scope"] = {"id": "va", "noteType": "7", "card": ""}
                row["skeletons"] = {}
                row["ruleSources"] = []
        return run_in_page(
            _PAGE, _PANE, _script(), _bridge(opened), opening, _SAY_A_WORD, *steps
        )

    def test_viewing_draws_the_same_order_and_takes_no_tab(self, run_in_page):
        before, after = self._run(
            run_in_page,
            _view(),
            "out.push([sayAWord(), tabs()]);",
            "fire(tab(0), 'click'); out.push([sayAWord(), tabs()]);",
        )

        rows, shown = before
        own_page = panel_payload(
            plugin_id="va",
            name="Voice Answer",
            fields=get_registered()["voice_answer"]().config_schema(),
            values={},
        )["fields"]
        assert [key for key, _hidden, _depth in rows] == [
            row["key"] for row in own_page if row["key"].startswith("done_")
        ]
        assert rows[:2] == [["done_enabled", False, 1], ["done_mode", False, 2]]
        assert shown == ["segmented", True, ["false", "true"]]
        assert after == before

    def test_editing_hides_start_listening_after_under_manual(self, run_in_page):
        auto, manual = self._run(
            run_in_page,
            _edit(),
            "out.push([sayAWord(), tabs()]);",
            "fire(tab(0), 'click'); out.push([sayAWord(), tabs()]);",
        )

        def seen(drawn: list, key: str) -> list:
            return next(row[1:] for row in drawn[0] if row[0] == key)

        assert auto[1] == ["segmented", False, ["false", "true"]]
        assert manual[1] == ["segmented", False, ["true", "false"]]
        assert seen(auto, "done_mode") == [False, 2]
        assert seen(auto, "done_listen_after_seconds") == [False, 3]
        assert seen(manual, "done_listen_after_seconds") == [True, 3]
        assert seen(auto, "done_end_silence_seconds") == [False, 2]
        assert seen(manual, "done_end_silence_seconds") == [False, 2]


#: The note type's "Say it again when it was wrong" row and its tick box (``companion``).
_TICK = """
function againRow() { return ntRow('say_again_when_wrong'); }
function tickBox() {
  return againRow().querySelector('.omnia-companion').querySelector('input');
}
function switchBox() { return againRow().querySelector('.omnia-switch').querySelector('input'); }
function tickSeen() {
  return {hidden: againRow().querySelector('.omnia-companion').hidden === true,
    inert: !!againRow().querySelector('.omnia-tick').inert, ticked: tickBox().checked};
}
"""


class TestATickBoxOnASwitchsRow:
    """A note type's "while the audio plays" box (TODO 77): drawn as on the feature's own page,
    read-only while viewing, and while editing marked with its row and saved as it changes.
    """

    def _run(self, run_in_page, opening: str, *steps: str) -> list:
        opened = _note_type_payload({"say_again_when_wrong": True}, "voice_answer")
        return run_in_page(
            _PAGE, _PANE, _script(), _bridge(opened), opening, _TICK, *steps
        )

    def test_viewing_shows_it_under_its_switch_and_takes_no_input(self, run_in_page):
        before, after = self._run(
            run_in_page,
            _view(),
            "out.push(tickSeen());",
            "actOnEveryControl(); out.push(tickSeen());",
        )

        assert before == {"hidden": False, "inert": True, "ticked": True}
        assert after == before

    def test_editing_marks_its_row_and_saves_it(self, run_in_page):
        shown, saves = self._run(
            run_in_page,
            _edit(),
            "const box = tickBox(); box.checked = false; fire(box, 'change');"
            "out.push([state().marked, state().saved]);",
            "tick();"
            " out.push(sent('note-type', 'save').map(function (m) { return m.data; }));",
        )

        marked, before = shown
        assert "say_again_when_wrong" in marked and before == 0
        assert saves[0]["values"]["say_again_overlap"] is False
        assert saves[0]["values"]["say_again_when_wrong"] is True

    def test_editing_it_hides_with_its_switch(self, run_in_page):
        (hidden,) = self._run(
            run_in_page,
            _edit(),
            "const sw = switchBox(); sw.checked = false; fire(sw, 'change');"
            "out.push(tickSeen().hidden);",
        )

        assert hidden is True


class TestTheItemsHidingTick:
    """ "Fields whose items move on [✓] Hide [3] s to recall them": the tick sits on the items'
    row's title line, read-only while viewing, and saved under its own key while editing.
    """

    def _run(self, run_in_page, opening: str, *steps: str) -> list:
        opened = _note_type_payload({"done_enabled": True}, "voice_answer")
        for row in opened["fields"]:
            if row["key"] == "done_items":
                # As the note-type op draws it (``ItemSources.decorate``).
                row["scope"] = {"id": "va", "noteType": "7", "card": ""}
                row["skeletons"] = {}
                row["ruleSources"] = []
        return run_in_page(
            _PAGE,
            _PANE,
            _script(),
            _bridge(opened),
            opening,
            "const itemsRow = ntRow('done_items');"
            " const hideTick = itemsRow.querySelector('.omnia-companion');"
            " const hideBox = hideTick.querySelector('input');",
            *steps,
        )

    def test_it_is_on_the_items_title_line(self, run_in_page):
        (seen,) = self._run(
            run_in_page,
            _view(),
            "out.push([hideTick.parentNode.className,"
            " hideTick.querySelector('.omnia-tick').textContent.trim(),"
            " !!hideBox.checked, !!hideTick.querySelector('.omnia-ctl').inert]);",
        )

        assert seen == ["omnia-field-head", "Hide", False, True]

    def test_ticked_while_editing_it_is_saved(self, run_in_page):
        (values,) = self._run(
            run_in_page,
            _edit(),
            "hideBox.checked = true; fire(hideBox, 'change'); tick();"
            " out.push(sent('note-type', 'save').pop().data.values);",
        )

        assert values["done_hide_items"] is True

    def test_its_seconds_follow_its_words_while_ticked(self, run_in_page):
        off, shown, values = self._run(
            run_in_page,
            _edit(),
            "const spin = hideTick.querySelector('.omnia-number--spin');"
            " const steps = spin.querySelectorAll('.omnia-stepper-btn');"
            " out.push(spin.hidden);"
            " hideBox.checked = true; fire(hideBox, 'change');"
            " out.push([spin.hidden, spin.querySelector('.omnia-stepper-num').value,"
            " spin.querySelector('.omnia-unit').textContent]);",
            "fire(steps[0], 'click'); tick();"
            " out.push(sent('note-type', 'save').pop().data.values);",
        )

        assert off is True
        assert shown == [False, "3", "s to recall them"]
        assert values["done_hide_seconds"] == 4


def _with_a_second_microphone() -> dict:
    """Voice Answer's note-type form, with a microphone to pick besides the system default."""
    opened = _note_type_payload({}, "voice_answer")
    for field in opened["fields"]:
        if field["key"] == "microphone":
            field["choices"] = ["", "USB mic"]
            field["choiceLabels"] = ["System default", "USB mic"]
    return opened


#: Pick "USB mic" in the note type's Microphone row.
_PICK_USB_MIC = (
    "const mic = ntRow('microphone');"
    "mic.querySelector('.omnia-drop').getBoundingClientRect = function () {"
    " return {top: 100, bottom: 130, left: 600, right: 820, width: 220}; };"
    "fire(mic.querySelector('.omnia-drop-btn'), 'click');"
    "fire(document.querySelector('.omnia-drop-floating')"
    ".querySelectorAll('.omnia-drop-item')[1], 'click'); tick();"
)


class TestThisComputersRows:
    """The microphone belongs to this computer: set on a note type's page, for the computer."""

    def test_noise_handling_is_a_note_types_own_and_the_microphone_is_not(self):
        fields = {f["key"]: f for f in _note_type_payload({}, "voice_answer")["fields"]}

        assert fields["noise_handling"]["overridable"] is True
        assert fields["voice_strictness"]["overridable"] is True
        assert fields["speech_threshold"]["overridable"] is True
        # A model is one choice for every note type (ADR-090).
        assert fields["vad_model"]["overridable"] is False
        assert fields["microphone"]["overridable"] is False
        assert fields["microphone"]["perMachine"] is True

    @pytest.mark.parametrize("mode", ["view", "edit"])
    def test_it_takes_input_and_saves_for_this_computer(self, run_in_page, mode):
        (seen,) = run_in_page(
            _PAGE,
            _PANE,
            _script(),
            _bridge(_with_a_second_microphone()),
            _view() if mode == "view" else _edit(),
            "const before = sent('save-config').length;",
            _PICK_USB_MIC,
            "const row = ntRow('microphone');"
            "out.push({inert: !!row.querySelector('.omnia-ctl').inert,"
            " note: row.querySelector('.omnia-nt-machine').textContent,"
            " saved: sent('save-config').slice(before).map(function (m) { return m.data; }),"
            " noteTypeSaves: sent('note-type', 'save').length});",
        )

        assert seen == {
            "inert": False,
            "note": "This computer, every note type",
            "saved": [{"id": "va", "values": {"microphone": "USB mic"}}],
            "noteTypeSaves": 0,
        }

    @pytest.mark.parametrize("mode", ["view", "edit"])
    def test_a_model_every_note_type_shares_is_picked_here_for_all_of_them(
        self, run_in_page, mode
    ):
        # Just downloaded, it is picked on the card's own page: the row was once locked there
        # and still looked like a button.
        opened = _note_type_payload({}, "voice_answer")
        field = next(f for f in opened["fields"] if f["key"] == "vad_model")
        field["sources"]["providers"] = [
            {
                "id": "custom:here",
                "label": "here",
                "models": [{"value": "vad", "label": "VAD"}],
            }
        ]

        (seen,) = run_in_page(
            _PAGE,
            _PANE,
            _script(),
            MENU_STEPS,
            _bridge(opened),
            _view() if mode == "view" else _edit(),
            "const before = sent('save-config').length;"
            "const row = ntRow('vad_model');"
            "menuPick(row, ['here', 'VAD']); tick();"
            "const saved = {};"
            "sent('save-config').slice(before).forEach(function (m) {"
            " Object.assign(saved, m.data.values); });"
            "out.push({inert: !!row.querySelector('.omnia-ctl').inert,"
            " note: row.querySelector('.omnia-nt-machine').textContent, saved: saved,"
            " noteTypeSaves: sent('note-type', 'save').length});",
        )

        assert seen == {
            "inert": False,
            "note": "Every note type",
            "saved": {"vad_provider": "custom:here", "vad_model": "vad"},
            "noteTypeSaves": 0,
        }

    def test_the_note_types_save_never_carries_it(self, run_in_page):
        (values,) = run_in_page(
            _PAGE,
            _PANE,
            _script(),
            _bridge(_with_a_second_microphone()),
            _edit(),
            # A row of the note type's own changes too, so its values are saved.
            "const tidy = ntRow('ignore_speech_case').querySelector('input');"
            " tidy.checked = !tidy.checked; fire(tidy, 'change');",
            _PICK_USB_MIC,
            "tick(); out.push(sent('note-type', 'save').pop().data.values);",
        )

        assert "microphone" not in values
        assert "noise_handling" in values

    def test_back_draws_the_features_own_form_again(self, run_in_page):
        (asked,) = run_in_page(
            _PAGE,
            _PANE,
            _script(),
            _bridge(_with_a_second_microphone()),
            _view(),
            _PICK_USB_MIC,
            "const before = sent('open-pane').length;"
            "fire(back, 'click'); out.push(sent('open-pane').length - before);",
        )

        assert asked == 1


class TestNoteTypeMode:
    """Edited, a note type's page saves as it changes, as the feature's own form does: half a
    second after the last change, with Undo in the toast; there is no Save button."""

    def test_edit_enters_the_mode_with_the_banner(self, run_in_page):
        (shown,) = _run(run_in_page, _edit(), "tick(); out.push(state());")

        assert shown["mode"] == "edit"
        assert shown["banner"] is False and shown["fields"] is False
        assert shown["editing"] == "Editing for Vocab"
        # Nothing changed: nothing is saved (the first change stores a scope not stored yet).
        assert shown["saved"] == 0

    def test_a_change_is_saved_half_a_second_later(self, run_in_page):
        waiting, saves = _run(
            run_in_page,
            _edit(),
            "pickSemiAuto(); out.push(state().saved);",
            "tick();"
            " out.push(sent('note-type', 'save').map(function (m) { return m.data; }));",
        )

        assert waiting == 0
        assert len(saves) == 1
        assert saves[0]["noteType"] == "7" and saves[0]["card"] == ""
        assert saves[0]["values"]["mode"] == "semi_auto"

    def test_the_toast_says_where_it_was_saved_and_offers_undo(self, run_in_page):
        said, undone = _run(
            run_in_page,
            _edit(),
            "pickSemiAuto(); tick();"
            " out.push(document.getElementById('omnia-toast')"
            ".querySelector('.omnia-toast-text').textContent);",
            "fire(document.querySelector('.omnia-toast-undo'), 'click');"
            " out.push(sent('undo-config').length);",
        )

        assert (said, undone) == ("Saved for Vocab", 1)

    def test_one_change_after_another_is_one_save_each(self, run_in_page):
        (count,) = _run(
            run_in_page,
            _edit(),
            "pickSemiAuto(); tick(); tick();"
            " fire(ntFields.querySelectorAll('.omnia-choice')[0], 'click'); tick();"
            " out.push(sent('note-type', 'save').map(function (m) {"
            " return m.data.values.mode; }));",
        )

        assert count == ["semi_auto", "auto"]

    def test_a_refusal_is_said_under_the_header(self, run_in_page):
        (said,) = _run(
            run_in_page,
            _edit(),
            "ANSWERS.save = {error: 'Not saved — no.'}; pickSemiAuto(); tick();"
            " out.push(refused.querySelector('.omnia-callout-text').textContent);",
        )

        assert said == "Not saved — no."

    def test_ctrl_s_saves_at_once(self, run_in_page):
        (count,) = _run(
            run_in_page,
            _edit(),
            "pickSemiAuto(); saveNow(); out.push(state().saved);",
        )

        assert count == 1

    def test_a_card_names_itself(self, run_in_page):
        card = _note_type_payload({}, card="word2mean")
        (shown,) = run_in_page(
            _PAGE,
            _PANE,
            _script(),
            _bridge(card),
            _edit(),
            "pickSemiAuto(); tick();"
            " out.push([state().editing, sent('note-type', 'save').pop().data.card]);",
        )

        assert shown == ["Editing for Vocab › word2mean", "word2mean"]

    def test_add_offers_cards_by_label(self, run_in_page):
        placeholder, opened = _run(
            run_in_page,
            "fire(ntButton, 'click');"
            " const adder = document.querySelector('.omnia-map-add-input');"
            " out.push(adder.placeholder);"
            " adder.value = ''; fire(adder, 'click');"
            " fire(document.querySelectorAll('.omnia-drop-item')[1], 'click');"
            " out.push(sent('note-type', 'open').map(function (m) {"
            " return [m.data.noteType, m.data.card]; }));",
        )

        assert placeholder == "Add a note type or card…"
        assert opened == [["7", "mean2word"]]

    def test_a_changed_control_is_marked(self, run_in_page):
        (shown,) = _run(run_in_page, _edit(), "pickSemiAuto(); out.push(state());")

        assert shown["marked"] == ["mode"]

    def test_a_models_cascading_menu_pick_is_saved_too(self, run_in_page, config_dir):
        # A model row's picks land in a popup layer on `document.body` (model-menu.js), never
        # inside `.omnia-nt-fields`: the first pick there is saved, not only once some other
        # row's event (inside the container) catches the form up.
        repo = ConfigRepository(ConfigLoader(config_dir))
        repo.update_section("stt", {"openai": {"api_key": "sk-test"}})
        stored = _note_type_payload(
            {"tidy": False},
            plugin_id="voice_answer",
            models=ModelChoices.read(repo),
        )
        (saves,) = run_in_page(
            _PAGE,
            _PANE,
            _script(),
            MENU_STEPS,
            _bridge(stored),
            _edit(),
            "menuPick(ntRow('own_speech_model'), ['OpenAI', 'gpt-4o-transcribe']);"
            " tick(); out.push(sent('note-type', 'save').map(function (m) {"
            " return m.data.values.own_speech_model; }));",
        )

        assert saves == ["gpt-4o-transcribe"]

    def test_a_reset_row_is_saved(self, run_in_page):
        stored = _note_type_payload({"mode": "semi_auto"})
        (saves,) = run_in_page(
            _PAGE,
            _PANE,
            _script(),
            _bridge(stored),
            "ANSWERS.render = " + json.dumps(_note_type_payload({})) + ";",
            _edit(),
            "fire(ntRow('mode').querySelector('.omnia-nt-reset'), 'click'); tick();"
            " out.push(sent('note-type', 'save').map(function (m) {"
            " return m.data.values.mode; }));",
        )

        assert saves == ["auto"]

    def test_back_to_default_restores_the_features_form(self, run_in_page):
        (shown,) = _run(run_in_page, _edit(), "fire(back, 'click'); out.push(state());")

        assert shown["mode"] is None
        assert shown["banner"] is True and shown["fields"] is True

    def test_back_saves_what_still_waits_then_leaves(self, run_in_page):
        (shown,) = _run(
            run_in_page,
            _edit(),
            "pickSemiAuto(); fire(back, 'click'); tick();"
            " out.push([state().mode, sent('note-type', 'save').length]);",
        )

        assert shown == [None, 1]

    def test_a_language_switch_saves_what_still_waits_first(self, run_in_page):
        lang = (
            'const toVi = make(document.body, "button",'
            ' {"data-op": "set-language", "data-lang": "vi", "aria-pressed": "false"});\n'
        )
        (order,) = run_in_page(
            _PAGE,
            _PANE + lang,
            _script(),
            _bridge(),
            _edit(),
            "pickSemiAuto(); fire(toVi, 'click');"
            " out.push(calls.map(function (m) { const d = JSON.parse(m.slice(6));"
            " return d.op === 'note-type' ? d.data.action : d.op; }).filter(function (op) {"
            " return op === 'save' || op === 'set-language'; }));",
        )

        assert order == ["save", "set-language"]

    def test_a_clean_note_type_form_lets_the_language_switch(self, run_in_page):
        lang = (
            'const toVi = make(document.body, "button",'
            ' {"data-op": "set-language", "data-lang": "vi", "aria-pressed": "false"});\n'
        )
        (switched,) = run_in_page(
            _PAGE,
            _PANE + lang,
            _script(),
            _bridge(),
            _edit(),
            "fire(toVi, 'click'); out.push(sent('set-language').length);",
        )

        assert switched == 1


class TestSharedRowsLink:
    """A row every note type shares links to the feature's own form, where it is changed."""

    def test_a_shared_row_offers_the_way_to_the_default_form(self, run_in_page):
        (shown,) = _run(
            run_in_page,
            _view(),
            "var row = ntRow('wait_for_audio');"
            " out.push([!!row.querySelector('.omnia-ctl').inert,"
            " !!row.querySelector('.omnia-nt-change-shared')]);",
        )

        assert shown == [True, True]

    def test_the_link_leaves_note_type_mode(self, run_in_page):
        (mode,) = _run(
            run_in_page,
            _view(),
            "fire(ntRow('wait_for_audio').querySelector('.omnia-nt-change-shared'), 'click');"
            " out.push(state().mode);",
        )

        assert mode != "view"


_TARGETS = [
    {"id": "42", "card": "", "label": "Basic", "stored": False},
    {"id": "8", "card": "", "label": "Pairs", "stored": True},
]


def _run_copy(run_in_page, *steps: str) -> list:
    """The popover open, with Copy to…'s targets and copy answered."""
    bridge = (
        _bridge(_note_type_payload({"mode": "semi_auto"}))
        .replace(
            "const ANSWERS = ",
            "const COPY = {targets: " + json.dumps({"targets": _TARGETS}) + ","
            " copy: {count: 3, copied: 'Basic', missingFields: []}};\n"
            "const ANSWERS = ",
        )
        .replace(
            "  if (cb) { cb(ANSWERS[key] || {}); }",
            "  if (cb) { cb(COPY[key] || ANSWERS[key] || {}); }",
        )
    )
    return run_in_page(
        _PAGE, _PANE, _script(), bridge, "fire(ntButton, 'click');", *steps
    )


def _copy_from(row: int) -> str:
    """Press the Copy to of the popover's ``row``-th row that has one."""
    return f"fire(document.querySelectorAll('.omnia-nt-copy')[{row}], 'click');"


def _copies() -> str:
    return (
        "out.push(sent('note-type', 'copy').map(function (m) {"
        " return [m.data.noteType, m.data.card, m.data.to.noteType, m.data.replace]; }));"
    )


class TestCopyTo:
    def test_a_rows_copy_asks_for_that_rows_targets(self, run_in_page):
        asked, pops = _run_copy(
            run_in_page,
            _copy_from(1),
            "out.push(sent('note-type', 'targets').map(function (m) {"
            " return [m.data.noteType, m.data.card]; }));",
            "out.push([document.querySelectorAll('.omnia-nt-pop').length,"
            " !!document.querySelector('.omnia-nt-copy-pop'),"
            " document.querySelector('.omnia-nt-copy-pop')"
            ".querySelector('.omnia-nt-pop-title').textContent]);",
        )

        assert asked == [["7", "word2mean"]]
        # The Note types popover gave way to Copy to…'s.
        assert pops == [1, True, "Copy Vocab › word2mean's settings to…"]

    def test_it_lists_the_targets_and_copies_to_one_without_its_own(self, run_in_page):
        rows, copied = _run_copy(
            run_in_page,
            _copy_from(0),
            "out.push(document.querySelector('.omnia-nt-copy-pop')"
            ".querySelectorAll('.omnia-nt-row-note').map(function (n) {"
            " return n.textContent; }));",
            "fire(document.querySelector('.omnia-nt-copy-pop')"
            ".querySelectorAll('.omnia-nt-row')[0], 'click');" + _copies(),
        )

        assert rows == [
            "Uses the default now",
            "Has its own settings: a copy replaces them",
        ]
        assert copied == [["7", "", "42", False]]

    @pytest.mark.parametrize("key", ["Enter", " "])
    def test_a_target_is_a_button_to_the_keyboard(self, run_in_page, key):
        shape, copied = _run_copy(
            run_in_page,
            _copy_from(0),
            "const row = document.querySelector('.omnia-nt-copy-pop')"
            ".querySelectorAll('.omnia-nt-row')[0];"
            " out.push([row.getAttribute('role'), row.getAttribute('tabindex')]);"
            f" fire(row, 'keydown', {{key: {key!r}}});" + _copies(),
        )

        assert shape == ["button", "0"]
        assert copied == [["7", "", "42", False]]

    def test_a_target_with_its_own_asks_before_replacing(self, run_in_page):
        asked, after_cancel, replaced = _run_copy(
            run_in_page,
            _copy_from(1),
            "fire(document.querySelector('.omnia-nt-copy-pop')"
            ".querySelectorAll('.omnia-nt-row')[1], 'click');"
            " out.push([document.querySelector('.omnia-nt-replace-question').textContent,"
            " sent('note-type', 'copy').length]);",
            "fire(document.querySelector('.omnia-nt-replace-cancel'), 'click');"
            " out.push(document.querySelectorAll('.omnia-nt-replace').length);",
            "fire(document.querySelector('.omnia-nt-copy-pop')"
            ".querySelectorAll('.omnia-nt-row')[1], 'click');"
            " fire(document.querySelector('.omnia-nt-replace'), 'click');" + _copies(),
        )

        assert asked == ["Pairs already has its own settings. Replace them?", 0]
        assert after_cancel == 0
        assert replaced == [["7", "word2mean", "8", True]]


def _acts() -> str:
    """Push each popover row's buttons: class, aria-label, tooltip, whether that is all its
    text, and aria-pressed."""
    return (
        "out.push(document.querySelector('.omnia-nt-list').children.map(function (r) {"
        " return r.querySelectorAll('.omnia-nt-act').map(function (b) {"
        " const tip = b.querySelector('.omnia-nt-tip');"
        " return [b.className, b.getAttribute('aria-label'), tip ? tip.textContent : null,"
        " b.textContent === (tip ? tip.textContent : ''), b.getAttribute('aria-pressed')];"
        " }); }));"
    )


class TestRowButtons:
    def test_edit_switch_copy_remove_named_by_their_tips_only(self, run_in_page):
        (acts,) = _run(run_in_page, "fire(ntButton, 'click');", _acts())

        assert acts[0] == [
            ["omnia-nt-act omnia-nt-edit", "Edit", "Edit", True, None],
            [
                "omnia-nt-act omnia-nt-switch",
                "On here",
                "On here: turn off",
                True,
                "true",
            ],
            ["omnia-nt-act omnia-nt-copy", "Copy to…", "Copy to…", True, None],
            ["omnia-nt-act omnia-nt-remove", "Remove", "Remove", True, None],
        ]

    def test_a_missing_row_has_remove_only_and_a_heading_none(self, run_in_page):
        (acts,) = _run(run_in_page, "fire(ntButton, 'click');", _acts())

        assert [[b[0] for b in row] for row in acts[2:]] == [
            ["omnia-nt-act omnia-nt-remove"],  # Gone: not in the collection
            [],  # Pairs: a heading
            ["omnia-nt-act omnia-nt-remove"],  # Pairs › b: not in the note type
        ]

    def test_a_switched_off_row_is_marked_and_its_switch_says_so(self, run_in_page):
        (shown,) = _run(
            run_in_page,
            "fire(ntButton, 'click');"
            " out.push(document.querySelectorAll('.omnia-nt-row').map(function (r) {"
            " const s = r.querySelector('.omnia-nt-switch');"
            " return [r.hasAttribute('data-off'), s ? s.getAttribute('aria-pressed') : null,"
            " s ? s.getAttribute('aria-label') : null,"
            " s ? s.querySelector('.omnia-nt-tip').textContent : null]; }));",
        )

        # A toggle's name stays put: aria-pressed carries its state, the tip says both.
        assert shown[:2] == [
            [False, "true", "On here", "On here: turn off"],
            [True, "false", "On here", "Off here: turn on"],
        ]

    def test_the_tip_is_placed_under_its_button_on_hover(self, run_in_page):
        (placed,) = _run(
            run_in_page,
            "fire(ntButton, 'click');"
            " const edit = document.querySelector('.omnia-nt-edit');"
            " edit._left = 900; edit._width = 26;"
            " fire(edit, 'mouseenter');"
            " const tip = edit.querySelector('.omnia-nt-tip');"
            " out.push([tip.style.top, tip.style.right]);",
        )

        assert placed == ["6px", "74px"]

    def test_a_scroll_of_the_list_hides_the_tip_until_pointed_at_again(
        self, run_in_page
    ):
        (seen,) = _run(
            run_in_page,
            "fire(ntButton, 'click');"
            " const edit = document.querySelector('.omnia-nt-edit');"
            " const tip = edit.querySelector('.omnia-nt-tip');"
            " fire(edit, 'mouseenter'); const before = tip.style.visibility;"
            " fire(document.querySelector('.omnia-nt-list'), 'scroll');"
            " const scrolled = tip.style.visibility;"
            " fire(edit, 'mouseenter');"
            " out.push([before, scrolled, tip.style.visibility]);",
        )

        assert seen == ["", "hidden", ""]

    def test_a_buttons_press_does_not_view_the_row(self, run_in_page):
        (opened,) = _run(
            run_in_page,
            "fire(ntButton, 'click');"
            " fire(document.querySelector('.omnia-nt-remove'), 'click');"
            " out.push(sent('note-type', 'open').length);",
        )

        assert opened == 0


#: What ``enable`` answers: the listing with Vocab switched off.
_SWITCHED = {
    **_LISTING,
    "rows": [{**_LISTING["rows"][0], "enabled": False}, *_LISTING["rows"][1:]],
    "switched": "Auto Flip is off for Vocab",
}


def _run_switch(run_in_page, *steps: str, opened: Optional[dict] = None) -> list:
    bridge = (
        _bridge(opened)
        .replace(
            "const ANSWERS = ",
            "const SWITCH = {enable: " + json.dumps(_SWITCHED) + "};\nconst ANSWERS = ",
        )
        .replace(
            "  if (cb) { cb(ANSWERS[key] || {}); }",
            "  if (cb) { cb(SWITCH[key] || ANSWERS[key] || {}); }",
        )
    )
    return run_in_page(_PAGE, _PANE, _script(), bridge, *steps)


def _first_off() -> str:
    return "out.push(document.querySelector('.omnia-nt-row').hasAttribute('data-off'));"


class TestSwitch:
    def test_it_sends_the_scope_and_the_opposite_and_redraws(self, run_in_page):
        sent_, off, said = _run_switch(
            run_in_page,
            "fire(ntButton, 'click');"
            " fire(document.querySelectorAll('.omnia-nt-switch')[0], 'click');"
            " fire(document.querySelectorAll('.omnia-nt-switch')[1], 'click');"
            " out.push(sent('note-type', 'enable').map(function (m) { return m.data; }));",
            _first_off(),
            "out.push(document.getElementById('omnia-toast')"
            ".querySelector('.omnia-toast-text').textContent);",
        )

        assert sent_ == [
            {"id": "va", "action": "enable", "noteType": "7", "card": "", "on": False},
            {
                "id": "va",
                "action": "enable",
                "noteType": "7",
                "card": "word2mean",
                "on": True,
            },
        ]
        assert (off, said) == (True, "Auto Flip is off for Vocab")

    def test_undo_draws_the_open_popover_again(self, run_in_page):
        off, undone = _run_switch(
            run_in_page,
            "fire(ntButton, 'click');"
            " fire(document.querySelector('.omnia-nt-switch'), 'click');",
            _first_off(),
            "fire(document.querySelector('.omnia-toast-undo'), 'click');"
            " out.push([sent('undo-config').length,"
            " document.querySelector('.omnia-nt-row').hasAttribute('data-off')]);",
        )

        assert off is True and undone == [1, False]

    def test_switching_the_open_scope_draws_its_page_again(self, run_in_page):
        (opens,) = _run_switch(
            run_in_page,
            _view(),
            "fire(ntButton, 'click');"
            " fire(document.querySelector('.omnia-nt-switch'), 'click');"
            " out.push(sent('note-type', 'open').length);",
        )

        assert opens == 2

    def test_switching_a_scope_being_edited_keeps_the_edits_on_screen(
        self, run_in_page
    ):
        payload = _note_type_payload({"mode": "auto"})
        unsaved, after = _run_switch(
            run_in_page,
            _edit() + "pickSemiAuto(); out.push(state().saved);",
            # The page now reads the scope off: only its banner says so.
            "ANSWERS.open.noteType.enabled = false;"
            " fire(ntButton, 'click');"
            " fire(document.querySelector('.omnia-nt-switch'), 'click');"
            " out.push([sent('note-type', 'open').length, state().mode,"
            " offNote.hidden,"
            " ntFields.querySelectorAll('.omnia-choice')[1].getAttribute('aria-checked')]);",
            opened=payload,
        )

        assert unsaved == 0  # the edit still waits to be saved
        assert after == [2, "edit", False, "true"]

    def test_undo_of_a_switch_keeps_the_edits_on_screen(self, run_in_page):
        payload = _note_type_payload({"mode": "auto"})
        (after,) = _run_switch(
            run_in_page,
            _edit() + "pickSemiAuto();"
            " fire(ntButton, 'click');"
            " fire(document.querySelector('.omnia-nt-switch'), 'click');"
            " fire(document.querySelector('.omnia-toast-undo'), 'click');"
            " out.push([sent('undo-config').length, state().mode,"
            " ntFields.querySelectorAll('.omnia-choice')[1].getAttribute('aria-checked')]);",
            opened=payload,
        )

        assert after == [1, "edit", "true"]


class TestTheBanner:
    def test_it_has_no_copy_button(self, run_in_page):
        (copies,) = _run(
            run_in_page,
            _view(),
            "out.push(banner.querySelectorAll('button')"
            ".filter(function (b) { return b.classList.contains('omnia-nt-copy'); }).length);",
        )

        assert copies == 0

    @pytest.mark.parametrize("enabled, hidden", [(True, True), (False, False)])
    def test_it_says_when_the_scope_is_off(self, run_in_page, enabled, hidden):
        payload = _note_type_payload({"mode": "auto"})
        payload["noteType"]["enabled"] = enabled
        (shown,) = run_in_page(
            _PAGE,
            _PANE,
            _script(),
            _bridge(payload),
            _view(),
            "out.push(offNote.hidden);",
        )

        assert shown is hidden

    def test_an_off_scope_is_still_edited(self, run_in_page):
        payload = _note_type_payload({"mode": "auto"})
        payload["noteType"]["enabled"] = False
        (mode,) = run_in_page(
            _PAGE,
            _PANE,
            _script(),
            _bridge(payload),
            _edit(),
            "out.push(state().mode);",
        )

        assert mode == "edit"


#: What ``unlisted`` answers: the listing with the feature off on the note types not listed.
_UNLISTED_OFF = {
    **_LISTING,
    "runUnlisted": False,
    "switched": "Auto Flip runs only on the note types listed",
}


def _run_unlisted(run_in_page, *steps: str, opened: Optional[dict] = None) -> list:
    bridge = (
        _bridge(opened)
        .replace(
            "const ANSWERS = ",
            "const UNLISTED = {unlisted: " + json.dumps(_UNLISTED_OFF) + "};\n"
            "const ANSWERS = ",
        )
        .replace(
            "  if (cb) { cb(ANSWERS[key] || {}); }",
            "  if (cb) { cb(UNLISTED[key] || ANSWERS[key] || {}); }",
        )
    )
    return run_in_page(_PAGE, _PANE, _script(), bridge, *steps)


def _unlisted_box() -> str:
    return "document.querySelector('.omnia-nt-unlisted-box')"


class TestRunOnOtherNoteTypes:
    def test_the_foot_draws_the_switch_on_by_default_with_its_tip(self, run_in_page):
        (drawn,) = _run(
            run_in_page,
            "fire(ntButton, 'click');"
            " const foot = document.querySelector('.omnia-nt-unlisted');"
            " out.push([foot.querySelector('.omnia-nt-unlisted-text').textContent,"
            f" {_unlisted_box()}.checked,"
            " foot.querySelector('.omnia-nt-tip').textContent]);",
        )

        assert drawn == [
            "Run on other note types",
            True,
            "Off: only the note types and cards listed above",
        ]

    def test_turning_it_off_sends_the_op_and_draws_the_answer(self, run_in_page):
        sent_, checked, said = _run_unlisted(
            run_in_page,
            "fire(ntButton, 'click');"
            f" {_unlisted_box()}.checked = false; fire({_unlisted_box()}, 'change');"
            " out.push(sent('note-type', 'unlisted').map(function (m) { return m.data; }));",
            f"out.push({_unlisted_box()}.checked);",
            "out.push(document.getElementById('omnia-toast')"
            ".querySelector('.omnia-toast-text').textContent);",
        )

        assert sent_ == [{"id": "va", "action": "unlisted", "on": False}]
        assert checked is False
        assert said == "Auto Flip runs only on the note types listed"

    def test_a_refusal_draws_it_as_stored(self, run_in_page):
        (checked,) = run_in_page(
            _PAGE,
            _PANE,
            _script(),
            _bridge().replace(
                "  if (cb) { cb(ANSWERS[key] || {}); }",
                "  if (cb) { cb(key === 'unlisted' ? {error: 'Taken.'}"
                " : (ANSWERS[key] || {})); }",
            ),
            "fire(ntButton, 'click');"
            f" {_unlisted_box()}.checked = false; fire({_unlisted_box()}, 'change');"
            f" out.push({_unlisted_box()}.checked);",
        )

        assert checked is True

    def test_undo_draws_an_open_page_again(self, run_in_page):
        (opens,) = _run_unlisted(
            run_in_page,
            _view() + "fire(ntButton, 'click');"
            f" {_unlisted_box()}.checked = false; fire({_unlisted_box()}, 'change');"
            " const before = sent('note-type', 'open').length;"
            " fire(document.querySelector('.omnia-toast-undo'), 'click');"
            " out.push([before, sent('note-type', 'open').length,"
            " sent('undo-config').length]);",
        )

        assert opens[2] == 1 and opens[1] == opens[0] + 1

    def test_undo_keeps_the_edits_of_a_page_being_edited(self, run_in_page):
        payload = _note_type_payload({"mode": "auto"})
        (after,) = _run_unlisted(
            run_in_page,
            _edit() + "pickSemiAuto(); fire(ntButton, 'click');"
            f" {_unlisted_box()}.checked = false; fire({_unlisted_box()}, 'change');"
            " fire(document.querySelector('.omnia-toast-undo'), 'click');"
            " out.push([sent('undo-config').length, state().mode,"
            " ntFields.querySelectorAll('.omnia-choice')[1].getAttribute('aria-checked')]);",
            opened=payload,
        )

        assert after == [1, "edit", "true"]

    def test_a_switch_already_as_asked_says_nothing_and_offers_no_undo(
        self, run_in_page
    ):
        (toast,) = run_in_page(
            _PAGE,
            _PANE,
            _script(),
            _bridge().replace(
                "  if (cb) { cb(ANSWERS[key] || {}); }",
                "  if (cb) { cb(key === 'unlisted' ? ANSWERS.list"
                " : (ANSWERS[key] || {})); }",
            ),
            "fire(ntButton, 'click');"
            f" {_unlisted_box()}.checked = false; fire({_unlisted_box()}, 'change');"
            " out.push(!!document.querySelector('.omnia-toast-undo'));",
        )

        assert toast is False
