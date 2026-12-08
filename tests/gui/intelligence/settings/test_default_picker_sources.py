"""The Text, Image, Sound and Speech recognition defaults, drawn by the shared model picker.

Provider (the learner's own endpoints, then the cloud providers, each wearing its own name and
quiet hint, ADR-073) and Model — and, for Sound, Voice (Provider → Model → Voice); no Source
select and no reload button.
What is saved is still the plain provider id and model the hub reads (ADR-010). The shipped
page script runs whole on the shared fake DOM, with the elements the save-bar test lays out.
"""

from __future__ import annotations

import pytest

from omnia.gui.intelligence.settings.catalog_inputs import CatalogInputs
from omnia.gui.intelligence.settings.document import build_ai_settings_html
from tests.gui.intelligence.settings.test_default_save_bar import _PAGE


def _tag(label: str, hint: str = "", endpoint: bool = False) -> dict:
    return {"label": label, "hint": hint, "endpoint": endpoint}


_DEFAULTS = {
    "text": {"provider": "gemini", "model": "my-tuned-model"},
    "image": {"provider": "gemini", "model": ""},
    "sound": {"provider": "edge_tts", "model": "", "voice": "en-US-AriaNeural"},
    "stt": {"provider": "openai", "model": "whisper-1"},
}


def _catalog() -> dict:
    return {
        "llm_providers": ["gemini", "openai", "custom:infer"],
        "image_providers": ["gemini"],
        "tts_providers": ["edge_tts", "google_translate", "custom:infer"],
        "text_models": {"gemini": ["gemini-2.5-flash"], "openai": ["gpt-4o-mini"]},
        "image_models": {},
        "voices": {
            "edge_tts": [{"voice": "en-US-AriaNeural", "label": "Aria (en-US)"}],
        },
        "stt": {
            "providers": ["groq", "openai", "custom:infer"],
            "offered": {"groq": ["whisper-large-v3-turbo"], "openai": ["whisper-1"]},
        },
        # No "stt_endpoint_models" entry for "custom:infer" here: these tests pick it fresh,
        # with nothing of its own known yet (the card's own model merging in beside the
        # endpoint's answer is covered in test_refresh_after_save.py / test_account_controller.py).
        "provider_labels": {
            "llm": {
                "gemini": _tag("Gemini (AI Studio)"),
                "openai": _tag("OpenAI"),
                "custom:infer": _tag("infer", "omnia-infer · this computer", True),
            },
            "tts": {
                "edge_tts": _tag("Edge TTS"),
                "google_translate": _tag("Google Translate"),
                "custom:infer": _tag("infer", "omnia-infer · this computer", True),
            },
            "stt": {
                "groq": _tag("Groq"),
                "openai": _tag("OpenAI"),
                "custom:infer": _tag("infer", "omnia-infer · this computer", True),
            },
        },
        "model_source_labels": {
            "provider": "Provider",
            "model": "Model",
            "model_default": "(default)",
            "loading": "Loading models…",
            "retry": "Retry",
            "mode": "Mode",
            "mode_unsupported": "{mode} — not supported: {reason}",
            "voice": "Voice",
            "voice_default": "(model’s own voice)",
            "loading_voices": "Loading voices…",
        },
    }


def _page_script(catalog: dict, defaults: dict, auto_voices: dict | None = None) -> str:
    account = {
        "models": {"text": [], "image": [], "sound": []},
        "defaults": defaults,
        "auto_voices": auto_voices or {},
    }
    page = build_ai_settings_html(
        dark=False, catalog=catalog, tab="text", account=account
    )
    scripts = page.split("<script>")[1:]
    return "\n".join(chunk.split("</script>", 1)[0] for chunk in scripts)


@pytest.fixture(scope="module")
def script() -> str:
    return _page_script(_catalog(), _DEFAULTS)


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


