"""The Pronunciation check's reviewer scripts, run on the shared fake DOM (pure)."""

from __future__ import annotations

import json
import re

from omnia.core.intelligence.speech.pronunciation.check import PANEL_LABELS, CheckReport
from omnia.plugins.reviewing.voice_answer.panel.pronunciation_view import (
    CSS,
    LABELS,
    PronunciationView,
)

_PAYLOAD = {
    "labels": CheckReport.labels(),
    "legend": [{"band": "sure", "label": "sure"}],
    "busy": "",
    "status": "",
    "error": "",
    "can_probe": True,
    "expected": {
        "text": "I thought so",
        "score": "2 of 3 words heard right",
        "rows": [
            {
                "op": "match",
                "expected": "I",
                "heard": "I",
                "band": "sure",
                "tip": "98%",
            },
            {
                "op": "sub",
                "expected": "thought",
                "heard": "taught",
                "band": "doubtful",
                "tip": "41% sure",
            },
            {"op": "match", "expected": "so", "heard": "so", "band": "sure", "tip": ""},
        ],
    },
    "heard": {
        "model": "small.en",
        "words": [
            {"text": "I", "band": "sure", "tip": "I · 98% sure", "diff": False},
            {"text": "taught", "band": "doubtful", "tip": "41%", "diff": False},
        ],
        "meta": "Model confidence 80%",
    },
    "verdicts": [
        {"kind": "practise", "word": "thought", "line": "“thought”: practise."}
    ],
    "recheck": {
        "sources": {
            "providers": [
                {
                    "id": "faster_whisper",
                    "label": "faster_whisper",
                    "hint": "",
                    "models": [
                        {"value": "small.en", "label": "small.en"},
                        {
                            "value": "medium.en",
                            "label": "medium.en · downloads ~1528 MB",
                        },
                    ],
                },
                {"id": "custom:infer", "label": "infer", "hint": "", "models": []},
            ],
        },
        "labels": {"provider": "Provider"},
        "selected": {"provider": "faster_whisper", "model": "medium.en"},
    },
    "rechecks": [],
    "probe": None,
    "drawer": {
        "width": 420,
        "min": 280,
        "max": 900,
        "labels": {"title": "Pronunciation check", "resize": "Drag to resize"},
    },
}

_PAGE = "make(document.body, 'div', {id: 'qa'});"


def _envelopes(calls_js: str = "calls") -> str:
    return (
        f"out.push({calls_js}.map(function (m) {{"
        " return m.indexOf('omnia:{') === 0 ? JSON.parse(m.slice(6)) : m; }));"
    )


class TestPronunciationView:
    def test_every_snippet_has_its_placeholders_filled(self):
        for js in (
            PronunciationView.button_js(),
            PronunciationView.render_js(_PAYLOAD),
            PronunciationView.close_js(),
            PronunciationView.remove_js(),
        ):
            assert re.search(r"__[A-Z]+__", js) is None
            assert "/*__WORDS__*/" not in js
            assert js.startswith("(function")

    def test_a_transcript_reaches_the_page_as_json_not_markup(self):
        said = {**_PAYLOAD, "status": '<img src=x onerror="alert(1)">'}
        js = PronunciationView.render_js(said)
        assert json.dumps(said["status"]) in js
        assert "innerHTML" not in js

    def test_the_words_the_panel_and_the_side_panel_share_the_reviewer_sheet(self):
        assert ".omnia-sw--doubtful" in CSS and ".omnia-pron-panel" in CSS
        assert ".omnia-drawer" in CSS and "#omnia-pron-drawer" in CSS

    def test_the_side_panel_has_light_and_night_tokens(self):
        assert ".nightMode #omnia-pron-drawer" in CSS
        assert ".night_mode #omnia-pron-drawer" in CSS
        assert "prefers-reduced-motion" in CSS

    def test_the_side_panel_script_holds_no_words(self):
        from omnia.gui.shell.kit.assets import side_drawer

        code = re.sub(r"/\*.*?\*/|//[^\n]*", "", side_drawer()[1], flags=re.S)
        literals = re.findall(r'"([^"]*)"', code)
        assert literals and not [text for text in literals if " " in text]

    def test_the_drawer_payload_carries_width_bounds_and_words(self):
        assert PronunciationView.drawer(2000) == {
            "width": 900,
            "min": 280,
            "max": 900,
            "labels": {"title": "Pronunciation check", "resize": "Drag to resize"},
        }
        assert PronunciationView.drawer(10)["width"] == 280

    def test_every_fixed_word_is_a_pair(self):
        assert all(text.vi for text in LABELS.values())


