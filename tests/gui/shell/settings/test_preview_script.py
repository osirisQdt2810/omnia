"""A pane's live preview and the new controls, in the shipped page script.

The whole page script is run as the page builder assembles it — every feature's preview inside
it — on the shared fake DOM (``tests/fake_dom.js``), with the harness of ``test_panel_script``:
a press on a feature's sidebar item opens its real panel payload, and what the pane then draws,
asks and saves is read back.
"""

from __future__ import annotations

import json

import pytest

from omnia.gui.shell.kit.assets import with_i18n
from omnia.gui.shell.settings import document as settings_html
from omnia.gui.shell.settings.form import panel_payload
from omnia.plugins.grading.overdue_guard import OverdueGuardPlugin
from omnia.plugins.reviewing.auto_flip import AutoFlipPlugin
from omnia.plugins.reviewing.voice_answer import VoiceAnswerPlugin
from tests.gui.shell.settings.test_panel_script import _PAGE


def _page(plugin_id: str) -> str:
    """The panel harness, its one pane being ``plugin_id``'s (a preview is found by id)."""
    return _PAGE.replace('"va"', json.dumps(plugin_id))


def _script() -> str:
    return with_i18n(settings_html.page_script())


def _payload(plugin, values: dict | None = None) -> dict:
    return panel_payload(
        plugin_id=plugin.id,
        name=plugin.name,
        fields=plugin.config_schema(),
        values={**plugin.config_model().dict(), **(values or {})},
    )


def _open(payload: dict, preview: dict | None = None) -> str:
    """Answer ``open-pane`` with ``payload`` and ``preview`` with ``preview``; open the pane."""
    return (
        "const OPENED = " + json.dumps(payload) + ";\n"
        "const PREVIEW = " + json.dumps(preview or {}) + ";\n"
        "pycmd = function (msg, cb) {\n"
        "  calls.push(msg);\n"
        "  if (!cb) { return; }\n"
        "  if (msg.indexOf('\"open-pane\"') >= 0) { cb(OPENED); }\n"
        "  else if (msg.indexOf('\"preview\"') >= 0) { cb(PREVIEW); }\n"
        "  else { cb({}); }\n"
        "};\n"
        "fire(configure, 'click');\n"
        "const hero = () => document.querySelector('.omnia-hero');\n"
        "function asked() {\n"
        "  return calls.filter(function (m) { return m.indexOf('\"preview\"') >= 0; })\n"
        "    .map(function (m) { return JSON.parse(m.slice('omnia:'.length)).data; });\n"
        "}\n"
        "function savedValues() {\n"
        "  saveNow();\n"
        "  const sent = saves();\n"
        "  return sent.length ? JSON.parse(sent[sent.length - 1].slice('omnia:'.length))"
        ".data.values : null;\n"
        "}\n"
        "const rowOf = (key) => fields.querySelector('[data-key=\"' + key + '\"]');\n"
    )


@pytest.fixture
def overdue() -> tuple[dict, dict]:
    plugin = OverdueGuardPlugin()
    payload = _payload(plugin)
    preview = plugin.settings_preview(
        plugin.config_model().dict(), {"interval": 10, "late": 9, "pressed": 3}
    )
    return payload, preview


