"""Tests for ``ShotListLoader`` and for the shot lists the repo ships.

Every shipped list must parse, name a guide that exists, switch on only components Omnia
registers, and give each picture a path no other picture takes: each of these failing would
otherwise only show up as a broken run inside a scratch Anki.
"""

from __future__ import annotations

import json

import pytest

import omnia.plugins  # noqa: F401  (registers every component)
from omnia.core.components.config.models import PROVIDER_SECTIONS
from omnia.core.registry import get_registered
from omnia.plugins.samples.sample import registered_sample_features
from scripts.dev.guide_shots.shot_list import (
    EXAMPLES_DIR,
    ShotFile,
    ShotListError,
    ShotListLoader,
)
from tests.conftest import REPO_ROOT

_SHIPPED = ShotListLoader()
_EXAMPLES = ShotListLoader(EXAMPLES_DIR)


def _write(folder, name, data):
    (folder / name).write_text(
        data if isinstance(data, str) else json.dumps(data), encoding="utf-8"
    )


_MINIMAL = {
    "guide": "auto-flip",
    "shots": [{"id": "01-pane", "surface": "settings", "pane": "auto_flip"}],
}


class TestTheShippedLists:
    def test_there_are_the_example_lists(self):
        assert {"voice-answer", "auto-flip", "samples/learning-quiz"} <= set(
            _SHIPPED.guides()
        )

    @pytest.mark.parametrize("guide", _SHIPPED.guides())
    def test_each_names_a_guide_that_exists(self, guide):
        folder = REPO_ROOT / ShotFile.images_dir(guide).parent

        assert folder.is_dir(), f"{guide}: no {folder}"

    @pytest.mark.parametrize("guide", _SHIPPED.guides())
    def test_each_switches_on_only_registered_components(self, guide):
        shots = _SHIPPED.load(guide)
        enabled, configured = {*shots.enable}, {*shots.config}
        for shot in shots.shots:
            enabled |= {*shot.enable}
            configured |= {*shot.config}

        assert enabled <= set(get_registered())
        # A sample's feature has a config section too, though no switch of its own.
        known = {*get_registered(), *PROVIDER_SECTIONS, *registered_sample_features()}
        assert configured <= known, sorted(configured - known)

    def test_every_swap_group_a_sample_list_writes_names_its_linked_pairs(self):
        # A group without "with" links every companion field Memory Stages can infer, so a
        # sample's shots set up its swaps with their links said, as its manifest does.
        def groups(value):
            if isinstance(value, dict):
                for key, item in value.items():
                    if key in ("front_swaps", "back_swaps") and isinstance(item, list):
                        yield from item
                    else:
                        yield from groups(item)
            elif isinstance(value, list):
                for item in value:
                    yield from groups(item)

        missing = [
            (shots.guide, group)
            for shots in _SHIPPED.load_many([])
            if shots.guide.startswith("samples/")
            for config in (shots.config, *(shot.config for shot in shots.shots))
            for group in groups(config)
            if "with" not in group
        ]

        assert missing == []

    def test_no_two_pictures_share_a_path(self):
        paths = [
            ShotFile.path(shots.guide, shot.id, lang, theme)
            for shots in _SHIPPED.load_many([])
            for shot in shots.shots
            for lang in shot.langs
            for theme in shot.themes
        ]

        assert len(paths) == len(set(paths))

    def test_load_many_with_nothing_named_loads_every_list(self):
        assert [s.guide for s in _SHIPPED.load_many([])] == _SHIPPED.guides()


class TestTheExamples:
    """The working lists that show each surface and step: they must keep parsing as the
    schema moves, or a writer copies a shot that no longer runs."""

    def test_they_show_the_anki_windows_and_the_canned_flows(self):
        shots = [shot for lst in _EXAMPLES.load_many([]) for shot in lst.shots]
        surfaces = {shot.surface.value for shot in shots}
        actions = {step.action for shot in shots for step in shot.steps}

        assert {"main", "add", "browser", "settings", "reviewer"} <= surfaces
        assert {"ask", "sync_connect", "context_menu", "probe", "recheck"} <= actions

    @pytest.mark.parametrize("guide", _EXAMPLES.guides())
    def test_each_names_a_guide_that_exists(self, guide):
        assert (REPO_ROOT / ShotFile.images_dir(guide).parent).is_dir()

    @pytest.mark.parametrize("guide", _EXAMPLES.guides())
    def test_each_switches_on_only_registered_components(self, guide):
        shots = _EXAMPLES.load(guide)
        named = {*shots.enable, *shots.config}
        for shot in shots.shots:
            named |= {*shot.enable, *shot.config}

        known = set(get_registered()) | set(PROVIDER_SECTIONS)
        assert named <= known, sorted(named - known)


class TestTheLoader:
    def test_a_guide_is_found_by_its_file_name(self, tmp_path):
        _write(
            tmp_path,
            "samples-learning-quiz.json",
            {**_MINIMAL, "guide": "samples/learning-quiz"},
        )

        assert ShotListLoader(tmp_path).load("samples/learning-quiz").guide == (
            "samples/learning-quiz"
        )

    def test_a_guide_without_a_list_is_an_error(self, tmp_path):
        with pytest.raises(ShotListError, match="no shot list"):
            ShotListLoader(tmp_path).load("auto-flip")

    def test_a_file_must_say_it_is_the_guide_it_is_named_after(self, tmp_path):
        _write(tmp_path, "voice-answer.json", _MINIMAL)

        with pytest.raises(ShotListError, match="says it is 'auto-flip'"):
            ShotListLoader(tmp_path).load("voice-answer")

    def test_errors_name_the_file(self, tmp_path):
        _write(tmp_path, "auto-flip.json", "{not json")
        _write(tmp_path, "index.json", {"guide": "index", "shots": [{"id": "x"}]})

        with pytest.raises(ShotListError, match=r"auto-flip\.json: not JSON"):
            ShotListLoader(tmp_path).load("auto-flip")
        with pytest.raises(ShotListError, match=r"index\.json: shots\[0\]"):
            ShotListLoader(tmp_path).load("index")
