"""Memory Stages' page script, run in node on the shared fake DOM over a real payload.

The page draws the note types, one note type's block (its thresholds and a row per card
template) and the settings every note type shares from what Python sends; it reports what the
learner did, saving its whole edit as it changes, and has the settings window around it
(``window.omniaHost``, stood in for here) say how each save went.
"""

from __future__ import annotations

import json
import types

import pytest

from omnia.gui.reviewing.memory_stage import page as page_module
from omnia.gui.reviewing.memory_stage.form import MemoryStagesForm
from omnia.gui.shell.kit.assets import item_rule, read_asset
from omnia.plugins.reviewing.memory_stage.asking.setup_checks import SetupWarning

_ENTRY = {
    "enabled": True,
    "templates": {
        "Typing": {"answer_field": "Front"},
        "Synonyms": {"unlocks_after": "Typing"},
    },
}


class _Inspector:
    @staticmethod
    def note_types():
        return ["Vocab", "Verbs", "Basic"]

    @staticmethod
    def templates(_name):
        return ["Typing", "Synonyms", "Recall"]

    @staticmethod
    def typed_templates(_name):
        return ["Typing"]

    @staticmethod
    def fields(_name):
        return ["Front", "Back"]

    @staticmethod
    def sample_notes(_name):
        return [
            {"Front": w, "Back": f"meaning of {w}"}
            for w in ("resilient", "curious", "fragile")
        ]

    @staticmethod
    def swap_choices(_name):
        return {
            "Typing": {"front": {"Back": ["Front", "Example"]}, "back": {}},
            "Synonyms": {"front": {}, "back": {}},
            "Recall": {"front": {}, "back": {"Audio": ["Audio 2"]}},
        }

    @staticmethod
    def open_cards(_name):
        return {"Typing": (40, 40), "Synonyms": (0, 40), "Recall": (3, 40)}

    @staticmethod
    def check(_name, _setup):
        return [SetupWarning.of("overlay_cloze")]


@pytest.fixture(scope="module")
def payloads() -> dict:
    repo = types.SimpleNamespace(
        raw_section=lambda _name: {"note_types": {"Vocab": dict(_ENTRY)}}
    )
    form = MemoryStagesForm(repo, _Inspector())
    return {"page": form.payload("en"), "vocab": form.note_type("Vocab", "en")}


_HARNESS = """
const _create = document.createElement;
document.createElement = function (tag) {
  const node = _create(tag);
  node.style.setProperty = function (k, v) { node.style[k] = v; };
  return node;
};
Object.defineProperty(Node.prototype, "innerHTML", {
  set: function (v) { this.children = []; this._text = String(v); },
  get: function () { return this._text; },
});
Node.prototype.focus = function () {};
Node.prototype.closest = function (selector) {
  for (let node = this; node && node.classList; node = node.parentNode) {
    if (matches(node, selector)) { return node; }
  }
  return null;
};
const timers = [];
window.setTimeout = function (cb) { timers.push(cb); return timers.length; };
window.clearTimeout = function (id) { if (id) { timers[id - 1] = null; } };
function tick() { timers.splice(0, timers.length).forEach(function (cb) { if (cb) { cb(); } }); }
make(document.body, "div", {id: "ms-page"});
window.__MS = %(page)s;
const replies = {note_type: %(vocab)s, checks: [{text: "Checked again.", blocks: true}],
  journey: {},
  save: {saved: true, warning: ""}, help: {html: "<h2>Help</h2>"}};
// The settings window around the page (the frame's bridge gives it): what it was told.
const told = [];
window.omniaHost = {
  saved: function (summary, note) { told.push(["saved", summary, note]); },
  refused: function (reason) { told.push(["refused", reason]); },
};
const sent = [];
pycmd = function (msg, cb) {
  const env = JSON.parse(msg.slice("omnia:".length));
  sent.push(env);
  if (cb) { cb(replies[env.op]); }
};
function ops() { return sent.map(function (e) { return e.op; }); }
function last(op) { return sent.filter(function (e) { return e.op === op; }).pop(); }
function saves() { return sent.filter(function (e) { return e.op === "save"; }); }
const page = document.getElementById("ms-page");
function q(selector) { return page.querySelector(selector); }
function qa(selector) { return page.querySelectorAll(selector); }
function rows() { return qa(".ms-template"); }
function names() { return qa(".ms-template-name").map(function (n) { return n.textContent; }); }
function icons() { return qa(".ms-tab-icon").map(function (n) { return n.textContent; }); }
function tabs() { return qa(".ms-tab-chip"); }
function tab(name) {
  return tabs().filter(function (t) {
    return t.querySelector(".ms-template-name").textContent === name;
  })[0];
}
function shownPanels() { return rows().filter(function (r) { return !r.hidden; }); }
// The pickers of the line(s) a setting's name (or its inline words) heads, in `scope`.
function selectsIn(scope, key) {
  return scope.querySelectorAll(".ms-row").filter(function (r) {
    return r.querySelectorAll(".ms-link").some(function (l) {
      return l.getAttribute("data-href") === "setting:" + key;
    });
  }).map(function (r) { return r.querySelectorAll("select"); });
}
function selectIn(row, key) { return selectsIn(row, key)[0]; }
// Each card template's Card order picker, in the note type's Unlocking group.
function orderPicker(index) { return selectsIn(q(".ms-editor"), "unlocks_after")[index][0]; }
function groupNamed(scope, title) {
  return scope.querySelectorAll(".ms-group").filter(function (g) {
    return g.querySelector(".ms-group-name").textContent === title;
  })[0];
}
function button(words) {
  return page.querySelectorAll("button").filter(function (b) { return b.textContent === words; })[0];
}
"""


def _run(run_in_page, payloads: dict, *steps: str, before: str = "") -> list:
    """Run the page after the harness (and ``before``), then ``steps``; their ``out``."""
    harness = (
        _HARNESS
        % {
            "page": json.dumps(payloads["page"]),
            "vocab": json.dumps(payloads["vocab"]),
        }
        + before
    )
    return run_in_page(harness, page_module.document_script(), *steps)


