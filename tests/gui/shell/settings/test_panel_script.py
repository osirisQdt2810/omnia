"""A pane's sections, dependent fields, shortcuts and pickers, in the shipped script.

The page script is run whole, as the page builder assembles it, on the shared fake DOM
(``tests/fake_dom.js``): a press on a feature's sidebar item opens Voice Answer's real panel
payload in its pane, and what the pane then draws, greys and saves is read back. A harness that re-implemented the grouping
or the greying would pass while the shipped code was broken.
"""

from __future__ import annotations

import json

import pytest

from omnia.core.components.config.fields import ConfigField
from omnia.core.components.config.schema import schema_from_model
from omnia.core.registry import get_registered
from omnia.gui.shell.kit.assets import (
    copy_picker,
    deck_picker,
    info_marker,
    model_source,
    read_asset,
    read_assets,
    row_actions,
    with_i18n,
    with_sender,
)
from omnia.gui.shell.settings import document as settings_html
from omnia.gui.shell.settings.form import panel_payload
from omnia.gui.shell.settings.form.choices.collection import CollectionChoices
from omnia.plugins.reviewing.audio_speed import AudioSpeedPlugin
from omnia.plugins.reviewing.voice_answer import VoiceAnswerPlugin
from omnia.plugins.samples.sample.shared_features.teacher_note.config import (
    TeacherNoteSettings,
)
from tests.gui.model_menu_page import MENU_STEPS
from tests.gui.shell.settings.map_settings import MapSettings


def _with_switched_rows() -> list[str]:
    """Every registered component whose form has a row that needs another row."""
    found = []
    for key, cls in get_registered().items():
        # A component whose schema cannot be built fails here, never left out unseen.
        schema = cls().config_schema()
        if any(field.requires for field in schema):
            found.append(key)
    return found


_WITH_SWITCHED_ROWS = _with_switched_rows()


#: What the page script needs of the document and the window to load and open a pane, beyond
#: what the fake DOM gives: the skeleton of ``settings.html`` with one feature's pane, its
#: sidebar item, inline style properties, text nodes, ``closest``, ``dataset`` and focus.
_PAGE = """
const _create = document.createElement;
document.createElement = function (tag) {
  const node = _create(tag);
  node.style.setProperty = function (k, v) { node.style[k] = v; };
  node.style.removeProperty = function (k) { delete node.style[k]; };
  return node;
};
document.createTextNode = function (text) {
  const node = _create("#text");
  node.textContent = text;
  return node;
};
Node.prototype.focus = function () {};
Node.prototype.closest = function (selector) {
  for (let node = this; node && node.classList; node = node.parentNode) {
    if (matches(node, selector)) { return node; }
  }
  return null;
};
// Timers run when a test says so (tick), so "half a second after the last change" is a step.
const timers = [];
window.setTimeout = function (cb) { timers.push(cb); return timers.length; };
window.clearTimeout = function (id) { if (id) { timers[id - 1] = null; } };
function tick() {
  const due = timers.splice(0, timers.length);
  due.forEach(function (cb) { if (cb) { cb(); } });
}
// Ctrl+S: save what changed, now.
function saveNow() { fire(document.body, "keydown", {key: "s", ctrlKey: true}); }
function saves() {
  return calls.filter(function (m) { return m.indexOf('"save-config"') >= 0; });
}
document.body.dataset = {};
const main = make(document.body, "main", {id: "omnia-main"});
make(main, "section", {id: "omnia-overview"});
const configure = make(document.body, "button", {class: "omnia-nav", "data-pane": "va"});
const view = make(main, "section", {class: "omnia-pane", "data-pane": "va"});
make(view, "h1", {});
const fields = make(view, "div", {class: "omnia-config-fields", "data-fields": "va"});
const refused = make(view, "div", {class: "omnia-pane-refused"});
make(refused, "span", {class: "omnia-callout-text"});
const results = make(main, "section", {id: "omnia-results"});
make(results, "h1", {id: "omnia-results-title"});
make(results, "div", {id: "omnia-results-list"});
make(results, "p", {id: "omnia-results-empty"});
make(document.body, "input", {id: "omnia-search"});
const vi = make(document.body, "button", {"data-op": "set-language", "data-lang": "vi",
  "aria-pressed": "false"});
"""


def _answer(payload: dict) -> str:
    """The bridge: answer ``open-pane`` with ``payload`` (and ``save-config`` with nothing)."""
    return (
        "pycmd = function (msg, cb) { calls.push(msg); if (cb) { cb("
        "msg.indexOf('\"open-pane\"') >= 0 ? " + json.dumps(payload) + " : {}); } };\n"
    )


def _open(payload: dict) -> str:
    """Answer ``open-pane`` with ``payload``, then open it."""
    return _answer(payload) + "fire(configure, 'click');\n"


#: Each row as the test reads it: its group's heading (or ""), and whether it is greyed or
#: hidden.
_READ = """
// Every row in form order, with its group's heading; a group drawn inside a section
// (ConfigField.within) is walked where it sits, under its own heading.
function walk(container, heading, visit) {
  container.forEach(function (child) {
    // A group's line of help, and a view's sub-tabs (05-views.js), are no rows.
    if (child.classList.contains("omnia-section-help") ||
        child.classList.contains("omnia-subtabs")) {
      return;
    }
    // A switch's frame (frameSwitchGroups) is no section: its rows and groups are its section's.
    if (child.classList.contains("omnia-switch-frame")) {
      walk(child.children, heading, visit);
      return;
    }
    if (child.classList.contains("omnia-section")) {
      const head = child.children[0];
      const name = head.querySelector(".omnia-section-name");
      walk(child.children.slice(1), (name || head).textContent, visit);
    } else {
      visit(child, heading);
    }
  });
}
function rows() {
  const found = [];
  walk(fields.children, "", function (row, heading) {
    const reason = row.querySelector(".omnia-field-reason");
    found.push({
      control: row.getAttribute("data-control"),
      section: heading,
      greyed: row.getAttribute("aria-disabled") === "true",
      hidden: row.hidden === true,
      // Set aside by a view switch (another view's row), and a switch's row away from its
      // first view.
      viewOff: row.hasAttribute("data-view-off"),
      // Set aside by a view's sub-tabs (another tab's row), and greyed because its switch, on
      // another tab, is off (05-views.js).
      subtabOff: row.hasAttribute("data-subtab-off"),
      across: row.hasAttribute("data-across-off"),
      away: row.hasAttribute("data-view-away"),
      // Drawn as a child of the row above it: indented, with a connector (page.css).
      child: row.hasAttribute("data-child"),
      // How many levels deep it is drawn (05-form.js markDepths), and the indent it is given.
      depth: Number(row.getAttribute("data-depth") || 0),
      indent: Number(row.style["--omnia-depth"] || 0),
      reason: reason && !reason.hidden ? reason.textContent : "",
    });
  });
  return found;
}
function switchOf(index) {
  const all = [];
  walk(fields.children, "", function (row) { all.push(row); });
  return all[index].querySelector("input");
}
"""


@pytest.fixture
def voice_payload() -> dict:
    plugin = VoiceAnswerPlugin()
    return panel_payload(
        plugin_id="va", name="Voice Answer", fields=plugin.config_schema(), values={}
    )


def _script() -> str:
    return with_i18n(
        with_sender(
            model_source()[1]
            + "\n"
            + deck_picker()[1]
            + "\n"
            + info_marker()[1]
            + "\n"
            + row_actions()[1]
            + "\n"
            + copy_picker()[1]
            + "\n"
            + read_assets(
                settings_html.__file__, "web", names=settings_html._PAGE_JS_PARTS
            )
        )
    )


