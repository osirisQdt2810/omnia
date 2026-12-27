"""Scene Player started and stopped."""

from __future__ import annotations

import types

from omnia.core.system import anki_compat
from omnia.plugins.samples.sample import ScenePlayerFeature
from omnia.plugins.samples.sample.movie_listening.player.config import (
    ScenePlayerNoteType,
    ScenePlayerSettings,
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
        entries = {"Film": ScenePlayerNoteType(enabled=True)}
        hook = anki_compat.gui_hooks().card_will_show
        before, feature = hook.count(), ScenePlayerFeature()

        feature.attach(ctx, FeatureScope(ScenePlayerSettings(), entries))
        feature.attach(ctx, FeatureScope(ScenePlayerSettings(), entries))
        assert hook.count() == before + 1
        assert list(handlers) == [("scene_player", "look")]

        feature.detach(ctx)
        assert hook.count() == before and not handlers
