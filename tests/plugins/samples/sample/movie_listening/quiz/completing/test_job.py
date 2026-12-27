"""The work on older scenes: what is asked of whom, and what is kept when it ends early."""

from __future__ import annotations

from omnia.core.intelligence.providers.errors import ProviderError
from omnia.core.language.i18n import Text
from omnia.plugins.samples.sample.movie_listening.quiz.completing import (
    CompletingJob,
    OlderScene,
)
from omnia.plugins.samples.sample.movie_listening.scene.fields import SceneTalk
from omnia.plugins.samples.sample.movie_listening.scene.writing import Asked, SceneText
from tests.plugins.samples.sample.movie_listening.scene.writing.test_questions import (
    SCENE,
)

_ALL = frozenset({"IPA", "Quiz", "Talk"})


def scene(note_id, film="Harbour Light", lacks=_ALL, text=SCENE) -> OlderScene:
    """An older scene."""
    return OlderScene(note_id, "Film", film, text, lacks)


class _Writer:
    """Writes the same talk for each scene, and notes who asked."""

    def __init__(self, asked, fails_at=99):
        self.asked, self.fails_at = asked, fails_at

    def __call__(self, note_type, film):
        self.film = (note_type, film)
        return self

    def write(self, scenes):
        if len(self.asked) >= self.fails_at:
            raise ProviderError(Text("busy", "bận"))
        self.asked.append((*self.film, len(scenes)))
        return [Asked(talk=SceneTalk("Why?")) for _scene in scenes]


class TestTheWork:
    def test_a_films_scenes_go_together_and_each_gets_what_it_lacks(self):
        asked: list = []
        said: list = []
        scenes = [scene(n) for n in range(7)] + [scene(7, "Another")]

        done = CompletingJob(
            scenes,
            writers=_Writer(asked),
            ipa=True,
            progress=lambda stage, n, total: said.append((str(stage), n, total)),
        ).run()

        assert asked == [
            ("Film", "Harbour Light", 6),
            ("Film", "Harbour Light", 1),
            ("Film", "Another", 1),
        ]
        assert set(done.values) == set(range(8))
        assert done.values[0]["Talk"] == "Why?" and "ˈpækɪŋ" in done.values[0]["IPA"]
        assert "Quiz" not in done.values[0] and done.without == 8
        assert said[-1] == ("Writing the questions", 8, 8)

    def test_only_what_is_ticked(self):
        asked: list = []

        only_ipa = CompletingJob([scene(1)], writers=None, ipa=True).run()
        only_asks = CompletingJob(
            [scene(1, lacks=frozenset({"IPA"})), scene(2)],
            writers=_Writer(asked),
            ipa=False,
        ).run()

        assert set(only_ipa.values[1]) == {"IPA"}
        assert set(only_asks.values) == {2} and len(asked) == 1

    def test_a_scene_that_says_little_is_not_asked_about(self):
        asked: list = []
        little = scene(1, text=SceneText(SCENE.lines[:1]))

        CompletingJob([little], writers=_Writer(asked), ipa=False).run()

        assert asked == []


class TestEndingEarly:
    def test_a_model_that_fails_leaves_what_is_ready(self):
        scenes = [scene(n) for n in range(8)]

        done = CompletingJob(scenes, writers=_Writer([], 1), ipa=False).run()

        assert len(done.values) == 6 and done.problem == "busy"

    def test_so_does_the_learner_who_stops(self):
        asked: list = []
        scenes = [scene(n) for n in range(8)]

        done = CompletingJob(
            scenes, writers=_Writer(asked), ipa=False, stopped=lambda: bool(asked)
        ).run()

        assert len(done.values) == 6 and done.problem == ""