class TestWhatItDraws:
    def test_the_chosen_note_types_and_the_first_ones_block(
        self, run_in_page, payloads
    ):
        listed, asked, templates = _run(
            run_in_page,
            payloads,
            "out.push(qa('.ntl-item-name').map(function (n) { return n.textContent; }));"
            "out.push(sent.map(function (e) { return [e.op, e.data]; }));"
            "out.push(names());",
        )

        assert listed == ["Vocab"]
        # Looking at a note type is not a change: nothing is saved, and nothing is previewed
        # until asked.
        assert [op for op, _data in asked] == ["note_type"]
        assert templates == ["Typing", "Synonyms", "Recall"]

    def test_every_threshold_and_global_setting_has_its_row(
        self, run_in_page, payloads
    ):
        (keys,) = _run(
            run_in_page,
            payloads,
            "out.push(qa('.ms-link').map(function (l) {"
            " return l.getAttribute('data-href'); }));",
        )

        for row in payloads["vocab"]["thresholds"] + payloads["page"]["global"]:
            assert f"setting:{row['key']}" in keys

    def test_an_asking_template_shows_its_answer_rows_and_a_self_asking_one_its_audio(
        self, run_in_page, payloads
    ):
        typing, recall = _run(
            run_in_page,
            payloads,
            "function keys(row) { return row.querySelectorAll('.ms-link').map("
            " function (l) { return l.getAttribute('data-href'); }); }"
            "out.push(keys(rows()[0])); out.push(keys(rows()[2]));",
        )

        for swaps in ("swap_when", "front_swaps", "back_swaps", "swap_share"):
            assert f"setting:{swaps}" in typing and f"setting:{swaps}" in recall
        for asking in ("answer_levels", "forms_choice", "choices_field", "cue_style"):
            assert f"setting:{asking}" in typing
            # No answer field: the Answer section holds nothing else, so no forms, no levels.
            assert f"setting:{asking}" not in recall

    def test_each_threshold_kind_is_one_line(self, run_in_page, payloads):
        lines, unlocking = _run(
            run_in_page,
            payloads,
            "const asked = groupNamed(q('.ms-editor'), 'When each form is asked');"
            "const shared = asked.querySelector('.ms-group-body').children"
            ".filter(function (r) { return r.classList.contains('ms-row'); });"
            "out.push(shared.map(function (r) {"
            " return r.querySelectorAll('.ms-number').length; }));"
            "out.push(groupNamed(q('.ms-editor'), 'Unlocking').querySelectorAll('.ms-link')"
            ".map(function (l) { return l.getAttribute('data-href'); }));",
        )

        assert lines == [1, 2]  # Choice; Type with S and R side by side
        assert unlocking == [
            "setting:unlock_stability_days",
            "setting:unlock_retrievability",
            "setting:daily_unlock_cap",
            *["setting:unlocks_after"]
            * 3,  # the Card order: one line per card template
            "setting:hold_below",
            "setting:release_to_front",
        ]

    def test_the_check_line_marks_a_warning_amber(self, run_in_page, payloads):
        (classes,) = _run(
            run_in_page,
            payloads,
            "out.push(qa('li').map(function (li) { return li.className; })"
            ".filter(function (c) { return c.indexOf('ms-') === 0; }));",
        )

        assert classes == ["ms-warn"]


class TestSaving:
    def test_a_pick_is_saved_at_once_with_the_whole_block(self, run_in_page, payloads):
        (data,) = _run(
            run_in_page,
            payloads,
            "const style = selectIn(rows()[0], 'forms_cue')[0];"
            "style.value = 'scramble'; fire(style, 'change');"
            "out.push(saves().map(function (e) { return e.data; }));",
        )

        assert len(data) == 1
        edit = data[0]["edit"]
        assert edit["chosen"] == ["Vocab"]
        block = edit["noteTypes"]["Vocab"]
        assert set(block) == {"thresholds", "penalties", "templates"}
        assert block["templates"]["Typing"]["cue_style"] == "scramble"
        assert set(edit["global"]) == {
            "hold_below",
            "release_to_front",
            "choice_spoken_penalty",
            "level_two_reward",
        }

    def test_an_opens_after_change_redraws_the_tab_and_asks_for_the_check(
        self, run_in_page, payloads
    ):
        icon, title, checks = _run(
            run_in_page,
            payloads,
            "const after = orderPicker(2);"
            "after.value = 'Synonyms'; fire(after, 'change'); tick();"
            "out.push(icons()[2]); out.push(tab('Recall').title);"
            "out.push(last('checks').data.state.templates.Recall);",
        )

        # Recall has 3 of its 40 cards open now: open in some notes.
        assert icon == "🔓"
        # Its words, then the tab's icon.
        assert title == (
            "Recall — Opens when Synonyms is secure · 3 of 40 notes open 🔓"
        )
        assert checks["unlocks_after"] == "Synonyms"

    def test_choosing_an_answer_field_shows_the_answer_rows(
        self, run_in_page, payloads
    ):
        (keys,) = _run(
            run_in_page,
            payloads,
            "const answer = selectIn(rows()[2], 'answer_field')[0];"
            "answer.value = 'Back'; fire(answer, 'change');"
            "out.push(rows()[2].querySelectorAll('.ms-link').map("
            " function (l) { return l.getAttribute('data-href'); }));",
        )

        assert "setting:cue_style" in keys and "setting:front_swaps" in keys

    def test_the_toast_names_what_was_saved(self, run_in_page, payloads):
        (said,) = _run(
            run_in_page,
            payloads,
            "const style = selectIn(rows()[0], 'forms_cue')[0];"
            "style.value = 'scramble'; fire(style, 'change'); out.push(told);",
        )

        assert said == [["saved", "Vocab — saved", ""]]


class TestASeriesOfCards:
    """Card templates that differ in their number are waited for together."""

    @pytest.fixture(scope="class")
    def numbered(self) -> dict:
        class Inspector(_Inspector):
            @staticmethod
            def templates(_name):
                return ["Question 1", "Question 2", "Whole", "Mock"]

            @staticmethod
            def swap_choices(_name):
                return {n: {"front": {}, "back": {}} for n in Inspector.templates("")}

            @staticmethod
            def open_cards(_name):
                return {n: (0, 40) for n in Inspector.templates("")}

        entry = {
            "enabled": True,
            "templates": {"Whole": {"unlocks_after": "Question *"}},
        }
        repo = types.SimpleNamespace(
            raw_section=lambda _name: {"note_types": {"Vocab": entry}}
        )
        form = MemoryStagesForm(repo, Inspector())
        return {"page": form.payload("en"), "vocab": form.note_type("Vocab", "en")}

    def test_every_one_of_them_is_a_choice_and_is_said_so(self, run_in_page, numbered):
        choices, ours, value, title = _run(
            run_in_page,
            numbered,
            "const shown = (i) => orderPicker(i).children.map((o) => o.textContent);"
            "out.push(shown(3)); out.push(shown(0));"
            "out.push(orderPicker(2).value); out.push(tab('Whole').title);",
        )

        assert choices[-1] == "opens after every Question card"
        assert "opens after every Question card" not in ours  # one of them itself
        assert value == "Question *"
        assert title == "Whole — Opens when every Question card is secure 🔒"

    def test_the_chain_names_them_in_words(self, run_in_page, numbered):
        (line,) = _run(
            run_in_page,
            numbered,
            "fire(tab('Whole'), 'click'); out.push(q('.ms-editor').textContent);",
        )

        assert "every Question card → Whole" in line


