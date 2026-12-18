"""Settings taken from another machine: never its credentials, never its own computer's keys."""

from __future__ import annotations

from omnia.gui.shell.sync.pull.apply import apply_config


class _Repo:
    def __init__(self) -> None:
        self.written: dict[str, dict] = {}

    def machine_keys(self, name: str) -> frozenset:
        return frozenset({"microphone"}) if name == "voice_answer" else frozenset()

    def update_section(self, name: str, values: dict) -> None:
        self.written[name] = values


class TestApplyConfig:
    def test_the_other_computers_own_keys_are_not_taken(self):
        repo = _Repo()

        applied = apply_config(
            repo, {"voice_answer": {"mode": "auto", "microphone": "Their USB mic"}}
        )

        assert applied == ("voice_answer",)
        assert repo.written == {"voice_answer": {"mode": "auto"}}

    def test_credentials_are_refused(self):
        repo = _Repo()

        assert apply_config(repo, {"llm": {"api_key": "sk"}}) == ()
        assert repo.written == {}
