"""Study Path's settings: the rules, the deck layout and the caps they make."""

from __future__ import annotations

import pytest

try:  # stdlib on Python 3.11+; the vendored tomli covers 3.10 (same fallback as loader.py)
    import tomllib  # noqa: TID251 - guarded below for Python 3.10
except ModuleNotFoundError:  # pragma: no cover - Python 3.10 only
    import tomli as tomllib  # type: ignore[no-redef]

from omnia.plugins.samples.sample.shared_features.study_path.config import (
    StudyPathNoteType,
    StudyPathSettings,
)
from omnia.plugins.samples.sample.shared_features.study_path.rules import Role
from tests.conftest import REPO_ROOT


class TestTheDefaults:
    def test_the_rules(self):
        rules = StudyPathSettings().thresholds()

        assert (rules.learn.stability_days, rules.learn.retrievability) == (3.0, 0.85)
        assert (rules.practice.stability_days, rules.practice.retrievability) == (
            7.0,
            0.85,
        )
        assert (rules.learned_share, rules.practiced_share) == (0.9, 0.9)

    def test_the_decks_follow_track_section_stage(self):
        layout = StudyPathSettings().layout()

        assert layout.tracks_deck == ""
        assert dict(layout.stage_names) == {
            Role.LEARN: "1 Learn",
            Role.PRACTICE: "2 Interview",
            Role.MOCK: "3 Mock",
        }
        assert layout.track_mock == "9 Track Mock"

    def test_the_caps(self):
        assert StudyPathSettings().caps() == {Role.PRACTICE: 3, Role.MOCK: 1}

    def test_a_note_type_is_off_until_ticked(self):
        assert StudyPathNoteType().enabled is False


class TestTheTopicPrefix:
    def test_is_cleaned(self):
        assert StudyPathSettings(topic_prefix=" area:: ").topic_prefix == "area"

    @pytest.mark.parametrize("bad", ["", "two words", "::"])
    def test_refuses_what_is_not_one_tag_word(self, bad):
        with pytest.raises(ValueError):
            StudyPathSettings(topic_prefix=bad)


def test_blank_deck_names_are_trimmed():
    layout = StudyPathSettings(tracks_deck="  Interview ", track_mock_deck=" ").layout()

    assert (layout.tracks_deck, layout.track_mock) == ("Interview", "")


def test_the_example_config_mirrors_the_model_defaults():
    example = REPO_ROOT / "config/features.example.toml"
    section = tomllib.loads(example.read_text(encoding="utf-8"))["study_path"]
    assert section == StudyPathSettings().dict()