class TestTheSwapLists:
    def test_a_pair_is_added_picked_and_saved(self, run_in_page, payloads):
        froms, tos, saved = _run(
            run_in_page,
            payloads,
            "const list = rows()[0].querySelectorAll('.ms-pairs')[0];"
            "fire(list.querySelectorAll('.ms-add')[0], 'click');"
            "const pickers = () => list.querySelectorAll('select');"
            "out.push(pickers()[0].children.map(function (o) { return o.value; }));"
            "pickers()[0].value = 'Back'; fire(pickers()[0], 'change');"
            "out.push(pickers()[1].children.map(function (o) { return o.value; }));"
            "pickers()[1].value = 'Example'; fire(pickers()[1], 'change');"
            "out.push(saves().pop().data.edit.noteTypes.Vocab.templates.Typing.front_swaps);",
        )

        assert froms == ["", "Back"]
        # The answer field (Front) is never offered.
        assert tos == ["", "Example"]
        assert saved == [{"from": "Back", "to": "Example", "with": []}]

    def test_a_pair_is_removed(self, run_in_page, payloads):
        (saved,) = _run(
            run_in_page,
            payloads,
            "const list = rows()[2].querySelectorAll('.ms-pairs')[1];"
            "fire(list.querySelectorAll('.ms-add')[0], 'click');"
            "fire(list.querySelectorAll('.ms-remove')[0], 'click');"
            "out.push(list.querySelectorAll('.ms-pair').length);",
        )

        assert saved == 0

    def test_the_arrow_turns_both_ways_and_back(self, run_in_page, payloads):
        arrows, saved, back = _run(
            run_in_page,
            payloads,
            "const list = rows()[0].querySelectorAll('.ms-pairs')[0];"
            "fire(list.querySelectorAll('.ms-add')[0], 'click');"
            "const pickers = () => list.querySelectorAll('select');"
            "pickers()[0].value = 'Back'; fire(pickers()[0], 'change');"
            "pickers()[1].value = 'Example'; fire(pickers()[1], 'change');"
            "const arrow = () => list.querySelectorAll('.ms-arrow')[0];"
            "const shown = [arrow().textContent];"
            "fire(arrow(), 'click'); shown.push(arrow().textContent,"
            " arrow().getAttribute('aria-pressed'));"
            "const both = saves().pop().data.edit.noteTypes.Vocab.templates.Typing.front_swaps;"
            "fire(arrow(), 'click'); shown.push(arrow().textContent); out.push(shown);"
            "out.push(both);"
            "out.push(saves().pop().data.edit.noteTypes.Vocab.templates.Typing.front_swaps);",
        )

        assert arrows == ["→", "↔", "true", "→"]
        assert saved == [{"from": "Back", "to": "Example", "with": [], "both": True}]
        # Turned back, the pair is saved one way again.
        assert back == [{"from": "Back", "to": "Example", "with": []}]

    def test_plus_links_a_pair_drawn_one_level_in(self, run_in_page, payloads):
        drawn, saved, after = _run(
            run_in_page,
            payloads,
            "const list = rows()[0].querySelectorAll('.ms-pairs')[0];"
            "fire(list.querySelectorAll('.ms-add')[0], 'click');"
            "const pickers = () => list.querySelectorAll('select');"
            "pickers()[0].value = 'Back'; fire(pickers()[0], 'change');"
            "pickers()[1].value = 'Example'; fire(pickers()[1], 'change');"
            "fire(list.querySelectorAll('.ms-link-pair')[0], 'click');"
            "out.push(list.querySelectorAll('.ms-pair').map(function (r) {"
            " return [r.className, r.querySelectorAll('.ms-link-pair').length]; }));"
            "pickers()[2].value = 'Back'; fire(pickers()[2], 'change');"
            "pickers()[3].value = 'Example'; fire(pickers()[3], 'change');"
            "out.push(saves().pop().data.edit.noteTypes.Vocab.templates.Typing.front_swaps);"
            "fire(list.querySelectorAll('.ms-remove')[1], 'click');"
            "out.push(list.querySelectorAll('.ms-pair').length);",
        )

        # The group's own row has + ; a linked one, one level in, does not.
        assert drawn == [["ms-pair", 1], ["ms-pair ms-pair--linked", 0]]
        assert saved == [
            {
                "from": "Back",
                "to": "Example",
                "with": [{"from": "Back", "to": "Example"}],
            }
        ]
        assert after == 1

    def test_a_side_with_nothing_to_offer_cannot_add(self, run_in_page, payloads):
        (disabled,) = _run(
            run_in_page,
            payloads,
            "out.push(rows()[1].querySelectorAll('.ms-pairs').map(function (p) {"
            " return !!p.querySelector('.ms-add').disabled; }));",
        )

        assert disabled == [True, True]


class TestTheWindowsUndo:
    def test_it_asks_python_to_draw_it_anew_on_the_note_type_on_screen(
        self, run_in_page, payloads
    ):
        (asked,) = _run(
            run_in_page,
            payloads,
            "window.omniaRestored(); out.push(last('revert').data);",
        )

        assert asked == {"note_type": "Vocab", "tabs": {"Vocab": "Typing"}}


class TestTheExplanations:
    def test_a_note_types_threshold_sends_the_value_its_block_shows(
        self, run_in_page, payloads
    ):
        # The block's numbers are the note type's own: the help's "Now" line must say them.
        (asked,) = _run(
            run_in_page,
            payloads,
            "const box = q('.ms-editor').querySelectorAll('.ms-number')[0];"
            "box.value = '30'; fire(box, 'input');"
            "fire(q('.ms-editor').querySelectorAll('.ms-link')[0], 'click');"
            "out.push(last('help').data);",
        )

        assert asked == {"kind": "setting", "target": "choice_below", "shown": 30}

    def test_a_settings_name_opens_its_page(self, run_in_page, payloads):
        asked, shown, shared = _run(
            run_in_page,
            payloads,
            "fire(q('.ms-global').querySelectorAll('.ms-link')[0], 'click');"
            "out.push(last('help').data); out.push(!q('.ms-help').hidden);"
            "fire(q('.ms-shared-rows').querySelectorAll('.ms-link')[0], 'click');"
            "out.push(last('help').data);",
        )

        assert asked == {
            "kind": "setting",
            "target": "choice_spoken_penalty",
            "shown": 0,
        }
        assert shown is True
        assert shared == {"kind": "setting", "target": "hold_below", "shown": 80}

    def test_the_terms_button_opens_memory_stages_terms_page(
        self, run_in_page, payloads
    ):
        (asked,) = _run(
            run_in_page,
            payloads,
            "fire(button('Terms'), 'click'); out.push(last('guide-link').data);",
        )

        assert asked == {"href": "terms.md"}


class TestTheBlocksHead:
    def test_it_holds_the_check_alone_no_name_and_no_copy_picker(
        self, run_in_page, payloads
    ):
        (head,) = _run(
            run_in_page,
            payloads,
            "const top = q('.ms-editor-head');"
            "out.push([top.children.map(function (c) { return c.className; }),"
            " qa('h2').filter(function (h) { return h.textContent === 'Vocab'; }).length,"
            " qa('.ms-editor select').filter(function (s) {"
            "  return s.getAttribute('aria-label') === 'Copy this setup to'; }).length]);",
        )

        # The note type's name is its row in the list; it is copied from there.
        assert head == [["ms-checks"], 0, 0]


# The answer field's line of a template's row: its links, its pickers and its buttons.
_ANSWER_LINE = (
    "function answerLine(row) { return row.querySelectorAll('.ms-row').filter(function (r) {"
    " return r.children[0].getAttribute('data-href') === 'setting:answer_field'; })[0]; }"
    "function describe(row) { const l = answerLine(row); return ["
    " l.querySelectorAll('.ms-link').map(function (a) { return a.getAttribute('data-href'); }),"
    " l.querySelectorAll('select').length,"
    " l.querySelectorAll('button').filter(function (b) { return !b.classList.contains('ms-link'); })"
    "  .map(function (b) { return b.textContent; })]; }"
)


class TestTheAnswerLine:
    def test_the_answer_field_alone_and_no_key_phrases(self, run_in_page, payloads):
        typing, keys = _run(
            run_in_page,
            payloads,
            _ANSWER_LINE + "out.push(describe(rows()[0]));"
            "out.push(rows()[0].querySelectorAll('.ms-link').map("
            " function (l) { return l.getAttribute('data-href'); }));",
        )

        assert typing == [["setting:answer_field"], 1, []]
        assert "setting:answer_mode" not in keys
        assert "setting:cue_phrases_field" not in keys


