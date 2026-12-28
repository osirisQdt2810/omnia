"""What older scenes lack, what it takes, and how it went."""

from __future__ import annotations

from tests.gui import aqt_stubs  # noqa: F401  (installs the stubs)

from omnia.gui.samples.sample.movie_listening.quiz.form import (  # isort: skip
    IPA,
    QUESTIONS,
    CompletingForm,
)
from omnia.plugins.samples.sample.movie_listening.quiz.completing import (  # isort: skip
    Completed,
)
from tests.plugins.samples.sample.movie_listening.quiz.completing.test_job import (  # isort: skip
    scene,
)


class TestWhatItTakes:
    def test_a_films_scenes_share_their_requests(self):
        scenes = [scene(n) for n in range(7)] + [scene(8, "Another")]

        assert CompletingForm.requests(scenes) == 3
        assert CompletingForm.requests([]) == 0

    def test_what_is_missing_starts_ticked(self):
        form = CompletingForm([scene(1), scene(2)])
        said = form.payload()

        assert [tick["name"] for tick in said["ticks"]] == [IPA, QUESTIONS]
        assert all(tick["on"] for tick in said["ticks"]) and said["ready"]
        assert said["ticks"][0]["hint"].startswith("Scenes: 2.")

    def test_nothing_ticked_starts_nothing(self):
        form = CompletingForm([scene(1)])
        form.tick(IPA, False)
        form.tick(QUESTIONS, False)
        assert not form.payload()["ready"]

        form.tick(IPA, True)
        form.tick("else", True)
        assert form.payload()["ready"] and not form.wants("else")

    def test_questions_nobody_can_write_cannot_be_ticked(self):
        form = CompletingForm([scene(1)], "Add a key first.")
        form.tick(QUESTIONS, True)
        said = form.payload()

        assert not form.wants(QUESTIONS) and form.wants(IPA) and said["ready"]
        assert said["ticks"][1]["off"] and said["problem"] == "Add a key first."

    def test_nothing_is_missing(self):
        said = CompletingForm([]).payload()

        assert said["ticks"] == [] and not said["ready"] and said["note"] == ""
        assert "nothing to do" in said["head"]


class TestHowItWent:
    def test_all_of_it(self):
        assert CompletingForm.told(Completed({1: {}, 2: {}})) == [
            "Scenes completed: 2."
        ]

    def test_what_is_left_and_why(self):
        said = CompletingForm.told(Completed({1: {}}, without=3, problem="busy"))

        assert "3 got no questions" in said[1] and "It ended early: busy" in said[2]
