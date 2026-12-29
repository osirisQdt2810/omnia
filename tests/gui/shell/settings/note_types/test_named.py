"""The List button's actions over a real repository, through the ``note-type`` op."""

from __future__ import annotations

from tests.gui.shell.settings.note_types.test_ops import (  # noqa: F401 - the fixture
    _send,
    _stored,
    window,
)


def _names(answer) -> list:
    return [(item["name"], item["inUse"]) for item in answer["items"]]


class TestNamedSettings:
    def _saved(self, window) -> None:  # noqa: F811
        opened = _send(window, "open", noteType="42")
        values = {
            row["key"]: row["value"] for row in opened["fields"] if row["overridable"]
        }
        _send(window, "save", noteType="42", values=values)

    def test_a_scope_not_saved_is_asked_to_be_saved_first(self, window):  # noqa: F811
        assert "Save Basic first" in _send(window, "named-list", noteType="42")["error"]

    def test_add_use_rename_remove(self, window):  # noqa: F811
        self._saved(window)
        assert _names(_send(window, "named-list", noteType="42")) == [
            ("Settings 1", True)
        ]

        added = _send(window, "named-add", noteType="42", name="Back")
        assert _names(added) == [("Settings 1", False), ("Back", True)]
        assert "Back" in added["done"]
        assert window._manager.reloaded

        _send(window, "named-use", noteType="42", name="Settings 1")
        renamed = _send(window, "named-rename", noteType="42", name="Back", to="Behind")
        assert _names(renamed) == [("Settings 1", True), ("Behind", False)]

        row = _send(window, "list")["rows"][0]
        assert row["uses"] == "Settings 1"

        removed = _send(window, "named-remove", noteType="42", name="Behind")
        assert _names(removed) == [("Settings 1", True)]
        assert _send(window, "list")["rows"][0]["uses"] == ""

    def test_refusals_say_why_and_write_nothing(self, window):  # noqa: F811
        self._saved(window)
        _send(window, "named-add", noteType="42", name="Back")
        before = _stored(window)

        assert (
            "taken" in _send(window, "named-add", noteType="42", name="back")["error"]
        )
        assert "name" in _send(window, "named-add", noteType="42", name=" ")["error"]
        assert (
            "in use"
            in _send(window, "named-remove", noteType="42", name="Back")["error"]
        )
        assert "gone" in _send(window, "named-use", noteType="42", name="Nope")["error"]
        assert "error" in _send(window, "named-dance", noteType="42")
        assert _stored(window) == before
