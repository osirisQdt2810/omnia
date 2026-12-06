"""The Pronunciation check's reviewer scripts, run on the shared fake DOM (pure)."""

from __future__ import annotations

import json
import re

from omnia.plugins.reviewing.voice_answer.ui.pronunciation_view import (
    CSS,
    LABELS,
    PronunciationView,
)

_PAYLOAD = {
    "labels": {"legend": "How sure:", "expected": "Expected", "heard": "Heard"},
    "legend": [{"band": "sure", "label": "sure"}],
    "busy": "",
    "status": "",
    "error": "",
    "can_probe": True,
    "expected": {
        "text": "I thought so",
        "score": "2 of 3 expected words heard as expected",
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
        "title": "What small.en heard:",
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
            "builtin": [
                {
                    "id": "faster_whisper",
                    "label": "builtin::faster_whisper",
                    "models": [
                        {"value": "small.en", "label": "small.en"},
                        {
                            "value": "medium.en",
                            "label": "medium.en · downloads ~1528 MB",
                        },
                    ],
                }
            ],
            "remote": [{"id": "custom:infer", "label": "remote::infer", "models": []}],
        },
        "labels": {"provider": "Provider", "builtin": "Builtin", "remote": "Remote"},
        "selected": {"provider": "faster_whisper", "model": "medium.en"},
        "words": None,
    },
    "probe": None,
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

    def test_the_words_and_the_panel_share_the_reviewer_sheet(self):
        assert ".omnia-sw--doubtful" in CSS and "#omnia-pron-panel" in CSS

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

    def test_it_takes_a_stale_panel_away(self, run_in_page):
        (gone,) = run_in_page(
            _PAGE,
            PronunciationView.render_js(_PAYLOAD),
            PronunciationView.button_js(),
            "out.push(document.getElementById('omnia-pron-panel'));",
        )
        assert gone is None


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
            " words: panel.querySelectorAll('.omnia-sw-word').map(function (n) {"
            "   return n.className; }),"
            " cells: panel.querySelectorAll('.omnia-sw-cell').map(function (n) {"
            "   return n.className; }),"
            " verdict: panel.querySelector('.omnia-pron-verdict').textContent});",
        )
        assert "omnia-sw-word omnia-sw--doubtful" in drawn["words"]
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
            "pron_recheck",
            "pron_probe",
        ]
        assert sent[0]["data"] == {"text": "thought"}
        assert sent[3]["data"] == {"text": "I thought so"}
        assert sent[5]["data"] == {"provider": "faster_whisper", "model": "small.en"}

    def test_the_recheck_picker_starts_on_the_chosen_model(self, run_in_page):
        (selected,) = self._draw(
            run_in_page,
            "out.push(panel.querySelector('.omnia-ms').querySelectorAll('option').filter(function (o) {"
            " return o.selected; }).map(function (o) { return o.textContent; }));",
        )
        assert selected == [
            "builtin::faster_whisper",
            "medium.en · downloads ~1528 MB",
        ]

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
        assert LABELS["no_expected"] in notes

    def test_close_leaves_the_button_and_remove_takes_both(self, run_in_page):
        (state,) = self._draw(
            run_in_page,
            PronunciationView.close_js(),
            "const after = [!!document.getElementById('omnia-pron-panel'),"
            " !!document.getElementById('omnia-pron-open')];",
            PronunciationView.remove_js(),
            "out.push(after.concat([!!document.getElementById('omnia-pron')]));",
        )
        assert state == [False, True, False]
