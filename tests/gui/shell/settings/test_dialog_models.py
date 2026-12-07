"""A feature's own model choices in its pane of the settings window (ADR-034).

The form of a feature that does AI work carries one model row per declared need, among its own
rows (no section of its own), and ``save-ai-choice`` stores one choice in ``[ai_presets]``, the
keys the AI settings' Per feature tab wrote before the choice moved here. No Qt: the dialog is built with ``__new__`` over
a stand-in manager and a real config repository, so what is written is read back from the files.
"""

from __future__ import annotations

import types

import pytest

from tests.gui.aqt_stubs import install_gui_stubs

install_gui_stubs()

from omnia.core.components.config import ConfigLoader, ConfigRepository  # noqa: E402
from omnia.gui.shell.settings.dialog import HANDLERS, SettingsDialog  # noqa: E402
from omnia.gui.shell.settings.form.undo import SettingsUndo  # noqa: E402
from omnia.plugins.intelligence.phrase_check import PhraseCheckPlugin  # noqa: E402
from omnia.plugins.reviewing.auto_flip import AutoFlipPlugin  # noqa: E402
from tests.conftest import FakeHost  # noqa: E402


@pytest.fixture
def repo(config_dir) -> ConfigRepository:
    return ConfigRepository(ConfigLoader(config_dir))


@pytest.fixture
def dialog(repo, monkeypatch):
    import aqt

    monkeypatch.setattr(
        aqt, "mw", types.SimpleNamespace(pm=types.SimpleNamespace(profile={}))
    )
    reloaded: list[str] = []
    window = SettingsDialog.__new__(SettingsDialog)
    window._manager = FakeHost(
        lambda: [AutoFlipPlugin(), PhraseCheckPlugin()],
        config=repo,
        reload=reloaded.append,
        provider_view=lambda _id: None,
    )
    window._pane = ""
    window._undo = SettingsUndo()
    window._samples = types.SimpleNamespace(
        sample=lambda _id: None,
        sample_of_pane=lambda _id: None,
        feature=lambda _id: None,
    )
    window._frames = types.SimpleNamespace(has=lambda _id: False)
    window.setWindowTitle = lambda _title: None
    window._sections = lambda: types.SimpleNamespace(categories=lambda: frozenset())
    window.reloaded = reloaded
    return window


class TestTheFeaturesPane:
    def test_a_feature_that_does_ai_work_carries_its_model_row_in_its_form(
        self, dialog
    ):
        payload = dialog._config_ops.panel_payload(dialog._plugin("phrase_check"))

        keys = [field["key"] for field in payload["fields"]]
        (row,) = [f for f in payload["fields"] if f["control"] == "ai_model"]
        assert (row["owner"], row["kind"], row["label"]) == (
            "phrase_check",
            "text",
            "Model",
        )
        # After the language the reasons are written in, as Phrase Check declares.
        assert keys[keys.index("language") + 1] == "ai_presets.text"
        assert "model" not in keys
        assert "aiModels" not in payload

    def test_a_feature_without_ai_work_has_none(self, dialog):
        payload = dialog._config_ops.panel_payload(dialog._plugin("auto_flip"))

        assert "ai_model" not in [field["control"] for field in payload["fields"]]


class TestSavingAChoice:
    def test_the_op_is_routed(self):
        assert HANDLERS["save-ai-choice"] == "_on_save_ai_choice"

    def test_it_is_stored_in_ai_presets_and_nothing_is_reloaded(self, dialog, repo):
        answer = dialog._on_save_ai_choice(
            {"id": "phrase_check", "kind": "text", "provider": "gemini", "model": "x"}
        )

        assert "error" not in answer
        assert repo.raw_section("ai_presets") == {
            "phrase_check": {"text": {"provider": "gemini", "model": "x"}}
        }
        assert answer["models"]["needs"][0]["value"] == {
            "provider": "gemini",
            "model": "x",
        }
        # A feature reads its choice afresh on every call: nothing to re-apply.
        assert dialog.reloaded == []
        # Its own section is left as it was: the choice is not one of its settings.
        assert repo.raw_section("phrase_check").get("model", "") == ""

    def test_a_feature_without_ai_work_is_refused(self, dialog, repo):
        answer = dialog._on_save_ai_choice(
            {"id": "auto_flip", "kind": "text", "provider": "gemini", "model": "x"}
        )

        assert answer["error"]
        assert repo.raw_section("ai_presets") == {}
