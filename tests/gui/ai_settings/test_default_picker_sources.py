"""The Text, Image, Sound and Speech recognition defaults, drawn by the shared two-source control.

Each provider sits under Builtin or Remote and wears its ``builtin::`` / ``remote::`` tag; what is
saved is still the plain provider id and model the hub reads (ADR-010). The shipped page script
runs whole on the shared fake DOM, with the elements the save-bar test lays out.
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
            "source": "Source",
            "builtin": "Builtin",
            "remote": "Remote",
            "model": "Model",
            "model_default": "(default)",
            "kept": "{model} (saved)",
        },
    }
    account = {"models": {"text": [], "image": [], "sound": []}, "defaults": _DEFAULTS}
    page = build_ai_settings_html(
        dark=False, catalog=catalog, tab="text", account=account, presets={}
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
    def test_sound_starts_on_its_saved_builtin_voice(self, run_in_page, script):
        (shown,) = _run(run_in_page, script, "tab('sound'); out.push(picked());")
        assert shown == ["Builtin", "builtin::kokoro", "Heart (en-US)"]

    def test_builtin_engines_come_by_name_and_remote_ones_under_remote(
        self, run_in_page, script
    ):
        builtin, remote = _run(
            run_in_page,
            script,
            "tab('sound'); out.push(offered(1));"
            "source().value = 'remote'; fire(source(), 'change'); out.push(offered(1));",
        )
        assert builtin == ["builtin::kokoro", "builtin::piper", "builtin::viettts"]
        assert remote == ["remote::edge_tts", "remote::google_translate"]

    def test_a_users_endpoint_follows_the_shipped_remote_providers(
        self, run_in_page, script
    ):
        (offered_,) = _run(run_in_page, script, "out.push(offered(1));")
        assert offered_ == ["remote::gemini", "remote::openai", "remote::infer"]

    def test_a_voice_less_engine_says_so_instead_of_an_empty_list(
        self, run_in_page, script
    ):
        (state,) = _run(
            run_in_page,
            script,
            "tab('sound'); source().value = 'remote'; fire(source(), 'change');"
            "selects()[0].value = 'google_translate'; fire(selects()[0], 'change');"
            "out.push({selects: box().querySelectorAll('select').length,"
            " inputs: box().querySelectorAll('input').length,"
            " note: box().querySelector('.omnia-ms-note').textContent});",
        )
        assert state == {
            "selects": 2,
            "inputs": 0,
            "note": "— this provider has no selectable voice —",
        }

    def test_speech_recognition_offers_the_local_sizes_under_builtin(
        self, run_in_page, script
    ):
        (shown,) = _run(run_in_page, script, "tab('stt'); out.push(picked());")
        assert shown == ["Builtin", "builtin::faster_whisper", "small"]


class TestSpeechRecognitionOffersTheUsersEndpoints:
    def test_an_endpoint_is_listed_last_under_remote(self, run_in_page, script):
        (offered_,) = _run(
            run_in_page,
            script,
            "tab('stt'); source().value = 'remote'; fire(source(), 'change');"
            "out.push(offered(1));",
        )
        assert offered_ == ["remote::openai", "remote::infer"]

    def test_it_is_saved_by_its_plain_id_with_the_model_typed(
        self, run_in_page, script
    ):
        (envelopes,) = _run(
            run_in_page,
            script,
            "tab('stt'); source().value = 'remote'; fire(source(), 'change');"
            "selects()[0].value = 'custom:infer'; fire(selects()[0], 'change');"
            "const field = box().querySelector('input');"
            "field.value = 'whisper-large-v3'; fire(field, 'change');"
            "reply = {defaults: {}};"
            "fire(bar().querySelector('.sn-savebar-save'), 'click');"
            "out.push(sent('set_default_model').map(function (e) { return e.data; }));",
        )
        assert envelopes == [
            {"kind": "stt", "provider": "custom:infer", "model": "whisper-large-v3"}
        ]


class TestWhatIsSavedIsUnchanged:
    def test_a_saved_model_the_list_does_not_offer_is_kept(self, run_in_page, script):
        (shown,) = _run(run_in_page, script, "out.push(picked());")
        assert shown == ["Remote", "remote::gemini", "my-tuned-model (saved)"]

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
            "tab('sound'); source().value = 'remote'; fire(source(), 'change');"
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
        assert tags["tts"]["kokoro"] == {"label": "builtin::kokoro", "builtin": True}
        assert tags["tts"]["edge_tts"] == {
            "label": "remote::edge_tts",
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


class TestPerFeatureProvidersWearTheirSource:
    """The Per feature provider select tags each provider too, builtin ones first."""

    @pytest.fixture(scope="class")
    def features_script(self, script) -> str:
        presets = {
            "features": [
                {
                    "id": "voice_answer",
                    "name": "Voice Answer",
                    "usage": "",
                    "needs": [
                        {"kind": "stt", "purpose": "hears", "provider": "", "model": ""}
                    ],
                }
            ]
        }
        import json

        assert "window.__AI_PRESETS = null" in script
        return script.replace(
            "window.__AI_PRESETS = null", f"window.__AI_PRESETS = {json.dumps(presets)}"
        )

    def test_the_options_are_tagged_and_builtin_first(
        self, run_in_page, features_script
    ):
        (shown,) = run_in_page(
            _PAGE,
            features_script,
            "tab('features');"
            "out.push(document.getElementById('sn-features-list')"
            ".querySelector('select').children.map(function (o) {"
            " return o.textContent; }));",
        )

        assert shown[1:] == [
            "builtin::faster_whisper",
            "remote::openai",
            "remote::infer",
        ]
