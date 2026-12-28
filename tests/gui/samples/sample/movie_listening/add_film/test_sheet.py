"""The sheet of scenes: what each says of itself, and which are added."""

from __future__ import annotations

import pytest

from tests.gui.samples.sample.movie_listening.add_film.stand_ins import (
    draft,
    episode,
    made,
)

from omnia.core.language.i18n import Text  # isort: skip
from omnia.gui.samples.sample.movie_listening.add_film.sheet import (  # isort: skip
    SceneSheet,
)
from omnia.plugins.samples.sample.movie_listening.add_film.checking.report import (  # isort: skip
    Finding,
)

QUIET = Text("no sound under this line", "không có âm thanh dưới câu này")
SILENT = Text("there is no sound", "không có âm thanh")


@pytest.fixture
def sheet(tmp_path) -> SceneSheet:
    return SceneSheet(
        draft(
            tmp_path,
            made(1, tmp_path, title="At the gate", about="Two friends wait."),
            made(2, tmp_path, Finding(QUIET, line=1)),
            made(3, tmp_path, Finding(SILENT, fails=True)),
        )
    )


class TestTheTicks:
    def test_a_scene_that_failed_starts_left_out(self, sheet):
        assert [scene.number for scene in sheet.chosen()] == [1, 2]
        assert sheet.ticks() == {"kept": [1, 2], "add": "Add 2 scenes · 1.0 MB"}

    def test_the_learner_decides(self, sheet):
        sheet.tick(3, True)
        sheet.tick(1, False)
        sheet.tick(99, True)

        assert sheet.ticks()["kept"] == [2, 3]
        sheet.tick(2, False)
        assert sheet.ticks()["add"] == "Add 1 scene · 0.5 MB"


class TestWhatThePageIsTold:
    def test_the_head_and_what_to_know(self, sheet):
        sheet.draft.remarks.append(Text("The subtitle was off.", "Phụ đề bị lệch."))
        said = sheet.payload()

        assert (said["head"], said["look"]) == ("3 scenes, 2 to look at", 2)
        assert said["remarks"][0].startswith("Failed the sound check: 1.")
        assert said["remarks"][1:] == ["The subtitle was off."]

    def test_a_scene_named_and_one_told_by_its_first_line(self, sheet):
        named, unnamed, _ = sheet.payload()["scenes"]

        assert (named["title"], named["about"]) == ("At the gate", "Two friends wait.")
        assert (named["at"], named["length"], named["look"]) == ("1:40", "1:00", False)
        assert unnamed["title"] == "“Where are we going now?”"

    def test_a_line_with_something_against_it_is_marked(self, sheet):
        scene = sheet.payload()["scenes"][1]

        assert scene["why"] == "1 line to look at" and scene["reasons"] == []
        assert [line["why"] for line in scene["lines"]] == ["", str(QUIET)]
        assert [line["from"] for line in scene["lines"]] == [1, 4]

    def test_what_is_wrong_with_a_whole_scene(self, sheet):
        scene = sheet.payload()["scenes"][2]

        assert scene["failed"] and scene["why"] == scene["reasons"][0] == str(SILENT)

    def test_all_of_them_fine_and_an_episodes_parts(self, tmp_path):
        said = SceneSheet(draft(tmp_path, made(1, tmp_path), of=episode())).payload()

        assert said["head"] == "1 part, all of them fine" and said["remarks"] == []
        assert said["add"] == "Add 1 part · 0.5 MB" and said["talk"]