class TestTheButton:
    def test_it_opens_the_check(self, run_in_page):
        (sent,) = run_in_page(
            _PAGE,
            PronunciationView.button_js(),
            PronunciationView.button_js(),
            "const btns = document.querySelectorAll('#omnia-pron-open');"
            "fire(btns[0], 'click'); out.push([btns.length, btns[0].textContent, calls]);",
        )
        assert sent == [1, "🗣 Pronunciation check", ["omnia:voice_answer:pron_open"]]

    def test_it_leaves_the_side_panel_as_it_is(self, run_in_page):
        (kept,) = run_in_page(
            _PAGE,
            PronunciationView.render_js(_PAYLOAD),
            PronunciationView.button_js(),
            "out.push(!!document.getElementById('omnia-pron-panel'));",
        )
        assert kept is True


class TestThePanelAlone:
    def test_it_leaves_no_empty_box_in_the_card(self, run_in_page):
        (boxes,) = run_in_page(
            _PAGE,
            PronunciationView.render_js(_PAYLOAD),
            PronunciationView.close_js(),
            "out.push([!!document.getElementById('omnia-pron'),"
            " !!document.getElementById('omnia-pron-drawer')]);",
        )
        assert boxes == [False, True]


class TestThePanel:
    def _draw(self, run_in_page, *checks: str, payload=None) -> list:
        return run_in_page(
            _PAGE,
            PronunciationView.button_js(),
            PronunciationView.render_js(payload or _PAYLOAD),
            "const panel = document.getElementById('omnia-pron-panel');",
            *checks,
        )

    def test_it_draws_the_heard_words_tinted_and_the_alignment(self, run_in_page):
        (drawn,) = self._draw(
            run_in_page,
            "out.push({"
            " words: panel.querySelectorAll('.omnia-pron-word').map(function (n) {"
            "   return n.className; }),"
            " cells: panel.querySelectorAll('.omnia-sw-cell').map(function (n) {"
            "   return n.className; }),"
            " verdict: panel.querySelector('.omnia-pron-verdict').textContent});",
        )
        assert "omnia-pron-word omnia-sw--doubtful" in drawn["words"]
        assert drawn["cells"] == [
            "omnia-sw-cell omnia-sw-op--match",
            "omnia-sw-cell omnia-sw-op--sub",
            "omnia-sw-cell omnia-sw-op--match",
        ]
        assert drawn["verdict"].startswith("“thought”: practise.")

    def test_its_buttons_send_their_ops(self, run_in_page):
        (sent,) = self._draw(
            run_in_page,
            "fire(panel.querySelector('.omnia-sw-say'), 'click');"
            "const pick = panel.querySelector('.omnia-ms').querySelectorAll('select');"
            "pick[1].value = pick[1].children.filter(function (o) {"
            " return o.textContent === 'small.en'; })[0].value;"
            "fire(pick[1], 'change');"
            "const buttons = panel.querySelectorAll('.omnia-pron-btn');"
            "buttons.forEach(function (b) { fire(b, 'click'); });",
            _envelopes(),
        )
        ops = [m["op"] if isinstance(m, dict) else m for m in sent]
        assert ops == [
            "pron_say",
            "pron_close",
            "pron_play",
            "pron_say",
            "pron_say",
            "pron_probe",
            "pron_recheck",
        ]
        assert sent[0]["data"] == {"text": "thought"}
        assert sent[3]["data"] == {"text": "I thought so"}
        assert sent[6]["data"] == {"provider": "faster_whisper", "model": "small.en"}

    def test_try_again_sits_on_the_action_bar_and_sends_its_op(self, run_in_page):
        payload = {
            **_PAYLOAD,
            "retake": {"label": "↻ Try again", "title": "…", "recording": False},
        }
        (drawn,) = self._draw(
            run_in_page,
            "const loop = panel.querySelector('.omnia-pron-loop');"
            "const texts = loop.children.map(function (b) { return b.textContent; });"
            "fire(loop.children[2], 'click');"
            "out.push({texts: texts, sent: calls.filter(function (m) {"
            " return m.indexOf('pron_retake') >= 0; }).length});",
            payload=payload,
        )
        assert drawn == {
            "texts": ["▶ Replay mine", "🔊 Hear the answer", "↻ Try again"],
            "sent": 1,
        }

    def test_while_a_new_take_records_only_stop_answers(self, run_in_page):
        payload = {
            **_PAYLOAD,
            "busy": "retake",
            "retake": {"label": "■ Stop", "title": "…", "recording": True},
        }
        (drawn,) = self._draw(
            run_in_page,
            "const stop = panel.querySelector('.omnia-pron-btn--recording');"
            "out.push({stop: stop.textContent, off: stop.disabled,"
            " probe: panel.querySelectorAll('.omnia-pron-btn').filter(function (b) {"
            "   return b.textContent === 'Is it me or the model?'; })[0].disabled});",
            payload=payload,
        )
        assert drawn == {"stop": "■ Stop", "off": False, "probe": True}

    def test_listen_to_sits_on_the_action_bar_as_one_segmented_control(
        self, run_in_page
    ):
        payload = {
            **_PAYLOAD,
            "options": {
                "labels": {
                    "listens_to": "Listen to",
                    "hint": "Hint the expected answer",
                },
                "hint": True,
                "listens_to": "words",
                "locked": False,
                "modes": [
                    {"id": "words", "label": "Words", "help": ""},
                    {"id": "sounds", "label": "Sounds", "help": ""},
                ],
                "sounds": None,
            },
        }
        (drawn,) = self._draw(
            run_in_page,
            "const listen = panel.querySelector('.omnia-pron-listen');"
            "out.push({bar: listen.parentNode.className,"
            " text: listen.textContent,"
            " hint: panel.querySelector('.omnia-pron-hint').parentNode.className});",
            payload=payload,
        )
        assert drawn == {
            "bar": "omnia-pron-bar",
            "text": "Listen toWordsSounds",
            # The hint switch is the re-check grid's fourth cell (Provider, Model / Mode, hint).
            "hint": "omnia-pron-pick omnia-pron-pick--two",
        }

    def test_the_recheck_picker_starts_on_the_chosen_model(self, run_in_page):
        (selected,) = self._draw(
            run_in_page,
            "out.push(panel.querySelector('.omnia-ms').querySelectorAll('option').filter(function (o) {"
            " return o.selected; }).map(function (o) { return o.textContent; }));",
        )
        assert selected == [
            "faster_whisper",
            "medium.en · downloads ~1528 MB",
        ]

    def test_recheck_with_is_a_two_column_grid_of_full_width_selects(self, run_in_page):
        (drawn,) = self._draw(
            run_in_page,
            "const grid = panel.querySelector('.omnia-ms').parentNode;"
            "const body = grid.parentNode;"
            "out.push({grid: grid.className,"
            " button: body.children[body.children.length - 1].textContent,"
            " titles: grid.querySelectorAll('select').map(function (s) {"
            "   return s.title; })});",
        )
        assert drawn["grid"] == "omnia-pron-pick omnia-pron-pick--two"
        assert drawn["button"] == "Re-check"
        # A select cut short says its whole choice in its tooltip.
        assert drawn["titles"][1] == "medium.en · downloads ~1528 MB"
        assert re.search(r"\.omnia-pron-pick \.omnia-ms \{ display: contents; \}", CSS)
        assert re.search(
            r"\.omnia-pron-pick--two \{[^}]*grid-template-columns: repeat\(2", CSS
        )
        assert re.search(
            r"\.omnia-pron-pick select \{[^}]*width: 100%[^}]*text-overflow: ellipsis",
            CSS,
        )

    def test_listen_to_never_breaks_inside_and_wraps_as_one(self):
        # At the default 420 px panel width the bar wraps "Listen to [Words | Sounds]" below
        # the loop's buttons, as one block, rather than splitting the label over two lines.
        assert re.search(
            r"\.omnia-pron-listen \{[^}]*flex: none[^}]*white-space: nowrap", CSS
        )
        assert re.search(r"\.omnia-pron-listen-label \{[^}]*white-space: nowrap", CSS)

    def test_recheck_with_folds_and_stays_as_the_learner_left_it(self, run_in_page):
        (drawn,) = run_in_page(
            _PAGE,
            PronunciationView.render_js(_PAYLOAD),
            "const first = document.querySelector('.omnia-pron-recheck')"
            " .getAttribute('data-open');"
            "fire(document.querySelector('.omnia-pron-toggle'), 'click');",
            PronunciationView.render_js(_PAYLOAD),
            "const section = document.querySelector('.omnia-pron-recheck');"
            "out.push({first: first, redrawn: section.getAttribute('data-open'),"
            " expanded: section.querySelector('.omnia-pron-toggle')"
            "   .getAttribute('aria-expanded')});",
        )
        assert drawn == {"first": "false", "redrawn": "true", "expanded": "true"}

    def test_steps_are_disabled_while_one_runs(self, run_in_page):
        busy = {**_PAYLOAD, "busy": "recheck", "status": "Re-checking with medium.en…"}
        (state,) = self._draw(
            run_in_page,
            "out.push({status: panel.querySelector('.omnia-pron-status').textContent,"
            " disabled: panel.querySelectorAll('.omnia-pron-btn').filter(function (b) {"
            "   return b.disabled; }).length});",
            payload=busy,
        )
        assert state == {"status": "Re-checking with medium.en…", "disabled": 2}

    def test_a_card_without_an_expected_answer_says_so(self, run_in_page):
        bare = {**_PAYLOAD, "expected": None, "verdicts": [], "can_probe": False}
        (notes,) = self._draw(
            run_in_page,
            "out.push(panel.querySelectorAll('.omnia-pron-note').map(function (n) {"
            " return n.textContent; }));",
            payload=bare,
        )
        assert PANEL_LABELS["no_expected"] in notes

    def test_close_slides_it_out_and_remove_takes_both(self, run_in_page):
        (state,) = self._draw(
            run_in_page,
            PronunciationView.close_js(),
            "const drawer = document.getElementById('omnia-pron-drawer');"
            "const after = [drawer.classList.contains('omnia-drawer--open'),"
            " document.documentElement.classList.contains('omnia-drawer-open'),"
            " !!document.getElementById('omnia-pron-open')];",
            PronunciationView.remove_js(),
            "out.push(after.concat([!!document.getElementById('omnia-pron'),"
            " !!document.getElementById('omnia-pron-drawer'),"
            " document.documentElement.style['--omnia-drawer-w'] || null]));",
        )
        assert state == [False, False, True, False, False, None]


