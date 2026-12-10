"""The ``note-type`` op over a real repository: list, open, save, remove and Undo.

The dialog is a subclass that sets the fields Qt would, as in ``test_config_guards``: there is
no display here, and nothing under test touches Qt.
"""

from __future__ import annotations

import types

import pytest

import omnia.plugins  # noqa: F401 — registers plugins so config_model resolves
from omnia.core.components.config.note_types import OVERRIDES_KEY
from omnia.core.registry import get_registered
from omnia.core.system import anki_compat

_ID = "answer_grading"


class _Manager:
    def __init__(self, repo, plugin) -> None:
        self.config = repo
        self._plugin = plugin
        self.reloaded: list[str] = []

    def component(self, component_id: str):
        return self._plugin if self._plugin.id == component_id else None

    def reload(self, plugin_id: str) -> None:
        self.reloaded.append(plugin_id)

    def provider_view(self, _plugin_id: str) -> None:
        return None


@pytest.fixture
def window(config_repo, monkeypatch):
    from tests.gui.aqt_stubs import install_gui_stubs

    install_gui_stubs()
    from omnia.gui.shell.settings.dialog import SettingsDialog
    from omnia.gui.shell.settings.form.undo import SettingsUndo

    monkeypatch.setattr(
        anki_compat, "note_type_id_names", lambda: [(42, "Basic"), (7, "Vocab")]
    )
    manager = _Manager(config_repo, get_registered()[_ID]())

    class _Dialog(SettingsDialog):
        def __init__(self) -> None:  # deliberately NOT SettingsDialog's
            self._manager = manager
            self._undo = SettingsUndo()
            self._frames = types.SimpleNamespace(has=lambda _id: False)
            self.pushed: list[str] = []

        def _push_card_state(self, plugin_id: str) -> None:
            self.pushed.append(plugin_id)

    return _Dialog()


def _send(window, action: str, **data):
    return window._on_note_type({"id": _ID, "action": action, **data})


def _stored(window) -> dict:
    return window._manager.config.raw_section(_ID).get(OVERRIDES_KEY, {})


class TestListAndOpen:
    def test_list_offers_the_collections_note_types(self, window):
        listing = _send(window, "list")
        assert listing["count"] == 0
        assert [item["name"] for item in listing["addable"]] == ["Basic", "Vocab"]

    def test_open_draws_the_default_pages_rows_from_the_features_values(self, window):
        payload = _send(window, "open", noteType="42")
        page = window._config_ops.panel_payload(window._manager.component(_ID))
        assert [f["key"] for f in payload["fields"]] == [
            f["key"] for f in page["fields"]
        ]
        assert [f["key"] for f in payload["fields"] if f["overridable"]] == [
            "threshold",
            "choice_hard_from",
            "choice_slow_seconds",
            "choice_slow_penalty",
        ]
        assert payload["noteType"] == {"id": "42", "name": "Basic"}
        assert payload["stored"] is False and payload["changed"] == []
        assert payload["defaults"]["threshold"] == 0.7

    def test_render_draws_the_working_values(self, window):
        payload = _send(window, "render", noteType="42", values={"threshold": 0.9})
        assert payload["changed"] == ["threshold"]

    def test_no_note_type_is_an_error(self, window):
        assert "error" in _send(window, "open", noteType="")

    def test_an_unknown_feature_is_an_error(self, window):
        assert "error" in window._on_note_type({"id": "nope", "action": "list"})


class TestSave:
    def test_only_differing_keys_are_stored_and_the_feature_reloads(self, window):
        answer = _send(
            window,
            "save",
            noteType="42",
            values={"threshold": 0.9, "pass_ease": "good", "again_threshold": 0.0},
        )

        assert answer == {"count": 1, "stored": True, "saved": "Basic"}
        assert _stored(window) == {
            "42": {"name": "Basic", "values": {"threshold": 0.9}}
        }
        assert window._manager.reloaded == [_ID] and window.pushed == [_ID]

    def test_a_shared_setting_is_never_written(self, window):
        before = window._manager.config.raw_section(_ID).get("show_stats")

        _send(
            window,
            "save",
            noteType="42",
            values={"threshold": 0.9, "show_stats": not before},
        )

        assert window._manager.config.raw_section(_ID).get("show_stats") == before
        assert _stored(window)["42"]["values"] == {"threshold": 0.9}

    def test_it_merges_onto_the_stored_map(self, window):
        window._manager.config.update_section(
            _ID, {OVERRIDES_KEY: {"999": {"name": "Other", "values": {"x": 1}}}}
        )

        _send(window, "save", noteType="42", values={"threshold": 0.9})

        assert set(_stored(window)) == {"999", "42"}

    def test_values_equal_to_the_default_remove_the_entry(self, window):
        _send(window, "save", noteType="42", values={"threshold": 0.9})

        answer = _send(window, "save", noteType="42", values={"threshold": 0.7})

        assert answer["stored"] is False and answer["count"] == 0
        assert _stored(window) == {}

    def test_a_value_the_model_refuses_writes_nothing(self, window):
        answer = _send(window, "save", noteType="42", values={"threshold": 7.0})

        assert answer["error"].startswith("Not saved")
        assert _stored(window) == {} and window._manager.reloaded == []

    def test_undo_restores_the_empty_map_after_the_first_save(self, window):
        _send(window, "save", noteType="42", values={"threshold": 0.9})

        window._on_undo_config({})

        assert _stored(window) == {}


class TestRemove:
    def test_it_drops_the_entry_and_answers_the_listing(self, window):
        _send(window, "save", noteType="42", values={"threshold": 0.9})

        answer = _send(window, "remove", noteType="42")

        assert answer["removed"] == "Basic" and answer["count"] == 0
        assert _stored(window) == {}

    def test_undo_brings_it_back(self, window):
        _send(window, "save", noteType="42", values={"threshold": 0.9})
        _send(window, "remove", noteType="42")

        window._on_undo_config({})

        assert _stored(window)["42"]["values"] == {"threshold": 0.9}
