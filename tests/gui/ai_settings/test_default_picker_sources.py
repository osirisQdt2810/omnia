"""The Text, Image, Sound and Speech recognition defaults, drawn by the shared two-source control.

Exactly two selects: Provider (the builtin engines, then the remote providers, each wearing its
``builtin::`` / ``remote::`` tag) and Model; no Source select and no reload button. What is saved
is still the plain provider id and model the hub reads (ADR-010). The shipped page script runs
whole on the shared fake DOM, with the elements the save-bar test lays out.
"""

from __future__ import annotations

import pytest

from omnia.gui.ai_settings.catalog_inputs import CatalogInputs
from omnia.gui.ai_settings.html import build_ai_settings_html
from tests.gui.ai_settings.test_default_save_bar import _PAGE


def _tag(name: str, builtin: bool) -> dict:
    label = name.split(":", 1)[-1]
    return {
        "label": f"{'builtin' if builtin else 'remote'}::{label}",
        "builtin": builtin,
    }


_DEFAULTS = {
    "text": {"provider": "gemini", "model": "my-tuned-model"},
    "image": {"provider": "gemini", "model": ""},
    "sound": {"provider": "kokoro", "model": "af_heart"},
    "stt": {"provider": "faster_whisper", "model": "small"},
}


@pytest.fixture(scope="module")
def script() -> str:
    catalog = {
        "llm_providers": ["gemini", "openai", "custom:infer"],
        "image_providers": ["gemini"],
        "tts_providers": ["edge_tts", "google_translate", "viettts", "piper", "kokoro"],
        "text_models": {"gemini": ["gemini-2.5-flash"], "openai": ["gpt-4o-mini"]},
        "image_models": {},
        "voices": {
            "kokoro": [{"voice": "af_heart", "label": "Heart (en-US)"}],
            "edge_tts": [{"voice": "en-US-AriaNeural", "label": "Aria (en-US)"}],
        },
        "stt": {
            "providers": ["faster_whisper", "openai", "custom:infer"],
            "local": "faster_whisper",
            "local_models": ["small", "medium"],
        },
        "provider_labels": {
            "llm": {
                "gemini": _tag("gemini", False),
                "openai": _tag("openai", False),
                "custom:infer": _tag("custom:infer", False),
            },
            "tts": {
                "edge_tts": _tag("edge_tts", False),
                "google_translate": _tag("google_translate", False),
                "viettts": _tag("viettts", True),
                "piper": _tag("piper", True),
                "kokoro": _tag("kokoro", True),
            },
            "stt": {
                "faster_whisper": _tag("faster_whisper", True),
                "openai": _tag("openai", False),
                "custom:infer": _tag("custom:infer", False),
            },
        },
        "model_source_labels": {
            "provider": "Provider",
            "builtin": "Builtin",
            "remote": "Remote",
            "model": "Model",
            "model_default": "(default)",
            "kept": "{model} (saved)",
            "loading": "Loading models…",
            "retry": "Retry",
            "mode": "Mode",
            "mode_unsupported": "{mode} — not supported: {reason}",
        },
    }
    account = {"models": {"text": [], "image": [], "sound": []}, "defaults": _DEFAULTS}
    page = build_ai_settings_html(
        dark=False, catalog=catalog, tab="text", account=account
    )
    scripts = page.split("<script>")[1:]
    return "\n".join(chunk.split("</script>", 1)[0] for chunk in scripts)


#: The options of each select in the default picker, and the one selected in each.
_READ = """
function picked() {
  return box().querySelectorAll("select").map(function (sel) {
    return sel.children.filter(function (o) { return o.selected; })
      .map(function (o) { return o.textContent; })[0];
  });
}
function offered(index) {
  return box().querySelectorAll("select")[index].children.map(function (o) {
    return o.textContent;
  });
}
"""


def _run(run_in_page, script: str, *checks: str) -> list:
    return run_in_page(_PAGE, script, _READ, *checks)