class TestTheOverdueGuardPreview:
    def test_it_sits_above_the_form_and_draws_the_grade_path(
        self, run_in_page, overdue
    ):
        payload, preview = overdue
        (drawn,) = run_in_page(
            _page("overdue_guard"),
            _script(),
            _open(payload, preview),
            "out.push({preview: hero().getAttribute('data-preview'),"
            " before: hero().nextSibling === fields,"
            " steps: hero().querySelectorAll('.omnia-og-step').map(function (s) {"
            "   return [s.getAttribute('data-state'), s.querySelector('.omnia-grade').textContent];"
            " }),"
            " final: hero().querySelector('.omnia-og-out')"
            ".querySelector('.omnia-grade-solid').textContent});",
        )

        assert drawn["preview"] == "overdue_guard"
        assert drawn["before"] is True
        # Force Again is off by default: the late Good is lowered to Hard, which Anki's
        # estimated Hard (12 days) already keeps within the cap (10 × 1.2).
        assert drawn["steps"] == [
            ["", "Good"],
            ["skip", "Good"],
            ["hit", "Hard"],
            ["skip", "Hard"],
            ["skip", "Hard"],
        ]
        assert drawn["final"] == "Hard"

    def test_it_asks_with_the_values_on_screen_and_the_example(
        self, run_in_page, overdue
    ):
        payload, preview = overdue
        (first,) = run_in_page(
            _page("overdue_guard"),
            _script(),
            _open(payload, preview),
            "out.push(asked()[0]);",
        )

        assert first["id"] == "overdue_guard"
        assert first["values"]["force_again_after_days"] == 0
        assert first["example"] == {
            "interval": 10,
            "late": 9,
            "pressed": 3,
            "source": "button",
        }

    def test_a_change_asks_again_with_the_unsaved_value(self, run_in_page, overdue):
        payload, preview = overdue
        (last,) = run_in_page(
            _page("overdue_guard"),
            _script(),
            _open(payload, preview),
            "const range = rowOf('ratio').querySelector('.omnia-range');"
            "range.value = '1.5'; fire(range, 'input');"
            "out.push(asked()[asked().length - 1].values.ratio);",
        )

        assert last == 1.5

    def test_an_example_pick_asks_again_and_saves_nothing(self, run_in_page, overdue):
        payload, preview = overdue
        example, sent = run_in_page(
            _page("overdue_guard"),
            _script(),
            _open(payload, preview),
            "const pick = hero().querySelectorAll('.omnia-drop')[0];"
            "fire(pick.querySelector('.omnia-drop-btn'), 'click');"
            "const thirty = document.querySelector('.omnia-drop-floating').querySelectorAll('.omnia-drop-item')[4];"
            "fire(thirty, 'click'); tick();"
            "out.push(asked()[asked().length - 1].example); out.push(saves().length);",
        )

        assert example == {"interval": 30, "late": 9, "pressed": 3, "source": "button"}
        assert sent == 0

    def test_the_example_asks_with_where_the_answer_came_from(
        self, run_in_page, overdue
    ):
        payload, preview = overdue
        (example,) = run_in_page(
            _page("overdue_guard"),
            _script(),
            _open(payload, preview),
            "const pick = hero().querySelectorAll('.omnia-drop')[3];"
            "fire(pick.querySelector('.omnia-drop-btn'), 'click');"
            "fire(document.querySelector('.omnia-drop-floating').querySelectorAll('.omnia-drop-item')[2], 'click'); tick();"
            "out.push(asked()[asked().length - 1].example.source);",
        )

        assert example == "spoken"

    def test_leaving_the_pane_takes_the_preview_off(self, run_in_page, overdue):
        payload, preview = overdue
        (left,) = run_in_page(
            _page("overdue_guard"),
            _script(),
            _open(payload, preview),
            "fire(document.body, 'keydown', {key: 'Escape'});"
            "out.push(document.querySelectorAll('.omnia-hero').length);",
        )

        assert left == 0


class TestTheAutoFlipPreview:
    def test_it_follows_the_mode_the_audio_and_the_ring(self, run_in_page):
        payload = _payload(
            AutoFlipPlugin(),
            {"mode": "semi_auto", "wait_for_audio": False, "show_timer": False},
        )
        (drawn,) = run_in_page(
            _page("auto_flip"),
            _script(),
            _open(payload),
            "out.push({by: hero().querySelector('.omnia-af-q').getAttribute('data-by'),"
            " audio: hero().querySelectorAll('.omnia-af-audio').length,"
            " ring: hero().querySelector('.omnia-af-ring').getAttribute('data-shown'),"
            " good: hero().querySelectorAll('.omnia-grade').length,"
            " hidden: hero().getAttribute('aria-hidden')});",
        )

        assert drawn == {
            "by": "you",
            "audio": 0,
            "ring": "false",
            "good": 1,
            "hidden": "true",
        }

    def test_flip_only_leaves_the_answer_to_you(self, run_in_page):
        payload = _payload(AutoFlipPlugin(), {"mode": "semi_auto_flip"})
        (drawn,) = run_in_page(
            _page("auto_flip"),
            _script(),
            _open(payload),
            "out.push([hero().querySelector('.omnia-af-q').getAttribute('data-by'),"
            " hero().querySelector('.omnia-af-a').getAttribute('data-by'),"
            " hero().querySelectorAll('.omnia-af-fill').length,"
            " hero().querySelectorAll('.omnia-grade').length]);",
        )

        # No Good at the end: Auto Flip grades nothing here, the press or the voice does.
        assert drawn == ["timer", "you", 0, 0]

    def test_it_redraws_as_a_setting_changes(self, run_in_page):
        before, after = run_in_page(
            _page("auto_flip"),
            _script(),
            _open(_payload(AutoFlipPlugin())),
            "out.push(hero().querySelectorAll('.omnia-af-audio').length);"
            "const box = rowOf('wait_for_audio').querySelector('input');"
            "box.checked = false; fire(box, 'change');"
            "out.push(hero().querySelectorAll('.omnia-af-audio').length);",
        )

        assert (before, after) == (1, 0)