class TestTheSidePanel:
    """The check opens on the right, pushes the card aside, and keeps the width it is dragged to."""

    def _open(self, run_in_page, *checks: str, payload=None) -> list:
        return run_in_page(
            _PAGE,
            PronunciationView.button_js(),
            PronunciationView.render_js(payload or _PAYLOAD),
            "const drawer = document.getElementById('omnia-pron-drawer');"
            "const handle = drawer.querySelector('.omnia-drawer-handle');",
            *checks,
        )

    def test_it_is_built_once_on_the_body_and_pushes_the_card(self, run_in_page):
        (state,) = self._open(
            run_in_page,
            PronunciationView.render_js(_PAYLOAD),
            "out.push([document.querySelectorAll('#omnia-pron-drawer').length,"
            " drawer.parentNode === document.body,"
            " !!drawer.querySelector('#omnia-pron-panel'),"
            " document.querySelectorAll('#omnia-pron-panel').length,"
            " drawer.classList.contains('omnia-drawer--open'),"
            " document.documentElement.classList.contains('omnia-drawer-open'),"
            " document.documentElement.style['--omnia-drawer-w'],"
            " handle.getAttribute('role'), handle.getAttribute('aria-label')]);",
        )
        assert state == [
            1,
            True,
            True,
            1,
            True,
            True,
            "420px",
            "separator",
            "Drag to resize",
        ]

    def test_a_drag_resizes_and_is_remembered_on_release(self, run_in_page):
        (state,) = self._open(
            run_in_page,
            "fire(handle, 'pointerdown', {pointerId: 1, clientX: 580});"
            "fire(handle, 'pointermove', {pointerId: 1, clientX: 500});"
            "var during = calls.length;"
            "fire(handle, 'pointerup', {pointerId: 1, clientX: 500});",
            "out.push([document.documentElement.style['--omnia-drawer-w'], during,"
            " calls.slice(during)]);",
        )
        width, _during, sent = state
        assert width == "500px"
        # One message, on release.
        assert [json.loads(m[6:]) for m in sent] == [
            {"plugin": "voice_answer", "op": "pron_width", "data": {"width": 500}}
        ]

    def test_it_is_clamped_to_three_quarters_of_the_window(self, run_in_page):
        (width,) = self._open(
            run_in_page,
            "fire(handle, 'pointerdown', {pointerId: 1, clientX: 0});"
            "fire(handle, 'pointermove', {pointerId: 1, clientX: 0});"
            "out.push(document.documentElement.style['--omnia-drawer-w']);",
        )
        assert width == "750px"  # the fake window is 1000 px wide

    def test_the_arrow_keys_resize_and_their_release_remembers(self, run_in_page):
        (state,) = self._open(
            run_in_page,
            "fire(handle, 'keydown', {key: 'ArrowLeft'});"
            "fire(handle, 'keyup', {key: 'ArrowLeft'});",
            "out.push([document.documentElement.style['--omnia-drawer-w'],"
            " JSON.parse(calls[calls.length - 1].slice(6)).data]);",
        )
        assert state == ["436px", {"width": 436}]

    def test_esc_inside_it_closes_the_check(self, run_in_page):
        (sent,) = self._open(
            run_in_page,
            "fire(handle, 'keydown', {key: 'Escape', bubbles: true});",
            "out.push(JSON.parse(calls[calls.length - 1].slice(6)).op);",
        )
        assert sent == "pron_close"

    def test_a_narrow_window_is_covered_not_pushed(self, run_in_page):
        (overlay,) = run_in_page(
            _PAGE,
            "window.innerWidth = 500;",
            PronunciationView.render_js(_PAYLOAD),
            "out.push(document.documentElement.classList.contains('omnia-drawer-overlay'));",
        )
        assert overlay is True


