"""The AI settings Per feature controller, over a real config repository (ADR-034)."""

from __future__ import annotations

import sys
import types
from pathlib import Path

import pytest

# ``aqt_stubs`` lives in tests/gui; a module one folder down does not get that folder on
# sys.path from pytest, so it is added here rather than relying on collection order.
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from aqt_stubs import install_gui_stubs

install_gui_stubs()

import omnia.plugins  # noqa: E402, F401  (registration side effect)
from omnia.core.ai_presets import AIChoice  # noqa: E402
from omnia.core.registry import FEATURE_REGISTRY  # noqa: E402
from omnia.gui.ai_settings.controllers.presets import (  # noqa: E402
    FeaturePresetController,
)


@pytest.fixture
def controller(config_dir):
    from omnia.core.config.loader import ConfigLoader
    from omnia.core.config.repository import ConfigRepository

    ctx = types.SimpleNamespace(
        repo=ConfigRepository(ConfigLoader(config_dir)),
        parent_widget=lambda: "the-window",
    )
    return FeaturePresetController(ctx)


def _card(res: dict, plugin_id: str) -> dict:
    return next(card for card in res["features"] if card["id"] == plugin_id)


class TestTheCards:
    def test_every_ai_feature_and_the_speech_choices(self, controller):
        res = controller.on_presets_data({})

        assert {card["id"] for card in res["features"]} == {
            "smart_notes",
            "phrase_check",
            "voice_answer",
        }
        assert "faster_whisper" in res["stt"]["providers"]

    def test_an_older_setting_shows_as_the_starting_choice(self, controller):
        controller._ctx.repo.update_section("phrase_check", {"model": "gpt-4o"})

        need = _card(controller.on_presets_data({}), "phrase_check")["needs"][0]

        assert need["model"] == "gpt-4o"

    def test_details_is_offered_only_for_a_guide_that_ships(
        self, controller, monkeypatch
    ):
        monkeypatch.setattr(FEATURE_REGISTRY["voice_answer"], "guide", "voice-answer")
        monkeypatch.setattr(FEATURE_REGISTRY["phrase_check"], "guide", "no-such-guide")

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
    def test_it_opens_once_and_a_second_click_raises_it(self, controller, monkeypatch):
        import omnia.gui.guides.dialog as guide_dialog

        opened: list = []

        class _Window:
            raised = 0

            def __init__(self) -> None:
                self.finished = types.SimpleNamespace(connect=lambda fn: None)

            def raise_(self) -> None:
                _Window.raised += 1

            def activateWindow(self) -> None:
                pass

        def fake_open(plugin, repo, parent=None, catalog=None, on_language=None):
            opened.append((plugin.id, parent))
            return _Window()

        monkeypatch.setattr(guide_dialog, "open_plugin_guide", fake_open)

        controller.on_open_feature_guide({"id": "voice_answer"})
        controller.on_open_feature_guide({"id": "voice_answer"})

        assert opened == [("voice_answer", "the-window")]
        assert _Window.raised == 1

    def test_an_unknown_feature_opens_nothing(self, controller, monkeypatch):
        import omnia.gui.guides.dialog as guide_dialog

        monkeypatch.setattr(
            guide_dialog,
            "open_plugin_guide",
            lambda *a, **k: pytest.fail("opened a guide for nothing"),
        )

        controller.on_open_feature_guide({"id": "gone"})