class TestTheStepper:
    def test_it_shows_the_number_with_its_unit_and_range(self, run_in_page):
        (drawn,) = run_in_page(
            _page("auto_flip"),
            _script(),
            _open(_payload(AutoFlipPlugin())),
            "const row = rowOf('delay_answer_seconds');"
            "out.push({value: row.querySelector('.omnia-stepper-num').value,"
            " unit: row.querySelector('.omnia-unit').textContent,"
            " range: row.querySelector('.omnia-range-hint').textContent});",
        )

        assert drawn == {"value": "3.0", "unit": "s", "range": "0–900"}

    def test_its_buttons_and_keys_step_it_and_its_bounds_hold(self, run_in_page):
        plus, shifted, typed = run_in_page(
            _page("auto_flip"),
            _script(),
            _open(_payload(AutoFlipPlugin())),
            "const row = rowOf('delay_answer_seconds');"
            "const box = row.querySelector('.omnia-stepper-num');"
            "fire(row.querySelectorAll('.omnia-stepper-btn')[1], 'click');"
            "out.push(savedValues().delay_answer_seconds);"
            "fire(box, 'keydown', {key: 'ArrowUp', shiftKey: true});"
            "out.push(savedValues().delay_answer_seconds);"
            "box.value = '5000'; fire(box, 'input');"
            "out.push(savedValues().delay_answer_seconds);",
        )

        assert (plus, shifted, typed) == (3.1, 4.1, 900)

    def test_a_number_whose_0_means_never_is_a_switch(self, run_in_page):
        off, never, on = run_in_page(
            _page("overdue_guard"),
            _script(),
            _open(_payload(OverdueGuardPlugin(), {"force_again_after_days": 7})),
            "const row = rowOf('force_again_after_days');"
            "const toggle = row.querySelector('.omnia-switch').querySelector('input');"
            "toggle.checked = false; fire(toggle, 'change');"
            "out.push(savedValues().force_again_after_days);"
            "out.push(row.querySelector('.omnia-number-off').hidden ? '' :"
            " row.querySelector('.omnia-number-off').textContent);"
            "toggle.checked = true; fire(toggle, 'change');"
            "out.push(savedValues().force_again_after_days);",
        )

        assert (off, never, on) == (0, "Never", 7)

    @pytest.mark.parametrize(
        ("key", "on"), [("force_again_after_days", 7), ("hard_cap_days", 30)]
    )
    def test_turned_on_from_0_it_starts_from_its_declared_value(
        self, run_in_page, key, on
    ):
        # Both are off by default; 1 day would make Force Again turn almost every late press
        # into Again, so each declares what switching it on brings (``on_value``).
        (value,) = run_in_page(
            _page("overdue_guard"),
            _script(),
            _open(_payload(OverdueGuardPlugin())),
            f"const toggle = rowOf('{key}')"
            ".querySelector('.omnia-switch').querySelector('input');"
            "toggle.checked = true; fire(toggle, 'change');"
            f"out.push(savedValues().{key});",
        )

        assert value == on