class TestTheCardTemplatesTabs:
    def test_one_tab_per_template_with_a_status_icon_and_the_sentence_as_tooltip(
        self, run_in_page, payloads
    ):
        marks, counts, tips = _run(
            run_in_page,
            payloads,
            "out.push(icons());"
            "out.push(qa('.ms-tab-count').map(function (c) { return c.textContent; }));"
            "out.push(tabs().map(function (t) { return t.title; }));",
        )

        # Synonyms waits for Typing, and none of its cards is open yet.
        assert marks == ["●", "🔒", "●"]
        assert counts == ["", "", ""]
        assert tips == [
            "Typing — Always open ●",
            "Synonyms — Opens when Typing is secure 🔒",
            "Recall — Always open ●",
        ]

    def test_the_first_is_selected_and_only_its_settings_show(
        self, run_in_page, payloads
    ):
        selected, shown, said = _run(
            run_in_page,
            payloads,
            "out.push(tabs().map(function (t) { return t.getAttribute('aria-selected'); }));"
            "out.push(rows().map(function (r) { return !r.hidden; }));"
            "out.push([q('.ms-tab-said').textContent, q('.ms-tab-chain').textContent]);",
        )

        assert selected == ["true", "false", "false"]
        assert shown == [True, False, False]
        # Typing opens nothing itself, but Synonyms waits for it: the chain says so. The
        # status reads its words, then its icon.
        assert said == ["Always open ●", "Typing → Synonyms"]

    def test_a_tab_shows_its_settings_and_its_status_with_the_chain(
        self, run_in_page, payloads
    ):
        shown, said, chain = _run(
            run_in_page,
            payloads,
            "fire(tab('Synonyms'), 'click');"
            "out.push(rows().map(function (r) { return !r.hidden; }));"
            "out.push(q('.ms-tab-said').textContent); out.push(q('.ms-tab-chain').textContent);",
        )

        assert shown == [False, True, False]
        assert said == "Opens when Typing is secure 🔒"
        assert chain == "Typing → Synonyms"

    def test_a_template_open_in_some_notes_shows_how_many(self, run_in_page, payloads):
        icon, count = _run(
            run_in_page,
            payloads,
            "const after = orderPicker(2);"
            "after.value = 'Typing'; fire(after, 'change');"
            "out.push(icons()[2]); out.push(qa('.ms-tab-count')[2].textContent);",
        )

        assert (icon, count) == ("🔓", "3/40")

    def test_a_tab_whose_setup_blocks_is_marked(self, run_in_page, payloads):
        before, after = _run(
            run_in_page,
            payloads,
            "function marked() { return qa('.ms-tab-alert').map(function (a) {"
            " return !a.hidden; }); }"
            "out.push(marked());"
            "replies.checks = [{text: 'Synonyms: no such field.', blocks: true, pair: null,"
            " template: 'Synonyms'}, {text: 'Recall: only a warning.', blocks: false,"
            " pair: null, template: 'Recall'}];"
            "const style = selectIn(rows()[0], 'forms_cue')[0];"
            "style.value = 'scramble'; fire(style, 'change'); tick(); out.push(marked());",
        )

        assert before == [False, False, False]
        assert after == [False, True, False]

    def test_arrow_keys_move_between_tabs(self, run_in_page, payloads):
        (selected,) = _run(
            run_in_page,
            payloads,
            "fire(tab('Typing'), 'keydown', {key: 'ArrowLeft'});"
            "out.push(tabs().map(function (t) { return t.getAttribute('aria-selected'); }));",
        )

        assert selected == ["false", "false", "true"]

    def test_the_tab_on_screen_is_handed_to_a_redraw(self, run_in_page, payloads):
        place, reverted = _run(
            run_in_page,
            payloads,
            "fire(tab('Recall'), 'click'); out.push(window.omniaPlace());"
            "window.omniaRestored(); out.push(last('revert').data.tabs);",
        )

        assert place == {"tabs": {"Vocab": "Recall"}}
        assert reverted == {"Vocab": "Recall"}

    def test_a_redraw_opens_each_note_type_on_its_tab(self, run_in_page, payloads):
        redrawn = {
            **payloads,
            "page": {**payloads["page"], "tabs": {"Vocab": "Recall"}},
        }

        (selected,) = _run(
            run_in_page,
            redrawn,
            "out.push(tabs().map(function (t) { return t.getAttribute('aria-selected'); }));",
        )

        assert selected == ["false", "false", "true"]

    def test_each_tab_and_its_panel_name_each_other(self, run_in_page, payloads):
        (pairs,) = _run(
            run_in_page,
            payloads,
            "out.push(tabs().map(function (t, i) { const p = rows()[i];"
            " return [t.getAttribute('aria-controls') === p.id,"
            "  p.getAttribute('aria-labelledby') === t.id, !!t.id && !!p.id]; }));"
            "out[0].push(new Set(tabs().map(function (t) { return t.id; })).size);",
        )

        assert pairs[:3] == [[True, True, True]] * 3 and pairs[3] == 3

    def test_a_redraws_tab_is_scrolled_to_once_the_block_is_on_the_page(
        self, run_in_page, payloads
    ):
        redrawn = {
            **payloads,
            "page": {**payloads["page"], "tabs": {"Vocab": "Recall"}},
        }

        (attached,) = _run(
            run_in_page,
            redrawn,
            "out.push(scrolled.filter(function (s) { return s[1]; })"
            ".map(function (s) { return s[0].indexOf('Recall') >= 0; }));",
            # Each scroll, and whether the tab was on the page then (a detached one has no
            # layout: the browser scrolls nothing).
            before="const scrolled = [];"
            "Node.prototype.scrollIntoView = function () {"
            " let n = this; while (n && n !== document.body) { n = n.parentNode; }"
            " scrolled.push([this.textContent, !!n]); };",
        )

        assert attached and attached[-1] is True


# A template's Level 1 groups, each with the settings (their keys) under its title.
_GROUPS = (
    "function groups(row) { return row.querySelectorAll('.ms-section-group').map("
    " function (g) { return [g.querySelector('.ms-group-name').textContent,"
    "  g.querySelectorAll('.ms-link').filter(function (l) {"
    "   return !l.closest('.ms-level-two'); }).map(function (l) {"
    "   return l.getAttribute('data-href').slice('setting:'.length); })]; }); }"
)


class TestATemplatesGroups:
    def test_its_settings_are_in_three_peer_sections_the_advanced_one_folded(
        self, run_in_page, payloads
    ):
        drawn, folded, classes = _run(
            run_in_page,
            payloads,
            _GROUPS + "out.push(groups(rows()[0]));"
            "const advanced = groupNamed(rows()[0], 'Advanced');"
            "out.push([advanced.classList.contains('ms-folded'),"
            " advanced.querySelector('.ms-group-body').hidden]);"
            "out.push(['Answer', 'Swaps', 'Advanced'].map(function (t) {"
            " return groupNamed(rows()[0], t).classList.contains('ms-section-group'); }));",
        )

        assert drawn == [
            [
                "Answer",
                [
                    "answer_field",
                    "answer_levels",
                    "forms_choice",
                    "choices_field",
                    "forms_cue",
                    "cue_style",
                    "forms_type",
                ],
            ],
            ["Swaps", ["swap_when", "swap_share", "front_swaps", "back_swaps"]],
            ["Advanced", ["group_field", "distinct_field"]],
        ]
        assert folded == [True, True]
        assert classes == [True, True, True]

    def test_with_no_answer_field_the_answer_section_holds_nothing_else(
        self, run_in_page, payloads
    ):
        (drawn,) = _run(run_in_page, payloads, _GROUPS + "out.push(groups(rows()[1]));")

        assert drawn == [
            ["Answer", ["answer_field"]],
            ["Swaps", ["swap_when", "swap_share", "front_swaps", "back_swaps"]],
        ]

    def test_a_groups_title_folds_and_unfolds_it(self, run_in_page, payloads):
        (states,) = _run(
            run_in_page,
            payloads,
            "const forms = groupNamed(rows()[0], 'Forms');"
            "const head = forms.querySelector('.ms-group-title');"
            "const body = forms.querySelector('.ms-group-body');"
            "const seen = [[head.getAttribute('aria-expanded'), body.hidden]];"
            "fire(head, 'click'); seen.push([head.getAttribute('aria-expanded'), body.hidden]);"
            "fire(head, 'click'); seen.push([head.getAttribute('aria-expanded'), body.hidden]);"
            "out.push(seen);",
        )

        assert states == [["true", False], ["false", True], ["true", False]]


