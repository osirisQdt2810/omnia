"""What the Smart Notes window shows at its top: the models its fields reach (``models_in_use``)."""

from __future__ import annotations

import pytest

from tests.gui.aqt_stubs import install_gui_stubs

install_gui_stubs()

import omnia.plugins  # noqa: E402,F401  (registers Smart Notes, whose AI needs are read)
from omnia.core.ai_presets import AIChoice  # noqa: E402
from omnia.gui.smart_notes.dialogs.context import SmartNotesContext  # noqa: E402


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
            "own": False,
        }
        assert set(in_use) == {"text", "image", "sound"}
        assert in_use["image"]["own"] is False and in_use["sound"]["own"] is False

    def test_its_own_choice_under_per_feature_wins_and_says_so(
        self, context, config_repo
    ):
        config_repo.set_ai_choice(
            "smart_notes", "text", AIChoice("openai", "gpt-4o-mini")
        )

        assert context.models_in_use()["text"] == {
            "provider": "openai",
            "model": "gpt-4o-mini",
            "own": True,
        }

    def test_the_catalog_the_page_bakes_carries_them(self, context, monkeypatch):
        from omnia.gui.ai_settings.catalog_inputs import CatalogInputs

        monkeypatch.setattr(
            CatalogInputs,
            "read",
            classmethod(
                lambda cls, ctx: type("I", (), {"catalog": lambda self, v: {}})()
            ),
        )
        monkeypatch.setattr(context, "cached_fetched_voices", lambda: None)

        assert context.catalog()["in_use"] == context.models_in_use()
