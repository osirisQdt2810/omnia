"""Tests for the ``thread_view`` plugin itself: its registration and its enable/disable."""

from __future__ import annotations

import logging
import types

from omnia.core import anki_compat
from omnia.core.reviewer.web_injector import WebInjector
from omnia.plugins.thread_view import ThreadViewPlugin
from omnia.plugins.thread_view.config import ThreadViewSettings
from omnia.plugins.thread_view.integration import thread_reviewer


def _ctx(web: WebInjector):
    return types.SimpleNamespace(
        plugin_id="thread_view",
        settings=ThreadViewSettings(),
        log=logging.getLogger("omnia.test"),
        web=web,
    )


class TestRegistration:
    def test_is_a_reviewing_card_on_by_default_with_a_guide(self):
        from omnia.core.registry import get_registered

        cls = get_registered()["thread_view"]
        assert cls is ThreadViewPlugin
        assert (cls.group, cls.guide, cls.name) == (
            "Reviewing",
            "thread-view",
            "Conversation View",
        )
        assert cls.enabled_by_default is True
        assert cls.always_on is False

    def test_the_settings_form_is_derived_from_the_model(self):
        keys = [field.key for field in ThreadViewPlugin().config_schema()]
        assert keys == list(ThreadViewSettings.__fields__)


class TestLifecycle:
    def test_enable_draws_through_the_web_injector(self):
        web = WebInjector()
        ThreadViewPlugin().on_enable(_ctx(web))

        assert "omnia-style-thread_view" in web.collect_js("answer")
        handled, reply = web._router.dispatch("omnia:thread_view:load:x", None)
        assert handled is True
        assert reply["ok"] is False

    def test_disable_leaves_no_trace(self, monkeypatch):
        evals: list[str] = []
        monkeypatch.setattr(anki_compat, "reviewer_eval", evals.append)
        web = WebInjector()
        plugin = ThreadViewPlugin()
        plugin.on_enable(_ctx(web))

        plugin.on_disable(_ctx(web))

        assert web.collect_js("question") == ""
        assert web._router.dispatch("omnia:thread_view:load:1", None) == (False, None)
        assert evals == [thread_reviewer._REMOVE_JS]

    def test_disable_without_enable_is_harmless(self, monkeypatch):
        evals: list[str] = []
        monkeypatch.setattr(anki_compat, "reviewer_eval", evals.append)
        ThreadViewPlugin().on_disable(_ctx(WebInjector()))
        assert evals == [thread_reviewer._REMOVE_JS]