class TestTheFormTicks:
    def test_an_unticked_form_is_saved_with_the_block(self, run_in_page, payloads):
        (forms,) = _run(
            run_in_page,
            payloads,
            "const choice = groupNamed(rows()[0], 'Forms').querySelectorAll('.ms-check')[0];"
            "choice.checked = false; fire(choice, 'change');"
            "out.push(saves().pop().data.edit.noteTypes.Vocab.templates.Typing.forms);",
        )

        assert forms == {"choice": False, "cue": True, "type": True}


# A template's Level 2: its tab pressed, and the panel's parts.
_LEVEL_TWO = (
    "function levelTwo(row) {"
    " const seg = row.querySelector('.ms-levels-row').querySelectorAll('.ms-seg-btn');"
    " fire(seg[1], 'click'); return row.querySelector('.ms-level-two'); }"
)


class TestTheAnswerLevels:
    def test_level_one_shows_first_and_level_two_on_its_tab(
        self, run_in_page, payloads
    ):
        before, after, asked = _run(
            run_in_page,
            payloads,
            _LEVEL_TWO + "const row = rows()[0];"
            "function shown() { return [!row.querySelector('.ms-level-one').hidden,"
            " !row.querySelector('.ms-level-two').hidden]; }"
            "out.push(shown()); levelTwo(row); out.push(shown());"
            "out.push(last('level_preview').data.template);",
        )

        assert before == [True, False]
        assert after == [False, True]
        assert asked == "Typing"

    def test_what_each_segmented_control_shows_is_drawn_as_its_children(
        self, run_in_page, payloads
    ):
        """Each Level tab's groups, and a custom rule's rows, carry the child style: indented
        under their control on a guide line (page.css ``.ms-seg-children``)."""
        levels, rule = _run(
            run_in_page,
            payloads,
            _LEVEL_TWO + "const row = rows()[0]; const panel = levelTwo(row);"
            "out.push(row.querySelectorAll('.ms-level').map(function (level) {"
            " return level.classList.contains('ms-seg-children'); }));"
            "fire(panel.querySelector('.ms-target-adding').querySelector('.ms-add'), 'click');"
            "const box = panel.querySelector('.ms-target-label-new');"
            "box.value = 'Synonym'; fire(box, 'keydown', {key: 'Enter'});"
            "fire(panel.querySelectorAll('.omnia-ir-seg-btn').filter(function (b) {"
            " return b.textContent === 'Custom'; })[0], 'click');"
            "out.push(!!panel.querySelector('.omnia-ir-custom'));",
        )
        sheet = read_asset(page_module.__file__, "web", "page.css")
        start = sheet.index(".ms-seg-children {")
        # The custom rule's rows are the shared editor's, drawn as children the same way.
        rules = item_rule()[0]
        rule_start = rules.index(".omnia-ir-custom {")

        assert levels == [True, True]
        assert rule is True
        assert "padding-left: 18px" in sheet[start : sheet.index("}", start)]
        assert ".ms-seg-children::before {" in sheet
        assert "18px" in rules[rule_start : rules.index("}", rule_start)]
        assert ".omnia-ir-custom::before {" in rules

    def test_level_twos_settings_are_in_their_groups(self, run_in_page, payloads):
        (drawn,) = _run(
            run_in_page,
            payloads,
            _LEVEL_TWO + "const panel = levelTwo(rows()[0]);"
            "out.push(panel.querySelectorAll('.ms-group').map(function (g) {"
            " return g.querySelector('.ms-group-name').textContent; }));",
        )

        assert drawn == ["Entry", "Forms", "Answers", "Ladder", "Preview"]

    def test_an_answer_is_added_with_the_label_asked_for(self, run_in_page, payloads):
        targets, body = _run(
            run_in_page,
            payloads,
            _LEVEL_TWO + "const panel = levelTwo(rows()[0]);"
            "fire(panel.querySelector('.ms-target-adding').querySelector('.ms-add'), 'click');"
            "const box = panel.querySelector('.ms-target-label-new');"
            "box.value = 'Synonym'; fire(box, 'keydown', {key: 'Enter'});"
            "out.push(saves().pop().data.edit.noteTypes.Vocab.templates.Typing"
            ".level_two.targets);"
            "out.push(panel.querySelector('.ms-target-body').querySelectorAll('.ms-link')"
            ".map(function (l) { return l.getAttribute('data-href'); }));",
        )

        assert targets == [
            {
                "id": "a",
                "label": "Synonym",
                "field": "",
                "items": {"mode": "auto"},
                "answer_part": {"mode": "auto"},
                "sound_field": "",
                "no_clip": "tts",
            }
        ]
        assert body == [
            "setting:target_label",
            "setting:target_field",
            "setting:target_items",
            "setting:target_answer_part",
            "setting:target_sound_field",
            "setting:target_no_clip",
        ]

    def test_a_python_rule_opens_on_its_skeleton_and_is_checked(
        self, run_in_page, payloads
    ):
        code, asked = _run(
            run_in_page,
            payloads,
            _LEVEL_TWO + "const panel = levelTwo(rows()[0]);"
            "fire(panel.querySelector('.ms-target-adding').querySelector('.ms-add'), 'click');"
            "const box = panel.querySelector('.ms-target-label-new');"
            "box.value = 'Synonym'; fire(box, 'keydown', {key: 'Enter'});"
            "function seg(words) { return panel.querySelectorAll('.omnia-ir-seg-btn')"
            " .filter(function (b) { return b.textContent === words; })[0]; }"
            "fire(seg('Custom'), 'click'); fire(seg('Python'), 'click');"
            "const editor = panel.querySelector('.omnia-ir-code');"
            "out.push(editor.value.indexOf('class MyItems(ItemSplitter)') >= 0);"
            "fire(panel.querySelector('.omnia-ir-check'), 'click');"
            "const d = last('rule_check').data;"
            "out.push([d.kind, d.rule.mode, d.rule.source === editor.value]);",
        )

        assert code is True
        assert asked == ["items", "python", True]

    def test_the_preview_shows_each_item_and_folds_a_row_to_its_summary(
        self, run_in_page, payloads
    ):
        answers, summary = _run(
            run_in_page,
            payloads,
            "replies.level_preview = {note: 7, targets: [{id: 'a', label: 'Synonym',"
            " field: 'Back', count: 2, sound: true, items: ["
            " {text: 'tough (adj)', answer: 'tough', clip: 'tough.mp3', sound: 'clip'},"
            " {text: 'hardy', answer: 'hardy', clip: '', sound: 'none'}]}]};"
            + _LEVEL_TWO
            + "const panel = levelTwo(rows()[0]);"
            "fire(panel.querySelector('.ms-target-adding').querySelector('.ms-add'), 'click');"
            "const box = panel.querySelector('.ms-target-label-new');"
            "box.value = 'Synonym'; fire(box, 'keydown', {key: 'Enter'});"
            "fire(panel.querySelector('.ms-preview-next'), 'click');"
            "out.push(panel.querySelectorAll('.ms-preview-answer').map(function (a) {"
            " return a.textContent; }));"
            "fire(panel.querySelector('.ms-target-toggle'), 'click');"
            "out.push(panel.querySelector('.ms-target-summary').textContent);",
        )

        assert answers == ["tough", "hardy"]
        assert summary == "(none) · 2 items · sound ✓"