class TestTheShippedPanel:
    def test_rows_sit_in_their_sections_under_one_heading_each(
        self, run_in_page, voice_payload
    ):
        (drawn,) = run_in_page(
            _PAGE, _script(), _READ, _open(voice_payload), "out.push(rows());"
        )

        assert [row["section"] for row in drawn] == [
            field["section"] for field in voice_payload["fields"]
        ]
        headings = run_in_page(
            _PAGE,
            _script(),
            _open(voice_payload),
            "out.push(fields.querySelectorAll('h3').map(function (h) "
            "{ return h.textContent; }));",
        )[0]
        # The collapsible groups (the two matchings, Spoken score) head with a toggle, not h3.
        assert headings == [
            "Listening",
            "Recognition",
            "The card's answer",
            "Grading",
            "Grade bands",
            "After answering",
        ]

    def test_a_group_within_a_section_is_drawn_inside_it(
        self, run_in_page, voice_payload
    ):
        (nested,) = run_in_page(
            _PAGE,
            _script(),
            _open(voice_payload),
            "out.push(fields.querySelectorAll('.omnia-section-nested').map(function (c) {"
            "  const p = c.parentNode;"
            "  return [p.getAttribute('data-section') || p.getAttribute('data-switch'),"
            "          c.getAttribute('data-section'), c.getAttribute('data-open')];"
            "}));",
        )

        # Grading's four sub-groups inside it; the two that act under Grade spoken answers sit
        # in that switch's frame. The matchings and the spoken score fold until opened
        # (remembered per viewer).
        assert nested == [
            ["Grading", "Answer match", "false"],
            ["Grading", "Key phrases", "false"],
            ["grade_from_coverage", "Spoken score", "false"],
            ["grade_from_coverage", "Grade bands", None],
        ]

    def test_the_five_sections_follow_a_take(self, run_in_page, voice_payload):
        (order,) = run_in_page(
            _PAGE,
            _script(),
            _open(voice_payload),
            "out.push(fields.children.map(function (c) {"
            "  return c.getAttribute('data-section'); }));",
        )

        # Sentence case, never upper case (TODO 49).
        assert order == [
            "Listening",
            "Recognition",
            "The card's answer",
            "Grading",
            "After answering",
        ]

    def test_each_group_says_its_role_and_spoken_score_explains_itself(
        self, run_in_page, voice_payload
    ):
        (helps,) = run_in_page(
            _PAGE,
            _script(),
            _open(voice_payload),
            "out.push(fields.querySelectorAll('.omnia-section-help').map(function (p) {"
            "  return [p.parentNode.getAttribute('data-section'),"
            "          !!p.querySelector('.omnia-im')]; }));",
        )

        assert [name for name, _ in helps] == [
            "Listening",
            "Recognition",
            "The card's answer",
            "Grading",
            "Answer match",
            "Key phrases",
            "Spoken score",
            "Grade bands",
            "After answering",
        ]
        assert [name for name, info in helps if info] == [
            "Answer match",
            "Key phrases",
            "Spoken score",
        ]

    def test_a_group_with_a_line_is_marked_so_folding_keeps_its_gap(
        self, run_in_page, voice_payload
    ):
        # page.css drops a folded heading's foot only without ``data-help``: the mark must be
        # there folded and open alike, or the line under the heading moves.
        (states,) = run_in_page(
            _PAGE,
            _script(),
            _open(voice_payload),
            """
            const group = fields.querySelectorAll('.omnia-section-collapsible').filter(
              function (g) { return g.getAttribute('data-section') === 'Answer match'; })[0];
            const mark = function () {
              return [group.getAttribute('data-open'), group.hasAttribute('data-help')];
            };
            const folded = mark();
            fire(group.querySelector('.omnia-section-toggle'), 'click');
            out.push([folded, mark()]);
            """,
        )

        assert states == [["false", True], ["true", True]]

    def test_the_microphones_button_asks_python_to_check_the_one_on_screen(
        self, run_in_page, voice_payload
    ):
        (sent,) = run_in_page(
            _PAGE,
            _script(),
            _READ,
            _open(voice_payload),
            # The only field with a button: Microphone's "Check level…".
            "fire(document.querySelector('.omnia-field-action'), 'click');"
            "out.push(calls[calls.length - 1]);",
        )
        envelope = json.loads(sent[len("omnia:") :])

        assert envelope["op"] == "field-action"
        assert envelope["data"] == {"key": "microphone", "value": ""}

    def test_a_field_whose_switch_is_off_is_hidden(self, run_in_page, voice_payload):
        keys = [field["key"] for field in voice_payload["fields"]]
        (drawn,) = run_in_page(
            _PAGE, _script(), _READ, _open(voice_payload), "out.push(rows());"
        )
        hidden = {key for key, row in zip(keys, drawn, strict=True) if row["hidden"]}

        # Manual mode, the meaning check and coverage grading are the defaults; the 🎤 button
        # is on.
        assert hidden == {
            "question_overlap",
            "listen_after_seconds",
            "start_timeout_seconds",
            "listen_again",
            "listen_again_times",
            "end_silence_seconds",
            "max_duration_seconds",
            "sensitivity",
            # Noise handling is Standard: Robust's and Neural's rows wait under it.
            "voice_strictness",
            "vad_model",
            "speech_threshold",
            # Bias recognition is not Acoustic check: the scoring rows wait under it.
            "scoring_method",
            "scoring_model",
            # Round 1 is off: its rows wait under it (what both rounds share is set aside by its
            # tab instead).
            "done_answer_by",
            "done_over_audio",
            "done_items",
            "done_tries",
            "done_word_forms",
            "done_word_too",
            "done2_when",
            "done2_answer_by",
            "done2_typed_reviews",
            "done2_over_audio",
            "done2_items",
            "done2_tries",
            "done2_word_forms",
            "done2_word_too",
            "done_aloud_ask",
            "done_aloud_result",
            "done_aloud_item",
            "done_listen_after_seconds",
            # The items are said, not on Auto: its number waits under it.
            "done_typed_reviews",
            # Bias recognition is Full: the other levels' rows wait under it.
            "acoustic_ratio",
            "context_fields",
            "lead_in_fields",
            "neighbours",
            # Scoring method is By words: By sounds' phoneme model waits.
            "sounds_scoring_model",
            "semantic_threshold",
            "self_correction_penalty",
            "good_from",
            "penalty_per_try",
            "grace_seconds",
            # "Say the verdict when the answer shows" is off: its two rows wait under it.
            "verdict_pause_seconds",
            "verdict_when_correct",
            # "Say it again when it was wrong" is off: its tries wait under it.
            "say_again_tries",
            "say_again_practise",
            "slow_floor",
            "hesitation_cost",
        }
        assert not any(row["greyed"] for row in drawn)
        # Their switch is on another sub-tab ("Round 1"): greyed there, never hidden.
        greyed = {key for key, row in zip(keys, drawn, strict=True) if row["across"]}
        assert greyed == {
            "done_mode",
            "done_end_silence_seconds",
            "done_sensitivity",
            "done_idle_minutes",
            "answer_by_shortcut",
            "done_aloud",
            "done2_enabled",
            "done_aloud_make_sounds",
        }

    @pytest.mark.parametrize(
        "switch, child",
        [
            ("submit_after_transcribing", "on_silence"),
            ("grade_from_coverage", "self_correction_penalty"),
        ],
    )
    def test_turning_a_switch_off_hides_its_child_and_on_shows_it(
        self, run_in_page, voice_payload, switch, child
    ):
        keys = [field["key"] for field in voice_payload["fields"]]
        flip = (
            f"const box = switchOf({keys.index(switch)});\n"
            "box.checked = false; fire(box, 'change'); out.push(rows());\n"
            "box.checked = true; fire(box, 'change'); out.push(rows());"
        )

        off, on = run_in_page(_PAGE, _script(), _READ, _open(voice_payload), flip)

        assert (off[keys.index(child)]["hidden"], on[keys.index(child)]["hidden"]) == (
            True,
            False,
        )

    def test_a_child_of_a_hidden_child_is_hidden_too(self, run_in_page, voice_payload):
        keys = [field["key"] for field in voice_payload["fields"]]
        flip = (
            f"const box = switchOf({keys.index('grade_from_coverage')});\n"
            "box.checked = true; fire(box, 'change'); out.push(rows());\n"
            "box.checked = false; fire(box, 'change'); out.push(rows());"
        )

        on, off = run_in_page(_PAGE, _script(), _READ, _open(voice_payload), flip)

        # The penalty is still 25%, but it is hidden: so is "Per extra try" under it.
        assert on[keys.index("penalty_per_try")]["hidden"] is False
        assert off[keys.index("penalty_per_try")]["hidden"] is True

    @staticmethod
    def _grouped() -> dict:
        advanced = {"section": "Advanced", "collapsible": True}
        return panel_payload(
            plugin_id="va",
            name="Kit",
            fields=[
                ConfigField("plain", "Plain", "bool", default=True),
                ConfigField("a", "A", "bool", default=True, **advanced),
                ConfigField("b", "B", "bool", default=True, **advanced),
            ],
            values={},
        )

    #: A viewer's own storage, and a reader of the group as drawn.
    _GROUP = """
    const stored = {};
    window.localStorage = {
      getItem: function (k) { return k in stored ? stored[k] : null; },
      setItem: function (k, v) { stored[k] = String(v); },
    };
    function group() {
      const box = fields.querySelector(".omnia-section-collapsible");
      const head = box.children[0];
      return {open: box.getAttribute("data-open"), expanded: head.getAttribute("aria-expanded"),
              tag: head.tagName || head.tag, text: head.textContent, rows: box.children.length - 1};
    }
    """

    def test_a_collapsible_group_is_a_toggle_header_closed_by_default(
        self, run_in_page
    ):
        (drawn,) = run_in_page(
            _PAGE, _script(), self._GROUP, _open(self._grouped()), "out.push(group());"
        )

        assert (drawn["open"], drawn["expanded"], drawn["rows"]) == (
            "false",
            "false",
            2,
        )
        assert drawn["text"] == "Advanced\u203a"
        assert drawn["tag"].lower() == "button"

    def test_a_click_opens_it_a_second_closes_it_and_the_viewer_remembers(
        self, run_in_page
    ):
        toggle = """
        const head = () => fields.querySelector(".omnia-section-toggle");
        fire(head(), "click"); out.push(group());
        fire(head(), "click"); out.push(group());
        fire(head(), "click");
        """

        opened, closed, again = run_in_page(
            _PAGE,
            _script(),
            self._GROUP,
            _open(self._grouped()),
            toggle,
            # Drawn again (another pane, the next visit): it opens as it was left.
            "fire(configure, 'click'); out.push(group());",
        )

        assert (opened["open"], opened["expanded"]) == ("true", "true")
        assert closed["open"] == "false"
        assert again["open"] == "true"

    def test_a_group_without_storage_still_opens(self, run_in_page):
        toggle = (
            "window.localStorage = undefined;"
            "fire(fields.querySelector('.omnia-section-toggle'), 'click');"
            "out.push(fields.querySelector('.omnia-section-collapsible')"
            ".getAttribute('data-open'));"
        )

        (opened,) = run_in_page(_PAGE, _script(), _open(self._grouped()), toggle)

        assert opened == "true"

    def test_a_child_row_is_hidden_never_greyed_and_says_no_reason(self, run_in_page):
        payload = panel_payload(
            plugin_id="va",
            name="Kit",
            fields=[
                ConfigField("main", "Main", "bool", default=False),
                ConfigField("gone", "Gone", "int", requires="main"),
            ],
            values={},
        )

        (drawn,) = run_in_page(
            _PAGE, _script(), _READ, _open(payload), "out.push(rows());"
        )

        assert (drawn[1]["greyed"], drawn[1]["hidden"], drawn[1]["reason"]) == (
            False,
            True,
            "",
        )

    def test_each_child_sits_one_level_deeper_than_its_parent(self, run_in_page):
        payload = panel_payload(
            plugin_id="va",
            name="Kit",
            fields=[
                ConfigField("grand", "Grandparent", "bool", default=True),
                ConfigField("parent", "Parent", "bool", default=True, requires="grand"),
                ConfigField("child", "Child", "bool", default=True, requires="parent"),
                ConfigField("aunt", "Aunt", "int", default=1, requires="grand"),
                ConfigField("alone", "Alone", "int", default=1),
            ],
            values={},
        )

        (drawn,) = run_in_page(
            _PAGE, _script(), _READ, _open(payload), "out.push(rows());"
        )

        assert [row["depth"] for row in drawn] == [0, 1, 2, 1, 0]
        assert [row["indent"] for row in drawn] == [0, 1, 2, 1, 0]
        assert [row["child"] for row in drawn] == [False, True, True, True, False]

    #: A switch that is itself a child, a plain row that needs it, and a group under it.
    _NESTED_SWITCH = (
        "const frame = fields.querySelector('.omnia-switch-frame');\n"
        "const at = function (n) { return [n.getAttribute('data-key') ||"
        " n.getAttribute('data-section'), n.getAttribute('data-depth'),"
        " n.style['--omnia-depth']]; };\n"
        "out.push([frame.getAttribute('data-depth'), frame.style['--omnia-depth']]);\n"
        "out.push(frame.children.map(at));\n"
        "out.push(at(fields.querySelector('[data-key=\"tries\"]')));\n"
        "out.push(fields.querySelector('[data-key=\"plain\"]').parentNode === frame);"
    )

    def _nested_switch(self) -> dict:
        return panel_payload(
            plugin_id="va",
            name="Kit",
            fields=[
                ConfigField("grand", "Grandparent", "bool", default=True),
                ConfigField("parent", "Parent", "bool", default=True, requires="grand"),
                ConfigField("plain", "Plain", "int", default=1, requires="parent"),
                ConfigField(
                    "tries",
                    "Tries",
                    "int",
                    default=1,
                    section="Under it",
                    section_requires="parent",
                ),
            ],
            values={},
        )

    def test_a_group_goes_on_in_its_sections_block(self, run_in_page):
        # Only the row before another section closes a block at its foot: a group drawn inside
        # the section follows its row under a line (page.css).
        def field(key: str, section: str, within: str = "") -> ConfigField:
            return ConfigField(
                key, key, "bool", default=True, section=section, within=within
            )

        payload = panel_payload(
            plugin_id="va",
            name="Kit",
            fields=[
                field("first", "Grading"),
                field("inner", "Match", within="Grading"),
                field("next", "After"),
                ConfigField("loose", "Loose", "bool", default=True),
                field("last", "End"),
            ],
            values={},
        )

        (ends,) = run_in_page(
            # The test page's nodes know no lastChild, which closes a run.
            "Object.defineProperty(Node.prototype, 'lastChild', {"
            " get: function () { return this.children[this.children.length - 1] || null; }"
            "});",
            _PAGE,
            _script(),
            _open(payload),
            "out.push(fields.querySelectorAll('.omnia-field').filter(function (r) {"
            " return r.classList.contains('omnia-field-end'); }).map(function (r) {"
            " return r.getAttribute('data-key'); }));",
        )

        assert ends == ["loose"]

    def test_a_switchs_frame_holds_its_groups_never_a_plain_row_that_needs_it(
        self, run_in_page
    ):
        *_, held, _tries, plain_framed = run_in_page(
            _PAGE, _script(), _open(self._nested_switch()), self._NESTED_SWITCH
        )

        assert [key for key, *_ in held] == ["parent", "Under it"]
        assert plain_framed is False

    @pytest.mark.parametrize("value, hidden", [(0, True), (2, False)])
    def test_a_group_under_a_number_is_hidden_while_it_is_0(
        self, run_in_page, value, hidden
    ):
        payload = panel_payload(
            plugin_id="va",
            name="Kit",
            fields=[
                ConfigField("tries", "Tries", "int", default=0, minimum=0, maximum=5),
                ConfigField(
                    "wait",
                    "Wait",
                    "int",
                    default=1,
                    section="Retry",
                    section_requires="tries",
                ),
            ],
            values={"tries": value},
        )

        (group,) = run_in_page(
            _PAGE,
            _script(),
            _open(payload),
            "out.push(!!fields.querySelector('[data-section=\"Retry\"]').hidden);",
        )

        assert group is hidden

    def test_a_nested_switchs_frame_is_indented_as_deep_as_its_row(self, run_in_page):
        frame, held, tries, _plain = run_in_page(
            _PAGE, _script(), _open(self._nested_switch()), self._NESTED_SWITCH
        )

        # The frame sits one level in, like its switch; inside it, each indent is counted from
        # the frame's edge (the row's own depth is still its chain's length).
        assert frame == ["1", "1"]
        assert held == [["parent", "1", "0"], ["Under it", "2", "1"]]
        assert tries == ["tries", "3", "2"]

    @pytest.mark.parametrize("component", _WITH_SWITCHED_ROWS)
    def test_every_switchs_children_sit_one_level_under_it_and_hide_when_off(
        self, run_in_page, component
    ):
        """TODO 52, every form: a row that needs a switch is drawn one level deeper than it,
        never at its level, and is hidden (not greyed) while the switch is off."""
        schema = get_registered()[component]().config_schema()
        payload = panel_payload(
            plugin_id=component, name=component, fields=schema, values={}
        )
        fields = {field["key"]: field for field in payload["fields"]}
        keys = list(fields)

        (drawn,) = run_in_page(
            _PAGE, _script(), _READ, _open(payload), "out.push(rows());"
        )
        row = {key: drawn[keys.index(key)] for key in keys}

        for key, field in fields.items():
            parent = fields.get(field.get("requires", ""))
            # A switch on another sub-tab greys its row there instead (TestViewSubtabs).
            if parent is None or field.get("subtab", "") != parent.get("subtab", ""):
                continue
            assert row[key]["depth"] >= row[parent["key"]]["depth"] + 1, (key, parent)
            assert not row[key]["greyed"], key
            # A plain switch that is off (by default) hides it; shown is shown.
            plain = parent["kind"] == "bool" and "requiresValue" not in field
            shown = not row[parent["key"]]["hidden"] and not row[key]["viewOff"]
            if plain and shown:
                assert row[key]["hidden"] is (not parent["value"]), key

    def test_voice_answers_rows_nest_by_their_whole_chain(
        self, run_in_page, voice_payload
    ):
        keys = [field["key"] for field in voice_payload["fields"]]

        (drawn,) = run_in_page(
            _PAGE, _script(), _READ, _open(voice_payload), "out.push(rows());"
        )
        depth = {key: drawn[keys.index(key)]["depth"] for key in keys}

        # Mode (a view switch) → Say “done” (its On the answer tab) → its way.
        # The mode is on another sub-tab, so it starts at the first level there → its wait.
        assert [
            depth[key]
            for key in (
                "mode",
                "done_enabled",
                "done_answer_by",
                "done_typed_reviews",
                "done_mode",
                "done_listen_after_seconds",
            )
        ] == [0, 1, 2, 3, 1, 2]
        # Grade spoken answers → its Spoken score group (one level under it) → that group's
        # self-correction → per extra try; Grade bands' track sits in its group the same way.
        assert [
            depth[key]
            for key in (
                "grade_from_coverage",
                "self_correction_penalty",
                "penalty_per_try",
                "good_from",
            )
        ] == [0, 2, 3, 2]
        # Answer match and Key phrases are no child of it: they act with grading off too.
        assert depth["word_match"] == 0 and depth["stem"] == 0

    def test_spoken_score_and_grade_bands_are_children_of_grade_spoken_answers(
        self, run_in_page, voice_payload
    ):
        keys = [field["key"] for field in voice_payload["fields"]]
        probe = (
            "function groups() { return fields.querySelectorAll('.omnia-section-nested')"
            ".map(function (g) { return [g.getAttribute('data-section'),"
            " g.getAttribute('data-requires'), Number(g.getAttribute('data-depth') || 0),"
            " !!g.hidden]; }); }\n"
            "out.push(groups());\n"
            f"const box = switchOf({keys.index('grade_from_coverage')});\n"
            "box.checked = true; fire(box, 'change'); out.push(groups());"
        )

        off, on = run_in_page(_PAGE, _script(), _READ, _open(voice_payload), probe)

        assert off == [
            ["Answer match", None, 0, False],
            ["Key phrases", None, 0, False],
            ["Spoken score", "grade_from_coverage", 1, True],
            ["Grade bands", "grade_from_coverage", 1, True],
        ]
        assert [hidden for *_rest, hidden in on] == [False, False, False, False]

    def test_choosing_auto_frees_the_hands_free_settings(
        self, run_in_page, voice_payload
    ):
        keys = [field["key"] for field in voice_payload["fields"]]
        hands_free = (
            "question_overlap",
            "start_timeout_seconds",
            "end_silence_seconds",
            "max_duration_seconds",
            "sensitivity",
        )
        pick = (
            "const cards = fields.querySelectorAll('.omnia-choice');\n"
            "fire(cards[1], 'click'); out.push(rows());\n"
            "fire(cards[0], 'click'); out.push(rows());"
        )

        auto, manual = run_in_page(_PAGE, _script(), _READ, _open(voice_payload), pick)

        assert [auto[keys.index(key)]["hidden"] for key in hands_free] == [False] * 5
        assert [manual[keys.index(key)]["hidden"] for key in hands_free] == [True] * 5
        # Listen while the card's audio plays: one level under Mode, beside Start listening
        # after, right after Mode's row.
        overlap, after = keys.index("question_overlap"), keys.index(
            "listen_after_seconds"
        )
        assert (overlap, auto[overlap]["depth"]) == (
            keys.index("mode") + 1,
            auto[after]["depth"],
        )
        assert auto[overlap]["depth"] == auto[keys.index("mode")]["depth"] + 1

    #: The rows each view of the Mode row's switch shows.
    _QUESTION_ROWS = (
        "question_overlap",
        "listen_after_seconds",
        "end_silence_seconds",
        "start_timeout_seconds",
        "listen_again",
        "listen_again_times",
        "max_duration_seconds",
        "sensitivity",
    )
    _ANSWER_ROWS = (
        "answer_panel",
        "say_verdict",
        "verdict_pause_seconds",
        "verdict_when_correct",
        "move_on_when_right",
        "say_again_when_wrong",
        "say_again_tries",
        "say_again_practise",
        "done_enabled",
        "done_items",
        "done_tries",
        "done_word_forms",
        "done_word_too",
        "done2_enabled",
        "done2_when",
        "done2_answer_by",
        "done2_typed_reviews",
        "done2_over_audio",
        "done2_items",
        "done2_tries",
        "done2_word_forms",
        "done2_word_too",
        "done_aloud",
        "done_aloud_ask",
        "done_aloud_result",
        "done_aloud_item",
        "done_aloud_make_sounds",
        "retry_told_by",
        "speak_at_once",
        "done_next_after_seconds",
        "done_mode",
        "done_answer_by",
        "done_typed_reviews",
        "done_over_audio",
        "answer_by_shortcut",
        "done_listen_after_seconds",
        "done_end_silence_seconds",
        "done_sensitivity",
        "done_idle_minutes",
    )

    def test_the_mode_row_draws_both_views_and_opens_on_the_question(
        self, run_in_page, voice_payload
    ):
        (switch,) = run_in_page(
            _PAGE,
            _script(),
            _open(voice_payload),
            "const row = fields.querySelector('[data-key=\"mode\"]');"
            "const views = row.querySelector('.omnia-field-views');"
            "out.push(views.querySelectorAll('.omnia-seg-btn').map(function (b) {"
            "  return [b.textContent, b.getAttribute('aria-pressed')]; }));",
        )

        assert switch == [["On the question", "true"], ["On the answer", "false"]]

    def test_the_switch_shows_one_sides_rows_at_a_time(
        self, run_in_page, voice_payload
    ):
        keys = [field["key"] for field in voice_payload["fields"]]
        flip = (
            "const btns = fields.querySelector('.omnia-field-views')"
            ".querySelectorAll('.omnia-seg-btn');\n"
            "out.push(rows());\n"
            "fire(btns[1], 'click'); out.push(rows());\n"
            "fire(btns[0], 'click'); out.push(rows());"
        )

        question, answer, back = run_in_page(
            _PAGE, _script(), _READ, _open(voice_payload), flip
        )

        def set_aside(drawn, names):
            return [drawn[keys.index(key)]["viewOff"] for key in names]

        on_answer = len(self._ANSWER_ROWS)
        assert set_aside(question, self._QUESTION_ROWS) == [False] * 8
        assert set_aside(question, self._ANSWER_ROWS) == [True] * on_answer
        assert set_aside(answer, self._QUESTION_ROWS) == [True] * 8
        assert set_aside(answer, self._ANSWER_ROWS) == [False] * on_answer
        # The Mode row keeps its label and the switch; its Manual / Auto is the question's.
        mode = keys.index("mode")
        assert (question[mode]["away"], answer[mode]["away"]) == (False, True)
        assert not answer[mode]["viewOff"]
        assert back == question
        # On the answer, "Say “done” to move on" is off: the rows under it wait for it, one
        # level deeper than it (TODO 52); so do the verdict's and saying it again's.
        assert answer[keys.index("done_enabled")]["hidden"] is False
        for parent, child in (
            ("done_enabled", "done_items"),
            ("done_enabled", "done_answer_by"),
            ("say_verdict", "verdict_pause_seconds"),
            ("say_again_when_wrong", "say_again_tries"),
            ("say_again_when_wrong", "say_again_practise"),
        ):
            assert answer[keys.index(child)]["hidden"] is True
            assert (
                answer[keys.index(child)]["depth"]
                == answer[keys.index(parent)]["depth"] + 1
            )
        assert answer[keys.index("done_enabled")]["depth"] == 1

    def test_switching_views_saves_nothing(self, run_in_page, voice_payload):
        (count,) = run_in_page(
            _PAGE,
            _script(),
            _open(voice_payload),
            "const btns = fields.querySelector('.omnia-field-views')"
            ".querySelectorAll('.omnia-seg-btn');"
            "fire(btns[1], 'click'); tick(); tick(); saveNow();"
            "out.push(saves().length);",
        )

        assert count == 0

    def test_every_row_of_a_tab_is_drawn_as_a_child_of_the_switch(
        self, run_in_page, voice_payload
    ):
        """On either tab, each row the tab shows carries the child style (indent and
        connector); the switch's row and a row of every tab stay at the top level."""
        keys = [field["key"] for field in voice_payload["fields"]]
        tab_rows = [
            field["key"] for field in voice_payload["fields"] if field.get("view")
        ]
        flip = (
            "const btns = fields.querySelector('.omnia-field-views')"
            ".querySelectorAll('.omnia-seg-btn');\n"
            "out.push(rows());\n"
            "fire(btns[1], 'click'); out.push(rows());"
        )

        question, answer = run_in_page(
            _PAGE, _script(), _READ, _open(voice_payload), flip
        )

        assert sorted(tab_rows) == sorted(self._QUESTION_ROWS + self._ANSWER_ROWS)
        for drawn in (question, answer):
            children = [drawn[keys.index(key)]["child"] for key in tab_rows]
            assert children == [True] * len(tab_rows)
            # The Mode row is the parent; Bias recognition is the spoken answer's hint,
            # whichever side is shown, so it is no tab's row; its own rows are its children.
            assert drawn[keys.index("mode")]["child"] is False
            assert drawn[keys.index("hint_strength")]["child"] is False
            assert drawn[keys.index("acoustic_ratio")]["child"] is True

    def test_hint_strength_is_seven_segments_a_greyed_one_saying_why(
        self, run_in_page, voice_payload
    ):
        row = next(f for f in voice_payload["fields"] if f["key"] == "hint_strength")
        row["choiceUnavailable"] = ["", "No scoring model available", *[""] * 5]
        probe = (
            "const seg = [].concat(fields.querySelectorAll('.omnia-seg'))"
            ".map(function (g) { return g.querySelectorAll('.omnia-seg-btn'); })"
            ".filter(function (b) { return b.length === 7; })[0];\n"
            "out.push({labels: seg.map(function (b) { return b.textContent; }),"
            " disabled: seg.map(function (b) { return !!b.disabled; }),"
            " notes: fields.querySelectorAll('.omnia-seg-note')"
            ".map(function (n) { return n.textContent; })});"
        )

        (drawn,) = run_in_page(_PAGE, _script(), _open(voice_payload), probe)

        assert drawn["labels"] == [
            "Off",
            "Acoustic check",
            "Light",
            "Lead-in",
            "Sound-alikes",
            "Word list",
            "Full",
        ]
        assert drawn["disabled"] == [False, True, *[False] * 5]
        assert "Acoustic check: No scoring model available" in drawn["notes"]

    def test_so_many_options_stand_under_the_words_not_beside_them(
        self, run_in_page, voice_payload
    ):
        (drawn,) = run_in_page(
            _PAGE,
            _script(),
            _open(voice_payload),
            "out.push(['hint_strength', 'noise_handling'].map(function (key) {"
            " return fields.querySelector('[data-key=\"' + key + '\"]')"
            ".getAttribute('data-variant'); }));",
        )

        assert drawn == ["long", None]

    @pytest.mark.parametrize(
        ("level", "hidden"), [("acoustic", False), ("word_list", False), ("off", True)]
    )
    def test_the_acoustic_checks_rows_show_at_every_level_that_ends_with_it(
        self, run_in_page, voice_payload, level, hidden
    ):
        keys = [field["key"] for field in voice_payload["fields"]]
        row = voice_payload["fields"][keys.index("hint_strength")]
        row["value"] = level

        (drawn,) = run_in_page(
            _PAGE, _script(), _READ, _open(voice_payload), "out.push(rows());"
        )

        assert drawn[keys.index("acoustic_ratio")]["hidden"] is hidden
        assert drawn[keys.index("neighbours")]["hidden"] is True

    def test_the_child_style_is_drawn_from_the_child_mark(self):
        sheet = read_asset(settings_html.__file__, "web", "page.css")

        # One level is 34 px as before; each level deeper adds 18 px (`--omnia-depth`).
        assert (
            ".omnia-field[data-child] { padding-left: calc(16px + 18px * "
            "var(--omnia-depth, 1)); }"
        ) in sheet
        assert ".omnia-field[data-child]::before {" in sheet
        assert "left: calc(18px * var(--omnia-depth, 1))" in sheet
        # Nothing greys a row any more: a child disappears with its switch (TODO 52); only
        # one whose switch is on another sub-tab is greyed (`data-across-off`).
        assert "aria-disabled" not in sheet
        # One mark for every child row: none indented by a route of its own.
        assert ".omnia-field[data-requires]" not in sheet

    def test_turning_the_switch_on_frees_the_field(self, run_in_page, voice_payload):
        keys = [field["key"] for field in voice_payload["fields"]]
        flip = (
            f"const box = switchOf({keys.index('semantic_check')});\n"
            "box.checked = true; fire(box, 'change'); out.push(rows());"
        )

        (drawn,) = run_in_page(_PAGE, _script(), _READ, _open(voice_payload), flip)
        row = drawn[keys.index("semantic_threshold")]

        assert (row["greyed"], row["hidden"], row["reason"]) == (False, False, "")

    def test_a_change_elsewhere_saves_a_greyed_field_as_it_was(
        self, run_in_page, voice_payload
    ):
        keys = [field["key"] for field in voice_payload["fields"]]
        (sent,) = run_in_page(
            _PAGE,
            _script(),
            _READ,
            _open(voice_payload),
            f"const box = switchOf({keys.index('show_button')});"
            "box.checked = !box.checked; fire(box, 'change');"
            "saveNow(); out.push(saves()[0]);",
        )
        values = json.loads(sent[len("omnia:") :])["data"]["values"]

        assert values["semantic_threshold"] == 0.6
        # The grade bands are one track: its three cutoffs, and no key for its fixed bands.
        assert (values["hard_from"], values["good_from"], values["easy_from"]) == (
            0.5,
            0.8,
            0.95,
        )
        assert "" not in values


