"""The card's button to its settings."""

from __future__ import annotations

import types

import pytest

from omnia.core.components import services
from omnia.core.system import anki_compat
from omnia.plugins.samples.sample.dictation_notebook.tape.reviewer import (
    SettingsLink,
)


@pytest.fixture
def reviewer(monkeypatch):
    found = object()
    window = types.SimpleNamespace(reviewer=found)
    monkeypatch.setattr(anki_compat, "main_window", lambda: window)
    monkeypatch.setattr(anki_compat, "single_shot", lambda _ms, run: run())
    return found


class TestTheLink:
    def test_opens_the_samples_page(self, reviewer):
        opened: list = []
        services.provide("omnia.settings", lambda *pane: opened.append(pane))

        assert SettingsLink.open({}, reviewer) == {"ok": True}
        assert opened == [("sample:dictation-notebook",)]

    def test_not_from_another_page_nor_without_a_window(self, reviewer):
        assert SettingsLink.open({}, reviewer) == {"ok": False}
        services.provide("omnia.settings", lambda *_pane: None)
        assert SettingsLink.open({}, object()) == {"ok": False}