def _order(host: str = "qa") -> str:
    return (
        f"out.push(document.getElementById('{host}').children.map(function (n) {{"
        " return n.id || n.textContent; }));"
    )


class TestWhereTheBoxGoes:
    """Never at the end of a long back: under what was heard, the comparison, or the back's start."""

    def test_right_under_the_you_said_panel(self, run_in_page):
        (order,) = run_in_page(
            "var qa = make(document.body, 'div', {id: 'qa'});",
            "make(qa, 'div', {id: 'omnia-voice-panel'}); make(qa, 'div', {}, 'more');",
            PronunciationView.button_js(),
            _order(),
        )
        assert order == ["omnia-voice-panel", "omnia-pron", "more"]

    def test_under_the_heard_line_of_a_card_its_page_answered(self, run_in_page):
        (order,) = run_in_page(
            "var qa = make(document.body, 'div', {id: 'qa'});",
            "make(qa, 'hr', {id: 'answer'}); make(qa, 'div', {id: 'omnia-voice-heard'});",
            "make(qa, 'div', {}, 'options');",
            PronunciationView.button_js(),
            _order(),
        )
        assert order == ["answer", "omnia-voice-heard", "omnia-pron", "options"]

    def test_under_the_typing_comparison(self, run_in_page):
        (order,) = run_in_page(
            "var qa = make(document.body, 'div', {id: 'qa'});",
            "make(qa, 'hr', {id: 'answer'}); make(qa, 'code', {id: 'typeans'});",
            "make(qa, 'div', {}, 'notes');",
            PronunciationView.button_js(),
            _order(),
        )
        assert order == ["answer", "typeans", "omnia-pron", "notes"]

    def test_where_the_back_starts_on_any_other_card(self, run_in_page):
        (order,) = run_in_page(
            "var qa = make(document.body, 'div', {id: 'qa'});",
            "make(qa, 'div', {}, 'front'); make(qa, 'hr', {id: 'answer'});",
            "make(qa, 'div', {}, 'a long back');",
            PronunciationView.button_js(),
            _order(),
        )
        assert order == ["front", "answer", "omnia-pron", "a long back"]

    def test_at_the_top_of_a_card_with_no_place_of_its_own(self, run_in_page):
        (order,) = run_in_page(
            "var qa = make(document.body, 'div', {id: 'qa'});",
            "make(qa, 'div', {}, 'card');",
            PronunciationView.button_js(),
            PronunciationView.render_js(_PAYLOAD),
            _order(),
        )
        assert order[0] == "omnia-pron" and order[1] == "card"


