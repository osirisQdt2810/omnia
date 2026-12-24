"""The facility: always on, its op there while it runs and gone after."""

from __future__ import annotations

from types import SimpleNamespace

from omnia.core.reviewer.web_injector import WebInjector
from omnia.plugins.reviewing.word_sound import WordSoundFacility


class TestWordSoundFacility:
    def test_the_op_comes_and_goes_with_it(self):
        web = WebInjector()
        ctx = SimpleNamespace(web=web, providers=None)
        facility = WordSoundFacility()

        facility.on_enable(ctx)
        assert ("word_sound", "say") in web._router._handlers

        facility.on_disable(ctx)
        assert web._router._handlers == {}
