"""A renamed component's stored config moves to its new id (ADR-094)."""

from __future__ import annotations

import pytest

from omnia.core.components.config.repository import SectionRename


def _rename() -> SectionRename:
    return SectionRename("answer_grading", ("typed_accuracy",))


class TestSectionRename:
    def test_the_section_and_the_switch_move(self):
        features = {"typed_accuracy": {"threshold": 0.8}, "auto_flip": {"x": 1}}
        plugins = {"typed_accuracy": {"enabled": True}}

        assert _rename().apply(features, plugins) is True

        assert features == {"answer_grading": {"threshold": 0.8}, "auto_flip": {"x": 1}}
        assert plugins == {"answer_grading": {"enabled": True}}

    def test_the_note_types_own_settings_move_inside_the_section(self):
        overrides = {"1700": {"name": "Basic", "values": {"threshold": 0.9}}}
        features = {"typed_accuracy": {"note_type_overrides": overrides}}

        _rename().apply(features, {})

        assert features["answer_grading"]["note_type_overrides"] == overrides

    def test_with_both_present_the_new_section_wins_key_by_key(self):
        features = {
            "typed_accuracy": {"threshold": 0.6, "high_threshold": 0.95},
            "answer_grading": {"threshold": 0.8},
        }
        plugins = {
            "typed_accuracy": {"enabled": False},
            "answer_grading": {"enabled": True},
        }

        assert _rename().apply(features, plugins) is True

        assert features == {
            "answer_grading": {"threshold": 0.8, "high_threshold": 0.95}
        }
        assert plugins == {"answer_grading": {"enabled": True}}

    def test_nothing_under_the_old_name_changes_nothing(self):
        features = {"answer_grading": {"threshold": 0.8}}
        plugins: dict = {}

        assert _rename().apply(features, plugins) is False

        assert features == {"answer_grading": {"threshold": 0.8}}
        assert plugins == {}

    def test_it_is_idempotent(self):
        features = {"typed_accuracy": {"threshold": 0.8}}
        plugins = {"typed_accuracy": {"enabled": True}}
        _rename().apply(features, plugins)
        once = (dict(features), dict(plugins))

        assert _rename().apply(features, plugins) is False
        assert (features, plugins) == once

    def test_an_old_value_that_is_no_table_is_dropped(self):
        features = {"typed_accuracy": "garbage", "answer_grading": {"threshold": 0.8}}

        assert _rename().apply(features, {}) is True

        assert features == {"answer_grading": {"threshold": 0.8}}

    @pytest.mark.parametrize("old", [(), ("answer_grading",)])
    def test_no_former_id_or_its_own_id_moves_nothing(self, old):
        features = {"answer_grading": {"threshold": 0.8}}

        assert SectionRename("answer_grading", old).apply(features, {}) is False


class TestAdoptSection:
    """The repository writes the move to the live files, once."""

    def test_the_stored_section_and_switch_move(self, config_repo):
        loader = config_repo._loader
        features = loader.read_file("features.toml")
        features.pop("answer_grading", None)  # a store written before the rename
        features["typed_accuracy"] = {
            "threshold": 0.85,
            "note_type_overrides": {
                "42": {"name": "Basic", "values": {"threshold": 1.0}}
            },
        }
        loader.write_file("features.toml", features)
        omnia = loader.read_file("omnia.toml")
        omnia.setdefault("plugins", {})["typed_accuracy"] = {"enabled": True}
        omnia["plugins"].pop("answer_grading", None)
        loader.write_file("omnia.toml", omnia)
        config_repo._reload()

        config_repo.adopt_section("answer_grading", ("typed_accuracy",))

        section = config_repo.raw_section("answer_grading")
        assert section["threshold"] == 0.85
        assert section["note_type_overrides"]["42"]["values"] == {"threshold": 1.0}
        assert config_repo.raw_section("typed_accuracy") == {}
        assert "typed_accuracy" not in loader.read_file("features.toml")
        assert config_repo.stored_enabled("answer_grading") is True
        assert "typed_accuracy" not in loader.read_file("omnia.toml")["plugins"]

    def test_nothing_to_move_writes_nothing(self, config_repo, monkeypatch):
        writes: list = []
        monkeypatch.setattr(
            config_repo._loader, "write_file", lambda *args: writes.append(args)
        )

        config_repo.adopt_section("answer_grading", ("typed_accuracy",))

        assert writes == []
