"""The Speech recognition playground in the page: what it sends and what it draws.

The shipped page script is run whole on the shared fake DOM (``tests/fake_dom.js``), with the
elements the save-bar test lays out; Python's pushes are called by hand.
"""

from __future__ import annotations

import json

import pytest

from omnia.gui.intelligence.settings.document import build_ai_settings_html
from tests.gui.intelligence.settings.test_default_save_bar import _DEFAULTS, _PAGE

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
        "provider_labels": {
            "stt": {
                "faster_whisper": {"label": "builtin::faster_whisper", "builtin": True},
                "openai": {"label": "remote::openai", "builtin": False},
            }
        },
        "model_source_labels": {"provider": "Provider", "model_default": "(default)"},
        "stt": {
            "providers": ["faster_whisper", "openai"],
            "local": "faster_whisper",
            "local_models": ["small", "small.en", "medium", "medium.en", "large-v3"],
            "offered": {
                "faster_whisper": ["small", "small.en", "medium.en", "large-v3"],
                "openai": ["whisper-1", "gpt-4o-transcribe"],
            },
        },
        "stt_sources": {
            # The picker's one ordered list of providers (ADR-073), as ModelSources gives it.
            "sources": {
                "kind": "stt",
                "providers": [
                    {
                        "id": "faster_whisper",
                        "label": "builtin::faster_whisper",
                        "hint": "",
                        "models": [
                            {"value": m, "label": m}
                            for m in ("small", "small.en", "medium.en", "large-v3")
                        ],
                    },
                    {
                        "id": "openai",
                        "label": "remote::openai",
                        "hint": "",
                        "models": [],
                    },
                    {
                        "id": "custom:infer",
                        "label": "remote::infer",
                        "hint": "",
                        "models": [],
                    },
                ],
            },
            "labels": {
                "provider": "Provider",
                "builtin": "Builtin",
                "remote": "Remote",
            },
        },
    }
    account = {"models": {"text": [], "image": [], "sound": []}, "defaults": _DEFAULTS}
    page = build_ai_settings_html(
        dark=False, catalog=catalog, tab="stt", account=account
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

    def test_a_take_pushed_before_the_stop_reply_is_not_hidden_by_saving(
        self, run_in_page, script
    ):
        # macOS's native recorder calls back at once: Python pushes the take while the
        # Stop click is still waiting for its reply, and the reply must not cover it.
        (state,) = _run(
            run_in_page,
            script,
            "const rec = document.getElementById('sn-stt-record');"
            "reply = {ok: true, recording: true}; fire(rec, 'click');"
            "const plain = pycmd;"
            "pycmd = function (msg, cb) {"
            "  calls.push(msg);"
            "  window.__sttTake({ok: true, label: 'Your recording, 1.5 s'});"
            "  if (cb) { cb({ok: true, recording: false}); }"
            "};"
            "fire(rec, 'click'); pycmd = plain;"
            "out.push({take: document.getElementById('sn-stt-take').textContent,"
            " run: document.getElementById('sn-stt-run').disabled});",
        )
        assert state == {"take": "Your recording, 1.5 s", "run": False}

    def test_a_take_still_on_its_way_says_it_is_being_saved(self, run_in_page, script):
        (take,) = _run(
            run_in_page,
            script,
            "const rec = document.getElementById('sn-stt-record');"
            "reply = {ok: true, recording: true}; fire(rec, 'click');"
            "reply = {ok: true, recording: false}; fire(rec, 'click');"
            "out.push(document.getElementById('sn-stt-take').textContent);",
        )
        assert "Saving the recording" in take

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
            "reply = {ok: true}; fire(run, 'click');"
            "out.push({before: before, after: after,"
            " label: document.getElementById('sn-stt-take').textContent,"
            " sent: sent('stt_transcribe').map(function (e) { return e.data; })});",
        )
        assert state["before"] is True and state["after"] is False
        assert state["label"] == "Your recording, 2.0 s"
        assert state["sent"] == [
            {
                "slot": "main",
                "provider": "faster_whisper",
                "model": "small",
                "expected": "",
            }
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
            " offered: document.getElementById('sn-stt-compare-engine')"
            "   .querySelectorAll('option').filter(function (o) { return o.selected; })"
            "   .map(function (o) { return o.value; })});",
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
        # The take's engine, the next size up.
        assert drawn["offered"] == ["faster_whisper", "medium.en"]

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
        assert drawn["sent"] == [
            {
                "slot": "compare",
                "provider": "faster_whisper",
                "model": "medium.en",
                "expected": "",
            }
        ]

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


class TestThePlaygroundUsesThePickerAbove:
    """No picker of its own: the take is transcribed by what the tab's default picker shows."""

    def test_the_page_has_no_engine_picker_in_the_playground_and_says_so(self):
        page = build_ai_settings_html(dark=False, catalog={}, tab="stt")
        assert 'id="sn-stt-engine"' not in page
        assert "Uses the provider and model above." in page

    def test_a_pick_above_not_saved_yet_is_what_is_transcribed(
        self, run_in_page, script
    ):
        (sent,) = _run(
            run_in_page,
            script,
            "tab('stt');"
            "selects()[0].value = 'openai'; fire(selects()[0], 'change');"
            "const model = selects()[1];"
            "model.value = 'whisper-1'; fire(model, 'change');"
            "window.__sttTake({ok: true, label: 'x'});"
            "reply = {ok: true}; fire(document.getElementById('sn-stt-run'), 'click');"
            "out.push({saved: sent('set_default_model').length,"
            " sent: sent('stt_transcribe').map(function (e) { return e.data; })});",
        )
        assert sent["saved"] == 0
        assert sent["sent"] == [
            {"slot": "main", "provider": "openai", "model": "whisper-1", "expected": ""}
        ]


#: A check as ``SpeechCheck.payload`` sends it: the reviewer's panel, without the transcript.
_CHECK = {
    "labels": {
        "title": "Pronunciation check",
        "diagnostic": "",
        "hear_expected": "🔊 Hear the expected answer",
        "say": "Hear it",
        "expected_title": "The expected answer, over what was heard:",
        "verdicts_title": "What it means:",
        "probe": "Is it me or the model?",
        "probe_help": "A synthetic voice reads it.",
        "expected": "Expected",
        "heard": "Heard",
        "heard_as": "heard “{word}”",
        "missing": "not heard",
        "extra": "extra word",
    },
    "legend": [],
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
                "tip": "",
                "percent": 97,
            },
            {
                "op": "sub",
                "expected": "thought",
                "heard": "taught",
                "band": "doubtful",
                "tip": "",
            },
            {"op": "match", "expected": "so", "heard": "so", "band": "sure", "tip": ""},
            {"op": "miss", "expected": "much", "heard": "", "band": "", "tip": ""},
            {"op": "extra", "expected": "", "heard": "um", "band": "sure", "tip": ""},
        ],
    },
    "heard": None,
    "verdicts": [{"kind": "unchecked", "word": "thought", "line": "“thought”: heard."}],
    "recheck": None,
    "probe": None,
}