#: Voice Answer's pane with "Say a word to move on" on, switched to "On the answer".
_ON_THE_ANSWER = (
    "fire(fields.querySelector('.omnia-field-views').querySelectorAll('.omnia-seg-btn')[1],"
    " 'click');\n"
    "function row(key) { return fields.querySelector('[data-key=\"' + key + '\"]'); }\n"
    "function tab(n) { return row('done_mode').querySelectorAll('.omnia-seg-btn')[n]; }\n"
)


class TestTheModeOnTheAnswerTabs:
    """The items' Mode: first on Both rounds, drawn as two tabs like the view switch above it, Auto's Start listening after one level under it."""

    @pytest.fixture
    def saying_done(self) -> dict:
        return panel_payload(
            plugin_id="va",
            name="Voice Answer",
            fields=VoiceAnswerPlugin().config_schema(),
            values={"done_enabled": True},
        )

    def test_round_ones_rows_then_the_shared_ones_mode_first(
        self, run_in_page, saying_done
    ):
        (keys,) = run_in_page(
            _PAGE,
            _script(),
            _open(saying_done),
            "out.push(fields.querySelectorAll('.omnia-field').map(function (r) {"
            " return r.getAttribute('data-key'); }).filter(function (k) {"
            " return k.indexOf('done_') === 0; }));",
        )

        assert keys == [
            "done_enabled",
            "done_answer_by",
            "done_typed_reviews",
            "done_over_audio",
            "done_items",
            "done_tries",
            "done_word_forms",
            "done_word_too",
            "done_mode",
            "done_listen_after_seconds",
            "done_end_silence_seconds",
            "done_sensitivity",
            "done_idle_minutes",
            "done_aloud",
            "done_aloud_ask",
            "done_aloud_result",
            "done_aloud_item",
            "done_aloud_make_sounds",
            "done_next_after_seconds",
        ]

    def test_it_is_two_tabs_drawn_as_the_view_switch_is(self, run_in_page, saying_done):
        (drawn,) = run_in_page(
            _PAGE,
            _script(),
            _open(saying_done),
            _ON_THE_ANSWER,
            "const mode = row('done_mode');"
            "out.push({control: mode.getAttribute('data-control'),"
            " cards: mode.hasAttribute('data-variant')"
            "   || mode.querySelectorAll('.omnia-choice').length > 0,"
            " tabs: mode.querySelectorAll('.omnia-seg-btn').map(function (b) {"
            "   return [b.textContent, b.getAttribute('aria-pressed')]; }),"
            " look: [mode.querySelector('.omnia-ctl').className,"
            "   fields.querySelector('.omnia-field-views').className]});",
        )

        assert drawn["control"] == "segmented"
        assert drawn["cards"] is False
        assert drawn["tabs"] == [["Manual", "false"], ["Auto (hands-free)", "true"]]
        # One control, one look: the view switch is the same segmented control.
        tabs, views = (set(name.split()) for name in drawn["look"])
        assert "omnia-seg" in tabs and "omnia-seg" in views

    def test_each_tab_is_saved(self, run_in_page, saying_done):
        manual, auto = run_in_page(
            _PAGE,
            _script(),
            _READ,
            _open(saying_done),
            _ON_THE_ANSWER,
            "fire(tab(0), 'click'); saveNow(); out.push(saves().pop());",
            "fire(tab(1), 'click'); saveNow(); out.push(saves().pop());",
        )

        def saved(message: str) -> str:
            return json.loads(message[len("omnia:") :])["data"]["values"]["done_mode"]

        assert (saved(manual), saved(auto)) == ("manual", "auto")

    def test_start_listening_after_is_shown_only_under_auto_one_level_deeper(
        self, run_in_page, saying_done
    ):
        keys = [field["key"] for field in saying_done["fields"]]
        auto, manual, back = run_in_page(
            _PAGE,
            _script(),
            _READ,
            _open(saying_done),
            _ON_THE_ANSWER,
            "out.push(rows());",
            "fire(tab(0), 'click'); out.push(rows());",
            "fire(tab(1), 'click'); out.push(rows());",
        )

        def seen(drawn: list, key: str) -> tuple:
            shown = drawn[keys.index(key)]
            return shown["hidden"], shown["depth"]

        mode = seen(auto, "done_mode")
        assert mode == (False, 1)
        assert seen(auto, "done_listen_after_seconds") == (False, 2)
        assert seen(manual, "done_listen_after_seconds") == (True, 2)
        assert back == auto
        # The pause acts in either mode: a sibling of the Mode, never its child.
        for drawn in (auto, manual):
            assert seen(drawn, "done_end_silence_seconds") == (False, 1)


