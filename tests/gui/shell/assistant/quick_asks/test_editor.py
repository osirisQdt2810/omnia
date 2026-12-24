"""The Quick asks view's ops: what it draws, what a post stores, and a recorded key."""

from __future__ import annotations

import pytest

from omnia.core.components.config.repository import ConfigRepository
from omnia.core.components.config.storage import TomlConfigLoader
from omnia.core.intelligence.assistant import AssistantSettings
from omnia.gui.shell.assistant.quick_asks import QuickAskEditor

_TYPES = [{"id": "17", "name": "V", "fields": ["Word"], "cards": ["Card 1"]}]


@pytest.fixture
def rig(tmp_path):
    repo = ConfigRepository(TomlConfigLoader(tmp_path))
    pushed: list = []
    captured = {"value": "F9", "display": "F9", "takenBy": []}
    editor = QuickAskEditor(
        repo,
        lambda method, payload: pushed.append((method, payload)),
        note_types=lambda: _TYPES,
        capture=lambda _current, _label, then: then(captured),
    )
    return repo, editor, pushed


class TestTheList:
    def test_what_is_saved_is_drawn_again(self, rig):
        _repo, editor, _pushed = rig
        scope = {"note_type_id": "17", "name": "V", "card": ""}

        editor.save(
            {"asks": [{"id": "", "name": "Why", "text": "Why?", "where": [scope]}, 3]}
        )

        payload = editor.payload({})
        assert payload["noteTypes"] == _TYPES and payload["button"] is True
        [row] = payload["asks"]
        assert row["id"].startswith("my-") and row["where"] == [scope]

        editor.save({"asks": []})
        assert len(editor.payload({})["asks"]) == 1
        editor.save({"asks": [], "deleted": [row["id"], 3]})
        assert editor.payload({})["asks"] == []

    def test_a_post_with_no_list_changes_nothing(self, rig):
        assert "error" in rig[1].save({"asks": "x"})

    def test_unreadable_note_types_still_show_the_asks(self, rig):
        repo, _editor, _pushed = rig

        def broken():
            raise RuntimeError("no collection")

        editor = QuickAskEditor(repo, lambda *_: None, note_types=broken)

        assert editor.payload({})["noteTypes"] == []


class TestThePanel:
    def test_its_key_is_saved_at_once_an_asks_by_the_page(self, rig):
        repo, editor, pushed = rig

        editor.record_shortcut({"row": 0, "value": "", "label": "x"})
        assert AssistantSettings(repo).card_shortcut() == "Ctrl+Shift+E"

        editor.record_shortcut({"value": "", "label": "x"})
        assert AssistantSettings(repo).card_shortcut() == "F9"
        assert [payload["row"] for _method, payload in pushed] == [0, None]

    def test_its_button_is_switched(self, rig):
        repo, editor, _pushed = rig

        editor.set_button({"on": False})

        assert AssistantSettings(repo).card_button() is False
