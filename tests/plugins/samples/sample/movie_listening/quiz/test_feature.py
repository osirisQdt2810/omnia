"""Scene Quiz started and stopped, and what its page is told."""

from __future__ import annotations

import types

import pytest

from omnia.core.components import services
from omnia.core.system import anki_compat
from omnia.plugins.samples.sample import SceneQuizFeature
from omnia.plugins.samples.sample.movie_listening.add_film.making.service import (
    QUESTIONS,
)
from omnia.plugins.samples.sample.movie_listening.quiz import WRITER_CAPABILITY
from omnia.plugins.samples.sample.movie_listening.quiz.config import (
    SceneQuizNoteType,
    SceneQuizSettings,
)
from omnia.plugins.samples.sample.movie_listening.scene.writing import QuestionWriter
from omnia.plugins.samples.sample.scope import FeatureScope


class TestTheFeature:
    def test_it_starts_and_leaves_nothing_behind(self):
        hook = anki_compat.gui_hooks().card_will_show
        before, feature = hook.count(), SceneQuizFeature()
        asked: list = []
        providers = types.SimpleNamespace(llm=lambda **choice: asked.append(choice))
        ctx = types.SimpleNamespace(providers=providers)

        entries = {"Film": SceneQuizNoteType(enabled=True)}
        feature.attach(ctx, FeatureScope(SceneQuizSettings(), entries))
        assert hook.count() == before + 1
        writer = services.lookup(WRITER_CAPABILITY)
        assert isinstance(writer("Film", "Harbour Light"), QuestionWriter)
        assert writer("Words", "") is None and len(asked) == 1
        feature.detach(ctx)

        assert hook.count() == before
        assert services.lookup(WRITER_CAPABILITY) is None
        assert SceneQuizFeature.press(None) is False

    def test_add_a_film_asks_for_its_writer_by_the_name_it_has(self):
        assert QUESTIONS == WRITER_CAPABILITY


class TestOnThePage:
    def test_the_defaults(self):
        assert SceneQuizNoteType().on_page() == {
            "count": 3,
            "hint": True,
            "counts": "shown",
        }

    @pytest.mark.parametrize(
        ("stored", "told"), [({"count": "9"}, 3), ({"count": "5"}, 5)]
    )
    def test_a_count_another_build_wrote_reads_as_the_default(self, stored, told):
        assert SceneQuizNoteType(**stored).questions == told
        assert SceneQuizNoteType(counts="half").on_page()["counts"] == "shown"
