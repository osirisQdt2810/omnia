"""The Settings Per feature controller, over a real config repository (ADR-034)."""

from __future__ import annotations

import types

import pytest

from tests.gui.aqt_stubs import install_gui_stubs

install_gui_stubs()

import omnia.plugins  # noqa: E402, F401  (registration side effect)
from omnia.core.ai_presets import AIChoice  # noqa: E402
from omnia.core.registry import FEATURE_REGISTRY  # noqa: E402
from omnia.gui.ai_settings.controllers.presets import (  # noqa: E402
    FeaturePresetController,
)


@pytest.fixture
def controller(config_dir):
    from omnia.core.config.repository import ConfigRepository
    from omnia.core.config.storage.loader import ConfigLoader

    ctx = types.SimpleNamespace(
        repo=ConfigRepository(ConfigLoader(config_dir)),
        parent_widget=lambda: "the-window",
    )
    return FeaturePresetController(ctx)


def _card(res: dict, plugin_id: str) -> dict:
    return next(card for card in res["features"] if card["id"] == plugin_id)


class TestTheCards:
    def test_every_ai_feature_and_omnia_consumer_has_a_card(self, controller):
        res = controller.on_presets_data({})

        assert {card["id"] for card in res["features"]} == {
            "assistant",
            "smart_notes",
            "phrase_check",
            "voice_answer",
        }

    def test_the_assistants_choice_is_saved_like_a_features(self, controller):
        res = controller.on_set_preset(
            {"plugin": "assistant", "kind": "text", "provider": "gemini", "model": "x"}
        )

        assert "error" not in res
        assert _card(res, "assistant")["needs"][0]["provider"] == "gemini"
        assert controller._ctx.repo.stored_ai_preset("assistant").choice(
            "text"
        ) == AIChoice("gemini", "x")

    def test_an_older_setting_shows_as_the_starting_choice(self, controller):
        controller._ctx.repo.update_section("phrase_check", {"model": "gpt-4o"})

        need = _card(controller.on_presets_data({}), "phrase_check")["needs"][0]

        assert need["model"] == "gpt-4o"

    def test_details_is_offered_only_for_a_guide_that_ships(
        self, controller, monkeypatch
    ):
        monkeypatch.setattr(FEATURE_REGISTRY["voice_answer"], "guide", "voice-answer")
        monkeypatch.setattr(FEATURE_REGISTRY["phrase_check"], "guide", "no-such-guide")
        monkeypatch.setattr(FEATURE_REGISTRY["smart_notes"], "guide", "")

        res = controller.on_presets_data({})

        assert _card(res, "voice_answer")["guide"] is True
        assert _card(res, "phrase_check")["guide"] is False
        assert _card(res, "smart_notes")["guide"] is False


