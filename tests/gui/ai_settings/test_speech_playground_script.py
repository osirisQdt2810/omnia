"""The Speech recognition playground in the page: what it sends and what it draws.

The shipped page script is run whole on the shared fake DOM (``tests/fake_dom.js``), with the
elements the save-bar test lays out; Python's pushes are called by hand.
"""

from __future__ import annotations

import json

import pytest

from omnia.gui.ai_settings.html import build_ai_settings_html
from tests.gui.ai_settings.test_default_save_bar import _DEFAULTS, _PAGE

_WORDS = [
    {"text": "I", "band": "sure", "tip": "I · 98% sure", "diff": False},
    {"text": "taught", "band": "doubtful", "tip": "taught · 41% sure", "diff": False},
]
_RESULT = {
    "slot": "main",
    "ok": True,
    "model": "small.en",
    "stronger": "medium.en",
    "meta": "model small.en · took 1.2 s",
    "labels": {"legend": "How sure the model was:", "nothing": "(nothing heard)"},
    "legend": [{"band": "sure", "label": "sure"}],
    "words": _WORDS,
}


@pytest.fixture(scope="module")
def script() -> str:
    catalog = {
        "llm_providers": ["gemini"],
        "image_providers": ["gemini"],
        "tts_providers": ["edge_tts"],
        "text_models": {"gemini": ["gemini-2.5-flash"]},
        "image_models": {},
        "voices": {},
        "stt": {
            "providers": ["faster_whisper", "openai"],
            "local": "faster_whisper",
            "local_models": ["small.en", "medium", "medium.en", "large-v3"],
        },
    }
    account = {"models": {"text": [], "image": [], "sound": []}, "defaults": _DEFAULTS}
    page = build_ai_settings_html(
        dark=False, catalog=catalog, tab="stt", account=account, presets={}
    )
    scripts = page.split("<script>")[1:]
    return "\n".join(chunk.split("</script>", 1)[0] for chunk in scripts)


def _run(run_in_page, script: str, *checks: str) -> list:
    return run_in_page(_PAGE, script, *checks)