class TestThePronunciationCheck:
    """The Expected text: the take checked against it, with the reviewer's panel."""

    def test_a_result_with_a_check_draws_the_panel_and_its_buttons_send(
        self, run_in_page, script
    ):
        result = {**_RESULT, "check": _CHECK}
        (drawn,) = _run(
            run_in_page,
            script,
            "window.__sttTake({ok: true, label: 'x'});"
            f"window.__sttResult({json.dumps(result)});"
            "const checkBox = document.getElementById('sn-stt-check');"
            "const panel = checkBox.querySelector('.omnia-pron-panel');"
            "panel.querySelectorAll('.omnia-pron-btn').forEach(function (b) {"
            " fire(b, 'click'); });"
            "fire(panel.querySelector('.omnia-sw-say'), 'click');"
            "out.push({hidden: checkBox.hidden,"
            " score: panel.querySelector('.omnia-pron-pill').textContent,"
            " cells: panel.querySelectorAll('.omnia-sw-cell').length,"
            " said: sent('stt_say').map(function (e) { return e.data.text; }),"
            " probes: sent('stt_probe').length});",
        )
        assert drawn["hidden"] is False
        assert drawn["score"] == "2 of 3 words heard right"
        assert drawn["cells"] == 5
        # Hear the expected answer, the verdict's 🔊, then the cell's 🔊.
        assert drawn["said"] == ["I thought so", "thought", "thought"]
        assert drawn["probes"] == 1

    def test_is_it_me_shows_only_after_a_miss_and_keeps_its_help_in_the_tooltip(
        self, run_in_page, script
    ):
        all_heard = {**_CHECK, "verdicts": []}
        drawn = _run(
            run_in_page,
            script,
            *(
                "{ window.__sttTake({ok: true, label: 'x'});"
                f"window.__sttResult({json.dumps({**_RESULT, 'check': check})});"
                "const panel = document.getElementById('sn-stt-check')"
                ".querySelector('.omnia-pron-panel');"
                "const probe = Array.prototype.filter.call("
                " panel.querySelectorAll('.omnia-pron-btn'),"
                " function (b) { return b.textContent === 'Is it me or the model?'; });"
                "out.push({probe: probe.length,"
                " title: probe.length ? probe[0].title : '',"
                " help_shown: panel.textContent.indexOf('A synthetic voice') >= 0"
                "  && !probe.length}); }"
                for check in (_CHECK, all_heard)
            ),
        )
        missed, clean = drawn
        assert missed == {
            "probe": 1,
            "title": "A synthetic voice reads it.",
            "help_shown": False,
        }
        assert clean["probe"] == 0 and clean["help_shown"] is False

    def test_a_cell_shows_its_word_and_under_it_how_sure_or_what_went_differently(
        self, run_in_page, script
    ):
        (cells,) = _run(
            run_in_page,
            script,
            "window.__sttTake({ok: true, label: 'x'});"
            f"window.__sttResult({json.dumps({**_RESULT, 'check': _CHECK})});"
            "out.push(document.getElementById('sn-stt-check')"
            " .querySelectorAll('.omnia-sw-cell').map(function (c) {"
            "  return c.querySelectorAll('span').map(function (s) {"
            "   return s.textContent; }); }));",
        )
        # A word heard right says how sure the model was (when it said); one heard as
        # another says what was heard. Every chip has the line, so a row of the grid lines up.
        assert cells == [
            ["I", "97%"],
            ["thought", "heard “taught”"],
            ["so", ""],
            ["much", "not heard"],
            ["extra word", "um"],
        ]

    def test_the_legend_is_an_info_mark_in_the_results_corner(
        self, run_in_page, script
    ):
        (legend,) = _run(
            run_in_page,
            script,
            "window.__sttTake({ok: true, label: 'x'});"
            f"window.__sttResult({json.dumps(_RESULT)});"
            "const mark = document.getElementById('sn-stt-out')"
            " .querySelector('.omnia-sw-legend');"
            "out.push({host: mark.parentNode.className, tab: mark.tabIndex,"
            " icon: mark.querySelector('.omnia-sw-legend-icon').textContent,"
            " tip: mark.querySelector('.omnia-sw-legend-tip').textContent});",
        )
        assert legend == {
            "host": "omnia-sw-host",
            "tab": 0,
            "icon": "ⓘ",
            "tip": "How sure the model was:sure",
        }

    def test_the_expected_text_goes_with_transcribe(self, run_in_page, script):
        (sent,) = _run(
            run_in_page,
            script,
            "window.__sttTake({ok: true, label: 'x'});"
            "document.getElementById('sn-stt-expected').value = 'I thought so';"
            "reply = {ok: true}; fire(document.getElementById('sn-stt-run'), 'click');"
            "out.push(sent('stt_transcribe')[0].data.expected);",
        )
        assert sent == "I thought so"

    def test_editing_the_text_after_a_result_checks_it_again(self, run_in_page, script):
        (state,) = _run(
            run_in_page,
            script,
            # The debounce, run at once.
            "setTimeout = function (fn) { fn(); return 0; };",
            "window.__sttTake({ok: true, label: 'x'});"
            f"window.__sttResult({json.dumps(_RESULT)});"
            "const area = document.getElementById('sn-stt-expected');"
            "area.value = 'I thought so';"
            f"reply = {{ok: true, check: {json.dumps(_CHECK)}}};"
            "fire(area, 'input');"
            "out.push({sent: sent('stt_check').map(function (e) { return e.data; }),"
            " shown: !document.getElementById('sn-stt-check').hidden});",
        )
        assert state == {"sent": [{"expected": "I thought so"}], "shown": True}

    def test_a_pushed_empty_check_takes_the_panel_away(self, run_in_page, script):
        (hidden,) = _run(
            run_in_page,
            script,
            f"window.__sttCheck({json.dumps(_CHECK)});"
            "window.__sttCheck(null);"
            "out.push(document.getElementById('sn-stt-check').hidden);",
        )
        assert hidden is True
