"""Scene Quiz started and stopped, and what its page is told."""

from __future__ import annotations

import types

import pytest

from omnia.core.system import anki_compat
from omnia.plugins.samples.sample import SceneQuizFeature
from omnia.plugins.samples.sample.movie_listening.quiz.config import (
    SceneQuizNoteType,
    SceneQuizSettings,
)
from omnia.plugins.samples.sample.scope import FeatureScope


class TestTheFeature:
    def test_it_starts_and_leaves_nothing_behind(self):
        hook = anki_compat.gui_hooks().card_will_show
        before, feature = hook.count(), SceneQuizFeature()
        ctx = types.SimpleNamespace()

        entries = {"Film": SceneQuizNoteType(enabled=True)}
        feature.attach(ctx, FeatureScope(SceneQuizSettings(), entries))
        assert hook.count() == before + 1
        feature.detach(ctx)

        assert hook.count() == before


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
