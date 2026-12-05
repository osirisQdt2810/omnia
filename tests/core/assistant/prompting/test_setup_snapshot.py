"""The setup under a strict allowlist; the prompt carries exactly what "What is sent" shows."""

from __future__ import annotations

from types import SimpleNamespace

import pytest

from omnia.core.assistant.knowledge import FactSheet, LiveFacts
from omnia.core.assistant.prompting import (
    ContextBudget,
    PromptBuilder,
    SetupSnapshot,
)
from omnia.core.plugin import ConfigField

_PRIVATE = (
    "sk-test-SECRET123",
    "home-gpu",
    "Private Deck",
    "My Notes",
    "PERSONAL-TEXT",
)


class _Fake:
    name = "Fake Feature"
    always_on = False

    def config_schema(self, _repo=None):
        return [
            ConfigField("delay", "Delay", "float"),
            ConfigField("enabled_flag", "On", "bool"),
            ConfigField("mode", "Mode", "choice", choices=("auto", "manual")),
            ConfigField("shortcut", "Key", "shortcut"),
            ConfigField("provider", "Provider", "choice"),
            ConfigField("api_key", "Key", "secret"),
            ConfigField("deck", "Deck", "deck"),
            ConfigField("note_type", "Note type", "note_type"),
            ConfigField("prompt", "Prompt", "text"),
        ]


class _Off(_Fake):
    name = "Off Feature"


class _Repo:
    def __init__(self) -> None:
        self.values = {
            "delay": 2.5,
            "enabled_flag": True,
            "mode": "auto",
            "shortcut": "Ctrl+J",
            "provider": "custom:home-gpu",
            "api_key": "sk-test-SECRET123",
            "deck": "Private Deck",
            "note_type": "My Notes",
            "prompt": "PERSONAL-TEXT",
        }

    def is_enabled(self, plugin_id):
        return plugin_id == "fake"

    def feature_settings(self, _plugin_id):
        return SimpleNamespace(dict=lambda: dict(self.values))

    def raw_section(self, _plugin_id):
        return dict(self.values)


_REGISTRY = {"fake": _Fake, "off": _Off}


@pytest.fixture
def snapshot() -> SetupSnapshot:
    return SetupSnapshot(_Repo(), _REGISTRY)


class TestAllowlist:
    def test_only_scalar_settings_of_switched_on_features_are_sent(self, snapshot):
        text = snapshot.text()

        assert "Features switched on: fake (Fake Feature)." in text
        assert "delay=2.5" in text and "enabled_flag=on" in text
        assert "mode=auto" in text and "shortcut=Ctrl+J" in text
        assert "provider=a self-hosted endpoint" in text
        assert "off" not in text.split("\n", 1)[1]

    def test_nothing_private_reaches_the_prompt(self, snapshot):
        setup = snapshot.text()
        prompt = PromptBuilder().build(
            "Why does Fake Feature wait?",
            hits=[],
            facts=FactSheet(_REGISTRY).text(live=LiveFacts(enabled={"fake": True})),
            setup=setup,
            history=[],
            language="en",
            general_anki=False,
            budget=ContextBudget.for_endpoint(local=False),
            canary="omnia-canary",
        )
        sent = prompt.text() + "Why does Fake Feature wait?"

        assert not [value for value in _PRIVATE if value in sent]
        assert "delay=2.5" in sent and "Ctrl+J" in sent

    def test_what_is_sent_is_exactly_what_the_prompt_carries(self, snapshot):
        setup = snapshot.text()
        prompt = PromptBuilder().build(
            "q",
            hits=[],
            facts="",
            setup=setup,
            history=[],
            language="en",
            general_anki=False,
            budget=ContextBudget.for_endpoint(local=True),
            canary="c",
        )

        assert setup in prompt.parts.joined()

    def test_an_unreadable_section_sends_only_schema_keys(self):
        class _Broken(_Repo):
            def feature_settings(self, _plugin_id):
                raise ValueError("unreadable")

            def raw_section(self, _plugin_id):
                return {"delay": 3, "secret_extra": "sk-test-SECRET123"}

        text = SetupSnapshot(_Broken(), _REGISTRY).text()

        assert "delay=3" in text and "SECRET" not in text

    def test_only_limits_the_settings_not_the_list(self, snapshot):
        text = snapshot.text(only={"nothing"})

        assert text == "Features switched on: fake (Fake Feature)."