class TestThePreviewButton:
    def test_it_asks_for_the_selected_templates_journey_on_the_edit(
        self, run_in_page, payloads
    ):
        sent, hidden = _run(
            run_in_page,
            payloads,
            "fire(tab('Recall'), 'click'); fire(button('Preview'), 'click');"
            "const d = last('journey').data;"
            "out.push([d.name, d.template, Object.keys(d.state.templates)]);"
            "out.push(q('.ms-journey-said').hidden);",
        )

        assert sent == ["Vocab", "Recall", ["Typing", "Synonyms", "Recall"]]
        assert hidden is True

    def test_a_refusal_is_said_under_it_until_another_tab_is_chosen(
        self, run_in_page, payloads
    ):
        said, gone = _run(
            run_in_page,
            payloads,
            "replies.journey = {error: 'No card of Typing to preview yet.'};"
            "fire(button('Preview'), 'click');"
            "out.push(q('.ms-journey-said').textContent);"
            "fire(tab('Recall'), 'click'); out.push(q('.ms-journey-said').hidden);",
        )

        assert said == "No card of Typing to preview yet."
        assert gone is True


class TestFindingsUnderTheirPair:
    def test_a_pairs_finding_is_under_it_and_the_rest_at_the_top(
        self, run_in_page, payloads
    ):
        under, kind, top = _run(
            run_in_page,
            payloads,
            "const list = rows()[0].querySelectorAll('.ms-pairs')[0];"
            "fire(list.querySelectorAll('.ms-add')[0], 'click');"
            "const pickers = () => list.querySelectorAll('select');"
            "pickers()[0].value = 'Back'; fire(pickers()[0], 'change');"
            "pickers()[1].value = 'Example'; fire(pickers()[1], 'change');"
            "replies.checks = [{text: 'Typing: Example is empty.', blocks: true,"
            " pair: {template: 'Typing', side: 'front_swaps', from: 'Back', to: 'Example'}},"
            " {text: 'A cloze note type.', blocks: false, pair: null}];"
            "tick();"
            "const found = list.querySelectorAll('.ms-pair-checks')[0].querySelectorAll('li');"
            "out.push(found.map(function (li) { return li.textContent; }));"
            "out.push(found.map(function (li) { return li.className; }));"
            "out.push(q('.ms-editor-head').querySelectorAll('li').map("
            " function (li) { return li.textContent; }));",
        )

        assert under == ["Typing: Example is empty."]
        assert kind == ["ms-block"]
        assert top == ["A cloze note type."]

    def test_an_answer_fields_finding_is_small_text_right_under_its_picker(
        self, run_in_page, payloads
    ):
        under, top, again = _run(
            run_in_page,
            payloads,
            _ANSWER_LINE + "replies.checks = [{text: '“Front” is empty in 1 of 3 notes"
            " checked; Memory Stages asks nothing on those cards.', blocks: false,"
            " pair: null, row: 'answer_field', template: 'Typing'},"
            " {text: '“Back” is empty in every note checked.', blocks: true, pair: null,"
            " row: 'answer_field', template: 'Recall'}];"
            "const style = selectIn(rows()[0], 'forms_cue')[0];"
            "style.value = 'scramble'; fire(style, 'change'); tick();"
            "function hints(row) { const next = answerLine(row).nextSibling;"
            " return next.classList.contains('ms-field-hints') && !next.hidden ?"
            " next.children.map(function (p) { return [p.className, p.textContent]; }) :"
            " null; }"
            "out.push([hints(rows()[0]), hints(rows()[2])]);"
            "out.push(q('.ms-editor-head').querySelectorAll('li').map("
            " function (li) { return li.textContent; }));"
            "replies.checks = [];"
            "style.value = 'fill_blanks'; fire(style, 'change'); tick();"
            "out.push(hints(rows()[0]));",
        )

        assert under == [
            [
                [
                    "ms-field-hint",
                    "“Front” is empty in 1 of 3 notes checked; Memory Stages asks "
                    "nothing on those cards.",
                ]
            ],
            # One that stops a save is in red, under its own template's picker.
            [
                [
                    "ms-field-hint ms-field-hint--blocks",
                    "“Back” is empty in every note checked.",
                ]
            ],
        ]
        # Nothing about the answer field at the top of the block.
        assert top == []
        assert again is None


class TestTheStripAtANarrowWidth:
    """Many tabs, or long names, in a narrow pane: one row that scrolls, never a second row."""

    @pytest.fixture(scope="class")
    def sheet(self) -> str:
        return read_asset(page_module.__file__, "web", "page.css")

    @staticmethod
    def _rule(sheet: str, selector: str) -> str:
        start = sheet.index(selector + " {")
        return sheet[start : sheet.index("}", start)]

    def test_the_tabs_stay_on_one_row_that_scrolls_sideways(self, sheet):
        strip = self._rule(sheet, ".ms-tabs-scroll")

        assert "flex-wrap: nowrap" in strip and "overflow-x: auto" in strip
        assert "flex: 0 0 auto" in self._rule(sheet, ".ms-tab-chip")

    def test_a_long_name_ends_in_an_ellipsis_within_a_bounded_tab(self, sheet):
        name = self._rule(sheet, ".ms-template-name")

        assert "text-overflow: ellipsis" in name and "white-space: nowrap" in name
        assert "max-width:" in self._rule(sheet, ".ms-tab-chip")

    def test_the_strip_says_which_edge_has_more_beyond_it(self, run_in_page, payloads):
        at_start, in_middle, at_end = _run(
            run_in_page,
            payloads,
            "const strip = q('.ms-tabs'); const s = q('.ms-tabs-scroll');"
            "s.clientWidth = 300; s.scrollWidth = 600;"
            "function fades() { return [strip.classList.contains('ms-fade-left'),"
            " strip.classList.contains('ms-fade-right')]; }"
            "s.scrollLeft = 0; fire(s, 'scroll'); out.push(fades());"
            "s.scrollLeft = 150; fire(s, 'scroll'); out.push(fades());"
            "s.scrollLeft = 300; fire(s, 'scroll'); out.push(fades());",
        )

        assert at_start == [False, True]
        assert in_middle == [True, True]
        assert at_end == [True, False]

    def test_an_edge_with_more_beyond_it_fades(self, sheet):
        assert "mask-image" in self._rule(
            sheet, ".ms-tabs.ms-fade-right .ms-tabs-scroll"
        )
        assert "mask-image" in self._rule(
            sheet, ".ms-tabs.ms-fade-left .ms-tabs-scroll"
        )