class TestTheProvidersWearTheirHint:
    def test_each_tab_has_its_selects_and_no_reload_button(self, run_in_page, script):
        (counts,) = _run(
            run_in_page,
            script,
            "out.push(['text', 'image', 'sound', 'stt'].map(function (kind) {"
            " tab(kind); return [box().querySelectorAll('select').length,"
            " box().querySelectorAll('.omnia-ms-caption').map(function (c) {"
            "   return c.textContent; }),"
            " box().querySelectorAll('button').filter(function (b) {"
            "   return b.textContent.indexOf('↻') >= 0; }).length]; }));",
        )
        assert counts == [
            [2, ["Provider", "Model"], 0],
            [2, ["Provider", "Model"], 0],
            [3, ["Provider", "Model", "Voice"], 0],
            [2, ["Provider", "Model"], 0],
        ]

    def test_sound_starts_on_its_saved_voice(self, run_in_page, script):
        (shown,) = _run(run_in_page, script, "tab('sound'); out.push(picked());")
        assert shown == ["Edge TTS", "(default)", "Aria (en-US)"]

    def test_this_computers_endpoint_comes_before_the_cloud_providers(
        self, run_in_page, script
    ):
        (offered_,) = _run(run_in_page, script, "tab('sound'); out.push(offered(0));")
        assert offered_ == [
            "infer · omnia-infer · this computer",
            "Edge TTS",
            "Google Translate",
        ]

    def test_an_endpoint_comes_before_the_cloud_providers_on_text_too(
        self, run_in_page, script
    ):
        (offered_,) = _run(run_in_page, script, "out.push(offered(0));")
        assert offered_ == [
            "infer · omnia-infer · this computer",
            "Gemini (AI Studio)",
            "OpenAI",
        ]

    def test_a_voice_less_engine_offers_its_one_model_and_its_own_voice(
        self, run_in_page, script
    ):
        (state,) = _run(
            run_in_page,
            script,
            "tab('sound'); window.__snVoicesRefreshed({voices: {}});"
            "selects()[0].value = 'google_translate'; fire(selects()[0], 'change');"
            "out.push({selects: box().querySelectorAll('select').length,"
            " inputs: box().querySelectorAll('input').length,"
            " models: offered(1), voices: offered(2)});",
        )
        assert state == {
            "selects": 3,
            "inputs": 0,
            "models": ["(default)"],
            "voices": ["(model’s own voice)"],
        }

    def test_speech_recognition_starts_on_its_saved_cloud_choice(
        self, run_in_page, script
    ):
        (shown,) = _run(run_in_page, script, "tab('stt'); out.push(picked());")
        assert shown == ["OpenAI", "whisper-1"]


