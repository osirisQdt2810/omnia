"""What the Smart Notes window shows at its top: the models its fields reach (``models_in_use``)."""

from __future__ import annotations

import pytest

from tests.gui.aqt_stubs import install_gui_stubs

install_gui_stubs()

import omnia.plugins  # noqa: E402,F401  (registers Smart Notes, whose AI needs are read)
from omnia.core.intelligence.providers.presets import (  # noqa: E402
    AI_PRESETS_SECTION,
    AUTO_VOICES,
    AIChoice,
)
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

    def test_sound_is_omnias_default_with_the_auto_detect_voice_until_a_choice(
        self, context, config_repo
    ):
        # Before the Sound row, an inherited voice was the one the note's language maps to.
        config_repo.set_auto_voice("vi", "piper:vi_VN-vais1000-medium")
        config_repo.set_auto_voice("en", "edge_tts:en-GB-RyanNeural")
        config_repo.set_auto_voice("ja", "google_translate:")
        config_repo.set_auto_voice("ar", ":no-provider")

        sound = context.models_in_use()["sound"]

        assert sound["provider"] == config_repo.tts_settings().provider
        assert (sound["voice"], sound["auto"], sound["langs"]) == (
            AUTO_VOICES,
            True,
            ["en", "ja", "vi"],
        )
        assert sound["own"] is False

    def test_omnias_default_voice_on_auto_detect_shows_on_the_sound_tile(
        self, context, config_repo
    ):
        config_repo.set_auto_voice("en", "edge_tts:en-GB-RyanNeural")
        config_repo.set_active_tts("edge_tts", voice=AUTO_VOICES)
        config_repo.set_ai_choice("smart_notes", "tts", AIChoice())

        sound = context.models_in_use()["sound"]

        assert (sound["provider"], sound["voice"]) == ("edge_tts", AUTO_VOICES)
        assert (sound["auto"], sound["langs"], sound["own"]) == (True, ["en"], False)

    def test_with_no_auto_detect_voice_sound_is_omnias_default(self, context):
        sound = context.models_in_use()["sound"]

        assert sound["own"] is False and "auto" not in sound
        assert sound["provider"] == context.repo.tts_settings().provider
        assert sound["voice"] == ""

    def test_a_sound_choice_of_its_own_is_one_provider_its_model_and_voice(
        self, context, config_repo
    ):
        config_repo.set_auto_voice("en", "edge_tts:en-GB-RyanNeural")
        config_repo.add_custom_provider("llm", "home-server")
        config_repo.set_ai_choice(
            "smart_notes",
            "tts",
            AIChoice("custom:home-server", "kokoro-82m", "gpu", "af_heart"),
        )

        assert context.models_in_use()["sound"] == {
            "provider": "custom:home-server",
            "model": "kokoro-82m",
            "mode": "gpu",
            "voice": "af_heart",
            "own": True,
        }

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
        config_repo.set_ai_choice(
            "smart_notes", "text", AIChoice("custom:home-server", "")
        )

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
    def test_the_catalog_carries_it_with_its_text_image_and_sound_need(self, context):
        models = context.model_section().payload(context.repo)

        assert models["owner"] == "smart_notes"
        assert [need["kind"] for need in models["needs"]] == ["text", "image", "tts"]
        assert [need["label"] for need in models["needs"]] == ["Text", "Image", "Sound"]

    def test_the_sound_picker_offers_auto_detect_as_a_voice_never_a_provider(
        self, context, config_repo
    ):
        def sound() -> dict:
            needs = context.model_section().payload(context.repo)["needs"]
            return next(need for need in needs if need["kind"] == "tts")

        without = sound()["sources"]
        config_repo.set_auto_voice("vi", "edge_tts:vi-VN-HoaiMyNeural")
        config_repo.set_auto_voice("en", "edge_tts:en-GB-RyanNeural")
        mapped = sound()["sources"]

        for sources in (without, mapped):
            assert AUTO_VOICES not in [p["id"] for p in sources["providers"]]
            assert not [p for p in sources["providers"] if p.get("alone")]
        assert without["auto_voice"]["offered"] is False
        assert mapped["auto_voice"] == {
            "value": AUTO_VOICES,
            "label": "Auto-detect (en, vi)",
            "offered": True,
        }
        # With no Sound choice stored, Omnia's default with the Auto-detect voice, said so.
        assert sound()["value"] == {"provider": "", "model": "", "voice": AUTO_VOICES}
        assert mapped["inherit"]["label"].startswith("Omnia’s default")
        assert mapped["inherit"]["label"].endswith("Auto-detect (en, vi)")

    def test_auto_detect_is_saved_as_the_voice_of_a_provider(self, context):
        from omnia.gui.intelligence.smart_notes.controllers import (
            AiSettingsLinkController,
        )

        context.repo.set_auto_voice("en", "edge_tts:en-GB-RyanNeural")
        link = AiSettingsLinkController(context)

        default = link.on_save_ai_choice({"kind": "tts", "provider": "", "model": ""})
        stored_default = context.repo.stored_ai_preset("smart_notes").choice("tts")
        auto = link.on_save_ai_choice(
            {"kind": "tts", "provider": "edge_tts", "model": "", "voice": AUTO_VOICES}
        )
        stored_auto = context.repo.stored_ai_preset("smart_notes").choice("tts")
        as_provider = link.on_save_ai_choice(
            {"kind": "tts", "provider": AUTO_VOICES, "model": ""}
        )

        assert "error" not in default and "error" not in auto
        assert stored_default == AIChoice()
        assert "auto" not in default["in_use"]["sound"]
        assert stored_auto == AIChoice("edge_tts", voice=AUTO_VOICES)
        assert auto["in_use"]["sound"] == {
            "provider": "edge_tts",
            "model": "",
            "mode": "",
            "voice": AUTO_VOICES,
            "own": True,
            "auto": True,
            "langs": ["en"],
        }
        assert "error" in as_provider

    def test_an_older_auto_detect_provider_is_read_as_a_voice_never_rewritten(
        self, context, config_repo
    ):
        stored = {"smart_notes": {"tts": {"provider": AUTO_VOICES, "model": ""}}}
        config_repo.update_section(AI_PRESETS_SECTION, stored)
        config_repo.set_auto_voice("en", "edge_tts:en-GB-RyanNeural")

        choice = config_repo.ai_preset("smart_notes").choice("tts")
        context.models_in_use()
        context.model_section().payload(context.repo)

        assert choice == AIChoice(voice=AUTO_VOICES)
        assert config_repo.raw_section(AI_PRESETS_SECTION) == stored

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
