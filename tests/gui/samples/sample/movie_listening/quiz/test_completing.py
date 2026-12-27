"""What Complete older scenes says before and after its work."""

from __future__ import annotations

from tests.gui import aqt_stubs  # noqa: F401  (installs the stubs)

from omnia.gui.samples.sample.movie_listening.quiz import (  # isort: skip
    CompletingWindow,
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

        assert CompletingWindow.requests(scenes) == 3
        assert CompletingWindow.requests([]) == 0


class TestHowItWent:
    def test_all_of_it(self):
        assert (
            CompletingWindow.told(Completed({1: {}, 2: {}})) == "Scenes completed: 2."
        )

    def test_what_is_left_and_why(self):
        said = CompletingWindow.told(Completed({1: {}}, without=3, problem="busy"))

        assert "3 got no questions" in said and "It ended early: busy" in said