class TestTheSpeechPlayground:
    def test_it_shows_only_on_the_speech_recognition_tab(self, run_in_page, script):
        (shown,) = _run(
            run_in_page,
            script,
            "const area = document.getElementById('sn-stt-test');"
            "const seen = [area.hidden]; tab('text'); seen.push(area.hidden);"
            "out.push(seen);",
        )
        assert shown == [False, True]

    def test_record_asks_python_to_start_then_stop(self, run_in_page, script):
        (ops,) = _run(
            run_in_page,
            script,
            "const rec = document.getElementById('sn-stt-record');"
            "reply = {ok: true, recording: true}; fire(rec, 'click');"
            "const during = rec.textContent;"
            "reply = {ok: true, recording: false}; fire(rec, 'click');"
            "out.push({sent: sent('stt_record').map(function (e) { return e.data.action; }),"
            " during: during});",
        )
        assert ops == {"sent": ["start", "stop"], "during": "■ Stop"}

    def test_a_take_enables_transcribe_with_the_pickers_engine(
        self, run_in_page, script
    ):
        (state,) = _run(
            run_in_page,
            script,
            "const run = document.getElementById('sn-stt-run');"
            "const before = run.disabled;"
            "window.__sttTake({ok: true, label: 'Your recording, 2.0 s'});"
            "const after = run.disabled;"
            # The fake DOM's <select> has no value of its own: set what the picker shows.
            "selects()[0].value = 'faster_whisper'; selects()[1].value = 'small';"
            "reply = {ok: true}; fire(run, 'click');"
            "out.push({before: before, after: after,"
            " label: document.getElementById('sn-stt-take').textContent,"
            " sent: sent('stt_transcribe').map(function (e) { return e.data; })});",
        )
        assert state["before"] is True and state["after"] is False
        assert state["label"] == "Your recording, 2.0 s"
        assert state["sent"] == [
            {"slot": "main", "provider": "faster_whisper", "model": "small"}
        ]

    def test_a_result_draws_tinted_words_with_their_tips_and_a_legend(
        self, run_in_page, script
    ):
        (drawn,) = _run(
            run_in_page,
            script,
            "window.__sttTake({ok: true, label: 'x'});"
            f"window.__sttResult({json.dumps(_RESULT)});"
            "const out_ = document.getElementById('sn-stt-out');"
            "const chips = out_.querySelector('.omnia-sw').querySelectorAll('.omnia-sw-word');"
            "out.push({chips: chips.map(function (c) {"
            "  return [c.textContent, c.className, c.title, c.getAttribute('aria-label')]; }),"
            " legend: out_.querySelectorAll('.omnia-sw-legend').length,"
            " meta: out_.querySelector('.sn-stt-meta').textContent,"
            " compare: document.getElementById('sn-stt-compare-row').hidden,"
            " offered: document.getElementById('sn-stt-compare-model').children"
            "   .filter(function (o) { return o.selected; }).map(function (o) { return o.value; })});",
        )
        assert drawn["chips"] == [
            ["I", "omnia-sw-word omnia-sw--sure", "I · 98% sure", "I · 98% sure"],
            [
                "taught",
                "omnia-sw-word omnia-sw--doubtful",
                "taught · 41% sure",
                "taught · 41% sure",
            ],
        ]
        assert drawn["legend"] == 1
        assert drawn["meta"] == "model small.en · took 1.2 s"
        assert drawn["compare"] is False
        assert drawn["offered"] == ["medium.en"]

    def test_compare_draws_both_takes_side_by_side_with_differences_marked(
        self, run_in_page, script
    ):
        compared = {
            **_RESULT,
            "slot": "compare",
            "model": "medium.en",
            "main_words": [dict(_WORDS[0]), {**_WORDS[1], "diff": True}],
            "words": [dict(_WORDS[0]), {**_WORDS[1], "text": "thought", "diff": True}],
        }
        (drawn,) = _run(
            run_in_page,
            script,
            "window.__sttTake({ok: true, label: 'x'});"
            f"window.__sttResult({json.dumps(_RESULT)});"
            "const sel = document.getElementById('sn-stt-compare-model'); sel.value = 'medium.en';"
            "reply = {ok: true}; fire(document.getElementById('sn-stt-compare'), 'click');"
            f"window.__sttResult({json.dumps(compared)});"
            "const cols = document.getElementById('sn-stt-columns');"
            "out.push({hidden: cols.hidden,"
            " titles: cols.querySelectorAll('.sn-stt-col-title').map(function (n) { return n.textContent; }),"
            " diff: cols.querySelectorAll('.omnia-sw--diff').map(function (n) { return n.textContent; }),"
            " sent: sent('stt_transcribe').map(function (e) { return e.data; })});",
        )
        assert drawn["hidden"] is False
        assert drawn["titles"] == ["small.en", "medium.en"]
        assert drawn["diff"] == ["taught", "thought"]
        assert drawn["sent"] == [{"slot": "compare", "model": "medium.en"}]

    def test_an_error_is_said_in_the_message_line(self, run_in_page, script):
        (said,) = _run(
            run_in_page,
            script,
            "window.__sttTake({ok: true, label: 'x'});"
            "window.__sttResult({slot: 'main', error: 'Transcription failed: no runtime'});"
            "const msg = document.getElementById('sn-stt-msg');"
            "out.push([msg.className, msg.textContent]);",
        )
        assert said == ["sn-msg sn-err", "Transcription failed: no runtime"]

    def test_a_comparison_dropped_by_a_new_take_leaves_compare_usable(
        self, run_in_page, script
    ):
        (state,) = _run(
            run_in_page,
            script,
            "window.__sttTake({ok: true, label: 'x'});"
            f"window.__sttResult({json.dumps(_RESULT)});"
            "const cmp = document.getElementById('sn-stt-compare');"
            "reply = {ok: true}; fire(cmp, 'click');"
            "const during = [cmp.disabled, document.getElementById('sn-stt-run').disabled];"
            # A new take: Python drops the comparison, so its result never arrives.
            "window.__sttTake({ok: true, label: 'y'});"
            f"window.__sttResult({json.dumps(_RESULT)});"
            "out.push({during: during, after: cmp.disabled});",
        )
        assert state == {"during": [True, True], "after": False}