#: Voice Answer's pane: a row by its key, and the Bluetooth headset row's n-th tab.
_HEADSET_ROW = (
    "function row(key) { return fields.querySelector('[data-key=\"' + key + '\"]'); }\n"
    "function tab(n) {"
    " return row('bluetooth_headset').querySelectorAll('.omnia-seg-btn')[n]; }\n"
)


class TestTheBluetoothHeadsetTabs:
    """Under Microphone, at its level: Wait for the switch | Keep the mic open, as tabs, with
    nothing to set under either; a muted line about the devices under it."""

    @pytest.fixture
    def pane(self) -> dict:
        return panel_payload(
            plugin_id="va",
            name="Voice Answer",
            fields=VoiceAnswerPlugin().config_schema(),
            values={},
        )

    def test_it_is_drawn_right_under_the_microphone(self, run_in_page, pane):
        (keys,) = run_in_page(
            _PAGE,
            _script(),
            _open(pane),
            "out.push(fields.querySelectorAll('.omnia-field').map(function (r) {"
            " return r.getAttribute('data-key'); }));",
        )

        at = keys.index("microphone")
        assert keys[at : at + 3] == [
            "microphone",
            "bluetooth_headset",
            "noise_handling",
        ]

    def test_it_is_two_tabs_waiting_by_default(self, run_in_page, pane):
        (drawn,) = run_in_page(
            _PAGE,
            _script(),
            _open(pane),
            _HEADSET_ROW,
            "const headset = row('bluetooth_headset');"
            "out.push({control: headset.getAttribute('data-control'),"
            " cards: headset.querySelectorAll('.omnia-choice').length > 0,"
            " tabs: headset.querySelectorAll('.omnia-seg-btn').map(function (b) {"
            "   return [b.textContent, b.getAttribute('aria-pressed')]; })});",
        )

        assert drawn["control"] == "segmented" and drawn["cards"] is False
        assert drawn["tabs"] == [
            ["Wait for the switch", "true"],
            ["Keep the mic open", "false"],
        ]

    def test_each_tab_is_saved(self, run_in_page, pane):
        keep, wait = run_in_page(
            _PAGE,
            _script(),
            _READ,
            _open(pane),
            _HEADSET_ROW,
            "fire(tab(1), 'click'); saveNow(); out.push(saves().pop());",
            "fire(tab(0), 'click'); saveNow(); out.push(saves().pop());",
        )

        def saved(message: str) -> str:
            values = json.loads(message[len("omnia:") :])["data"]["values"]
            return values["bluetooth_headset"]

        assert (saved(keep), saved(wait)) == ("keep_open", "wait")

    def test_no_tab_shows_a_row_of_its_own(self, run_in_page, pane):
        keys = [field["key"] for field in pane["fields"]]
        wait, keep = run_in_page(
            _PAGE,
            _script(),
            _READ,
            _open(pane),
            _HEADSET_ROW,
            "out.push(rows());",
            "fire(tab(1), 'click'); out.push(rows());",
        )

        # Wait for the switch waits on its own: switching tabs shows or hides nothing.
        assert "headset_wait_seconds" not in keys
        assert wait == keep

    def test_its_line_is_drawn_under_it(self, run_in_page, pane):
        line = (
            "Your microphone and speakers are the same Bluetooth headset: AeroPhones X2"
        )
        for field in pane["fields"]:
            if field["key"] == "bluetooth_headset":
                field["status"] = line
        (drawn,) = run_in_page(
            _PAGE,
            _script(),
            _open(pane),
            _HEADSET_ROW,
            "const status = row('bluetooth_headset').querySelector('.omnia-field-status');"
            "out.push([status.textContent,"
            " !!row('microphone').querySelector('.omnia-field-status')]);",
        )

        assert drawn == [line, False]


class TestTwoNumbersOnOneRow:
    """``inline_with``: Voice Answer's grace is one row, "[2] s + [0.5] s per extra key phrase"."""

    def test_the_row_draws_both_and_a_save_sends_both(self, run_in_page, voice_payload):
        keys = [field["key"] for field in voice_payload["fields"]]
        assert "grace_per_extra_phrase_seconds" not in keys
        index = keys.index("grace_seconds")
        drawn, sent = run_in_page(
            _PAGE,
            _script(),
            _READ,
            _open(voice_payload),
            "const all = [];"
            "walk(fields.children, '', function (row) { all.push(row); });"
            f"const row = all[{index}];"
            "const boxes = row.querySelectorAll('.omnia-stepper-num');"
            "out.push({count: boxes.length,"
            "  joiner: row.querySelector('.omnia-inline-joiner').textContent});"
            "boxes[1].value = '0'; fire(boxes[1], 'input'); fire(boxes[1], 'change');"
            "saveNow(); out.push(saves()[0]);",
        )
        values = json.loads(sent[len("omnia:") :])["data"]["values"]

        assert drawn == {"count": 2, "joiner": "+"}
        assert (values["grace_seconds"], values["grace_per_extra_phrase_seconds"]) == (
            2.0,
            0.0,
        )

    def test_hesitation_is_one_row_of_a_cost_a_most_and_a_long_pause(
        self, run_in_page, voice_payload
    ):
        keys = [field["key"] for field in voice_payload["fields"]]
        index = keys.index("hesitation_cost")
        drawn, sent = run_in_page(
            _PAGE,
            _script(),
            _READ,
            _open(voice_payload),
            "const all = [];"
            "walk(fields.children, '', function (row) { all.push(row); });"
            f"const row = all[{index}];"
            "const boxes = row.querySelectorAll('.omnia-stepper-num');"
            "const joiners = row.querySelectorAll('.omnia-inline-joiner');"
            "out.push({count: boxes.length,"
            "  shown: [boxes[0].value, boxes[1].value, boxes[2].value],"
            "  joiners: [joiners[0].textContent, joiners[1].textContent]});"
            "boxes[2].value = '2'; fire(boxes[2], 'input'); fire(boxes[2], 'change');"
            "saveNow(); out.push(saves()[0]);",
        )
        values = json.loads(sent[len("omnia:") :])["data"]["values"]

        assert drawn == {
            "count": 3,
            "shown": ["5", "15", "1.2"],
            "joiners": ["per hesitation, at most", ", a pause over"],
        }
        assert (
            values["hesitation_cost"],
            values["hesitation_cap"],
            values["hesitation_long_pause_seconds"],
        ) == (0.05, 0.15, 2.0)

    def test_each_joiner_and_its_number_stay_together_and_the_groups_wrap(
        self, run_in_page, voice_payload
    ):
        """A narrow window wraps the groups instead of pushing them over the title (TODO 38)."""
        keys = [field["key"] for field in voice_payload["fields"]]
        index = keys.index("hesitation_cost")
        (drawn,) = run_in_page(
            _PAGE,
            _script(),
            _READ,
            _open(voice_payload),
            "const all = [];"
            "walk(fields.children, '', function (row) { all.push(row); });"
            f"const row = all[{index}];"
            "const groups = row.querySelectorAll('.omnia-inline-group');"
            "out.push({inline: row.hasAttribute('data-inline'),"
            "  groups: groups.map(function (g) {"
            "    return [g.querySelectorAll('.omnia-inline-joiner').length,"
            "            g.querySelectorAll('.omnia-stepper-num').length]; })});",
        )

        assert drawn == {"inline": True, "groups": [[0, 1], [1, 1], [1, 1]]}

    def test_a_switch_carries_its_number_before_it_shown_only_while_on(
        self, run_in_page
    ):
        """Voice Answer's "Ask for an item aloud": "then wait [0.3] s [switch]", the switch
        at the row's end, the wait hidden while it is off and saved with it (TODO 58).
        """
        payload = panel_payload(
            plugin_id="va",
            name="Voice Answer",
            fields=VoiceAnswerPlugin().config_schema(),
            values={"done_enabled": True, "done_aloud": True},
        )
        drawn, shown, sent = run_in_page(
            _PAGE,
            _script(),
            _open(payload),
            "const row = fields.querySelector('[data-key=\"done_aloud_ask\"]');"
            "const groups = row.querySelectorAll('.omnia-inline-group');"
            "const box = row.querySelectorAll('input').filter(function (i) {"
            "  return i.type === 'checkbox'; })[0];"
            "out.push({switch: row.getAttribute('data-control'),"
            "  order: groups.map(function (g) {"
            "    return g.querySelector('.omnia-switch') ? 'switch'"
            "      : g.querySelector('.omnia-inline-joiner').textContent; }),"
            "  wait: row.querySelector('.omnia-stepper-num').value,"
            "  hidden: groups[0].hidden});"
            "box.checked = true; fire(box, 'change');"
            "out.push(!groups[0].hidden);"
            "saveNow(); out.push(saves()[0]);",
        )
        values = json.loads(sent[len("omnia:") :])["data"]["values"]

        assert drawn == {
            "switch": "switch",
            "order": ["then wait", "switch"],
            "wait": "0.3",
            "hidden": True,
        }
        assert shown is True
        assert (values["done_aloud_ask"], values["done_aloud_ask_pause_seconds"]) == (
            True,
            0.3,
        )

    def test_the_page_lets_the_groups_wrap_and_keeps_room_for_the_title(self):
        css = read_asset(settings_html.__file__, "web", "page.css")
        rule = css.split(".omnia-field-control--inline {", 1)[1].split("}", 1)[0]
        assert "flex-wrap: wrap" in rule
        group = css.split(".omnia-inline-group {", 1)[1].split("}", 1)[0]
        assert "white-space: nowrap" in group
        assert (
            ".omnia-field[data-inline] { grid-template-columns: minmax(45%, 1fr)" in css
        )


#: Voice Answer's "Say it again when it was wrong" row and its tick box (``companion``).
_TICK_ROW = """
const again = fields.querySelector('[data-key="say_again_when_wrong"]');
const group = again.querySelector('.omnia-companion');
const parts = again.querySelector('.omnia-field-control').children;
function boxes() {
  return again.querySelectorAll('input').filter(function (i) {
    return i.type === 'checkbox'; });
}
function seen() {
  return {hidden: group.hidden === true, ticked: boxes()[0].checked,
    words: group.querySelector('.omnia-tick-words').textContent,
    order: parts.map(function (p) {
      return p.querySelector('.omnia-switch') || p.classList.contains('omnia-switch')
        ? 'switch' : p.classList.contains('omnia-companion') ? 'tick' : '?'; }),
    info: !!group.querySelector('.omnia-im-btn'),
    why: again.querySelectorAll('.omnia-companion-why').map(function (w) {
      return [w.textContent, w.hidden === true]; }),
    greyed: group.hasAttribute('data-unavailable')};
}
"""


class TestATickBoxOnASwitchsRow:
    """``companion``: "Say it again when it was wrong: [✓] while the audio plays ⓘ [switch]",
    the box shown only while the switch is on and saved under its own key (TODO 77)."""

    @staticmethod
    def _payload(**values) -> dict:
        return panel_payload(
            plugin_id="va",
            name="Voice Answer",
            fields=VoiceAnswerPlugin().config_schema(),
            values=values,
        )

    def test_it_sits_before_the_switch_and_hides_with_it(self, run_in_page):
        on, off = run_in_page(
            _PAGE,
            _script(),
            _open(self._payload(say_again_when_wrong=True)),
            _TICK_ROW,
            "out.push(seen());",
            "const sw = boxes()[1]; sw.checked = false; fire(sw, 'change');"
            "out.push(seen());",
        )

        assert on == {
            "hidden": False,
            "ticked": True,
            "words": "while the audio plays",
            "order": ["tick", "switch"],
            "info": True,
            "why": [],
            "greyed": False,
        }
        assert off["hidden"] is True

    def test_off_it_is_hidden_and_shown_once_switched_on(self, run_in_page):
        off, on = run_in_page(
            _PAGE,
            _script(),
            _open(self._payload()),
            _TICK_ROW,
            "out.push(seen().hidden);",
            "const sw = boxes()[1]; sw.checked = true; fire(sw, 'change');"
            "out.push(seen().hidden);",
        )

        assert (off, on) == (True, False)

    def test_a_save_sends_it_under_its_own_key(self, run_in_page):
        (sent,) = run_in_page(
            _PAGE,
            _script(),
            _open(self._payload(say_again_when_wrong=True)),
            _TICK_ROW,
            "const box = boxes()[0]; box.checked = false; fire(box, 'change');"
            "saveNow(); out.push(saves()[0]);",
        )
        values = json.loads(sent[len("omnia:") :])["data"]["values"]

        assert (values["say_again_when_wrong"], values["say_again_overlap"]) == (
            True,
            False,
        )

    def test_one_that_cannot_act_here_is_greyed_with_why_and_hides_with_it(
        self, run_in_page
    ):
        payload = self._payload(say_again_when_wrong=True)
        for field in payload["fields"]:
            if field["key"] == "say_again_when_wrong":
                field["companion"]["unavailable"] = "Sound goes to speakers"
        on, off = run_in_page(
            _PAGE,
            _script(),
            _open(payload),
            _TICK_ROW,
            "out.push(seen());",
            "const sw = boxes()[1]; sw.checked = false; fire(sw, 'change');"
            "out.push(seen().why);",
        )

        assert on["greyed"] is True
        assert on["why"] == [["Sound goes to speakers", False]]
        assert off == [["Sound goes to speakers", True]]

    def test_the_page_draws_it_small_and_greys_it(self):
        css = read_asset(settings_html.__file__, "web", "page.css")

        assert ".omnia-companion[data-unavailable] .omnia-tick { opacity:" in css
        assert ".omnia-companion-why[hidden] { display: none; }" in css


class TestASwitchThatCannotActHere:
    """A switch's ``status_from`` line says why it cannot act on this computer now: the switch
    is greyed, the line under it says why, and it still switches (TODO 79: "Listen while the
    card's audio plays" without headphones)."""

    _ROW = """
const row = fields.querySelector('[data-key="question_overlap"]');
function seen() {
  return {greyed: row.hasAttribute('data-unavailable'),
    why: row.querySelectorAll('.omnia-field-status').map(function (w) {
      return w.textContent; })};
}
"""

    @staticmethod
    def _payload(status: str) -> dict:
        payload = panel_payload(
            plugin_id="va",
            name="Voice Answer",
            fields=VoiceAnswerPlugin().config_schema(),
            values={"mode": "auto"},
        )
        for field in payload["fields"]:
            if field["key"] == "question_overlap":
                field.pop("status", None)
                if status:
                    field["status"] = status
        return payload

    def test_it_is_greyed_with_why(self, run_in_page):
        (seen,) = run_in_page(
            _PAGE,
            _script(),
            _open(self._payload("Sound goes to speakers")),
            self._ROW,
            "out.push(seen());",
        )

        assert seen == {"greyed": True, "why": ["Sound goes to speakers"]}

    def test_one_that_can_act_is_drawn_as_ever(self, run_in_page):
        (seen,) = run_in_page(
            _PAGE, _script(), _open(self._payload("")), self._ROW, "out.push(seen());"
        )

        assert seen == {"greyed": False, "why": []}

    def test_the_page_greys_only_the_switch(self):
        css = read_asset(settings_html.__file__, "web", "page.css")

        assert (
            ".omnia-field[data-unavailable] > .omnia-field-head > .omnia-field-control"
            " > .omnia-ctl--switch {" in css
        )


