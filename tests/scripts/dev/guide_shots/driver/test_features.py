"""Tests for ``FeatureState``: every shot starts from the list's configuration, whatever the last
one clicked.
"""

from __future__ import annotations

from copy import deepcopy

import pytest

from scripts.dev.guide_shots.driver.features import FeatureState


class _Loader:
    def __init__(self, files):
        self.files = deepcopy(files)
        self.writes = 0

    def read_file(self, name):
        return deepcopy(self.files.get(name, {}))

    def write_file(self, name, data):
        self.writes += 1
        self.files[name] = deepcopy(data)
        return True


class _Repo:
    def __init__(self, loader):
        self._loader = loader
        self.reloads = 0

    def _reload(self):
        self.reloads += 1

    def update_section(self, section, values):
        data = self._loader.read_file("features.toml")
        data.setdefault(section, {}).update(values)
        self._loader.write_file("features.toml", data)


class _Plugin:
    def __init__(self, plugin_id):
        self.id = plugin_id


class _Manager:
    def __init__(self, loader, refuses=()):
        self.config = _Repo(loader)
        self.active: set[str] = set()
        self.reloaded: list[str] = []
        self._refuses = set(refuses)

    def plugins(self):
        return [_Plugin("auto_flip"), _Plugin("voice_answer")]

    def set_enabled(self, plugin_id, on):
        if on and plugin_id not in self._refuses:
            self.active.add(plugin_id)
        else:
            self.active.discard(plugin_id)

    def is_active(self, plugin_id):
        return plugin_id in self.active

    def reload(self, plugin_id):
        self.reloaded.append(plugin_id)


_FILES = {
    "features.toml": {"auto_flip": {"delay_question_seconds": 4.0}},
    "providers.toml": {"llm": {"provider": "openrouter"}},
    "machine.toml": {"sync": {"key": "482915736"}},
}


class TestEachShotStartsFromTheList:
    def test_what_a_page_saved_is_gone_by_the_next_shot(self):
        loader = _Loader(_FILES)
        state = FeatureState(_Manager(loader))
        state.capture()
        # A step clicked "Use my collection" and a picker in AI settings.
        loader.files["features.toml"]["assistant"] = {"share_setup": False}
        loader.files["providers.toml"]["llm"]["provider"] = "gemini"

        state.apply(["auto_flip"], {})

        assert loader.files == _FILES

    def test_a_shots_settings_are_laid_over_the_list(self):
        loader = _Loader(_FILES)
        state = FeatureState(_Manager(loader))
        state.capture()

        state.apply(["auto_flip"], {"auto_flip": {"delay_answer_seconds": 8.0}})
        state.apply(["auto_flip"], {})

        assert loader.files["features.toml"] == _FILES["features.toml"]

    def test_nothing_is_written_back_when_nothing_changed(self):
        loader = _Loader(_FILES)
        state = FeatureState(_Manager(loader))
        state.capture()

        state.restore()

        assert loader.writes == 0

    def test_exactly_the_wanted_features_are_on_and_restarted(self):
        manager = _Manager(_Loader(_FILES))
        state = FeatureState(manager)
        state.capture()

        state.apply(["voice_answer"], {"auto_flip": {"delay_answer_seconds": 8.0}})

        assert manager.active == {"voice_answer"}
        assert manager.reloaded == ["voice_answer"]

    def test_a_component_the_restore_changed_restarts_with_its_settings(self):
        manager = _Manager(_Loader(_FILES))
        manager.active.add("grading_status")  # always on, as a section setting is
        state = FeatureState(manager)
        state.capture()
        state.apply([], {"grading_status": {"position": "top_right"}})
        manager.reloaded.clear()

        state.apply([], {})

        assert "grading_status" in manager.reloaded

    def test_the_end_of_a_list_restarts_what_its_last_shot_changed(self):
        manager = _Manager(_Loader(_FILES))
        manager.active.add("grading_status")
        state = FeatureState(manager)
        state.capture()
        state.apply([], {"grading_status": {"position": "top_right"}})
        manager.reloaded.clear()

        state.reset()

        assert manager.reloaded == ["grading_status"]

    def test_a_feature_that_does_not_start_fails_the_shot(self):
        state = FeatureState(_Manager(_Loader(_FILES), refuses={"voice_answer"}))
        state.capture()

        with pytest.raises(RuntimeError, match="voice_answer"):
            state.apply(["voice_answer"], {})