class TestSpeechRecognitionOffersTheUsersEndpoints:
    def test_an_endpoint_is_listed_first(self, run_in_page, script):
        (offered_,) = _run(run_in_page, script, "tab('stt'); out.push(offered(0));")
        assert offered_ == [
            "infer · omnia-infer · this computer",
            "Groq",
            "OpenAI",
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
            " label: 'whisper-large-v3 · GPU · 3.1 GB'}], error: '', hint: ''});"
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
    """Provider | Model | Mode (ADR-067): an omnia-infer's mode is saved with its model, and
    nothing more is asked of the endpoint: every request names its mode itself."""

    _MODAL = (
        "{models: [{value: 'whisper-small.en', label: 'whisper-small.en · CPU · 480 MB',"
        " mode: 'cpu', loaded: true}, {value: 'whisper-large-v3',"
        " label: 'whisper-large-v3 · GPU · 3.1 GB · recommended', mode: 'gpu'}], error: '',"
        " hint: '', modes: [{id: 'cpu', label: 'CPU', supported: true, reason: ''},"
        " {id: 'gpu', label: 'GPU', supported: true, reason: ''}]}"
    )

    def test_the_mode_is_a_third_column_and_saved_with_the_model(
        self, run_in_page, script
    ):
        captions, envelopes, asked = _run(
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
            "out.push(sent('endpoint_models').length);",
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
        assert asked == 1  # its list; the save asks the endpoint nothing


class TestTheSoundDefaultHasThreeLevels:
    def test_an_endpoints_model_and_voice_are_saved_together(self, run_in_page, script):
        (envelopes,) = _run(
            run_in_page,
            script,
            "tab('sound');"
            "selects()[0].value = 'custom:infer'; fire(selects()[0], 'change');"
            "const models = sent('endpoint_models')[0].data;"
            "omniaModelSourceLoaded(models.token, {models: [{value: 'kokoro-82m',"
            " label: 'kokoro-82m', mode: 'cpu'}], error: '', hint: '',"
            " modes: [{id: 'cpu', label: 'CPU', supported: true, reason: ''}]});"
            "const voices = sent('endpoint_models')[1].data;"
            "omniaModelSourceLoaded(voices.token, {models: [{value: 'af_heart',"
            " label: 'Heart'}], error: '', hint: ''});"
            "selects()[3].value = 'af_heart'; fire(selects()[3], 'change');"
            "reply = {defaults: {}};"
            "fire(bar().querySelector('.sn-savebar-save'), 'click');"
            "out.push([voices.voices_of, sent('set_default_model').map(function (e) {"
            " return e.data; })]);",
        )
        assert envelopes == [
            "kokoro-82m",
            [
                {
                    "kind": "sound",
                    "provider": "custom:infer",
                    "model": "kokoro-82m",
                    "mode": "cpu",
                    "voice": "af_heart",
                }
            ],
        ]


class TestWhatIsSavedIsUnchanged:
    def test_a_saved_model_the_list_does_not_offer_is_shown_plainly(
        self, run_in_page, script
    ):
        (shown,) = _run(run_in_page, script, "out.push(picked());")
        assert shown == ["Gemini (AI Studio)", "my-tuned-model"]

    def test_looking_at_every_tab_drafts_nothing(self, run_in_page, script):
        (state,) = _run(
            run_in_page,
            script,
            "['image', 'sound', 'stt', 'text'].forEach(tab);"
            "out.push({unsaved: window.omniaUnsaved(), bar: !!bar()});",
        )
        assert state == {"unsaved": False, "bar": False}

    def test_an_endpoint_is_saved_by_its_id_never_its_label(self, run_in_page, script):
        (envelopes,) = _run(
            run_in_page,
            script,
            "selects()[0].value = 'custom:infer'; fire(selects()[0], 'change');"
            "reply = {defaults: {}};"
            "fire(bar().querySelector('.sn-savebar-save'), 'click');"
            "out.push(sent('set_default_model').map(function (e) { return e.data; }));",
        )
        assert envelopes == [{"kind": "text", "provider": "custom:infer", "model": ""}]

    def test_a_voiceless_provider_is_saved_with_a_blank_model(
        self, run_in_page, script
    ):
        (envelopes,) = _run(
            run_in_page,
            script,
            "tab('sound');"
            "selects()[0].value = 'google_translate'; fire(selects()[0], 'change');"
            "reply = {defaults: {}};"
            "fire(bar().querySelector('.sn-savebar-save'), 'click');"
            "out.push(sent('set_default_model').map(function (e) { return e.data; }));",
        )
        assert envelopes == [
            {"kind": "sound", "provider": "google_translate", "model": ""}
        ]


class TestTheCatalogTagsEveryProvider:
    def test_an_omnia_infer_endpoint_is_tagged_this_computer(self):
        tags = CatalogInputs(["custom:infer"], {}, {}).catalog()["provider_labels"]
        # TTS endpoints are not folded into the shipped TTS registry's own tag payload (the
        # account picker reads `tts_providers`, a fixed registry list); llm/stt append them.
        assert tags["llm"]["custom:infer"]["endpoint"] is True
        assert tags["stt"]["custom:infer"]["endpoint"] is True
        assert tags["llm"]["gemini"] == {
            "label": "Gemini (AI Studio)",
            "hint": "",
            "endpoint": False,
        }

    def test_speech_recognition_lists_the_users_endpoints(self):
        stt = CatalogInputs(["custom:infer"], {}, {}).catalog()["stt"]
        assert "custom:infer" in stt["providers"]

    def test_the_control_gets_its_words_in_the_interface_language(self):
        labels = CatalogInputs([], {}, {}).catalog()["model_source_labels"]
        assert labels["loading"] == "Loading models…"
        assert "kept" not in labels and "retry" not in labels
        assert labels["provider"] == "Provider"


class TestTheSoundTabsVoiceList:
    """The full voice list is fetched when the Sound tab is shown: no button asks for it."""

    def test_it_is_fetched_once_and_said_loading_in_the_voice_list(
        self, run_in_page, script
    ):
        (state,) = _run(
            run_in_page,
            script,
            "tab('sound'); const loading = offered(2);"
            "tab('text'); tab('sound');"
            "out.push({asked: sent('refresh_voices').length, loading: loading});",
        )
        assert state == {
            "asked": 1,
            "loading": ["(model’s own voice)", "Aria (en-US)", "Loading voices…"],
        }

    def test_a_failure_is_said_in_the_list_and_opening_it_asks_again(
        self, run_in_page, script
    ):
        (state,) = _run(
            run_in_page,
            script,
            "tab('sound');"
            "window.__snVoicesRefreshed({error: 'Could not load the full voice list'});"
            "const failed = offered(2);"
            "fire(selects()[2], 'mousedown');"
            "const again = offered(2);"
            "window.__snVoicesRefreshed({voices: {edge_tts: [{voice: 'en-US-AriaNeural',"
            " label: 'Aria (en-US)'}, {voice: 'en-US-JennyNeural', label: 'Jenny (en-US)'}]}});"
            "out.push({failed: failed, again: again, asked: sent('refresh_voices').length,"
            " done: offered(2), unsaved: window.omniaUnsaved()});",
        )
        assert state == {
            "failed": [
                "(model’s own voice)",
                "Aria (en-US)",
                "Could not load the full voice list",
            ],
            "again": ["(model’s own voice)", "Aria (en-US)", "Loading voices…"],
            "asked": 2,
            "done": ["(model’s own voice)", "Aria (en-US)", "Jenny (en-US)"],
            "unsaved": False,
        }


def _with_model_naming_voices(sound: dict) -> str:
    """The page with a cloud TTS whose voices name a model (OpenAI's), Sound on ``sound``."""
    catalog = _catalog()
    catalog["tts_providers"] = [*catalog["tts_providers"], "openai"]
    catalog["voices"]["openai"] = [
        {"voice": "alloy", "label": "Alloy", "model": "gpt-4o-mini-tts"}
    ]
    catalog["provider_labels"]["tts"]["openai"] = _tag("OpenAI")
    return _page_script(catalog, {**_DEFAULTS, "sound": sound})


class TestTheSoundDefaultOfAProviderWhoseVoicesNameAModel:
    def test_a_stored_blank_model_reads_as_its_own_default(self, run_in_page):
        page = _with_model_naming_voices(
            {"provider": "openai", "model": "", "voice": ""}
        )

        (state,) = _run(
            run_in_page,
            page,
            "tab('sound'); out.push({models: offered(1), shown: picked()[1]});",
        )

        # What is shown is what is saved: the provider's own model, not the first named one.
        assert state == {
            "models": ["(default)", "gpt-4o-mini-tts"],
            "shown": "(default)",
        }

    def test_a_stored_model_is_offered_without_a_default(self, run_in_page):
        page = _with_model_naming_voices(
            {"provider": "openai", "model": "gpt-4o-mini-tts", "voice": "alloy"}
        )

        (state,) = _run(
            run_in_page,
            page,
            "tab('sound'); out.push({models: offered(1), shown: picked()[1]});",
        )

        assert state == {"models": ["gpt-4o-mini-tts"], "shown": "gpt-4o-mini-tts"}


class TestAutoDetectIsADefaultVoice:
    """Omnia's default Sound voice may be Auto-detect: a voice under the model, never a
    provider."""

    _AUTO_VOICES = {
        "vi": "edge_tts:vi-VN-HoaiMyNeural",
        "en": "edge_tts:en-US-AriaNeural",
        "ja": ":no-provider",
    }

    @classmethod
    def _script(cls, sound: dict, auto_voices: dict | None = None) -> str:
        catalog = _catalog()
        catalog["auto_voice"] = {
            "value": "auto_voices",
            "label": "Auto-detect (per language)",
        }
        catalog["model_source_labels"] = {
            **catalog["model_source_labels"],
            "voice_auto": "Auto-detect (per language)",
            "voice_auto_langs": "Auto-detect ({langs})",
        }
        defaults = {**_DEFAULTS, "sound": sound}
        return _page_script(
            catalog,
            defaults,
            cls._AUTO_VOICES if auto_voices is None else auto_voices,
        )

    def test_it_is_offered_as_a_voice_never_as_a_provider(self, run_in_page):
        script = self._script(_DEFAULTS["sound"])
        (state,) = _run(
            run_in_page,
            script,
            "tab('sound'); window.__snVoicesRefreshed({voices: {}});"
            "out.push({providers: offered(0), voices: offered(2)});",
        )
        assert "Auto-detect" not in " ".join(state["providers"])
        assert state["voices"] == [
            "(model’s own voice)",
            "Auto-detect (en, vi)",
            "Aria (en-US)",
        ]

    def test_with_no_language_mapped_it_is_not_offered(self, run_in_page):
        script = self._script(_DEFAULTS["sound"], auto_voices={})
        (voices,) = _run(
            run_in_page,
            script,
            "tab('sound'); window.__snVoicesRefreshed({voices: {}});"
            "out.push(offered(2));",
        )
        assert voices == ["(model’s own voice)", "Aria (en-US)"]

    def test_a_saved_auto_detect_voice_is_shown_and_picking_it_saves_it(
        self, run_in_page
    ):
        saved = self._script(
            {"provider": "edge_tts", "model": "", "voice": "auto_voices"}
        )
        (shown,) = _run(run_in_page, saved, "tab('sound'); out.push(picked());")
        assert shown == ["Edge TTS", "(default)", "Auto-detect (en, vi)"]

        script = self._script(_DEFAULTS["sound"])
        (sent_,) = _run(
            run_in_page,
            script,
            "tab('sound'); const sel = box().querySelectorAll('select')[2];"
            "sel.value = 'auto_voices'; fire(sel, 'change');"
            "fire(box().querySelector('.sn-savebar-save'), 'click');"
            "out.push(sent('set_default_model').map(function (e) { return e.data; }));",
        )
        assert sent_ == [
            {
                "kind": "sound",
                "provider": "edge_tts",
                "model": "",
                "voice": "auto_voices",
            }
        ]