class TestSavingAChoice:
    def test_it_is_stored_and_the_refreshed_cards_come_back(self, controller):
        res = controller.on_set_preset(
            {
                "plugin": "phrase_check",
                "kind": "text",
                "provider": "gemini",
                "model": "x",
            }
        )

        assert controller._ctx.repo.stored_ai_preset("phrase_check").choice(
            "text"
        ) == AIChoice("gemini", "x")
        assert _card(res, "phrase_check")["needs"][0]["provider"] == "gemini"
        assert "error" not in res

    def test_omnias_default_keeps_no_model(self, controller):
        # A model only means something on the provider it was picked for.
        controller.on_set_preset(
            {"plugin": "phrase_check", "kind": "text", "provider": "", "model": "x"}
        )

        stored = controller._ctx.repo.raw_section("ai_presets")
        assert stored == {"phrase_check": {"text": {"provider": "", "model": ""}}}

    @pytest.mark.parametrize(
        ("kind", "provider"),
        [("text", "no-such-provider"), ("stt", "gemini"), ("text", "faster_whisper")],
    )
    def test_a_provider_the_kind_cannot_use_is_refused(
        self, controller, kind, provider
    ):
        plugin = "voice_answer"

        res = controller.on_set_preset(
            {"plugin": plugin, "kind": kind, "provider": provider, "model": "m"}
        )

        assert provider in res["error"]
        assert controller._ctx.repo.raw_section("ai_presets") == {}

    @pytest.mark.parametrize(
        ("kind", "provider"), [("stt", "openai"), ("text", "openrouter")]
    )
    def test_a_provider_the_kind_can_use_is_stored(self, controller, kind, provider):
        res = controller.on_set_preset(
            {"plugin": "voice_answer", "kind": kind, "provider": provider}
        )

        assert "error" not in res
        stored = controller._ctx.repo.stored_ai_preset("voice_answer").choice(kind)
        assert stored == AIChoice(provider, "")

    def test_an_endpoint_added_on_this_computer_is_a_text_provider(self, controller):
        endpoint = controller._ctx.repo.add_custom_provider("llm", "gpu")

        res = controller.on_set_preset(
            {"plugin": "phrase_check", "kind": "text", "provider": endpoint}
        )

        assert "error" not in res

    def test_a_missing_or_null_provider_is_omnias_default(self, controller):
        res = controller.on_set_preset(
            {"plugin": "phrase_check", "kind": "text", "provider": None, "model": None}
        )

        assert "error" not in res
        assert controller._ctx.repo.raw_section("ai_presets") == {
            "phrase_check": {"text": {"provider": "", "model": ""}}
        }

    def test_a_kind_the_feature_does_not_use_is_refused_with_a_message(
        self, controller
    ):
        res = controller.on_set_preset(
            {"plugin": "phrase_check", "kind": "stt", "provider": "openai"}
        )

        assert res["error"] == "Could not save that choice — see logs."
        assert res["features"], "the cards still come back"
        assert controller._ctx.repo.raw_section("ai_presets") == {}


class TestOpeningAGuide:
    def test_in_the_settings_window_it_shows_the_features_guide_there(
        self, config_dir, monkeypatch
    ):
        import omnia.gui.guides.dialog as guide_dialog
        from omnia.core.config.repository import ConfigRepository
        from omnia.core.config.storage.loader import ConfigLoader

        monkeypatch.setattr(
            guide_dialog,
            "open_plugin_guide",
            lambda *a, **k: pytest.fail("a guide window opened"),
        )
        ctx = types.SimpleNamespace(
            repo=ConfigRepository(ConfigLoader(config_dir)),
            parent_widget=lambda: "the-window",
        )
        shown: list = []

        FeaturePresetController(ctx, show_guide=shown.append).on_open_feature_guide(
            {"id": "voice_answer"}
        )

        assert shown == ["voice_answer"]

    def test_in_a_window_of_its_own_it_opens_a_guide_window(
        self, config_dir, monkeypatch
    ):
        import omnia.gui.guides.dialog as guide_dialog
        from omnia.core.config.repository import ConfigRepository
        from omnia.core.config.storage.loader import ConfigLoader

        opened: list = []

        def fake_open(plugin, parent=None, catalog=None):
            opened.append((plugin, parent))
            return None

        monkeypatch.setattr(guide_dialog, "open_plugin_guide", fake_open)
        ctx = types.SimpleNamespace(
            repo=ConfigRepository(ConfigLoader(config_dir)),
            parent_widget=lambda: "the-window",
        )

        FeaturePresetController(ctx).on_open_feature_guide({"id": "voice_answer"})

        assert opened == [(FEATURE_REGISTRY["voice_answer"], "the-window")]

    def test_the_assistants_details_open_its_guide_in_its_pane(self):
        opened: list = []
        ctx = types.SimpleNamespace(repo=None, parent_widget=lambda: None)

        FeaturePresetController(
            ctx,
            show_guide=lambda _id: pytest.fail("not a feature pane"),
            open_pane=lambda pane, script: opened.append((pane, script)),
        ).on_open_feature_guide({"id": "assistant"})

        assert opened == [
            (
                "omnia:assistant",
                "window.omniaAssistant && window.omniaAssistant.openGuide();",
            )
        ]

    def test_an_unknown_feature_opens_nothing(self, controller, monkeypatch):
        import omnia.gui.guides.dialog as guide_dialog

        monkeypatch.setattr(
            guide_dialog,
            "open_plugin_guide",
            lambda *a, **k: pytest.fail("opened a guide for nothing"),
        )

        controller.on_open_feature_guide({"id": "gone"})
