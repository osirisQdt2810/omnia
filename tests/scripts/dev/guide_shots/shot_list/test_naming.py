"""Tests for ``ShotFile``: one naming scheme, so a picture's variants are found from its name."""

from __future__ import annotations

from pathlib import PurePosixPath

import pytest

from scripts.dev.guide_shots.shot_list import ShotFile


class TestTheFileName:
    @pytest.mark.parametrize(
        ("lang", "theme", "name"),
        [
            ("en", "light", "05-result.png"),
            ("en", "dark", "05-result.dark.png"),
            ("vi", "light", "05-result.vi.png"),
            ("vi", "dark", "05-result.vi.dark.png"),
        ],
    )
    def test_vi_comes_before_dark(self, lang, theme, name):
        assert ShotFile.name("05-result", lang, theme) == name

    def test_an_unknown_variant_is_refused(self):
        with pytest.raises(ValueError, match="unknown variant"):
            ShotFile.name("05-result", "fr", "light")


class TestWhereAPictureLives:
    def test_a_feature_guide_keeps_its_pictures_in_its_folder(self):
        assert ShotFile.path(
            "voice-answer", "p01-panel", "vi", "dark"
        ) == PurePosixPath("docs/guidance/voice-answer/images/p01-panel.vi.dark.png")

    def test_a_sample_guide_keeps_them_in_the_sample(self):
        assert ShotFile.images_dir("samples/learning-quiz") == PurePosixPath(
            "docs/samples/learning-quiz/images"
        )

    def test_the_index_keeps_them_beside_itself(self):
        assert ShotFile.images_dir("index") == PurePosixPath("docs/guidance/images")

    def test_a_list_file_is_the_guide_with_dashes(self):
        assert (
            ShotFile.list_name("samples/learning-quiz") == "samples-learning-quiz.json"
        )


class TestWhatTheHarnessWrote:
    @pytest.mark.parametrize(
        "name",
        [
            "01-runtime.png",
            "05-result.vi.dark.png",
            "p01-panel.dark.png",
            "o03-models.vi.png",
        ],
    )
    def test_numbered_pictures_are_the_harnesses(self, name):
        assert ShotFile.is_harness_image(name)

    @pytest.mark.parametrize(
        "name",
        [
            "settings-pane.png",
            "05-result.dark.vi.png",
            "05-Result.png",
            "05-result.webp",
        ],
    )
    def test_hand_made_or_misnamed_pictures_are_not(self, name):
        assert not ShotFile.is_harness_image(name)