class TestTheProvidersWearTheirSource:
    def test_each_tab_has_exactly_two_selects_and_no_reload_button(
        self, run_in_page, script
    ):
        (counts,) = _run(
            run_in_page,
            script,
            "out.push(['text', 'image', 'sound', 'stt'].map(function (kind) {"
            " tab(kind); return [box().querySelectorAll('select').length,"
            " box().querySelectorAll('.omnia-ms-caption').map(function (c) {"
            "   return c.textContent; }),"
            " box().querySelectorAll('button').filter(function (b) {"
            "   return b.textContent.indexOf('\u21bb') >= 0; }).length]; }));",
        )
        assert counts == [
            [2, ["Provider", "Model"], 0],
            [2, ["Provider", "Model"], 0],
            [2, ["Provider", "Voice"], 0],
            [2, ["Provider", "Model"], 0],
        ]

    def test_sound_starts_on_its_saved_builtin_voice(self, run_in_page, script):
        (shown,) = _run(run_in_page, script, "tab('sound'); out.push(picked());")
        assert shown == ["builtin::kokoro", "Heart (en-US)"]

    def test_one_provider_list_builtin_engines_first_then_remote_ones(
        self, run_in_page, script
    ):
        (offered_,) = _run(run_in_page, script, "tab('sound'); out.push(offered(0));")
        assert offered_ == [
            "builtin::kokoro",
            "builtin::piper",
            "builtin::viettts",
            "remote::edge_tts",
            "remote::google_translate",
        ]

    def test_a_users_endpoint_follows_the_shipped_remote_providers(
        self, run_in_page, script
    ):
        (offered_,) = _run(run_in_page, script, "out.push(offered(0));")
        assert offered_ == ["remote::gemini", "remote::openai", "remote::infer"]

    def test_a_voice_less_engine_says_so_instead_of_an_empty_list(
        self, run_in_page, script
    ):
        (state,) = _run(
            run_in_page,
            script,
            "tab('sound');"
            "selects()[0].value = 'google_translate'; fire(selects()[0], 'change');"
            "out.push({selects: box().querySelectorAll('select').length,"
            " inputs: box().querySelectorAll('input').length,"
            " note: box().querySelector('.omnia-ms-note').textContent});",
        )
        assert state == {
            "selects": 1,
            "inputs": 0,
            "note": "— this provider has no selectable voice —",
        }

    def test_speech_recognition_offers_the_local_sizes_under_builtin(
        self, run_in_page, script
    ):
        (shown,) = _run(run_in_page, script, "tab('stt'); out.push(picked());")
        assert shown == ["builtin::faster_whisper", "small"]


class TestSpeechRecognitionOffersTheUsersEndpoints:
    def test_an_endpoint_is_listed_last(self, run_in_page, script):
        (offered_,) = _run(run_in_page, script, "tab('stt'); out.push(offered(0));")
        assert offered_ == [
            "builtin::faster_whisper",
            "remote::openai",
            "remote::infer",
        ]

    def test_it_is_asked_for_its_models_and_saved_by_its_plain_id(
        self, run_in_page, script
    ):
        asked, loading, envelopes = _run(
            run_in_page,
            script,
            "tab('stt');"
            "selects()[0].value = 'custom:infer'; fire(selects()[0], 'change');"
            "const request = sent('endpoint_models')[0].data;"
            "out.push({provider: request.provider, kind: request.kind});"
            "out.push(picked()[1]);"
            "omniaModelSourceLoaded(request.token, {models: [{value: 'whisper-large-v3',"
            " label: 'whisper-large-v3 · GPU · served'}], error: '', hint: ''});"
            "reply = {defaults: {}};"
            "fire(bar().querySelector('.sn-savebar-save'), 'click');"
            "out.push(sent('set_default_model').map(function (e) { return e.data; }));",
        )
        assert asked == {"provider": "custom:infer", "kind": "stt"}
        assert loading == "Loading models…"
        assert envelopes == [
            {"kind": "stt", "provider": "custom:infer", "model": "whisper-large-v3"}
        ]


class TestAnEndpointsModeOnTheDefaultCard:
    """Provider | Model | Mode (ADR-067): an omnia-infer's mode is saved with its model, and the
    endpoint is then asked to serve it there."""

    _MODAL = (
        "{models: [{value: 'whisper-small.en', label: 'whisper-small.en · CPU · served',"
        " mode: 'cpu', served: true}, {value: 'whisper-large-v3',"
        " label: 'whisper-large-v3 · GPU · recommended', mode: 'gpu'}], error: '', hint: '',"
        " modes: [{id: 'cpu', label: 'CPU', supported: true, reason: ''},"
        " {id: 'gpu', label: 'GPU', supported: true, reason: ''}]}"
    )

    def test_the_mode_is_a_third_column_and_saved_with_the_model(
        self, run_in_page, script
    ):
        captions, envelopes, ensure, message = _run(
            run_in_page,
            script,
            "tab('stt');"
            "selects()[0].value = 'custom:infer'; fire(selects()[0], 'change');"
            "const request = sent('endpoint_models')[0].data;"
            f"omniaModelSourceLoaded(request.token, {self._MODAL});"
            "out.push(box().querySelectorAll('.omnia-ms-caption').map(function (c) {"
            " return c.textContent; }));"
            "selects()[2].value = 'gpu'; fire(selects()[2], 'change');"
            "reply = {defaults: {}};"
            "fire(bar().querySelector('.sn-savebar-save'), 'click');"
            "out.push(sent('set_default_model').map(function (e) { return e.data; }));"
            "const ensure = sent('endpoint_models')[1].data;"
            "out.push(ensure.ensure);"
            "omniaModelSourceLoaded(ensure.token, {ensured: 'refused',"
            " message: 'This server runs whisper-large-v3 on CPU; ask its admin or pick CPU.'});"
            "out.push(document.getElementById('sn-acct-msg').textContent);",
        )

        assert captions == ["Provider", "Model", "Mode"]
        assert envelopes == [
            {
                "kind": "stt",
                "provider": "custom:infer",
                "model": "whisper-large-v3",
                "mode": "gpu",
            }
        ]
        assert ensure == {"model": "whisper-large-v3", "mode": "gpu"}
        assert message.startswith("This server runs whisper-large-v3 on CPU")