#: A page built on a pane, as a language switch or a reopened window builds it, with Anki's
#: bridge as it really arrives: Anki injects ``pycmd`` at DocumentReady and defines it once its
#: QWebChannel connects, so there is none while the page's own script runs.
_BUILT_ON_THE_PANE_BEFORE_THE_BRIDGE = (
    'document.body.setAttribute("data-pane", "va");\npycmd = undefined;\n'
)


class TestAPageBuiltOnAPane:
    def test_its_settings_are_drawn_once_the_bridge_connects(
        self, run_in_page, voice_payload
    ):
        (state,) = run_in_page(
            _PAGE,
            _BUILT_ON_THE_PANE_BEFORE_THE_BRIDGE,
            _script(),
            _READ,
            _answer(voice_payload),
            "tick();",
            "out.push({rows: rows().length, asked: calls.filter(function (m) {"
            " return m.indexOf('\"open-pane\"') >= 0; }).length});",
        )

        assert state == {"rows": len(voice_payload["fields"]), "asked": 1}


@pytest.fixture
def speed_payload() -> dict:
    plugin = AudioSpeedPlugin()
    return panel_payload(
        plugin_id="va",
        name="Audio Speed",
        fields=plugin.config_schema(),
        values={"reset_shortcut": "Ctrl+]"},
        describe_shortcut=lambda value: f"<{value}>",
    )


#: Each shortcut control as the test reads it, by key, and the values a Save would send.
_SHORTCUTS = """
function control(key) {
  return fields.querySelectorAll(".omnia-ctl--shortcut")[KEYS.indexOf(key)];
}
function shown(key) {
  const node = control(key);
  const warn = node.querySelector(".omnia-keys-warn");
  return {
    keys: node.querySelector(".omnia-keys-value").textContent,
    button: node.querySelector(".omnia-keys-record").textContent,
    warning: warn.hidden ? "" : warn.textContent,
    state: node.getAttribute("data-state"),
  };
}
function saved() {
  saveNow();
  return JSON.parse(saves()[saves().length - 1].slice("omnia:".length)).data.values;
}
// A change to another setting, so a save goes out and what it sends can be read.
function touch() {
  const box = fields.querySelectorAll(".omnia-ctl--switch")[0].querySelector("input");
  box.checked = !box.checked;
  fire(box, "change");
}
"""


def _keys(payload: dict) -> str:
    keys = [row["key"] for row in payload["fields"] if row["control"] == "shortcut"]
    return f"const KEYS = {json.dumps(keys)};\n"


class TestTheShortcutControl:
    def test_with_a_key_of_ankis_own_it_is_two_buttons(self, run_in_page):
        from omnia.plugins.reviewing.settings.answer_key import AnswerKeySetting

        payload = panel_payload(
            plugin_id="answer_key",
            name="Shortcuts",
            fields=AnswerKeySetting().config_schema(),
            values={"submit_key": ""},
            describe_shortcut=lambda value: f"<{value}>",
        )
        states = run_in_page(
            _PAGE,
            _script(),
            _keys(payload),
            _SHORTCUTS,
            _open(payload),
            """
            const row = control("submit_key");
            const two = row.querySelectorAll(".omnia-seg-btn");
            function look() {
              return Array.from(two).map(function (b) {
                return [b.textContent, b.getAttribute("aria-pressed")];
              });
            }
            out.push(look());
            window.omniaSettings.setShortcut("submit_key",
              {value: "Tab", display: "Tab", takenBy: []});
            out.push(look());
            touch();
            out.push(saved().submit_key);
            fire(two[0], "click");
            out.push(look());
            touch();
            out.push(saved().submit_key);
            """,
        )

        assert states == [
            [["Default", "true"], ["Press a key…", "false"]],
            [["Default", "false"], ["Tab", "true"]],
            "Tab",
            [["Default", "true"], ["Press a key…", "false"]],
            "",
        ]

    def test_it_shows_the_keys_as_this_platform_writes_them(
        self, run_in_page, speed_payload
    ):
        (state,) = run_in_page(
            _PAGE,
            _script(),
            _keys(speed_payload),
            _SHORTCUTS,
            _open(speed_payload),
            "out.push(shown('reset_shortcut'));",
        )

        assert state["keys"] == "<Ctrl+]>"
        assert state["button"] == "Change\u2026"

    def test_record_asks_python_for_the_keys_of_that_field(
        self, run_in_page, speed_payload
    ):
        (sent,) = run_in_page(
            _PAGE,
            _script(),
            _keys(speed_payload),
            _SHORTCUTS,
            _open(speed_payload),
            "fire(control('reset_shortcut').querySelector('.omnia-keys-record'), 'click');"
            "out.push(calls[calls.length - 1]);",
        )
        envelope = json.loads(sent[len("omnia:") :])

        assert envelope["op"] == "capture-shortcut"
        assert envelope["data"] == {
            "key": "reset_shortcut",
            "value": "Ctrl+]",
            "label": "Reset speed shortcut",
        }

    def test_a_change_elsewhere_saves_the_shortcuts_exactly_as_stored(
        self, run_in_page, speed_payload
    ):
        (values,) = run_in_page(
            _PAGE,
            _script(),
            _keys(speed_payload),
            _SHORTCUTS,
            _open(speed_payload),
            "touch(); out.push(saved());",
        )
        stored = {
            row["key"]: row["value"]
            for row in speed_payload["fields"]
            if row["control"] == "shortcut"
        }

        assert {key: values[key] for key in stored} == stored

    def test_a_recorded_shortcut_is_shown_and_saved(self, run_in_page, speed_payload):
        state, values = run_in_page(
            _PAGE,
            _script(),
            _keys(speed_payload),
            _SHORTCUTS,
            _open(speed_payload),
            "window.omniaSettings.setShortcut('reset_shortcut',"
            " {value: 'F9', display: 'F9!', takenBy: []});"
            "out.push(shown('reset_shortcut')); out.push(saved());",
        )

        assert (state["keys"], state["warning"]) == ("F9!", "")
        assert values["reset_shortcut"] == "F9"

    def test_keys_another_field_here_holds_are_named(self, run_in_page, speed_payload):
        (state,) = run_in_page(
            _PAGE,
            _script(),
            _keys(speed_payload),
            _SHORTCUTS,
            _open(speed_payload),
            "window.omniaSettings.setShortcut('reset_shortcut',"
            " {value: ']', display: ']', takenBy: ['Some menu item']});"
            "out.push(shown('reset_shortcut'));",
        )

        assert state["state"] == "taken"
        assert state["warning"] == ("Also used by Some menu item, Speed up shortcut.")

    def test_a_clash_that_is_gone_stops_being_reported(
        self, run_in_page, speed_payload
    ):
        held, freed = run_in_page(
            _PAGE,
            _script(),
            _keys(speed_payload),
            _SHORTCUTS,
            _open(speed_payload),
            "window.omniaSettings.setShortcut('reset_shortcut',"
            " {value: ']', display: ']', takenBy: []});"
            "out.push(shown('speed_up_shortcut').warning);"
            "fire(control('reset_shortcut').querySelector('.omnia-keys-clear'), 'click');"
            "out.push(shown('speed_up_shortcut').warning);",
        )

        assert held == "Also used by Reset speed shortcut."
        assert freed == ""

    def test_clear_leaves_it_unbound(self, run_in_page, speed_payload):
        state, values = run_in_page(
            _PAGE,
            _script(),
            _keys(speed_payload),
            _SHORTCUTS,
            _open(speed_payload),
            "fire(control('reset_shortcut').querySelector('.omnia-keys-clear'), 'click');"
            "out.push(shown('reset_shortcut')); out.push(saved());",
        )

        assert (state["keys"], state["button"]) == ("Not set", "Record\u2026")
        assert values["reset_shortcut"] == ""


# The combobox picker is the note type one: a deck is picked with the deck picker (below).
_DECKS = CollectionChoices(note_types=("Default", "Languages::French", "Words"))


def _picker_payload(value: str, *, allow_new: bool) -> dict:
    field = ConfigField(
        key="deck", label="Note type", kind="note_type", default="", allow_new=allow_new
    )
    return panel_payload(
        plugin_id="va",
        name="Picker",
        fields=[field],
        values={"deck": value},
        choices=_DECKS,
    )


#: The picker as the test reads it, and the value a Save would send.
_PICKER = """
const box = () => fields.querySelector(".omnia-pick-input");
function seen() {
  const root = fields.querySelector(".omnia-pick");
  const note = root.querySelector(".omnia-pick-note");
  return {
    typed: box().value,
    state: root.getAttribute("data-state"),
    note: note.hidden ? "" : note.textContent,
    // An open list is drawn on <body>; a closed one waits in its dropdown.
    listed: (document.querySelector(".omnia-drop-floating") || root).querySelectorAll(".omnia-drop-item").map(function (item) {
      return item.textContent.slice(1);
    }),
  };
}
function saved() {
  saveNow();
  const sent = saves();
  return sent.length ? JSON.parse(sent[sent.length - 1].slice("omnia:".length)).data.values.deck : null;
}
function type(text) { box().value = text; fire(box(), "input"); }
function enter() { fire(box(), "keydown", {key: "Enter"}); }
"""


class TestThePicker:
    def test_focus_lists_every_name_and_typing_narrows_it(self, run_in_page):
        everything, narrowed = run_in_page(
            _PAGE,
            _script(),
            _PICKER,
            _open(_picker_payload("Words", allow_new=False)),
            "fire(box(), 'focus'); out.push(seen().listed);"
            "type('fren'); out.push(seen().listed);",
        )

        assert everything == ["Default", "Languages::French", "Words"]
        assert narrowed == ["Languages::French"]

    def test_picking_a_name_is_what_is_saved(self, run_in_page):
        (value,) = run_in_page(
            _PAGE,
            _script(),
            _PICKER,
            _open(_picker_payload("Words", allow_new=False)),
            "fire(box(), 'focus');"
            "fire(document.querySelector('.omnia-drop-floating').querySelectorAll('.omnia-drop-item')[0], 'click');"
            "out.push(saved());",
        )

        assert value == "Default"

    def test_a_stored_name_the_collection_lacks_is_kept_and_said(self, run_in_page):
        state, value = run_in_page(
            _PAGE,
            _script(),
            _PICKER,
            _open(_picker_payload("Gone", allow_new=False)),
            "out.push(seen()); out.push(saved());",
        )

        assert (state["typed"], state["state"]) == ("Gone", "missing")
        assert state["note"] == "Not in this collection: kept as it is."
        assert value is None  # kept as stored: nothing to save

    def test_a_new_name_is_kept_where_new_ones_are_allowed(self, run_in_page):
        state, value = run_in_page(
            _PAGE,
            _script(),
            _PICKER,
            _open(_picker_payload("Words", allow_new=True)),
            "type('Omnia::Fresh'); enter(); out.push(seen()); out.push(saved());",
        )

        assert state["state"] == "new"
        assert state["note"] == (
            "Not in this collection yet: created the first time it is used."
        )
        assert value == "Omnia::Fresh"

    def test_elsewhere_a_typed_name_that_matches_nothing_is_not_kept(self, run_in_page):
        state, value = run_in_page(
            _PAGE,
            _script(),
            _PICKER,
            _open(_picker_payload("Words", allow_new=False)),
            "type('Nowhere'); enter(); out.push(seen()); out.push(saved());",
        )

        assert (state["typed"], value) == ("Words", None)


class TestTheDeckPicker:
    """A deck field is drawn with the kit's deck picker: picked, or made with Add deck…."""

    _FIELD = ConfigField(key="deck", label="Deck", kind="deck", default="")
    _STEPS = """
    function items() { return document.querySelectorAll('.omnia-mm-item'); }
    function openMenu() { fire(fields.querySelector('.omnia-mm-button'), 'click'); }
    function savedDeck() {
      saveNow();
      const sent = saves();
      return sent.length
        ? JSON.parse(sent[sent.length - 1].slice("omnia:".length)).data.values.deck : null;
    }
    """

    def _payload(self) -> dict:
        return panel_payload(
            plugin_id="va",
            name="Decks",
            fields=[self._FIELD],
            values={"deck": "Words"},
            choices=CollectionChoices(decks=("Default", "Words")),
        )

    def test_it_offers_the_decks_and_add_deck_with_no_text_box(self, run_in_page):
        offered, boxes = run_in_page(
            _PAGE,
            _script(),
            self._STEPS,
            _open(self._payload()),
            "openMenu(); out.push(items().map(function (i) {"
            " return i.querySelector('.omnia-mm-name').textContent; }),"
            " fields.querySelectorAll('.omnia-pick-input').length);",
        )

        assert offered == ["Default", "Words", "Add deck…"]
        assert boxes == 0

    def test_picking_a_deck_is_what_is_saved(self, run_in_page):
        (value,) = run_in_page(
            _PAGE,
            _script(),
            self._STEPS,
            _open(self._payload()),
            "openMenu(); fire(items()[0], 'click'); out.push(savedDeck());",
        )

        assert value == "Default"

    def test_add_deck_asks_python_to_create_it(self, run_in_page):
        (asked,) = run_in_page(
            _PAGE,
            _script(),
            self._STEPS,
            _open(self._payload()),
            "openMenu(); const all = items(); fire(all[all.length - 1], 'click');"
            "fields.querySelector('.omnia-dp-input').value = 'Reading';"
            "fire(fields.querySelector('.omnia-dp-confirm'), 'click');"
            "out.push(calls.filter(function (c) { return c.indexOf('create-deck') >= 0; })"
            ".map(function (c) { return JSON.parse(c.slice('omnia:'.length)).data; }));",
        )

        assert asked == [{"name": "Reading"}]


def _dropdown_and_picker() -> dict:
    fields = [
        ConfigField(
            key="mode",
            label="Mode",
            kind="choice",
            default="a",
            choices=("a", "b", "c", "d"),
        ),
        ConfigField(
            key="deck", label="Note type", kind="note_type", default="", allow_new=True
        ),
    ]
    return panel_payload(
        plugin_id="va", name="Both", fields=fields, values={}, choices=_DECKS
    )


