"""What the Smart Notes window shows at its top: the models its fields reach (``models_in_use``)."""

from __future__ import annotations

import pytest

from tests.gui.aqt_stubs import install_gui_stubs

install_gui_stubs()

import omnia.plugins  # noqa: E402,F401  (registers Smart Notes, whose AI needs are read)
from omnia.core.intelligence.providers.presets import AIChoice  # noqa: E402
from omnia.gui.intelligence.smart_notes.context import SmartNotesContext  # noqa: E402


@pytest.fixture
def context(config_repo) -> SmartNotesContext:
    config_repo.set_active_llm("gemini", text_model="gemini-2.5-flash")
    return SmartNotesContext(
        eval_js=lambda _js: None,
        parent_widget=lambda: None,
        repo=config_repo,
        store=None,
        native_manager=None,
        voice_cache=None,
    )


class TestTheModelsInUse:
    def test_with_no_choice_of_its_own_each_kind_is_omnias_default(self, context):
        in_use = context.models_in_use()

        assert in_use["text"] == {
            "provider": "gemini",
            "model": "gemini-2.5-flash",
            "mode": "",
            "own": False,
        }
        assert set(in_use) == {"text", "image", "sound"}
        assert in_use["image"]["own"] is False

    def test_speech_is_the_auto_detect_voices_not_the_default_voice(
        self, context, config_repo
    ):
        # An inherited voice is the one the note's language maps to; [tts].provider is not read.
        config_repo.set_auto_voice("vi", "piper:vi_VN-vais1000-medium")
        config_repo.set_auto_voice("en", "edge_tts:en-GB-RyanNeural")
        config_repo.set_auto_voice("ja", "google_translate:")

        assert context.models_in_use()["sound"] == {
            "voices": [
                {"lang": "en", "provider": "edge_tts", "voice": "en-GB-RyanNeural"},
                {"lang": "ja", "provider": "google_translate", "voice": ""},
                {"lang": "vi", "provider": "piper", "voice": "vi_VN-vais1000-medium"},
            ],
            "own": False,
        }

    def test_with_no_auto_detect_voice_speech_names_none(self, context):
        assert context.models_in_use()["sound"] == {"voices": [], "own": False}

    def test_a_mapping_with_no_provider_is_left_out(self):
        assert SmartNotesContext.auto_voices({"en": ":voice", "vi": ""}) == []

    def test_its_own_choice_under_per_feature_wins_and_says_so(
        self, context, config_repo
    ):
        config_repo.set_ai_choice(
            "smart_notes", "text", AIChoice("openai", "gpt-4o-mini")
        )

        assert context.models_in_use()["text"] == {
            "provider": "openai",
            "model": "gpt-4o-mini",
            "mode": "",
            "own": True,
        }

    def test_a_choice_naming_no_model_names_the_one_its_provider_runs(
        self, context, config_repo
    ):
        # Never "its default model": an endpoint's card row says which, and where it runs.
        config_repo.add_custom_provider("llm", "home-server")
        config_repo.set_provider_fields(
            "llm",
            "custom:home-server",
            [("text_model", "text", "qwen3-4b"), ("text_mode", "text", "gpu")],
        )
        config_repo.set_ai_choice("smart_notes", "text", AIChoice("custom:home-server", ""))

        assert context.models_in_use()["text"] == {
            "provider": "custom:home-server",
            "model": "qwen3-4b",
            "mode": "gpu",
            "own": True,
        }

    def test_the_catalog_the_page_bakes_carries_them(self, context, monkeypatch):
        from omnia.gui.intelligence.settings.catalog_inputs import CatalogInputs

        monkeypatch.setattr(
            CatalogInputs,
            "read",
            classmethod(
                lambda cls, ctx: type("I", (), {"catalog": lambda self, v: {}})()
            ),
        )
        monkeypatch.setattr(context, "cached_fetched_voices", lambda: None)

        assert context.catalog()["in_use"] == context.models_in_use()


class TestItsModelSection:
    def test_the_catalog_carries_it_with_its_text_and_image_need(self, context):
        models = context.model_section().payload(context.repo)

        assert models["owner"] == "smart_notes"
        assert [need["kind"] for need in models["needs"]] == ["text", "image"]

    def test_a_choice_saved_from_the_page_is_what_the_chips_then_show(self, context):
        from omnia.gui.intelligence.smart_notes.controllers import (
            AiSettingsLinkController,
        )

        answer = AiSettingsLinkController(context).on_save_ai_choice(
            {"kind": "text", "provider": "openrouter", "model": "gpt-x"}
        )

        assert "error" not in answer
        assert context.repo.stored_ai_preset("smart_notes").choice("text") == AIChoice(
            "openrouter", "gpt-x"
        )
        assert answer["in_use"]["text"] == {
            "provider": "openrouter",
            "model": "gpt-x",
            "mode": "",
            "own": True,
        }
        assert answer["models"]["needs"][0]["value"]["provider"] == "openrouter"