class TestWhatIsSavedIsUnchanged:
    def test_a_saved_model_the_list_does_not_offer_is_kept(self, run_in_page, script):
        (shown,) = _run(run_in_page, script, "out.push(picked());")
        assert shown == ["remote::gemini", "my-tuned-model (saved)"]

    def test_looking_at_every_tab_drafts_nothing(self, run_in_page, script):
        (state,) = _run(
            run_in_page,
            script,
            "['image', 'sound', 'stt', 'text'].forEach(tab);"
            "out.push({unsaved: window.omniaUnsaved(), bar: !!bar()});",
        )
        assert state == {"unsaved": False, "bar": False}

    def test_an_endpoint_is_saved_by_its_id_never_its_tag(self, run_in_page, script):
        (envelopes,) = _run(
            run_in_page,
            script,
            "selects()[0].value = 'custom:infer'; fire(selects()[0], 'change');"
            "reply = {defaults: {}};"
            "fire(bar().querySelector('.sn-savebar-save'), 'click');"
            "out.push(sent('set_default_model').map(function (e) { return e.data; }));",
        )
        assert envelopes == [{"kind": "text", "provider": "custom:infer", "model": ""}]

    def test_a_builtin_voice_is_saved_as_the_voice_id(self, run_in_page, script):
        (envelopes,) = _run(
            run_in_page,
            script,
            "tab('sound');"
            "selects()[0].value = 'edge_tts'; fire(selects()[0], 'change');"
            "selects()[1].value = 'en-US-AriaNeural'; fire(selects()[1], 'change');"
            "reply = {defaults: {}};"
            "fire(bar().querySelector('.sn-savebar-save'), 'click');"
            "out.push(sent('set_default_model').map(function (e) { return e.data; }));",
        )
        assert envelopes == [
            {"kind": "sound", "provider": "edge_tts", "model": "en-US-AriaNeural"}
        ]


class TestTheCatalogTagsEveryProvider:
    def test_engines_omnia_runs_are_builtin_and_the_rest_remote(self):
        tags = CatalogInputs(["custom:infer"], {}, {}).catalog()["provider_labels"]
        assert tags["tts"]["kokoro"] == {"label": "builtin::Kokoro", "builtin": True}
        assert tags["tts"]["edge_tts"] == {
            "label": "remote::Edge TTS",
            "builtin": False,
        }
        assert tags["stt"]["faster_whisper"]["builtin"] is True
        assert tags["llm"]["custom:infer"] == {
            "label": "remote::infer",
            "builtin": False,
        }
        assert tags["stt"]["custom:infer"] == {
            "label": "remote::infer",
            "builtin": False,
        }

    def test_speech_recognition_lists_the_users_endpoints_after_the_engines(self):
        stt = CatalogInputs(["custom:infer"], {}, {}).catalog()["stt"]
        assert stt["providers"][-1] == "custom:infer"
        assert "faster_whisper" in stt["providers"]

    def test_the_control_gets_its_words_in_the_interface_language(self):
        labels = CatalogInputs([], {}, {}).catalog()["model_source_labels"]
        assert labels["kept"] == "{model} (saved)"
        assert labels["builtin"].startswith("Builtin")


class TestTheSoundTabsVoiceList:
    """The full voice list is fetched when the Sound tab is shown: no button asks for it."""

    def test_it_is_fetched_once_and_said_loading_in_the_voice_list(
        self, run_in_page, script
    ):
        (state,) = _run(
            run_in_page,
            script,
            "tab('sound'); const loading = offered(1);"
            "tab('text'); tab('sound');"
            "out.push({asked: sent('refresh_voices').length, loading: loading});",
        )
        assert state == {
            "asked": 1,
            "loading": ["Heart (en-US)", "Loading voices…"],
        }

    def test_a_failure_is_said_in_the_list_and_retry_asks_again(
        self, run_in_page, script
    ):
        (state,) = _run(
            run_in_page,
            script,
            "tab('sound');"
            "window.__snVoicesRefreshed({error: 'Could not load the full voice list'});"
            "const failed = offered(1);"
            "selects()[1].value = ':retry'; fire(selects()[1], 'change');"
            "const again = offered(1);"
            "window.__snVoicesRefreshed({voices: {kokoro: [{voice: 'af_heart',"
            " label: 'Heart (en-US)'}, {voice: 'af_bella', label: 'Bella (en-US)'}]}});"
            "out.push({failed: failed, again: again, asked: sent('refresh_voices').length,"
            " done: offered(1), unsaved: window.omniaUnsaved()});",
        )
        assert state == {
            "failed": [
                "Heart (en-US)",
                "Could not load the full voice list",
                "Retry",
            ],
            "again": ["Heart (en-US)", "Loading voices…"],
            "asked": 2,
            "done": ["Heart (en-US)", "Bella (en-US)"],
            "unsaved": False,
        }
