"""A feature's keys in the reviewer: each bound unless something already holds it."""

from __future__ import annotations

import pytest

from omnia.core.reviewer.keys import ReviewerKey, ReviewerKeys
from omnia.core.system import anki_compat


@pytest.fixture
def tooltips(monkeypatch) -> list[str]:
    said: list[str] = []
    monkeypatch.setattr(anki_compat, "shortcut_already_taken", lambda seq: [])
    monkeypatch.setattr(
        anki_compat, "show_tooltip", lambda text, period_ms=None: said.append(text)
    )
    return said


def _noop() -> None:
    return None


class TestReviewerKeys:
    def test_free_keys_are_appended_in_order(self, tooltips):
        keys: list = [("e", _noop)]
        ReviewerKeys("Some Feature").bind(
            [ReviewerKey("Ctrl+Shift+R", _noop, "🎤"), ReviewerKey("F9", _noop, "🗣")],
            keys,
        )
        assert [key for key, _action in keys] == ["e", "Ctrl+Shift+R", "F9"]

    def test_the_same_key_twice_binds_once_and_names_the_other_button(self, tooltips):
        keys: list = []
        ReviewerKeys("Some Feature").bind(
            [ReviewerKey("F9", _noop, "🎤"), ReviewerKey("f9", _noop, "🗣")], keys
        )
        assert [key for key, _action in keys] == ["F9"]
        assert "the 🗣 button still works" in tooltips[0]

    def test_a_taken_key_is_said_once_per_key(self, tooltips):
        binder = ReviewerKeys("Some Feature")
        keys: list = [("Shift+V", _noop)]
        for _ in range(2):
            binder.bind([ReviewerKey("shift+v", _noop, "🎤")], keys)
        assert len(tooltips) == 1 and len(keys) == 1
        assert tooltips[0].startswith("Some Feature: shift+v is already used")
        assert "in Some Feature's settings" in tooltips[0]

    def test_an_empty_key_binds_nothing_and_says_nothing(self, tooltips):
        keys: list = []
        ReviewerKeys("Some Feature").bind([ReviewerKey("  ", _noop, "🎤")], keys)
        assert keys == [] and tooltips == []
