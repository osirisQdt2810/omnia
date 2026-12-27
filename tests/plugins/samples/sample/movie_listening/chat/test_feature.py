"""Scene Chat started and stopped."""

from __future__ import annotations

import types

from omnia.core.system import anki_compat
from omnia.plugins.samples.sample import SceneChatFeature
from omnia.plugins.samples.sample.movie_listening.chat.config import (
    SceneChatNoteType,
    SceneChatSettings,
)
from omnia.plugins.samples.sample.scope import FeatureScope


def test_it_answers_the_page_and_leaves_nothing_behind():
    hook = anki_compat.gui_hooks().card_will_show
    before, feature = hook.count(), SceneChatFeature()
    ops: dict = {}
    web = types.SimpleNamespace(
        add_handler=lambda _id, op, handler: ops.update({op: handler}),
        remove=lambda _id: ops.clear(),
    )
    ctx = types.SimpleNamespace(web=web, providers=None)

    entries = {"Film": SceneChatNoteType(enabled=True)}
    feature.attach(ctx, FeatureScope(SceneChatSettings(), entries))
    assert set(ops) == {"open", "close"} and hook.count() == before + 1
    feature.detach(ctx)

    assert not ops and hook.count() == before