#: Records which element each focus() lands on, after the panel is open.
_FOCUS = """
let focused = [];
Node.prototype.focus = function () { focused.push(this); };
const dropButton = () => fields.querySelector(".omnia-drop-btn");
const pickerBox = () => fields.querySelector(".omnia-pick-input");
"""


class TestClosingADropdownLeavesTheFocus:
    """Only a close the dropdown caused itself hands the focus back to its button."""

    def test_opening_a_picker_keeps_the_focus_in_its_box(self, run_in_page):
        (stolen,) = run_in_page(
            _PAGE,
            _script(),
            _open(_dropdown_and_picker()),
            _FOCUS,
            "fire(dropButton(), 'click'); focused = [];"
            "fire(pickerBox(), 'focus');"
            "out.push(focused.indexOf(dropButton()) >= 0);",
        )

        assert stolen is False

    def test_a_click_elsewhere_closes_it_without_taking_the_focus(self, run_in_page):
        stolen, still_open = run_in_page(
            _PAGE,
            _script(),
            _open(_dropdown_and_picker()),
            _FOCUS,
            "fire(dropButton(), 'click'); focused = [];"
            "fire(view, 'click');"
            "out.push(focused.indexOf(dropButton()) >= 0);"
            "out.push(!!fields.querySelector('.omnia-drop.omnia-open'));",
        )

        assert (stolen, still_open) == (False, False)

    def test_escape_still_hands_it_back(self, run_in_page):
        (returned,) = run_in_page(
            _PAGE,
            _script(),
            _open(_dropdown_and_picker()),
            _FOCUS,
            "document.body.dataset.view = 'config';"
            "fire(dropButton(), 'click'); focused = [];"
            "fire(document.body, 'keydown', {key: 'Escape'});"
            "out.push(focused.indexOf(dropButton()) >= 0);",
        )

        assert returned is True


#: The dropdown's button at a place in a window 800 px tall, and its list as the page drew it.
_PLACED = """
window.innerHeight = 800;
function placeDrop(top) {
  fields.querySelector(".omnia-drop").getBoundingClientRect = function () {
    return {top: top, bottom: top + 30, left: 600, right: 820, width: 220};
  };
}
const openList = () => document.querySelector(".omnia-drop-floating");
"""


class TestADropdownsListIsDrawnOverEverything:
    """Open, a list lives on <body> (nothing paints over it or clips it), placed by its button."""

    def test_it_opens_on_the_body_under_its_button_and_goes_back_when_closed(
        self, run_in_page
    ):
        on_body, top, bottom, in_drop, hidden = run_in_page(
            _PAGE,
            _script(),
            _open(_dropdown_and_picker()),
            _PLACED,
            "placeDrop(100); fire(fields.querySelector('.omnia-drop-btn'), 'click');"
            "out.push(openList().parentNode === document.body);"
            "out.push(openList().style.top); out.push(openList().style.bottom);"
            "fire(document.querySelectorAll('.omnia-drop-item')[1], 'click');"
            "const list = fields.querySelector('.omnia-drop').querySelector('.omnia-drop-list');"
            "out.push(!!list && !openList()); out.push(list.hidden);",
        )

        assert on_body is True
        assert (top, bottom) == ("134px", "auto")
        assert (in_drop, hidden) == (True, True)

    def test_it_flips_up_near_the_foot_of_the_window(self, run_in_page):
        top, bottom = run_in_page(
            _PAGE,
            _script(),
            _open(_dropdown_and_picker()),
            _PLACED,
            "placeDrop(720); fire(fields.querySelector('.omnia-drop-btn'), 'click');"
            "out.push(openList().style.top); out.push(openList().style.bottom);",
        )

        assert (top, bottom) == ("auto", "84px")

    def test_a_click_in_the_open_list_is_not_a_click_outside(self, run_in_page):
        (picked,) = run_in_page(
            _PAGE,
            _script(),
            _open(_dropdown_and_picker()),
            _PLACED,
            "placeDrop(100); fire(fields.querySelector('.omnia-drop-btn'), 'click');"
            "fire(document.querySelectorAll('.omnia-drop-item')[2], 'click');"
            "out.push(fields.querySelector('.omnia-drop-value').textContent);",
        )

        assert picked == "c"

    def test_a_pick_is_a_change_heard_around_its_dropdown(self, run_in_page):
        # The pick's own click happens on <body>, beyond the dropdown's ancestors.
        clicks, changes = run_in_page(
            _PAGE,
            _script(),
            _open(_dropdown_and_picker()),
            _PLACED,
            "const heard = {click: 0, change: 0};"
            "fields.addEventListener('click', function () { heard.click += 1; });"
            "fields.addEventListener('change', function (ev) {"
            " heard.change += ev.target === fields.querySelector('.omnia-drop') ? 1 : 0; });"
            "placeDrop(100); fire(fields.querySelector('.omnia-drop-btn'), 'click');"
            "heard.click = 0;"
            "fire(document.querySelectorAll('.omnia-drop-item')[2], 'click');"
            "out.push(heard.click); out.push(heard.change);",
        )

        assert (clicks, changes) == (0, 1)

    def test_a_pickers_list_is_placed_with_its_names_in_it(self, run_in_page):
        # Near the foot of the window: the filled list only fits above, an empty one below.
        bottom, height = run_in_page(
            _PAGE,
            _script(),
            _PICKER,
            _open(_picker_payload("Words", allow_new=False)),
            "window.innerHeight = 800;"
            "Object.defineProperty(Node.prototype, 'scrollHeight', {configurable: true,"
            " get: function () { return 8 + 30 * this.children.length; }});"
            "fields.querySelector('.omnia-pick').querySelector('.omnia-drop').getBoundingClientRect ="
            " function () { return {top: 720, bottom: 750, left: 600, right: 820, width: 220}; };"
            "fire(box(), 'focus');"
            "const list = document.querySelector('.omnia-drop-floating');"
            "out.push(list.style.bottom); out.push(list.style.maxHeight);",
        )

        assert (bottom, height) == ("84px", "232px")


@pytest.fixture
def map_payload() -> dict:
    return panel_payload(
        plugin_id="va",
        name="Voice Answer",
        fields=schema_from_model(MapSettings),
        values={
            "note_types": {
                "Interview": {"answer_fields": "Back, Say"},
                "Gone": {"answer_fields": "Back"},
            }
        },
        choices=CollectionChoices(
            note_types=("Basic", "Cloze", "Interview"),
            fields_by_note_type={
                "Basic": ("Front", "Back"),
                "Cloze": ("Text", "Back Extra"),
                "Interview": ("Prompt", "Back", "Say", "KeyPhrases"),
            },
        ),
    )


#: The map as the test reads it, and what a Save sends for it.
_MAP = """
function map() { return fields.querySelector(".omnia-ctl--note_type_map"); }
function listed() {
  return map().querySelectorAll(".omnia-map-item").map(function (item) {
    return {
      name: item.querySelector(".omnia-map-name").textContent,
      selected: item.getAttribute("aria-selected") === "true",
      state: item.getAttribute("data-state"),
    };
  });
}
function pane() {
  return map().querySelectorAll(".omnia-map-entry").filter(function (p) { return !p.hidden; })[0];
}
function chips() {
  return pane().querySelectorAll(".omnia-chip").map(function (chip) {
    return chip.querySelector(".omnia-chip-label").textContent;
  });
}
function item(name) {
  return map().querySelectorAll(".omnia-map-item").filter(function (i) {
    return i.querySelector(".omnia-map-name").textContent === name;
  })[0];
}
function add(typed) {
  const box = map().querySelector(".omnia-map-add-input");
  box.value = typed;
  fire(box, "input");
  fire(box, "keydown", {key: "Enter"});
}
function saved() {
  saveNow();
  return JSON.parse(saves()[saves().length - 1].slice("omnia:".length)).data.values.note_types;
}
function touch() {
  const box = fields.querySelectorAll(".omnia-ctl--switch")[0].querySelector("input");
  box.checked = !box.checked;
  fire(box, "change");
}
"""


@pytest.fixture
def cards_payload() -> dict:
    """Teacher's Note: a model for the note type, and one for a card of it."""
    return panel_payload(
        plugin_id="teacher_note",
        name="Teacher's Note",
        fields=schema_from_model(TeacherNoteSettings),
        values={
            "note_types": {
                "Speaking": {"enabled": True, "cards": {"Talk 2": {"enabled": False}}}
            }
        },
        choices=CollectionChoices(
            note_types=("Speaking",),
            fields_by_note_type={"Speaking": ("ID",)},
            templates_by_note_type={"Speaking": ("Ask 1", "Talk 2")},
        ),
    )


class TestTheCardsOfANoteType:
    """A map inside a note type's entry: its cards with settings of their own."""

    _CARDS = """
function cards() { return fields.querySelector(".omnia-ctl--card_map"); }
function names() {
  return cards().querySelectorAll(".omnia-map-name").map(function (n) { return n.textContent; });
}
"""

    def _run(self, run_in_page, payload, check: str):
        return run_in_page(_PAGE, _script(), _MAP, self._CARDS, _open(payload), check)

    def test_the_cards_with_their_own_are_listed_and_another_can_be_added(
        self, run_in_page, cards_payload
    ):
        listed_, added, sent = self._run(
            run_in_page,
            cards_payload,
            "out.push(names());"
            "const box = cards().querySelector('.omnia-map-add-input');"
            "out.push(box.placeholder); box.value = 'Ask 1'; fire(box, 'input');"
            "fire(box, 'keydown', {key: 'Enter'}); out.push(saved());",
        )

        assert listed_ == ["Talk 2"] and added == "Add a card…"
        own = {"enabled": True, "model": "", "provider": "", "mode": ""}
        own.update(language="", fixes="")
        assert sent["entries"]["Speaking"]["cards"] == {
            "entries": {"Talk 2": {**own, "enabled": False}, "Ask 1": own},
            "removed": [],
        }

    def test_every_listed_card_is_read_back_as_it_stands(
        self, run_in_page, cards_payload
    ):
        """Python drops those stored already; the page cannot know what a save has changed."""
        on, off, taken, back = self._run(
            run_in_page,
            cards_payload,
            "const turn = function (on) {"
            "  const box = cards().querySelector('.omnia-ctl--switch').querySelector('input');"
            "  box.checked = on; fire(box, 'change'); out.push(saved());"
            "};"
            "turn(true); turn(false);"
            "fire(cards().querySelector('.omnia-map-remove'), 'click'); out.push(saved());"
            "const box = cards().querySelector('.omnia-map-add-input');"
            "box.value = 'Talk 2'; fire(box, 'input'); fire(box, 'keydown', {key: 'Enter'});"
            "out.push(saved());",
        )

        def read(sent):
            cards = sent["entries"]["Speaking"]["cards"]
            return cards["entries"].get("Talk 2", {}).get("enabled"), cards["removed"]

        assert [read(sent) for sent in (on, off, taken, back)] == [
            (True, []),
            (False, []),
            (None, ["Talk 2"]),
            (False, []),
        ]

    def test_a_card_can_go_back_to_the_note_types(self, run_in_page, cards_payload):
        (sent,) = self._run(
            run_in_page,
            cards_payload,
            "fire(cards().querySelector('.omnia-map-remove'), 'click');"
            "out.push(saved());",
        )

        assert sent["entries"]["Speaking"]["cards"]["removed"] == ["Talk 2"]


class TestThePerNoteTypeMap:
    def _run(self, run_in_page, payload, check: str):
        return run_in_page(_PAGE, _script(), _MAP, _open(payload), check)[0]

    def test_the_stored_note_types_are_listed_and_the_first_is_open(
        self, run_in_page, map_payload
    ):
        drawn = self._run(run_in_page, map_payload, "out.push(listed());")

        assert drawn == [
            {"name": "Interview", "selected": True, "state": None},
            {"name": "Gone", "selected": False, "state": "missing"},
        ]

    def test_the_open_entry_shows_its_fields_as_chips(self, run_in_page, map_payload):
        assert self._run(run_in_page, map_payload, "out.push(chips());") == [
            "Back",
            "Say",
        ]

    def test_a_save_sends_every_listed_entry_and_nothing_removed(
        self, run_in_page, map_payload
    ):
        sent = self._run(run_in_page, map_payload, "touch(); out.push(saved());")

        assert sent == {
            "entries": {
                "Interview": {
                    "answer_fields": "Back, Say",
                    "key_phrases_field": "KeyPhrases",
                    "stem": True,
                    "language": "",
                    "mode": "",
                    "on_silence": "show",
                    "grades": True,
                    "submit_after_transcribing": True,
                },
                "Gone": {
                    "answer_fields": "Back",
                    "key_phrases_field": "KeyPhrases",
                    "stem": True,
                    "language": "",
                    "mode": "",
                    "on_silence": "show",
                    "grades": True,
                    "submit_after_transcribing": True,
                },
            },
            "removed": [],
        }

    def test_looking_at_an_entry_saves_nothing(self, run_in_page, map_payload):
        sent = self._run(
            run_in_page,
            map_payload,
            'fire(item("Gone"), "click"); tick(); saveNow(); out.push(saves().length);',
        )

        assert sent == 0

    def test_chips_are_removed_and_added_in_order(self, run_in_page, map_payload):
        edit = """
        fire(pane().querySelectorAll(".omnia-chip")[0], "click");
        const button = pane().querySelector(".omnia-fields-add-btn");
        fire(button, "click");
        const back = document.querySelector(".omnia-drop-floating").querySelectorAll(".omnia-drop-item").filter(function (i) {
          return i.textContent === "Back";
        })[0];
        fire(back, "click");
        out.push(saved().entries.Interview.answer_fields);
        """

        assert self._run(run_in_page, map_payload, edit) == "Say, Back"

    def test_a_note_type_is_added_with_its_own_fields_offered(
        self, run_in_page, map_payload
    ):
        added = """
        add("clo");
        out.push({list: listed(), chips: chips(), sent: saved()});
        """

        drawn = self._run(run_in_page, map_payload, added)

        assert drawn["list"][-1] == {"name": "Cloze", "selected": True, "state": None}
        assert drawn["chips"] == []
        assert drawn["sent"]["entries"]["Cloze"] == {
            "answer_fields": "",
            "key_phrases_field": "",
            "stem": True,
            "language": "",
            "mode": "",
            "on_silence": "show",
            "grades": True,
            "submit_after_transcribing": True,
        }

    def test_the_arrow_keys_reach_the_adders_options_and_come_back(
        self, run_in_page, map_payload
    ):
        # Its list is drawn on <body>: Tab from the box would go on to the rest of the page.
        walked = """
        let focused = null;
        Node.prototype.focus = function () { focused = this; };
        const box = map().querySelector(".omnia-map-add-input");
        box.value = "";
        fire(box, "focus");
        const name = () => focused === box ? "box" : focused.textContent;
        const walk = [];
        fire(box, "keydown", {key: "ArrowDown"}); walk.push(name());
        fire(focused, "keydown", {key: "ArrowDown"}); walk.push(name());
        fire(focused, "keydown", {key: "ArrowDown"}); walk.push(name());
        fire(focused, "keydown", {key: "ArrowUp"}); walk.push(name());
        fire(focused, "keydown", {key: "ArrowUp"}); walk.push(name());
        fire(box, "keydown", {key: "ArrowDown"});
        fire(focused, "click");
        walk.push(listed().map(function (row) { return row.name; }));
        out.push(walk);
        """

        walk = self._run(run_in_page, map_payload, walked)

        assert walk[:5] == ["Basic", "Cloze", "Cloze", "Basic", "box"]
        assert walk[5] == ["Interview", "Gone", "Basic"]

    def test_a_removed_note_type_is_sent_as_removed(self, run_in_page, map_payload):
        removed = """
        fire(item("Gone"), "click");
        fire(pane().querySelector(".omnia-map-remove"), "click");
        out.push({list: listed(), sent: saved()});
        """

        drawn = self._run(run_in_page, map_payload, removed)

        assert [row["name"] for row in drawn["list"]] == ["Interview"]
        assert drawn["sent"]["removed"] == ["Gone"]
        assert "Gone" not in drawn["sent"]["entries"]

    def test_a_note_type_added_then_removed_is_sent_as_removed(
        self, run_in_page, map_payload
    ):
        # It may have been saved between the two; Python forgets only what is stored.
        removed = """
        add("clo");
        fire(pane().querySelector(".omnia-map-remove"), "click");
        out.push({list: listed(), sent: saved()});
        """

        drawn = self._run(run_in_page, map_payload, removed)

        assert [row["name"] for row in drawn["list"]] == ["Interview", "Gone"]
        assert drawn["sent"]["removed"] == ["Cloze"]
        assert "Cloze" not in drawn["sent"]["entries"]

    def test_a_field_the_note_type_lacks_is_kept_and_marked(
        self, run_in_page, map_payload
    ):
        lost = """
        fire(item("Gone"), "click");
        out.push({
          chip: pane().querySelector(".omnia-chip").getAttribute("data-state"),
          note: pane().querySelector(".omnia-map-entry-note").textContent,
          sent: (touch(), saved()).entries.Gone.answer_fields,
        });
        """

        drawn = self._run(run_in_page, map_payload, lost)

        assert drawn == {
            "chip": "stale",
            "note": "Not in this collection: kept as it is.",
            "sent": "Back",
        }


