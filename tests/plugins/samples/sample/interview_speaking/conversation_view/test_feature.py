"""Conversation View as a sample feature: its registration, and its attach and detach."""

from __future__ import annotations

import logging
import types

from omnia.core.registry import get_registered
from omnia.core.reviewer.web_injector import WebInjector
from omnia.core.system import anki_compat
from omnia.plugins.samples.sample import SAMPLE_FEATURE_REGISTRY
from omnia.plugins.samples.sample.interview_speaking.conversation_view import (
    ConversationViewFeature,
)
from omnia.plugins.samples.sample.interview_speaking.conversation_view.config import (
    ConversationViewNoteType,
    ConversationViewSettings,
)
from omnia.plugins.samples.sample.interview_speaking.conversation_view.reviewer import (
    panel as thread_reviewer,
)
from omnia.plugins.samples.sample.scope import FeatureScope


def _ctx(web: WebInjector):
    return types.SimpleNamespace(
        plugin_id="sample_library",
        log=logging.getLogger("omnia.test"),
        web=web,
    )


def _scope() -> FeatureScope:
    return FeatureScope(
        ConversationViewSettings(),
        {"Interview Speaking": ConversationViewNoteType(enabled=True)},
        ConversationViewNoteType(),
    )


class TestRegistration:
    def test_is_a_sample_feature_and_no_longer_a_plugin(self):
        assert SAMPLE_FEATURE_REGISTRY["thread_view"] is ConversationViewFeature
        assert "thread_view" not in get_registered()

    def test_keeps_its_name_guide_and_old_switch(self):
        cls = ConversationViewFeature
        assert (cls.id, cls.name, cls.guide, cls.legacy_plugin_id) == (
            "thread_view",
            "Conversation View",
            "thread-view",
            "thread_view",
        )
        assert (cls.config_model, cls.note_type_model) == (
            ConversationViewSettings,
            ConversationViewNoteType,
        )


class TestLifecycle:
    def test_attach_draws_through_the_web_injector_under_its_own_id(self):
        web = WebInjector()
        ConversationViewFeature().attach(_ctx(web), _scope())

        assert "omnia-style-thread_view" in web.collect_js("answer")
        handled, reply = web._router.dispatch("omnia:thread_view:load:x", None)
        assert handled is True
        assert reply["ok"] is False

    def test_detach_leaves_no_trace(self, monkeypatch):
        evals: list[str] = []
        monkeypatch.setattr(anki_compat, "reviewer_eval", evals.append)
        web = WebInjector()
        feature = ConversationViewFeature()
        feature.attach(_ctx(web), _scope())

        feature.detach(_ctx(web))

        assert web.collect_js("question") == ""
        assert web._router.dispatch("omnia:thread_view:load:1", None) == (False, None)
        assert evals == [thread_reviewer._REMOVE_JS]

    def test_detach_without_attach_is_harmless(self, monkeypatch):
        evals: list[str] = []
        monkeypatch.setattr(anki_compat, "reviewer_eval", evals.append)
        ConversationViewFeature().detach(_ctx(WebInjector()))
        assert evals == [thread_reviewer._REMOVE_JS]
