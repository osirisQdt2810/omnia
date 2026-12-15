"""Where a batch reports: the do-nothing surfaces, and the tracker the plugin publishes.

The Browser's job reports through :class:`JobSlice` (tested beside it, in ``browser/``).
"""

from __future__ import annotations

from omnia.core.reviewer.answer_events import AnswerEvents
from omnia.core.system.concurrency.progress import JobTracker
from omnia.plugins.intelligence.smart_notes.generation.progress import (
    ProgressSurface,
    Silent,
)


class TestSilence:
    def test_it_says_nothing_and_never_cancels(self):
        quiet = Silent()

        quiet.start(4)
        quiet.publish(2, 4)
        quiet.finish()

        assert quiet.cancelled() is False


class TestSilenceStopsWhenTheProfileCloses:
    def test_a_clip_batch_nobody_sees_is_stopped_by_the_close(self, monkeypatch):
        # Nobody can press Stop on it, and Anki waits for it before it finishes closing.
        from omnia.core.system.concurrency import shutdown
        from omnia.plugins.intelligence.smart_notes.generation import progress

        registry = shutdown.ShutdownRegistry()
        monkeypatch.setattr(progress, "SHUTDOWN", registry)
        quiet = Silent()
        assert quiet.cancelled() is False

        registry.cancel_all()

        assert quiet.cancelled() is True


class TestTheBaseIsTheSilentOne:
    def test_a_surface_that_implements_nothing_still_works(self):
        # Deliberately not abstract: a batch must not fail because the thing drawing it does
        # not care about one of these.
        surface = ProgressSurface()

        surface.start(1)
        surface.publish(1, 1)
        surface.finish()

        assert surface.cancelled() is False


class TestThePluginPublishesItsProgress:
    """A reader finds the tracker by NAME, so nothing drawing it imports this plugin."""

    def _plugin_and_ctx(self):
        """A plugin and the minimum context its enable/disable path actually reads."""
        import logging
        import tempfile
        from pathlib import Path

        from omnia.core.intelligence.providers import ProviderHub
        from omnia.core.plugin import AddonPaths, PluginContext
        from omnia.core.reviewer.bottom_bar import BottomBar
        from omnia.core.reviewer.ease_pipeline import EasePipeline
        from omnia.core.reviewer.voice_input import VoiceInput
        from omnia.core.reviewer.web_injector import WebInjector
        from omnia.plugins.intelligence.smart_notes import SmartNotesPlugin
        from omnia.plugins.intelligence.smart_notes.config import SmartNotesSettings

        tmp = Path(tempfile.mkdtemp())
        return SmartNotesPlugin(), PluginContext(
            plugin_id="smart_notes",
            settings=SmartNotesSettings(),
            log=logging.getLogger("omnia.test"),
            ease=EasePipeline(),
            web=WebInjector(),
            bar=BottomBar(WebInjector()),
            voice=VoiceInput(WebInjector()),
            answers=AnswerEvents(WebInjector()),
            providers=ProviderHub(),
            paths=AddonPaths(tmp, tmp, tmp),
            config=None,  # not read by the enable/disable path exercised here
            reload_self=lambda: None,
        )

    def test_enable_publishes_and_disable_withdraws(self):
        from omnia.core.components import services
        from omnia.core.system.concurrency.progress import progress_service

        name = progress_service("smart_notes")
        plugin, ctx = self._plugin_and_ctx()
        try:
            plugin.on_enable(ctx)
            assert isinstance(services.lookup(name), JobTracker)

            plugin.on_disable(ctx)

            assert services.lookup(name) is None
        finally:
            plugin.on_disable(ctx)  # idempotent; guarantees the hooks are unsubscribed
            services.revoke(name)

    def test_the_same_tracker_survives_a_reload(self):
        """Because a batch outlives the plugin object that started it.

        ``PluginManager.reload`` rebuilds the plugin — saving a setting is enough — and a
        tracker owned by the instance would be replaced mid-batch by an empty one, so a running
        generation would appear to have stopped.
        """
        from omnia.core.components import services
        from omnia.core.system.concurrency.progress import progress_service

        name = progress_service("smart_notes")
        plugin, ctx = self._plugin_and_ctx()
        rebuilt, ctx2 = self._plugin_and_ctx()
        try:
            plugin.on_enable(ctx)
            first = services.lookup(name)
            plugin.on_disable(ctx)

            rebuilt.on_enable(ctx2)

            assert services.lookup(name) is first
        finally:
            # on_enable SUBSCRIBES hooks; leaving the rebuilt plugin enabled leaks a second
            # subscription into whatever runs next, which is how this first showed up — as a
            # failure in another file's "enable subscribes exactly one of each" test.
            rebuilt.on_disable(ctx2)
            services.revoke(name)