class TestGroupTitles:
    """A group whose first row would repeat its title carries that row's ⓘ itself."""

    def test_no_groups_first_row_repeats_its_title(self, run_in_page, payloads):
        (repeats,) = _run(
            run_in_page,
            payloads,
            _LEVEL_TWO + "rows().forEach(function (row) {"
            " if (row.querySelector('.ms-levels-row')) { levelTwo(row); } });"
            "const found = [];"
            "page.querySelectorAll('.ms-group').forEach(function (g) {"
            " const title = g.querySelector('.ms-group-name').textContent;"
            " const first = g.querySelector('.ms-group-body').children.filter(function (c) {"
            "  return c.classList.contains('ms-row'); })[0];"
            " if (!first) { return; }"
            " const said = first.children[0].textContent.replace(' ⓘ', '').trim();"
            " if (said === title) { found.push(title); } });"
            "out.push(found);",
        )

        assert repeats == []

    def test_the_cue_penalties_title_carries_its_explanation(
        self, run_in_page, payloads
    ):
        (head,) = _run(
            run_in_page,
            payloads,
            "const g = groupNamed(q('.ms-editor'), 'Cue score penalties');"
            "const info = g.querySelector('.ms-group-head').querySelector('.ms-group-help');"
            "out.push([info.getAttribute('data-href'), info.textContent,"
            " g.querySelector('.ms-group-body').querySelectorAll('.ms-number').length]);",
        )

        assert head == ["setting:cue_penalties", "ⓘ", 4]


class TestTheAnswerSection:
    def test_the_answer_field_offers_none_first_and_drawing_saves_nothing(
        self, run_in_page, payloads
    ):
        options, sent_ops = _run(
            run_in_page,
            payloads,
            _LEVEL_TWO + "const pick = selectIn(rows()[2], 'answer_field')[0];"
            "out.push(pick.querySelectorAll('option').map(function (o) {"
            " return [o.value, o.textContent]; }).slice(0, 1));"
            "tab('Recall'); fire(tab('Recall'), 'click');"
            "rows().forEach(function (row) { if (row.querySelector('.ms-levels-row')) {"
            " levelTwo(row); } }); tick();"
            "out.push(ops());",
        )

        assert options == [["", "(none)"]]
        assert "save" not in sent_ops

    def test_choosing_none_leaves_only_the_answer_field(self, run_in_page, payloads):
        (after,) = _run(
            run_in_page,
            payloads,
            "const pick = selectIn(rows()[0], 'answer_field')[0];"
            "pick.value = ''; fire(pick, 'change');"
            "const typing = saves().pop().data.edit.noteTypes.Vocab.templates.Typing;"
            "out.push([typing.answer_field, !!rows()[0].querySelector('.ms-levels-row'),"
            " !!rows()[0].querySelector('.ms-section-hint')]);",
        )

        assert after == ["", False, True]

    def test_each_level_keeps_its_own_ticks(self, run_in_page, payloads):
        (saved,) = _run(
            run_in_page,
            payloads,
            _LEVEL_TWO + "const panel = levelTwo(rows()[0]);"
            "const choice = groupNamed(panel, 'Forms').querySelectorAll('.ms-check')[0];"
            "choice.checked = false; fire(choice, 'change');"
            "const typing = saves().pop().data.edit.noteTypes.Vocab.templates.Typing;"
            "out.push([typing.forms, typing.level_two.forms]);",
        )

        assert saved == [
            {"choice": True, "cue": True, "type": True},
            {"choice": False, "cue": True, "type": True},
        ]


# The Swap when line of the first template.
_SWAP_WHEN = (
    "function swapWhen(row) { return row.querySelectorAll('.ms-row').filter(function (r) {"
    " return r.children[0].getAttribute('data-href') === 'setting:swap_when'; })[0]; }"
    "function numbers(row) { return swapWhen(row).querySelectorAll('.ms-number')"
    " .map(function (b) { return b.value; }); }"
)


class TestSwapWhen:
    def test_it_shows_and_follows_the_type_line_while_linked(
        self, run_in_page, payloads
    ):
        before, after, linked = _run(
            run_in_page,
            payloads,
            _SWAP_WHEN + "out.push(numbers(rows()[0]));"
            "const typeLine = selectsIn(q('.ms-editor'), 'type_stability_days')[0];"
            "const box = q('.ms-editor').querySelectorAll('.ms-row').filter(function (r) {"
            " return r.children[0].getAttribute('data-href') === "
            "'setting:type_stability_days'; })[0].querySelectorAll('.ms-number')[0];"
            "box.value = '9'; fire(box, 'input');"
            "out.push(numbers(rows()[0]));"
            "out.push(!!swapWhen(rows()[0]).querySelector('.ms-linked'));",
        )

        assert before == ["7", "85"]
        assert after == ["9", "85"]
        assert linked is True

    def test_setting_a_number_unlinks_and_same_as_type_links_again(
        self, run_in_page, payloads
    ):
        unlinked, relinked = _run(
            run_in_page,
            payloads,
            _SWAP_WHEN
            + "const box = swapWhen(rows()[0]).querySelectorAll('.ms-number')[0];"
            "box.value = '2'; fire(box, 'input'); fire(box, 'blur');"
            "let tt = saves().pop().data.edit.noteTypes.Vocab.templates.Typing;"
            "out.push([tt.swap_by_type, tt.swap_stability_days, tt.swap_retrievability]);"
            "fire(swapWhen(rows()[0]).querySelector('.ms-relink'), 'click');"
            "tt = saves().pop().data.edit.noteTypes.Vocab.templates.Typing;"
            "out.push([tt.swap_by_type, numbers(rows()[0])]);",
        )

        assert unlinked == [False, 2, 85]
        assert relinked == [True, ["7", "85"]]


# The row of a note type in the list, and its icon buttons.
_ROWS = (
    "function row(name) { return qa('.ntl-item').filter(function (r) {"
    " return r.querySelector('.ntl-item-name').textContent === name; })[0]; }"
    "function acts(name) { return row(name).querySelectorAll('.omnia-nt-act').map("
    " function (b) { const tip = b.querySelector('.omnia-nt-tip');"
    " return [b.className, b.getAttribute('aria-label'), tip ? tip.textContent : null,"
    " b.getAttribute('aria-pressed')]; }); }"
    "function picker() { return document.querySelector('.omnia-nt-copy-pop'); }"
    "function target(name) { return picker().querySelectorAll('.omnia-nt-row').filter("
    " function (r) { return r.getAttribute('data-name') === name; })[0]; }"
)


