"""Tests for ``thread_view/config``: the settings model and its shipped defaults."""

from __future__ import annotations

try:  # stdlib on Python 3.11+; the vendored tomli covers 3.10 (same fallback as loader.py)
    import tomllib  # noqa: TID251 - guarded below for Python 3.10
except ModuleNotFoundError:  # pragma: no cover - Python 3.10 only
    import tomli as tomllib  # type: ignore[no-redef]

from pathlib import Path

from omnia.plugins.thread_view.config import ThreadViewSettings


class TestThreadViewSettings:
    def test_the_defaults(self):
        settings = ThreadViewSettings()
        assert (settings.position, settings.show_later_turns) == ("top_left", False)
        assert (settings.question_field, settings.answer_field) == ("Prompt", "Answer")

    def test_a_key_from_a_newer_build_is_kept(self):
        # ADR-010: the section syncs; a key this build does not know must round-trip.
        settings = ThreadViewSettings.parse_obj({"future": 1, "position": "middle"})
        assert settings.dict()["future"] == 1

    def test_the_example_config_mirrors_the_model_defaults(self):
        example = Path(__file__).resolve().parents[3] / "config/features.example.toml"
        section = tomllib.loads(example.read_text(encoding="utf-8"))["thread_view"]
        assert section == ThreadViewSettings().dict()