class TestDrawnAfterAnkisRender:
    """The finding this PR fixes: a back with an image swaps ``#qa`` after the show-answer hook."""

    _QUEUE = (
        "var queued = []; var broken = false;"
        "function _queueAction(a) { queued.push(a); }"
        "function flush() { var p = queued; queued = []; p.forEach(function (a) {"
        " if (!broken) { try { a(); } catch (e) { broken = true; } } }); }"
    )

    def test_the_button_is_drawn_into_the_card_anki_swapped_in(self, run_in_page):
        (state,) = run_in_page(
            self._QUEUE,
            "var old = make(document.body, 'div', {id: 'qa'});",
            PronunciationView.button_js(),
            # Anki's queued render: the old #qa content goes, the back (with its image) comes.
            "_queueAction(function () {});",
            "var early = !!document.getElementById('omnia-pron-open');",
            "flush();",
            "out.push({early: early, drawn: !!document.getElementById('omnia-pron-open'),"
            " broken: broken});",
        )
        assert state == {"early": False, "drawn": True, "broken": False}

    def test_a_throwing_panel_never_stops_the_next_card(self, run_in_page):
        (state,) = run_in_page(
            self._QUEUE,
            "make(document.body, 'div', {id: 'qa'});",
            # A payload the drawing cannot read: the snippet throws inside Anki's queue.
            PronunciationView.render_js({"labels": None, "expected": {"rows": 7}}),
            "var next = false; _queueAction(function () { next = true; });",
            "flush();",
            "out.push({broken: broken, next: next});",
        )
        assert state == {"broken": False, "next": True}

    def test_opened_from_the_bar_it_takes_the_focus(self, run_in_page):
        (focused,) = run_in_page(
            "make(document.body, 'div', {id: 'qa'});",
            "var seen = []; Node.prototype.focus = function () { seen.push(this.id); };",
            PronunciationView.render_js({**_PAYLOAD, "reveal": True}),
            PronunciationView.render_js({**_PAYLOAD, "reveal": False}),
            "out.push(seen);",
        )
        assert focused == ["omnia-pron-drawer"]