#: A pane with one switch, and Python's answers as the test sets them.
_APPLY = """
const box = () => fields.querySelector("input");
function flip() { box().checked = !box().checked; fire(box(), "change"); }
function ops() {
  return calls.map(function (m) { return JSON.parse(m.slice("omnia:".length)).op; });
}
function toastText() {
  const node = document.getElementById("omnia-toast");
  return node && !node.hidden ? node.querySelector(".omnia-toast-text").textContent : "";
}
let answers = {};
pycmd = function (msg, cb) {
  calls.push(msg);
  const op = JSON.parse(msg.slice("omnia:".length)).op;
  if (cb) { cb(op in answers ? answers[op] : (op === "open-pane" ? PAYLOAD : {})); }
};
"""


def _one_switch() -> dict:
    fields = [ConfigField("wait", "Wait for the audio", "bool", True)]
    return panel_payload(plugin_id="va", name="Speed", fields=fields, values={})


class TestChangesApplyAsTheyAreMade:
    def _run(self, run_in_page, *steps: str):
        payload = _one_switch()
        return run_in_page(
            _PAGE,
            _script(),
            f"const PAYLOAD = {json.dumps(payload)};",
            _APPLY,
            "fire(configure, 'click');",
            *steps,
        )

    def test_a_change_is_saved_a_moment_later_once(self, run_in_page):
        before, after = self._run(
            run_in_page,
            "flip(); out.push(saves().length); tick(); tick();",
            "out.push(saves().map(function (m) {"
            " return JSON.parse(m.slice(6)).data.values; }));",
        )

        assert before == 0
        assert after == [{"wait": False}]

    def test_a_change_undone_by_hand_before_the_moment_saves_nothing(self, run_in_page):
        (count,) = self._run(
            run_in_page, "flip(); flip(); tick(); out.push(saves().length);"
        )

        assert count == 0

    def test_the_toast_names_the_setting_and_offers_undo(self, run_in_page):
        text, undo = self._run(
            run_in_page,
            "flip(); saveNow(); out.push(toastText());",
            "out.push(!document.getElementById('omnia-toast')"
            ".querySelector('.omnia-toast-undo').hidden);",
        )

        assert (text, undo) == ("Wait for the audio — saved", True)

    def test_undo_asks_python_and_redraws_what_it_sends_back(self, run_in_page):
        ops, checked, said = self._run(
            run_in_page,
            "flip(); saveNow();",
            "answers['undo-config'] = {id: 'va', payload: PAYLOAD};",
            "fire(document.getElementById('omnia-toast').querySelector('.omnia-toast-undo'),"
            " 'click');",
            "out.push(ops()); out.push(box().checked); out.push(toastText());",
        )

        assert ops[-1] == "undo-config"
        assert checked is True  # the stored value, drawn again
        assert said == "Undone"

    def test_ctrl_z_undoes_the_last_save_outside_a_text_box(self, run_in_page):
        (ops,) = self._run(
            run_in_page,
            "flip(); saveNow();",
            "fire(document.body, 'keydown', {key: 'z', ctrlKey: true});"
            "out.push(ops());",
        )

        assert ops[-1] == "undo-config"

    def test_a_refused_change_is_said_and_tried_again_on_the_next(self, run_in_page):
        said, shown, tries = self._run(
            run_in_page,
            "answers['save-config'] = {error: 'Not saved — x.'};",
            "flip(); saveNow();",
            "out.push(refused.querySelector('.omnia-callout-text').textContent);"
            "out.push(!refused.hidden);",
            "flip(); flip(); saveNow(); out.push(saves().length);",
        )

        assert (said, shown) == ("Not saved — x.", True)
        assert tries == 2

    def test_a_refused_change_leaves_no_toast_of_an_earlier_save(self, run_in_page):
        before, after, undone = self._run(
            run_in_page,
            "flip(); saveNow(); out.push(toastText());",
            "answers['save-config'] = {error: 'Not saved — x.'};",
            "flip(); saveNow(); out.push(toastText());",
            "fire(document.body, 'keydown', {key: 'z', ctrlKey: true});"
            "out.push(ops().indexOf('undo-config'));",
        )

        assert before == "Wait for the audio — saved"
        # Its Undo would take back a save the refusal says nothing about.
        assert after == "" and undone == -1

    def test_leaving_the_pane_saves_what_was_waiting(self, run_in_page):
        (ops,) = self._run(
            run_in_page,
            "flip(); fire(document.body, 'keydown', {key: 'Escape'}); out.push(ops());",
        )

        assert ops[-2:] == ["save-config", "open-pane"]

    def test_switching_the_language_saves_first(self, run_in_page):
        (ops,) = self._run(run_in_page, "flip(); fire(vi, 'click'); out.push(ops());")

        assert ops[-2:] == ["save-config", "set-language"]


@pytest.fixture
def model_payload() -> dict:
    """A form with one model choice (the shared two-source control) and a switch beside it."""
    return panel_payload(
        plugin_id="va",
        name="Kit",
        fields=[
            ConfigField(
                "model",
                "Speech model",
                "model_source",
                default="",
                help="The model that hears your answer.",
                model_kind="stt",
                provider_key="provider",
                mode_key="mode",
            ),
            ConfigField("other", "Other", "bool", default=False),
        ],
        values={"provider": "openai", "model": "whisper-1", "mode": ""},
    )


#: The model row's cascading menu: what its button says, and a pick through it by its entries'
#: words.
_RECHECK = MENU_STEPS + """
function recheck() {
  return fields.querySelectorAll(".omnia-field").filter(function (row) {
    return row.getAttribute("data-key") === "model";
  })[0];
}
function recheckShown() { return menuShown(recheck()); }
function recheckPick(path) { menuPick(recheck(), path); }
"""


class TestTheModelSourceControl:
    def test_it_shows_the_stored_choice_on_one_button(self, run_in_page, model_payload):
        (shown,) = run_in_page(
            _PAGE,
            _script(),
            _READ,
            _RECHECK,
            _open(model_payload),
            "out.push({shown: recheckShown(),"
            " buttons: recheck().querySelectorAll('.omnia-mm-button').length,"
            " selects: recheck().querySelectorAll('select').length});",
        )

        # One button, on the row's line: the stored choice.
        assert shown == {
            "shown": ["OpenAI · whisper-1"],
            "buttons": 1,
            "selects": 0,
        }

    def test_it_sits_on_its_rows_line_not_under_the_label(
        self, run_in_page, model_payload
    ):
        (parts,) = run_in_page(
            _PAGE,
            _script(),
            _READ,
            _RECHECK,
            _open(model_payload),
            "out.push(recheck().children.map(function (c) { return c.className; }));",
        )

        # The label's line, then the control (drawn in the row's right-hand column), then the
        # help: the order every control that is not full width has.
        assert parts[1:4] == [
            "omnia-field-head",
            "omnia-field-control",
            "omnia-field-help",
        ]

    def test_a_cloud_provider_is_saved_as_its_provider_and_model(
        self, run_in_page, model_payload
    ):
        (sent,) = run_in_page(
            _PAGE,
            _script(),
            _READ,
            _RECHECK,
            _open(model_payload),
            # The provider's models are entries of its level: nothing is typed.
            "recheckPick(['OpenAI', 'gpt-4o-transcribe']);"
            "saveNow(); out.push(saves()[0]);",
        )
        values = json.loads(sent[len("omnia:") :])["data"]["values"]

        assert (values["provider"], values["model"]) == (
            "openai",
            "gpt-4o-transcribe",
        )
        # The choice's third half (ADR-067) is saved with it: no mode for a cloud API.
        assert values["mode"] == ""

    def test_a_pick_in_a_mode_is_saved_with_its_mode_and_asks_the_endpoint_nothing(
        self, run_in_page, model_payload
    ):
        # Every request names its mode itself (X-Omnia-Mode): saving the choice is all.
        payload = json.loads(json.dumps(model_payload))
        field = next(f for f in payload["fields"] if f["key"] == "model")
        field["sources"]["providers"].append(
            {
                "id": "custom:gpu",
                "label": "gpu",
                "hint": "omnia-infer",
                "modes": True,
                "live": True,
                "models": [],
            }
        )
        modal = {
            "error": "",
            "hint": "",
            "modes": [
                {"id": "cpu", "label": "CPU", "supported": True, "reason": ""},
                {"id": "gpu", "label": "GPU", "supported": True, "reason": ""},
            ],
            "models": [
                {
                    "value": "w",
                    "label": "w",
                    "name": "w",
                    "mode": "gpu",
                    "runs_on": "GPU",
                }
            ],
        }
        before, after, values = run_in_page(
            _PAGE,
            _script(),
            _READ,
            _RECHECK,
            _open(payload),
            "function asks() { return calls.map(function (m) {"
            " return JSON.parse(m.slice('omnia:'.length)); }).filter(function (e) {"
            " return e.op === 'endpoint-models'; }).map(function (e) { return e.data; }); }"
            "recheckPick(['gpu']);"
            f"omniaModelSourceLoaded(asks()[0].token, {json.dumps(modal)});"
            "fire(menuEntry(recheck(), 'GPU'), 'click');"
            "fire(menuEntry(recheck(), 'w'), 'click');"
            "out.push(asks().length);"
            "saveNow(); tick();"
            "out.push(asks().length);"
            "out.push(JSON.parse(saves()[0].slice('omnia:'.length)).data.values);",
        )

        assert before == 1  # its list
        assert after == 1  # nothing more once saved
        assert (values["provider"], values["model"]) == (
            "custom:gpu",
            "w",
        )
        assert values["mode"] == "gpu"

    def test_looking_at_the_panel_saves_nothing(self, run_in_page, model_payload):
        # The choice is written only with a change the learner makes.
        (count,) = run_in_page(
            _PAGE,
            _script(),
            _READ,
            _RECHECK,
            _open(model_payload),
            "saveNow(); tick(); out.push(saves().length);",
        )

        assert count == 0

    def test_a_change_elsewhere_writes_the_explicit_choice(
        self, run_in_page, model_payload
    ):
        keys = [field["key"] for field in model_payload["fields"]]
        (sent,) = run_in_page(
            _PAGE,
            _script(),
            _READ,
            _open(model_payload),
            f"const box = switchOf({keys.index('other')});"
            "box.checked = !box.checked; fire(box, 'change');"
            "saveNow(); out.push(saves()[0]);",
        )
        values = json.loads(sent[len("omnia:") :])["data"]["values"]

        assert (values["provider"], values["model"]) == (
            "openai",
            "whisper-1",
        )


def _placed(config_dir, plugin, payload: dict) -> dict:
    """``payload`` as the dialog sends it: the feature's model rows placed among its fields."""
    import omnia.plugins  # noqa: F401  (registration side effect)
    from omnia.core.components.config.repository import ConfigRepository
    from omnia.core.components.config.storage import ConfigLoader
    from omnia.gui.shell.settings.form.controls.feature_models import FeatureModels

    repo = ConfigRepository(ConfigLoader(config_dir))
    # Every speech-to-text engine needs a key now (D5): one is set up so the Model row's
    # picker has a provider to offer and pick.
    repo.update_section("stt", {"openai": {"api_key": "sk-test"}})
    section = FeatureModels.of(plugin.id)
    assert section is not None
    return {**payload, "fields": section.place(payload["fields"], repo)}


@pytest.fixture
def modelled_payload(config_dir, voice_payload) -> dict:
    """Voice Answer's panel as the dialog sends it: its form, with its two model rows."""
    return _placed(config_dir, VoiceAnswerPlugin, voice_payload)