class TestChoiceCards:
    def test_each_option_is_a_card_with_its_sentence(self, run_in_page):
        (cards,) = run_in_page(
            _page("auto_flip"),
            _script(),
            _open(_payload(AutoFlipPlugin())),
            "out.push(rowOf('mode').querySelectorAll('.omnia-choice').map(function (c) {"
            " return [c.getAttribute('aria-checked'),"
            " c.querySelector('.omnia-choice-help').textContent]; }));",
        )

        # Three modes, side by side on one row.
        assert cards == [
            ["true", "Flips the question, then moves on from the answer"],
            [
                "false",
                "You flip with Enter or Space; it moves on from the answer on its timer",
            ],
            [
                "false",
                "It flips the question on its timer; you move on from the answer",
            ],
        ]

    def test_a_click_or_an_arrow_picks_and_it_is_saved(self, run_in_page):
        clicked, arrowed = run_in_page(
            _page("auto_flip"),
            _script(),
            _open(_payload(AutoFlipPlugin())),
            "const cards = rowOf('mode').querySelectorAll('.omnia-choice');"
            "fire(cards[1], 'click'); out.push(savedValues().mode);"
            "fire(cards[1], 'keydown', {key: 'ArrowRight'}); out.push(savedValues().mode);",
        )

        assert (clicked, arrowed) == ("semi_auto", "semi_auto_flip")


class TestAFormattedSlider:
    def test_a_fraction_reads_and_is_typed_as_a_percentage(self, run_in_page):
        plugin = VoiceAnswerPlugin()
        shown, saved = run_in_page(
            _page("voice_answer"),
            _script(),
            _open(_payload(plugin)),
            "const row = rowOf('phrase_threshold');"
            "const box = row.querySelector('.omnia-slide-value');"
            "out.push([box.value, row.querySelector('.omnia-unit').textContent]);"
            "box.value = '75'; fire(box, 'input');"
            "out.push(savedValues().phrase_threshold);",
        )

        assert shown == ["60", "%"]
        assert saved == 0.75


class TestOneLineOfHelp:
    def test_the_row_says_its_first_sentence_and_keeps_the_rest_behind_its_info_marker(
        self, run_in_page
    ):
        before, after = run_in_page(
            _page("auto_flip"),
            _script(),
            _open(_payload(AutoFlipPlugin())),
            "const row = rowOf('delay_question_seconds');"
            "const marker = row.querySelector('.omnia-field-label').querySelector('.omnia-im-btn');"
            "const pop = row.querySelector('.omnia-im-pop');"
            "out.push({line: row.querySelectorAll('.omnia-field-help')"
            ".map(function (h) { return h.textContent; }),"
            " more: row.querySelectorAll('.omnia-field-why').length,"
            " marker: marker.getAttribute('aria-label'), hidden: pop.hidden});"
            "fire(marker, 'click');"
            "out.push({hidden: pop.hidden,"
            " titles: pop.querySelectorAll('.omnia-im-title').map(function (t) {"
            "   return t.textContent; }),"
            " first: pop.querySelector('.omnia-im-list').children[0].textContent});",
        )

        line = "How long the question shows before the card flips to the answer."
        assert before == {
            "line": [line],
            "more": 0,
            "marker": "About “Question shown for”",
            "hidden": True,
        }
        # Drawn in its sections (TODO 38), its row's line the first bullet.
        assert after == {
            "hidden": False,
            "titles": [
                "What it is",
                "What it's for",
                "Example",
                "Details",
                "Watch out",
            ],
            "first": line,
        }


class TestClosingTheWindow:
    def test_what_waits_is_saved_and_then_the_window_may_close(self, run_in_page):
        (ops,) = run_in_page(
            _page("auto_flip"),
            _script(),
            _open(_payload(AutoFlipPlugin())),
            "const box = rowOf('wait_for_audio').querySelector('input');"
            "box.checked = false; fire(box, 'change');"
            "window.omniaBeforeClose();"
            "out.push(calls.map(function (m) { return JSON.parse(m.slice('omnia:'.length)).op; })"
            ".filter(function (op) { return op === 'save-config' || op === 'close'; }));",
        )

        assert ops == ["save-config", "close"]

    def test_with_nothing_waiting_it_may_close_at_once(self, run_in_page):
        (ops,) = run_in_page(
            _page("auto_flip"),
            _script(),
            _open(_payload(AutoFlipPlugin())),
            "window.omniaBeforeClose();"
            "out.push(calls.map(function (m) { return JSON.parse(m.slice('omnia:'.length)).op; })"
            ".filter(function (op) { return op === 'save-config' || op === 'close'; }));",
        )

        assert ops == ["close"]