class TestTheRowButtons:
    def test_on_off_copy_to_and_remove_named_by_their_tips(self, run_in_page, payloads):
        (buttons,) = _run(run_in_page, payloads, _ROWS + "out.push(acts('Vocab'));")

        # The settings window's popover's buttons, but Edit: a click on the row opens it.
        assert buttons == [
            ["omnia-nt-act omnia-nt-switch", "On here", "On here: turn off", "true"],
            ["omnia-nt-act omnia-nt-copy", "Copy to…", "Copy to…", None],
            [
                "omnia-nt-act omnia-nt-remove ntl-item-remove",
                "Remove from the list",
                "Remove from the list",
                None,
            ],
        ]

    def test_off_greys_the_row_and_saves_the_switch_on_keeps_its_setup(
        self, run_in_page, payloads
    ):
        off, saved, said, back = _run(
            run_in_page,
            payloads,
            _ROWS + "fire(row('Vocab').querySelector('.omnia-nt-switch'), 'click');"
            "out.push([row('Vocab').getAttribute('data-off'), acts('Vocab')[0]]);"
            "out.push(saves().pop().data.edit.off); out.push(told.slice(-1));"
            "fire(row('Vocab').querySelector('.omnia-nt-switch'), 'click');"
            "out.push([row('Vocab').hasAttribute('data-off'),"
            " saves().pop().data.edit.off]);",
        )

        assert off == [
            "true",
            ["omnia-nt-act omnia-nt-switch", "On here", "Off here: turn on", "false"],
        ]
        assert saved == ["Vocab"]
        assert said == [["saved", "Vocab — saved", ""]]
        assert back == [False, []]

    def test_a_note_type_drawn_off_is_greyed(self, run_in_page, payloads):
        drawn = {
            **payloads,
            "page": {
                **payloads["page"],
                "noteTypes": {**payloads["page"]["noteTypes"], "off": ["Vocab"]},
            },
        }

        (shown,) = _run(
            run_in_page,
            drawn,
            _ROWS + "out.push([row('Vocab').getAttribute('data-off'),"
            " q('.ms-editor') !== null]);",
        )

        # Off, its setup is still there to edit.
        assert shown == ["true", True]

    def test_a_note_type_not_in_the_collection_can_only_be_removed(
        self, run_in_page, payloads
    ):
        lost = {
            **payloads,
            "page": {
                **payloads["page"],
                "noteTypes": {
                    **payloads["page"]["noteTypes"],
                    "chosen": ["Vocab", "Gone"],
                    "missing": ["Gone"],
                },
            },
        }

        (buttons,) = _run(
            run_in_page,
            lost,
            _ROWS + "out.push(qa('.ntl-item')[1].querySelectorAll('.omnia-nt-act')"
            ".map(function (b) { return b.className; }));",
        )

        assert buttons == ["omnia-nt-act omnia-nt-remove ntl-item-remove"]


class TestCopyTo:
    def test_it_offers_the_other_note_types_and_asks_before_replacing(
        self, run_in_page, payloads
    ):
        offered, asked, sent_ = _run(
            run_in_page,
            payloads,
            _ROWS + "fire(row('Vocab').querySelector('.omnia-nt-copy'), 'click');"
            "out.push([picker().querySelector('.omnia-nt-pop-title').textContent,"
            " picker().querySelectorAll('.omnia-nt-row').map(function (r) {"
            "  return [r.getAttribute('data-name'),"
            "   r.querySelector('.omnia-nt-row-note').textContent]; })]);",
            "replies.copy = {exists: 'Verbs'};"
            "fire(target('Verbs'), 'click'); tick();"
            "out.push(document.querySelector('.omnia-nt-replace-question').textContent);",
            "replies.copy = {copied: 'Verbs', warning: ''};"
            "fire(document.querySelector('.omnia-nt-replace'), 'click'); tick();"
            "out.push([sent.filter(function (e) { return e.op === 'copy'; })"
            ".map(function (e) { return [e.data.from, e.data.to, e.data.replace]; }),"
            " told.slice(-1), last('revert').data.note_type, picker()]);",
        )

        assert offered == [
            "Copy Vocab's setup to…",
            [["Verbs", "Not set up yet"], ["Basic", "Not set up yet"]],
        ]
        assert asked == "Verbs already has its own Memory Stages setup. Replace it?"
        copies, said, redrawn, still_open = sent_
        assert copies == [["Vocab", "Verbs", False], ["Vocab", "Verbs", True]]
        assert said == [["saved", "Memory Stages setup copied to Verbs", ""]]
        assert redrawn == "Verbs"
        assert still_open is None

    def test_one_with_a_stored_setup_asks_first(self, run_in_page, payloads):
        stored = {
            **payloads,
            "page": {
                **payloads["page"],
                "noteTypes": {
                    **payloads["page"]["noteTypes"],
                    "stored": ["Vocab", "Basic"],
                },
            },
        }

        note, copies = _run(
            run_in_page,
            stored,
            _ROWS + "fire(row('Vocab').querySelector('.omnia-nt-copy'), 'click');"
            "out.push(target('Basic').querySelector('.omnia-nt-row-note').textContent);"
            "fire(target('Basic'), 'click');"
            "out.push(ops().filter(function (op) { return op === 'copy'; }).length);",
        )

        assert note == "Has its own setup: a copy replaces it"
        assert copies == 0

    def test_its_button_closes_it_again(self, run_in_page, payloads):
        (shown,) = _run(
            run_in_page,
            payloads,
            _ROWS + "const copy = row('Vocab').querySelector('.omnia-nt-copy');"
            "fire(copy, 'click'); const opened = !!picker();"
            "fire(copy, 'click');"
            "out.push([opened, !!picker(), copy.getAttribute('aria-expanded')]);",
        )

        assert shown == [True, False, "false"]

    def test_a_change_the_save_refuses_stops_the_copy(self, run_in_page, payloads):
        (seen,) = _run(
            run_in_page,
            payloads,
            _ROWS + "replies.save = {error: 'Not saved — Vocab: no main card type.'};"
            "const style = selectIn(rows()[0], 'forms_cue')[0];"
            "style.value = 'scramble'; fire(style, 'change');"
            "fire(row('Vocab').querySelector('.omnia-nt-copy'), 'click');"
            "fire(target('Verbs'), 'click'); tick();"
            "out.push([ops().filter(function (op) {"
            " return op === 'copy' || op === 'revert'; }), !!picker(), told.slice(-1)]);",
        )

        assert seen == [
            [],
            False,
            [["refused", "Not saved — Vocab: no main card type."]],
        ]

    def test_in_a_window_of_its_own_the_redrawn_page_says_it(
        self, run_in_page, payloads
    ):
        (notice,) = _run(
            run_in_page,
            payloads,
            _ROWS
            + "replies.copy = {copied: 'Verbs', warning: 'Verbs has no Example field.'};"
            "fire(row('Vocab').querySelector('.omnia-nt-copy'), 'click');"
            "fire(target('Verbs'), 'click'); tick();"
            "out.push(last('revert').data.notice);",
            before="delete window.omniaHost;",
        )

        assert notice == (
            "Memory Stages setup copied to Verbs · Verbs has no Example field."
        )

    def test_a_page_drawn_with_a_notice_says_it_in_its_status_line(
        self, run_in_page, payloads
    ):
        (status,) = _run(
            run_in_page,
            payloads,
            "out.push([q('.ms-status').textContent, q('.ms-status').hidden]);",
            before="window.__MS.notice = 'Memory Stages setup copied to Verbs';",
        )

        assert status == ["Memory Stages setup copied to Verbs", False]

    def test_a_refused_copy_is_said_to_the_window(self, run_in_page, payloads):
        (told_,) = _run(
            run_in_page,
            payloads,
            _ROWS + "replies.copy = {error: 'Not copied — Verbs: no answer field.'};"
            "fire(row('Vocab').querySelector('.omnia-nt-copy'), 'click');"
            "fire(target('Verbs'), 'click'); tick(); out.push(told);",
        )

        assert told_ == [["refused", "Not copied — Verbs: no answer field."]]

    def test_without_a_window_a_refused_copy_is_said_in_the_status_line(
        self, run_in_page, payloads
    ):
        (status,) = _run(
            run_in_page,
            payloads,
            _ROWS + "replies.copy = {error: 'Not copied — Verbs: no answer field.'};"
            "fire(row('Vocab').querySelector('.omnia-nt-copy'), 'click');"
            "fire(target('Verbs'), 'click'); tick();"
            "out.push([q('.ms-status').textContent, q('.ms-status').hidden]);",
            before="delete window.omniaHost;",
        )

        assert status == ["Not copied — Verbs: no answer field.", False]
