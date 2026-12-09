"""Tests for SettingsUndo: what the last save of a settings window replaced."""

from __future__ import annotations

import types

from omnia.gui.shell.settings.form.undo import SettingsUndo


class _Repo:
    """Stored sections, and the defaults a model would fill in."""

    def __init__(self, stored: dict, defaults: dict) -> None:
        self.stored = stored
        self.defaults = defaults

    def raw_section(self, section: str) -> dict:
        return dict(self.stored.get(section, {}))

    def feature_settings(self, section: str):
        merged = {**self.defaults.get(section, {}), **self.stored.get(section, {})}
        return types.SimpleNamespace(dict=lambda: merged)


def _repo() -> _Repo:
    return _Repo(
        stored={"auto_flip": {"delay": 5.0, "per_deck": {"A": {"delay": 2.0}}}},
        defaults={"auto_flip": {"delay": 3.0, "mode": "auto", "per_deck": {}}},
    )


class TestSettingsUndo:
    def test_it_keeps_what_each_written_key_held(self):
        undo = SettingsUndo()

        undo.remember(_repo(), {"auto_flip": {"delay": 8.0}})

        assert undo.take() == {"auto_flip": {"delay": 5.0}}

    def test_a_key_not_stored_yet_goes_back_to_its_default(self):
        undo = SettingsUndo()

        undo.remember(_repo(), {"auto_flip": {"mode": "semi_auto"}})

        assert undo.take() == {"auto_flip": {"mode": "auto"}}

    def test_a_sub_map_comes_back_whole_as_it_was_stored(self):
        # A per-note-type map is posted as an edit; only the stored table can undo one.
        repo = _repo()
        undo = SettingsUndo()

        undo.remember(repo, {"auto_flip": {"per_deck": {"B": {"delay": 1.0}}}})
        repo.stored["auto_flip"]["per_deck"]["A"]["delay"] = 9.0  # the write, in place

        assert undo.take() == {"auto_flip": {"per_deck": {"A": {"delay": 2.0}}}}

    def test_a_key_no_one_knows_is_left_alone(self):
        undo = SettingsUndo()

        undo.remember(_repo(), {"auto_flip": {"stray": 1}})

        assert undo.take() == {"auto_flip": {}}

    def test_it_undoes_once_and_only_the_latest_save(self):
        undo = SettingsUndo()
        undo.remember(_repo(), {"auto_flip": {"delay": 8.0}})
        undo.remember(_repo(), {"auto_flip": {"mode": "semi_auto"}})

        assert undo.take() == {"auto_flip": {"mode": "auto"}}
        assert undo.take() == {}


class TestRememberBefore:
    def test_it_keeps_the_values_as_given(self):
        undo = SettingsUndo()

        undo.remember_before({"auto_flip": {"note_type_overrides": {}}})

        assert undo.take() == {"auto_flip": {"note_type_overrides": {}}}

    def test_it_is_a_deep_copy(self):
        held = {"42": {"name": "Basic", "values": {"delay": 1.0}}}
        undo = SettingsUndo()

        undo.remember_before({"auto_flip": {"note_type_overrides": held}})
        held["42"]["values"]["delay"] = 9.0

        assert undo.take()["auto_flip"]["note_type_overrides"]["42"]["values"] == {
            "delay": 1.0
        }

    def test_it_replaces_an_earlier_save(self):
        undo = SettingsUndo()
        undo.remember(_repo(), {"auto_flip": {"delay": 8.0}})

        undo.remember_before({"typed_accuracy": {"note_type_overrides": {}}})

        assert undo.take() == {"typed_accuracy": {"note_type_overrides": {}}}
