"""Tests for ``CannedRuntimes``: an answer faked on one instance for one shot, and taken back."""

from __future__ import annotations

from scripts.dev.guide_shots.driver.fakes import CannedRuntimes


class _Runtime:
    def status(self) -> str:
        return "not installed"


class TestAFakedAnswer:
    def test_it_is_the_instances_alone_and_goes_with_the_shot(self):
        runtime, other = _Runtime(), _Runtime()
        canned = CannedRuntimes(manager=None)

        canned._patch(runtime, "status", lambda: "running")
        faked = runtime.status(), other.status()
        canned.withdraw()

        assert faked == ("running", "not installed")
        assert runtime.status() == "not installed"
        assert "status" not in vars(runtime)

    def test_nothing_faked_changes_nothing(self):
        canned = CannedRuntimes(manager=None)

        canned.apply((), "")
        canned.withdraw()