#: The model rows, and a way to pick in one of them through its menu by the entries' words.
_MODELS = MENU_STEPS + """
function modelRow(kind) {
  return fields.querySelectorAll(".omnia-field").filter(function (row) {
    return row.getAttribute("data-key") === "ai_presets." + kind;
  })[0];
}
function pick(kind, path) { menuPick(modelRow(kind), path); }
function aiSaves() {
  return calls.filter(function (m) { return m.indexOf('"save-ai-choice"') >= 0; })
    .map(function (m) { return JSON.parse(m.slice("omnia:".length)).data; });
}
function feedbackSwitch() {
  return fields.querySelectorAll(".omnia-field").filter(function (row) {
    return row.getAttribute("data-key") === "llm_feedback";
  })[0].querySelector("input");
}
function order() {
  return fields.querySelectorAll(".omnia-field").map(function (row) {
    return row.getAttribute("data-key");
  });
}
"""


class TestTheModelRows:
    """A feature's model sits beside the setting that uses it; no Model section (ADR-034)."""

    def test_each_is_a_row_beside_what_uses_it_and_no_model_section_remains(
        self, run_in_page, modelled_payload
    ):
        (drawn,) = run_in_page(
            _PAGE,
            _script(),
            _READ,
            _MODELS,
            _open(modelled_payload),
            "const keys = order();"
            "out.push({beforeBias: keys[keys.indexOf('hint_strength') - 1],"
            " afterFeedback: keys[keys.indexOf('llm_feedback') + 1],"
            " sttSection: rows()[keys.indexOf('ai_presets.stt')].section,"
            " textSection: rows()[keys.indexOf('ai_presets.text')].section,"
            " headings: fields.querySelectorAll('h3').map(function (h) {"
            "   return h.textContent; }),"
            " section: !!fields.querySelector('.omnia-fm'),"
            " labels: [modelRow('stt'), modelRow('text')].map(function (row) {"
            "   return row.querySelector('.omnia-field-name').textContent; })});",
        )

        assert drawn["beforeBias"] == "ai_presets.stt"
        assert drawn["afterFeedback"] == "ai_presets.text"
        assert (drawn["sttSection"], drawn["textSection"]) == (
            "Recognition",
            "After answering",
        )
        assert "Model" not in drawn["headings"]
        assert drawn["section"] is False
        assert drawn["labels"] == ["Speech model", "Text model"]

    def test_the_feedback_model_shows_only_while_ai_feedback_is_on(
        self, run_in_page, modelled_payload
    ):
        (seen,) = run_in_page(
            _PAGE,
            _script(),
            _READ,
            _MODELS,
            _open(modelled_payload),
            "const seen = [modelRow('text').hidden];"
            "const box = feedbackSwitch();"
            "box.checked = true; fire(box, 'change'); seen.push(modelRow('text').hidden);"
            "box.checked = false; fire(box, 'change'); seen.push(modelRow('text').hidden);"
            "seen.push(modelRow('text').getAttribute('data-requires'));"
            "seen.push(modelRow('text').getAttribute('aria-disabled'));"
            "seen.push(!!modelRow('text').querySelector('.omnia-field-reason'));"
            "seen.push(!!modelRow('stt').hidden);"
            "out.push(seen);",
        )

        # Hidden (not greyed, no reason) while off; the speech model is always there.
        assert seen == [True, False, True, "llm_feedback", None, False, False]

    def test_a_choice_is_saved_to_ai_presets_apart_from_the_form(
        self, run_in_page, modelled_payload
    ):
        (sent,) = run_in_page(
            _PAGE,
            _script(),
            _READ,
            _MODELS,
            _open(modelled_payload),
            "pick('stt', ['OpenAI', 'whisper-1']);"
            "saveNow(); tick();"
            "out.push({ai: aiSaves(), form: saves().length,"
            " toast: document.getElementById('omnia-toast').textContent});",
        )

        assert sent["ai"] == [
            {
                "id": "voice_answer",
                "kind": "stt",
                "provider": "openai",
                "model": "whisper-1",
            }
        ]
        assert sent["form"] == 0
        assert sent["toast"].startswith("Saved")

    def test_omnias_default_is_sent_as_the_blank_pair(
        self, run_in_page, modelled_payload
    ):
        row = next(
            field
            for field in modelled_payload["fields"]
            if field["key"] == "ai_presets.stt"
        )
        row["value"] = {"provider": "faster_whisper", "model": "small.en"}
        default = row["sources"]["inherit"]["label"]

        (sent,) = run_in_page(
            _PAGE,
            _script(),
            _READ,
            _MODELS,
            _open(modelled_payload),
            f"pick('stt', [{default!r}]); out.push(aiSaves());",
        )

        assert sent == [
            {"id": "voice_answer", "kind": "stt", "provider": "", "model": ""}
        ]

    def test_a_refused_choice_goes_back_to_what_is_stored_and_says_why(
        self, run_in_page, modelled_payload
    ):
        stored = next(
            field
            for field in modelled_payload["fields"]
            if field["key"] == "ai_presets.stt"
        )
        answer = {
            "error": "Not on this computer.",
            "models": {
                "needs": [
                    {
                        "kind": "stt",
                        "value": stored["value"],
                        "sources": stored["sources"],
                    }
                ]
            },
        }
        (seen,) = run_in_page(
            _PAGE,
            _script(),
            _READ,
            _MODELS,
            _open(modelled_payload),
            "pycmd = function (msg, cb) { calls.push(msg); if (cb) { cb("
            + json.dumps(answer)
            + "); } };"
            "pick('stt', ['OpenAI', 'whisper-1']);"
            "out.push({on: menuShown(modelRow('stt'))[0],"
            " toast: document.getElementById('omnia-toast').textContent});",
        )

        assert seen["on"] == stored["sources"]["inherit"]["label"]
        assert seen["toast"].startswith("Not on this computer.")

    def test_a_feature_with_one_always_used_need_has_one_model_row(
        self, run_in_page, config_dir
    ):
        from omnia.plugins.intelligence.phrase_check import PhraseCheckPlugin

        plugin = PhraseCheckPlugin()
        payload = _placed(
            config_dir,
            PhraseCheckPlugin,
            panel_payload(
                plugin_id=plugin.id,
                name="Phrase Check",
                fields=plugin.config_schema(),
                values={},
            ),
        )
        (drawn,) = run_in_page(
            _PAGE,
            _script(),
            _READ,
            _MODELS,
            _open(payload),
            "const row = modelRow('text');"
            "out.push({after: order()[order().indexOf('language') + 1],"
            " label: row.querySelector('.omnia-field-name').textContent,"
            " buttons: row.querySelectorAll('.omnia-mm-button').length,"
            " parts: row.children.map(function (c) { return c.className; }).slice(1, 4),"
            " hidden: !!row.hidden, models: fields.querySelectorAll('.omnia-ms').length});",
        )

        assert drawn == {
            "after": "ai_presets.text",
            "label": "Model",
            "buttons": 1,
            "parts": ["omnia-field-head", "omnia-field-control", "omnia-field-help"],
            "hidden": False,
            "models": 1,
        }

    def test_a_hidden_last_row_leaves_the_row_above_closing_the_group(
        self, run_in_page, config_dir
    ):
        from omnia.core.components.config.repository import ConfigRepository
        from omnia.core.components.config.storage import ConfigLoader
        from omnia.core.intelligence.providers.presets import AINeed
        from omnia.gui.shell.settings.form.controls.feature_models import FeatureModels

        form = panel_payload(
            plugin_id="x",
            name="X",
            fields=[
                ConfigField(
                    key="on", label="On", kind="bool", default=False, section="S"
                )
            ],
            values={},
        )
        needs = (AINeed("text", "Writes.", requires="on"),)
        repo = ConfigRepository(ConfigLoader(config_dir))
        payload = {
            **form,
            "fields": FeatureModels("x", needs).place(form["fields"], repo),
        }
        (ends,) = run_in_page(
            _PAGE,
            _script(),
            _READ,
            _MODELS,
            _open(payload),
            "const above = fields.querySelectorAll('.omnia-field')[0];"
            "const ends = [above.classList.contains('omnia-field-end')];"
            "const box = above.querySelector('input');"
            "box.checked = true; fire(box, 'change');"
            "ends.push(above.classList.contains('omnia-field-end'));"
            # Shown, the last row is its group's last child, which closes it unmarked.
            "const last = fields.querySelectorAll('.omnia-field')[1];"
            "ends.push(last.hidden || last.classList.contains('omnia-field-end'));"
            "out.push(ends);",
        )

        assert ends == [True, False, False]


class TestTheInfoMarkersGuideLink:
    def test_its_link_opens_the_guide_heading_in_the_pane(
        self, run_in_page, voice_payload
    ):
        (sent,) = run_in_page(
            _PAGE,
            _script(),
            _open(voice_payload),
            "const link = fields.querySelector('.omnia-im-link');"
            "out.push(link ? link.textContent : null);",
        )
        # Bias recognition's link answers one question, in its own words.
        assert sent == "Which models? →"

        (asked,) = run_in_page(
            _PAGE,
            _script(),
            _open(voice_payload),
            "fire(fields.querySelector('.omnia-im-link'), 'click');"
            "out.push(calls.filter(function (m) { return m.indexOf('\"guide-link\"') >= 0; })"
            ".map(function (m) { return JSON.parse(m.slice('omnia:'.length)).data; }));",
        )
        # The pane's first ⓘ with a guide is Bias recognition's.
        assert asked == [
            {
                "path": "voice-answer/README.md",
                "href": "README.md#which-models-can-hint-and-score",
            }
        ]


def _scope_payload(key_phrases: str) -> dict:
    """Voice Answer's form as a note type's page draws it, its Key phrases field
    ``key_phrases`` (grading on, so every row of the Spoken score shows)."""
    return panel_payload(
        plugin_id="va",
        name="Voice Answer",
        fields=VoiceAnswerPlugin().config_schema(),
        values={"key_phrases_field": key_phrases, "grade_from_coverage": True},
        note_fields=("Word", "Meaning"),
        for_scope=True,
    )


#: Each key-phrase-only row's state, the Key phrases sub-group's, and the grace's second number.
_KEY_PHRASE_ROWS = """
function rowOf(key) {
  return fields.querySelectorAll(".omnia-field").filter(function (row) {
    return row.getAttribute("data-key") === key;
  })[0];
}
function keyPhraseRows() {
  const group = fields.querySelectorAll(".omnia-section-nested").filter(function (g) {
    return g.getAttribute("data-section") === "Key phrases";
  })[0];
  const grace = rowOf("grace_seconds").querySelectorAll(".omnia-inline-group");
  return {
    phrase_threshold: rowOf("phrase_threshold").hidden === true,
    semantic_check: rowOf("semantic_check").hidden === true,
    group: group.hidden === true,
    per_phrase: grace[grace.length - 1].hidden === true,
    word_match: rowOf("word_match").hidden === true,
  };
}
"""


class TestTheWayWordMatchComparesSounds:
    """Two tabs that are the setting itself: the picked one's line under them, and the weight of
    sound in the IPA tab only. The threshold is outside them."""

    def test_a_tab_shows_its_line_and_its_rows_and_is_saved(
        self, run_in_page, voice_payload
    ):
        probe = """
const tabs = rowOf("word_sound").querySelectorAll(".omnia-seg-btn");
function seen() {
  return {
    pressed: tabs.map(function (b) { return b.getAttribute("aria-pressed"); }),
    line: rowOf("word_sound").querySelector(".omnia-seg-note").textContent,
    cards: rowOf("word_sound").querySelectorAll(".omnia-choice").length,
    weight: !rowOf("word_sound_share").hidden,
    threshold: !rowOf("word_match").hidden,
  };
}
out.push(seen());
fire(tabs[1], "click"); out.push(seen());
saveNow(); out.push(saves().pop());
"""
        ipa, metaphone, saved = run_in_page(
            _PAGE,
            _script(),
            _READ,
            _KEY_PHRASE_ROWS,
            _open(voice_payload),
            probe,
        )

        assert ipa["pressed"] == ["true", "false"]
        assert (ipa["weight"], ipa["threshold"], ipa["cards"]) == (True, True, 0)
        assert "vowels included" in ipa["line"]
        assert metaphone["pressed"] == ["false", "true"]
        assert (metaphone["weight"], metaphone["threshold"]) == (False, True)
        assert "half sound, half spelling" in metaphone["line"]
        assert '"word_sound":"metaphone"' in saved


class TestKeyPhraseRowsHideWithoutKeyPhrases:
    """TODO 49: a note type whose Key phrases field is None does not show what only acts on
    key phrases; the feature's own page shows those rows, saying where they act."""

    def test_none_hides_them_and_their_group(self, run_in_page):
        (seen,) = run_in_page(
            _PAGE,
            _script(),
            _KEY_PHRASE_ROWS,
            _open(_scope_payload("{none}")),
            "out.push(keyPhraseRows());",
        )

        assert seen == {
            "phrase_threshold": True,
            "semantic_check": True,
            "group": True,
            "per_phrase": True,
            "word_match": False,
        }

    def test_a_key_phrases_field_or_detect_shows_them(self, run_in_page):
        for value in ("", "Word"):
            (seen,) = run_in_page(
                _PAGE,
                _script(),
                _KEY_PHRASE_ROWS,
                _open(_scope_payload(value)),
                "out.push(keyPhraseRows());",
            )

            assert not any(seen.values()), value

    def test_picking_none_hides_them_at_once(self, run_in_page):
        before, after = run_in_page(
            _PAGE,
            _script(),
            _KEY_PHRASE_ROWS,
            _open(_scope_payload("Word")),
            """
            window.innerHeight = 800;
            const drop = rowOf("key_phrases_field").querySelector(".omnia-drop");
            drop.getBoundingClientRect = function () {
              return {top: 100, bottom: 130, left: 600, right: 820, width: 220};
            };
            out.push(keyPhraseRows());
            fire(drop.querySelector(".omnia-drop-btn"), "click");
            const none = document.querySelectorAll(".omnia-drop-item").filter(function (item) {
              return item.textContent.indexOf("None") >= 0;
            })[0];
            fire(none, "click");
            out.push(keyPhraseRows());
            """,
        )

        assert not any(before.values())
        assert after["phrase_threshold"] and after["group"] and after["per_phrase"]

    def test_the_features_own_page_shows_them_and_says_where_they_act(
        self, run_in_page, voice_payload
    ):
        (seen,) = run_in_page(
            _PAGE,
            _script(),
            _KEY_PHRASE_ROWS,
            _open(voice_payload),
            "out.push([rowOf('phrase_threshold').hidden === true,"
            " rowOf('phrase_threshold').querySelector('.omnia-field-shared').textContent,"
            " rowOf('semantic_check').querySelector('.omnia-field-shared').textContent,"
            " !!rowOf('word_match').querySelector('.omnia-field-shared'),"
            " rowOf('grace_seconds').querySelector('.omnia-field-shared').textContent]);",
        )

        note = "Only for note types with key phrases"
        assert seen == [False, note, note, False, note]
