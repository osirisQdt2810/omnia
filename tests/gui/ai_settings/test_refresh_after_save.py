"""What a save in the AI settings refreshes elsewhere on the page, without reopening it.

The page is baked once, when it opens. An endpoint added or saved in 🔑 Keys was missing from
the Speech recognition picker, and the usage table and the "active" provider stayed on the old
default after a new one was saved and run, until the window was opened again. The shipped page
script, on the shared fake DOM, with the elements the save-bar test lays out.
"""

from __future__ import annotations

import json

import pytest

from omnia.gui.ai_settings.html import build_ai_settings_html
from tests.gui.ai_settings.test_default_picker_sources import _READ
from tests.gui.ai_settings.test_default_save_bar import _PAGE
from tests.gui.ai_settings.test_endpoint_models import _KEYS as _CARDS

_DEFAULTS = {
    "text": {"provider": "gemini", "model": "gemini-2.5-flash"},
    "image": {"provider": "gemini", "model": ""},
    "sound": {"provider": "edge_tts", "model": ""},
    "stt": {"provider": "faster_whisper", "model": "small"},
}

#: An endpoint's card in Keys, as Python sends it.
_CARD = {
    "id": "custom:gpu",
    "label": "gpu",
    "custom": True,
    "credit": "note",
    "note": "",
    "console": ["How to connect one", "https://example.invalid"],
    "fields": [
        {"key": "base_url", "label": "Base URL", "type": "text", "value": "http://h"},
    ],
}

#: The rebuilt half a save sends back: the endpoint now serves speech recognition too.
_HALF = {
    "stt": {
        "providers": ["faster_whisper", "custom:gpu"],
        "local": "faster_whisper",
        "local_models": ["small"],
    },
    "stt_endpoint_models": {"custom:gpu": ["whisper-large-v3"]},
    "provider_labels": {
        "stt": {
            "faster_whisper": {"label": "builtin::faster-whisper", "builtin": True},
            "custom:gpu": {"label": "remote::gpu", "builtin": False},
        }
    },
}


@pytest.fixture(scope="module")
def script() -> str:
    catalog = {
        "llm_providers": ["gemini"],
        "image_providers": ["gemini"],
        "tts_providers": ["edge_tts"],
        "text_models": {"gemini": ["gemini-2.5-flash", "gemini-2.5-pro"]},
        "image_models": {},
        "voices": {},
        "stt": {
            "providers": ["faster_whisper"],
            "local": "faster_whisper",
            "local_models": ["small"],
        },
        "provider_labels": {
            "stt": {
                "faster_whisper": {"label": "builtin::faster-whisper", "builtin": True}
            }
        },
    }
    account = {"models": {"text": [], "image": [], "sound": []}, "defaults": _DEFAULTS}
    page = build_ai_settings_html(
        dark=False, catalog=catalog, tab="text", account=account
    )
    scripts = page.split("<script>")[1:]
    return "\n".join(chunk.split("</script>", 1)[0] for chunk in scripts)


#: Reads the Keys card (``card()`` and the browser-like ``dataset`` come with ``_CARDS``).
_KEYS = """
function chip() {
  const found = card().querySelector(".sn-key-chip");
  return found ? [found.textContent, found.className] : null;
}
function save() {
  fire(card().querySelectorAll("button").filter(function (b) {
    return b.textContent === "Save"; })[0], "click");
}
"""


def _run(run_in_page, script: str, *checks: str) -> list:
    return run_in_page(_PAGE, script, _READ, _CARDS, _KEYS, *checks)


class TestAKeysSaveReachesTheOtherTabs:
    def test_an_endpoint_saved_in_keys_is_offered_for_speech_recognition(
        self, run_in_page, script
    ):
        before, after = _run(
            run_in_page,
            script,
            f"reply = {{providers: [{json.dumps(_CARD)}]}}; tab('keys');"
            "tab('stt'); out.push(offered(0));"
            f"tab('keys'); reply = Object.assign({{ok: true}}, {json.dumps(_HALF)}); save();"
            "tab('stt'); out.push(offered(0));",
        )

        assert "remote::gpu" not in before
        assert after[:2] == ["builtin::faster-whisper", "remote::gpu"]

    def test_setting_up_the_default_turns_not_set_up_into_active(
        self, run_in_page, script
    ):
        before, after = _run(
            run_in_page,
            script,
            f"reply = {{providers: [Object.assign({json.dumps(_CARD)}, {{unset: true}})]}};"
            "tab('keys'); out.push(chip());"
            "reply = {ok: true, card: {active: true, unset: false}}; save();"
            "out.push(chip());",
        )

        assert before == ["not set up", "sn-key-chip sn-key-chip-unset"]
        assert after == ["active", "sn-key-chip"]


class TestASavedDefaultRefreshesWhatDependsOnIt:
    def test_the_usage_table_and_the_credit_line_are_asked_again(
        self, run_in_page, script
    ):
        (asked,) = _run(
            run_in_page,
            script,
            "const before = [sent('account_data').length, sent('account_credit').length];"
            "pick(1, 'gemini-2.5-pro');"
            f"reply = {{defaults: {json.dumps(_DEFAULTS)}}};"
            "fire(bar().querySelector('.sn-savebar-save'), 'click');"
            "out.push({data: sent('account_data').length - before[0],"
            " credit: sent('account_credit').length - before[1]});",
        )

        assert asked == {"data": 1, "credit": 1}

    def test_a_run_test_is_counted_in_the_usage_table_at_once(
        self, run_in_page, script
    ):
        (asked,) = _run(
            run_in_page,
            script,
            "const before = sent('account_data').length;"
            "window.__snAccountTestResult({kind: 'text', text: 'hi'});"
            "out.push(sent('account_data').length - before);",
        )

        assert asked == 1
