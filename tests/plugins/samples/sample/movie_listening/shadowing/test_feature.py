"""Shadowing started and stopped, and what its page is told."""

from __future__ import annotations

import types

import pytest

from omnia.core.components import services
from omnia.core.system import anki_compat
from omnia.plugins.reviewing.voice_answer.feedback.practice import CAPABILITY
from omnia.plugins.samples.sample import SceneShadowingFeature
from omnia.plugins.samples.sample.movie_listening.shadowing.config import (
    SceneShadowingNoteType,
    SceneShadowingSettings,
)
from omnia.plugins.samples.sample.movie_listening.shadowing.reviewer import MEASURER
from omnia.plugins.samples.sample.movie_listening.shadowing.reviewer.measurer import (
    PRACTICE,
)
from omnia.plugins.samples.sample.scope import FeatureScope


class TestTheFeature:
    def test_it_starts_and_leaves_nothing_behind(self):
        handlers: dict = {}
        ctx = types.SimpleNamespace(
            web=types.SimpleNamespace(
                add_handler=lambda owner, op, run: handlers.update({(owner, op): run}),
                remove=lambda _owner: handlers.clear(),
            )
        )
        entries = {"Film": SceneShadowingNoteType(enabled=True)}
        hooks = anki_compat.gui_hooks()
        before = (hooks.card_will_show.count(), hooks.reviewer_will_end.count())
        feature = SceneShadowingFeature()

        feature.attach(ctx, FeatureScope(SceneShadowingSettings(), entries))
        assert {op for _owner, op in handlers} == {
            "line",
            "record",
            "stop",
            "drop",
            "play",
        }
        assert services.lookup(MEASURER) is not None

        feature.detach(ctx)
        after = (hooks.card_will_show.count(), hooks.reviewer_will_end.count())
        assert after == before and not handlers
        assert services.lookup(MEASURER) is None

    def test_the_microphone_is_found_by_voice_answers_own_name(self):
        assert PRACTICE == CAPABILITY


class TestOnThePage:
    @pytest.mark.parametrize("records", [True, False])
    def test_the_page_is_told_whether_it_can_record(self, records):
        told = SceneShadowingNoteType(ipa=False).on_page(records=records)

        assert told == {
            "ipa": False,
            "records": records,
            "measures": True,
            "well": 0.85,
        }

    @pytest.mark.parametrize(
        ("stored", "counts"), [("full", 1), ("half", 0.5), ("shown", 0), ("new", 1)]
    )
    def test_what_pace_counts(self, stored, counts):
        assert SceneShadowingNoteType(pace_weight=stored).pace_counts == counts

    def test_sounds_wait_for_a_model(self):
        assert not SceneShadowingNoteType().hears_sounds
        assert SceneShadowingNoteType(sounds_model="s").hears_sounds
        off = SceneShadowingNoteType(sounds_model="s", measures=False)
        assert not off.hears_sounds
